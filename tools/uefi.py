"""Inspect GPT and UEFI variables, or register this project's OpenCore entry on Windows."""

import argparse
import ctypes as c
from ctypes import wintypes as w
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import struct
import subprocess
import uuid
import zlib

from prepare_assets import ROOT, sha256


GLOBAL_VARIABLES = "{8BE4DF61-93CA-11D2-AA0D-00E098032B8C}"
RECOVERY_PATH = r"\EFI\BOOT\BOOTX64.EFI"
DAILY_PATH = r"\EFI\OC\OpenCore.efi"
WINDOWS_PATH = r"\efi\microsoft\boot\bootmgfw.efi"


class Luid(c.Structure):
    _fields_ = [("LowPart", w.DWORD), ("HighPart", w.LONG)]


class Privileges(c.Structure):
    _fields_ = [("PrivilegeCount", w.DWORD), ("Luid", Luid), ("Attributes", w.DWORD)]


class Firmware:
    def __init__(self):
        self.kernel = c.WinDLL("kernel32", use_last_error=True)
        advapi = c.WinDLL("advapi32", use_last_error=True)
        self.kernel.GetCurrentProcess.restype = w.HANDLE
        self.kernel.CloseHandle.argtypes = [w.HANDLE]
        advapi.OpenProcessToken.argtypes = [w.HANDLE, w.DWORD, c.POINTER(w.HANDLE)]
        advapi.LookupPrivilegeValueW.argtypes = [w.LPCWSTR, w.LPCWSTR, c.POINTER(Luid)]
        advapi.AdjustTokenPrivileges.argtypes = [w.HANDLE, w.BOOL, c.POINTER(Privileges), w.DWORD,
                                                c.c_void_p, c.c_void_p]
        self.get = self.kernel.GetFirmwareEnvironmentVariableExW
        self.get.argtypes = [w.LPCWSTR, w.LPCWSTR, c.c_void_p, w.DWORD, c.POINTER(w.DWORD)]
        self.get.restype = w.DWORD
        self.set = self.kernel.SetFirmwareEnvironmentVariableExW
        self.set.argtypes = [w.LPCWSTR, w.LPCWSTR, c.c_void_p, w.DWORD, w.DWORD]
        self.set.restype = w.BOOL

        token = w.HANDLE()
        if not advapi.OpenProcessToken(self.kernel.GetCurrentProcess(), 0x28, c.byref(token)):
            raise c.WinError(c.get_last_error())
        try:
            luid = Luid()
            if not advapi.LookupPrivilegeValueW(None, "SeSystemEnvironmentPrivilege", c.byref(luid)):
                raise c.WinError(c.get_last_error())
            c.set_last_error(0)
            if not advapi.AdjustTokenPrivileges(token, False, c.byref(Privileges(1, luid, 2)), 0, None, None) or c.get_last_error():
                raise c.WinError(c.get_last_error())
        finally:
            self.kernel.CloseHandle(token)

    def read(self, name):
        buffer = c.create_string_buffer(65536)
        attributes = w.DWORD()
        length = self.get(name, GLOBAL_VARIABLES, buffer, len(buffer), c.byref(attributes))
        if length:
            return buffer.raw[:length], attributes.value
        error = c.get_last_error()
        if error == 203:  # ERROR_ENVVAR_NOT_FOUND
            return None
        raise c.WinError(error)

    def write(self, name, data, attributes=7):
        buffer = c.create_string_buffer(data)
        if not self.set(name, GLOBAL_VARIABLES, buffer, len(data), attributes):
            raise c.WinError(c.get_last_error())
        if self.read(name) != (data, attributes):
            raise ValueError(f"Readback failed: {name}")


