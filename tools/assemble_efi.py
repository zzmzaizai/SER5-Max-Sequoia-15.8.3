# -*- coding: utf-8 -*-
"""Assemble OC 1.0.8 install + daily EFI trees for Beelink SER5 Max (5800H).
Prep phase only: writes to staging dir, touches no disk partition.
"""
import argparse
import copy
import json
import os
from pathlib import Path
import plistlib
import re
import shutil
import subprocess
import uuid
import zipfile

from prepare_assets import ROOT, DOWNLOADS, OPENCORE as OC, MAX_EFI as CGART, PRO_CONFIG

KD = DOWNLOADS / "kexts"
SAMPLE = OC / "Docs/Sample.plist"
OUT = ROOT / "build/efi"
DEFAULT_IDENTITY = ROOT / "private/smbios.json"


def read_plist(path):
    with path.open("rb") as stream:
        return plistlib.load(stream)


def load_identity(path):
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if data["Model"] != "iMac20,1":
        raise ValueError("This baseline requires the iMac20,1 model")
    for key, size in (("SystemSerialNumber", 12), ("MLB", 17)):
        if not re.fullmatch("[A-Z0-9]{" + str(size) + "}", data[key]):
            raise ValueError(f"Invalid private identity field: {key}")
    data["SystemUUID"] = str(uuid.UUID(data["SystemUUID"])).upper()
    if uuid.UUID(data["SystemUUID"]).int == 0:
        raise ValueError("SystemUUID cannot be nil")
    rom = bytes.fromhex(data["ROM"])
    if len(rom) != 6 or not any(rom) or rom[0] & 1:
        raise ValueError("ROM must be a nonzero six-byte unicast address")
    return data


# Sections whose immediate child dict keys are dynamic (PCI paths / GUIDs).
FREE_FORM = {"DeviceProperties.Add", "DeviceProperties.Delete",
             "NVRAM.Add", "NVRAM.Delete", "NVRAM.Block", "Booter.MmioWhitelist"}

def merge_any(tpl, val, path=""):
    if path in FREE_FORM:
        return copy.deepcopy(val)
    if isinstance(tpl, dict) and isinstance(val, dict):
        out = {}
        for k, tv in tpl.items():
            p = f"{path}.{k}" if path else k
            out[k] = merge_any(tv, val[k], p) if k in val else copy.deepcopy(tv)
        return out
    if isinstance(tpl, list) and isinstance(val, list):
        if tpl and isinstance(tpl[0], dict) and val and isinstance(val[0], dict):
            return [merge_any(tpl[0], item, path + "[]") if isinstance(item, dict) else item
                    for item in val]
        return copy.deepcopy(val)
    return copy.deepcopy(val)

sample = read_plist(SAMPLE)
base = read_plist(CGART / "OC/config.plist")
zero = read_plist(PRO_CONFIG)
cfg    = merge_any(sample, base)

# ---- Kernel.Patch: zer0bytz Sequoia-proven set, re-templated to 1.0.8 fields ----
ptpl = sample["Kernel"]["Patch"][0]
cfg["Kernel"]["Patch"] = [merge_any(ptpl, p, "Kernel.Patch[]") for p in zero["Kernel"]["Patch"]]

# ---- Kernel.Add: curated kext list ----
atpl = sample["Kernel"]["Add"][0]
INSTALL_KEXTS = [
    ("Lilu.kext", "", ""), ("VirtualSMC.kext", "", ""), ("NootedRed.kext", "", ""),
    ("AppleALC_5800H.kext", "", ""), ("RealtekRTL8111.kext", "", ""),
    ("AppleMCEReporterDisabler.kext", "21.0.0", ""),
    ("NVMeFix.kext", "", ""), ("RestrictEvents.kext", "", ""),
    ("USBToolBox.kext", "", ""), ("UTBMap.kext", "", ""), ("FeatureUnlock.kext", "", ""),
]
DAILY_EXTRA = [
    ("itlwm.kext", "", ""), ("IntelBluetoothFirmware.kext", "", ""),
    ("IntelBTPatcher.kext", "", ""), ("BlueToolFixup.kext", "", ""),
]
def numeric_version(version):
    parts = tuple(int(part) for part in version.split("."))
    while parts and parts[-1] == 0:
        parts = parts[:-1]
    return parts


