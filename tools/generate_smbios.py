"""Generate a new private iMac20,1 identity with the pinned OpenCore macserial."""

import argparse
import json
from pathlib import Path
import re
import secrets
import subprocess
import uuid

from prepare_assets import OPENCORE, ROOT


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "private/smbios.json")
    args = parser.parse_args()
    destination = args.output.resolve()
    private = ROOT / "private"
    if not destination.is_relative_to(private) or private.resolve() != private:
        parser.error("--output must resolve inside this project's private directory")
    if destination.exists():
        parser.error("This identity already exists. Preserve it for the same machine.")

    generator = OPENCORE / "Utilities/macserial/macserial.exe"
    run = subprocess.run([str(generator), "-m", "iMac20,1", "-g", "-n", "1"],
                         capture_output=True, text=True, check=True)
    match = re.fullmatch(r"\s*([A-Z0-9]{12})\s*\|\s*([A-Z0-9]{17})\s*", run.stdout)
    if not match:
        raise ValueError("macserial did not return a serial and MLB pair")
    serial, mlb = match.groups()
    rom = bytearray(secrets.token_bytes(6))
    rom[0] = (rom[0] & 0xFC) | 0x02
    data = {"Model": "iMac20,1", "SystemSerialNumber": serial, "MLB": mlb,
            "SystemUUID": str(uuid.uuid4()).upper(), "ROM": rom.hex().upper()}
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("x", encoding="utf-8") as stream:
        json.dump(data, stream, indent=2)
        stream.write("\n")
    print(f"Private identity written to {destination.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