def read_gpt(disk_number, sector_size):
    with open(rf"\\.\PhysicalDrive{disk_number}", "rb", buffering=0) as disk:
        def read_sectors(lba, count):
            disk.seek(lba * sector_size)
            data = disk.read(count * sector_size)
            if len(data) != count * sector_size:
                raise ValueError("Short GPT read")
            return data

        def table_at(lba):
            header = read_sectors(lba, 1)
            length, expected = struct.unpack_from("<II", header, 12)
            if header[:8] != b"EFI PART" or not 92 <= length <= sector_size:
                raise ValueError("Invalid GPT header")
            if zlib.crc32(header[:16] + b"\0" * 4 + header[20:length]) != expected:
                raise ValueError("GPT header CRC mismatch")
            here, other = struct.unpack_from("<QQ", header, 24)
            start, count, entry_size, expected = struct.unpack_from("<QIII", header, 72)
            if here != lba or not 1 <= count <= 128 or entry_size != 128:
                raise ValueError("Unsupported GPT table layout")
            table = read_sectors(start, (count * entry_size + sector_size - 1) // sector_size)[:count * entry_size]
            if zlib.crc32(table) != expected:
                raise ValueError("GPT table CRC mismatch")
            return table, other

        primary, other = table_at(1)
        backup, first = table_at(other)
    if first != 1 or backup != primary:
        raise ValueError("Primary and secondary GPT tables disagree")
    partitions = {}
    for slot, begin in enumerate(range(0, len(primary), 128), start=1):
        entry = primary[begin:begin + 128]
        if entry[:16] != b"\0" * 16:
            guid = str(uuid.UUID(bytes_le=entry[16:32]))
            start, end = struct.unpack_from("<QQ", entry, 32)
            partitions[guid] = {"guid": guid, "slot": slot, "startLba": start, "sectors": end - start + 1}
    return partitions


def decode_entry(data):
    flags, length = struct.unpack_from("<IH", data)
    separator = next(i for i in range(6, len(data) - 1, 2) if data[i:i + 2] == b"\0\0")
    result = {"name": data[6:separator].decode("utf-16le"), "flags": flags}
    offset = separator + 2
    end = offset + length
    while offset < end:
        kind, subtype, size = struct.unpack_from("<BBH", data, offset)
        if size < 4 or offset + size > end or end > len(data):
            raise ValueError("Malformed EFI device path")
        if (kind, subtype, size) == (4, 1, 42):
            slot, start, count = struct.unpack_from("<IQQ", data, offset + 4)
            result.update(slot=slot, startLba=start, sectors=count,
                          guid=str(uuid.UUID(bytes_le=data[offset + 24:offset + 40])))
        if (kind, subtype) == (4, 4):
            result["path"] = data[offset + 4:offset + size].decode("utf-16le").rstrip("\0")
        offset += size
    return result


def encode_entry(partition, name, path):
    signature = uuid.UUID(partition["guid"]).bytes_le
    hard_drive = struct.pack("<BBHIQQ16sBB", 4, 1, 42, partition["slot"], partition["startLba"],
                             partition["sectors"], signature, 2, 2)
    file_path = (path + "\0").encode("utf-16le")
    nodes = hard_drive + struct.pack("<BBH", 4, 4, 4 + len(file_path)) + file_path + b"\x7f\xff\x04\x00"
    return struct.pack("<IH", 1, len(nodes)) + (name + "\0").encode("utf-16le") + nodes


def numbers(variable):
    return [number for number, in struct.iter_unpack("<H", variable[0])] if variable else []


def boot_name(number):
    return f"Boot{number:04X}"


def powershell_json(command):
    result = subprocess.run(["powershell.exe", "-NoProfile", "-Command", command], capture_output=True,
                            check=True, text=True)
    return json.loads(result.stdout)


def inspect(firmware, disk_number):
    disk = powershell_json(f"Get-Disk -Number {disk_number} | Select-Object LogicalSectorSize | ConvertTo-Json -Compress")
    partitions = read_gpt(disk_number, disk["LogicalSectorSize"])
    order = numbers(firmware.read("BootOrder"))
    entries = []
    for number in order:
        name = boot_name(number)
        variable = firmware.read(name)
        entries.append({"variable": name, **(decode_entry(variable[0]) if variable else {"missing": True})})
    return {"diskNumber": disk_number, "gpt": list(partitions.values()), "order": entries,
            "current": [boot_name(n) for n in numbers(firmware.read("BootCurrent"))],
            "next": [boot_name(n) for n in numbers(firmware.read("BootNext"))]}


def backup(firmware, order, alias):
    parent = ROOT / "private"
    if parent.resolve() != parent:
        raise ValueError("The private backup path resolves outside the repository")
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    destination = parent / f"uefi-{timestamp}"
    destination.mkdir(parents=True)
    attributes = {}
    for name in dict.fromkeys(["BootOrder", "BootNext", "BootCurrent", alias, *(boot_name(n) for n in order)]):
        variable = firmware.read(name)
        if variable:
            (destination / f"{name}.bin").write_bytes(variable[0])
            attributes[name] = variable[1]
    (destination / "attributes.json").write_text(json.dumps(attributes, indent=2) + "\n", encoding="utf-8")
    return destination


def register(firmware, drive, expected_guid, variant):
    selection = powershell_json(
        "$ErrorActionPreference = 'Stop'; "
        f"$p = Get-Partition -DriveLetter {drive}; $v = Get-Volume -DriveLetter {drive}; "
        "$d = Get-Disk -Number $p.DiskNumber; "
        "@{ guid=$p.Guid; disk=$p.DiskNumber; offset=$p.Offset; size=$p.Size; "
        "system=($p.IsSystem -or $p.IsBoot); fs=$v.FileSystem; sector=$d.LogicalSectorSize } | ConvertTo-Json -Compress"
    )
    if str(uuid.UUID(selection["guid"].strip("{}"))) != expected_guid or selection["system"] or selection["fs"] != "FAT32":
        raise ValueError("The selected letter must be the intended non-Windows FAT32 partition")
    sector = selection["sector"]
    part = read_gpt(selection["disk"], sector)[expected_guid]
    if part["startLba"] * sector != selection["offset"] or part["sectors"] * sector != selection["size"]:
        raise ValueError("Windows partition bounds differ from raw GPT")

    volume = Path(f"{drive}:/")
    if (volume / WINDOWS_PATH.lstrip("\\").replace("\\", "/")).exists():
        raise ValueError("The selected volume contains Windows Boot Manager")
    one_time = variant == "recovery"
    if one_time:
        from media import verify
        verify(volume)
        path, label = RECOVERY_PATH, "Sequoia Setup"
    else:
        relative = "EFI/OC/OpenCore.efi"
        stage = ROOT / "build/efi/daily"
        for file in (relative, "EFI/OC/config.plist"):
            if sha256(volume / file) != sha256(stage / file):
                raise ValueError(f"Deployed daily file differs from staging: {file}")
        path, label = DAILY_PATH, "OpenCore - Sequoia"

    before = firmware.read("BootOrder")
    order = numbers(before)
    protected = firmware.read(boot_name(order[0])) if order else None
    if not protected or decode_entry(protected[0]).get("path", "").lower() != WINDOWS_PATH:
        raise ValueError("Confirm Windows Boot Manager is currently first in the firmware menu")
    if firmware.read("BootNext"):
        raise ValueError("A one-time boot is already scheduled")
    data = encode_entry(part, label, path)
    expected = decode_entry(data)
    scanned = dict.fromkeys([*order, *range(0x20, 0x100)])
    known = {n: firmware.read(boot_name(n)) for n in scanned}
    matches = []
    for n, item in known.items():
        if item:
            existing = decode_entry(item[0])
            if existing.get("path", "").casefold() == path.casefold() and {**existing, "path": path} == expected:
                matches.append(n)
    free = next((n for n in range(0x20, 0x100) if known[n] is None), None)
    if len(matches) > 1 or not matches and free is None:
        raise ValueError("Ambiguous existing entries or no free boot variable")
    number = matches[0] if matches else free
    alias = boot_name(number)
    saved = backup(firmware, order, alias)
    print(f"Saved firmware variables to {saved.relative_to(ROOT)}", flush=True)
    if firmware.read("BootOrder") != before or firmware.read("BootNext") is not None or firmware.read(alias) != known[number]:
        raise ValueError("Firmware entries changed during preparation")
    if not matches:
        firmware.write(alias, data)
    if not one_time and number not in order:
        new_order = [order[0], number, *order[1:]]
        firmware.write("BootOrder", struct.pack(f"<{len(new_order)}H", *new_order), before[1])
    firmware.write("BootNext", struct.pack("<H", number))
    print(f"Next boot: {alias} {label}. Windows Boot Manager remains first for normal startup.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    info = commands.add_parser("inspect")
    info.add_argument("--disk", type=int, required=True)
    setup = commands.add_parser("register")
    setup.add_argument("--drive", required=True)
    setup.add_argument("--guid", type=uuid.UUID, required=True)
    setup.add_argument("--variant", choices=("recovery", "daily"), required=True)
    args = parser.parse_args()
    if args.command == "inspect":
        if args.disk < 0:
            parser.error("--disk must be nonnegative")
        print(json.dumps(inspect(Firmware(), args.disk), indent=2))
    else:
        if not re.fullmatch(r"[A-Za-z]", args.drive):
            parser.error("--drive must be one drive letter without a colon")
        register(Firmware(), args.drive.upper(), str(args.guid), args.variant)


if __name__ == "__main__":
    main()