def build_kext_entries(kext_root, selected_kexts):
    entries = []
    loaded = {}
    for bundle, min_kernel, max_kernel in selected_kexts:
        bundle_path = kext_root / bundle
        plist_path = "Contents/Info.plist"
        with (bundle_path / plist_path).open("rb") as stream:
            info = plistlib.load(stream)
        identifier = info["CFBundleIdentifier"]
        if identifier in loaded:
            raise RuntimeError(f"{bundle}: duplicate bundle identifier {identifier}")

        executable = info.get("CFBundleExecutable", "")
        executable_path = ""
        if executable:
            executable_path = f"Contents/MacOS/{executable}"
            if Path(executable).name != executable or not (bundle_path / executable_path).is_file():
                raise RuntimeError(f"{bundle}: missing or invalid executable {executable_path}")

        # Apple libraries are provided by macOS; injected dependencies must precede their clients.
        for dependency, required_version in info.get("OSBundleLibraries", {}).items():
            if dependency.startswith("com.apple."):
                continue
            provider = loaded.get(dependency)
            if provider is None:
                raise RuntimeError(f"{bundle}: load dependency {dependency} first")
            required = numeric_version(required_version)
            provided = numeric_version(provider["CFBundleVersion"])
            minimum = numeric_version(provider.get("OSBundleCompatibleVersion", "0"))
            if not minimum <= required <= provided:
                raise RuntimeError(f"{bundle}: {dependency} does not provide version {required_version}")

        entry = copy.deepcopy(atpl)
        entry.update(BundlePath=bundle, Enabled=True, MinKernel=min_kernel, MaxKernel=max_kernel,
                     Comment="", ExecutablePath=executable_path, PlistPath=plist_path)
        entries.append(entry)
        loaded[identifier] = info
    return entries


def build_config(kext_root, selected_kexts, daily, private_identity):
    c = copy.deepcopy(cfg)
    c["Kernel"]["Add"] = build_kext_entries(kext_root, selected_kexts)

    # Windows PCI location PCIROOT(0)#PCI(0102)#PCI(0000) is this machine's RTL8168.
    devices = c["DeviceProperties"]["Add"]
    ethernet = devices.setdefault("PciRoot(0x0)/Pci(0x1,0x2)/Pci(0x0,0x0)", {})
    ethernet["built-in"] = b"\x01"
    # The reference EFI includes a built-in override on a PCI branch absent on this machine.
    devices.pop("PciRoot(0x0)/Pci(0x2,0x2)/Pci(0x0,0x0)", None)

    identity = {key: private_identity[key] for key in ("SystemSerialNumber", "MLB", "SystemUUID")}
    identity["ROM"] = bytes.fromhex(private_identity["ROM"])
    reference_identity = base["PlatformInfo"]["Generic"]
    if any(not value or value == reference_identity.get(key) for key, value in identity.items()):
        raise RuntimeError("SMBIOS identity is blank or reuses a value from the public EFI")

    platform = c["PlatformInfo"]
    platform["Generic"].update(identity, SystemProductName=private_identity["Model"])
    platform.update(Automatic=True, UpdateDataHub=True, UpdateNVRAM=True, UpdateSMBIOS=True,
                    UpdateSMBIOSMode="Custom")
    # Retain the macOS-specific SMBIOS table when Windows is opened through the picker.
    c["Kernel"]["Quirks"]["CustomSMBIOSGuid"] = True
    sec = c["Misc"]["Security"]
    sec["ScanPolicy"] = 0
    sec["DmgLoading"] = "Signed"
    sec["AllowSetDefault"] = False
    sec["SecureBootModel"] = "Default" if daily else "Disabled"
    b = c["Misc"]["Boot"]
    b["PickerMode"] = "Builtin"
    b["HideAuxiliary"] = False
    b["ShowPicker"] = True
    if not daily:
        # Wait for an explicit Recovery selection during the first boot test.
        b["Timeout"] = 0
    b["LauncherOption"] = "Disabled"
    c["UEFI"]["Quirks"]["RequestBootVarRouting"] = True
    c["UEFI"]["APFS"]["HideVerbose"] = False if daily else True
    # No boot chime in this build.
    c["UEFI"]["Audio"]["AudioSupport"] = False
    # Drivers: minimal, proven set.
    c["UEFI"]["Drivers"] = [{"Path": p, "Enabled": True, "Comment": "", "HideVerbose": False,
                             "LoadEarly": False, "Arguments": ""}
                            for p in ["OpenRuntime.efi", "HfsPlus.efi", "ResetNvramEntry.efi"]]
    # Drivers are already in the 1.0.8 Sample schema (Comment, HideVerbose, etc.).
    # ACPI: four proven SSDTs only (SSDT-USBW deferred per plan).
    at = sample["ACPI"]["Add"][0]
    c["ACPI"]["Add"] = [merge_any(at, {"Path": p, "Enabled": True}, "ACPI.Add[]")
                        for p in ["SSDT-CPUR.aml", "SSDT-EC.aml", "SSDT-USB-Reset.aml", "SSDT-USBX.aml"]]
    return c

# ---- file staging ----
def copy_tree_to(src, dst):
    if os.path.isdir(src):
        shutil.copytree(src, dst, dirs_exist_ok=True)
    else:
        raise RuntimeError("missing " + src)

def extract_kext(zip_path, member_prefix, dest_kext):
    bundle_root = Path(dest_kext).resolve()
    with zipfile.ZipFile(zip_path) as z:
        names = z.namelist()
        if member_prefix.endswith(".kext") and (member_prefix + "/") not in names:
            raise RuntimeError("kext not in zip: " + member_prefix)
        pref = member_prefix.rstrip("/") + "/"
        found = False
        for n in names:
            if n.startswith(pref):
                rel = n[len(pref):]
                if not rel:
                    continue
                target = (bundle_root / rel).resolve()
                if not target.is_relative_to(bundle_root):
                    raise RuntimeError(f"kext archive member escapes its bundle: {n}")
                if n.endswith("/"):
                    os.makedirs(target, exist_ok=True)
                else:
                    os.makedirs(os.path.dirname(target), exist_ok=True)
                    with z.open(n) as s, open(target, "wb") as f:
                        shutil.copyfileobj(s, f)
                found = True
        if not found:
            raise RuntimeError("no members for " + member_prefix + " in " + zip_path)

KEXT_SRC = {
  "Lilu.kext": (os.path.join(KD, "Lilu-1.7.2-RELEASE.zip"), "Lilu.kext"),
  "VirtualSMC.kext": (os.path.join(KD, "VirtualSMC-1.3.8-RELEASE.zip"), "Kexts/VirtualSMC.kext"),
  "NootedRed.kext": (os.path.join(KD, "NootedRed-0.8.10-RELEASE.zip"), "NootedRed.kext"),
  "RealtekRTL8111.kext": (os.path.join(KD, "RealtekRTL8111-V3.0.0.zip"),
                          "RealtekRTL8111-V3.0.0/Release/RealtekRTL8111.kext"),
  "itlwm.kext": (os.path.join(KD, "itlwm_v2.3.0_stable.kext.zip"), "itlwm.kext"),
  "IntelBluetoothFirmware.kext": (os.path.join(KD, "IntelBluetooth-v2.4.0.zip"), "IntelBluetoothFirmware.kext"),
  "IntelBTPatcher.kext": (os.path.join(KD, "IntelBluetooth-v2.4.0.zip"), "IntelBTPatcher.kext"),
  "BlueToolFixup.kext": (os.path.join(KD, "BlueToolFixup-2.7.2-RELEASE.zip"), "BlueToolFixup.kext"),
}
def build_efi(root, daily, identity):
    oc = os.path.join(root, "EFI", "OC")
    bo = os.path.join(root, "EFI", "BOOT")
    for d in (oc, os.path.join(oc, "Kexts"), os.path.join(oc, "Drivers"),
              os.path.join(oc, "ACPI"), bo, os.path.join(oc, "Resources")):
        os.makedirs(d, exist_ok=True)
    # binaries
    shutil.copy2(os.path.join(OC, "X64", "EFI", "BOOT", "BOOTx64.efi"), os.path.join(bo, "BOOTx64.efi"))
    shutil.copy2(os.path.join(OC, "X64", "EFI", "OC", "OpenCore.efi"), os.path.join(oc, "OpenCore.efi"))
    for drv in ["OpenRuntime.efi", "ResetNvramEntry.efi"]:
        shutil.copy2(os.path.join(OC, "X64", "EFI", "OC", "Drivers", drv),
                     os.path.join(oc, "Drivers", drv))
    shutil.copy2(KD / "HfsPlus.efi", Path(oc) / "Drivers/HfsPlus.efi")
    # kexts
    selected_kexts = INSTALL_KEXTS + (DAILY_EXTRA if daily else [])
    for kn, _, _ in selected_kexts:
        if kn in KEXT_SRC:
            z, member = KEXT_SRC[kn]
            extract_kext(z, member, os.path.join(oc, "Kexts", kn))
        else:
            copy_tree_to(os.path.join(CGART, "OC", "Kexts", kn), os.path.join(oc, "Kexts", kn))
    # SSDTs
    for sdt in ["SSDT-CPUR.aml", "SSDT-EC.aml", "SSDT-USB-Reset.aml", "SSDT-USBX.aml"]:
        shutil.copy2(os.path.join(CGART, "OC", "ACPI", sdt), os.path.join(oc, "ACPI", sdt))
    # config
    config_path = Path(oc) / "config.plist"
    with config_path.open("wb") as f:
        plistlib.dump(build_config(Path(oc) / "Kexts", selected_kexts, daily, identity), f, sort_keys=True)
    validator = Path(OC) / "Utilities" / "ocvalidate" / "ocvalidate.exe"
    subprocess.run([str(validator), str(config_path)], check=True)
    print(f"{root.name}: validated {len(selected_kexts)} kexts and their dependencies", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--identity", type=Path, default=DEFAULT_IDENTITY)
    args = parser.parse_args()
    identity = load_identity(args.identity)
    macserial = OC / "Utilities/macserial/macserial.exe"
    result = subprocess.run([str(macserial), "--verify", identity["MLB"]], capture_output=True, text=True)
    if result.returncode or "valid" not in result.stdout.lower() or "invalid" in result.stdout.lower():
        raise ValueError("The private identity failed the macserial MLB checksum")
    output = OUT
    staging = output / ".assemble"
    variants = {"install": False, "daily": True}
    for path in (output, staging, *(output / name for name in variants)):
        if path.resolve() != path:
            raise RuntimeError(f"Assembly paths must not redirect outside their location: {path}")
    output.mkdir(parents=True, exist_ok=True)
    staging.mkdir()  # Refuse to overlap another assembly or overwrite interrupted staging.
    previous = staging / "previous"
    previous.mkdir()
    published = []
    try:
        for name, daily in variants.items():
            build_efi(staging / name, daily, identity)
        for name in variants:
            destination = output / name
            if destination.exists():
                destination.rename(previous / name)
            (staging / name).rename(destination)
            published.append(name)
    except BaseException:
        for name in reversed(published):
            (output / name).rename(staging / name)
        for backup in previous.iterdir():
            backup.rename(output / backup.name)
        shutil.rmtree(staging)
        raise
    shutil.rmtree(staging)
    print(f"Published install and daily EFI trees under {output}")


if __name__ == "__main__":
    main()
