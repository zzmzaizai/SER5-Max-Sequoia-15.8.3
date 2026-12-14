"""Stage a local Recovery tree or verify a copied FAT32 medium, without formatting it."""

import argparse
from pathlib import Path
import shutil
import subprocess

from prepare_assets import OPENCORE, RECOVERY, ROOT, sha256, verify_recovery


STAGE = ROOT / "build/recovery-media"
INSTALL_EFI = ROOT / "build/efi/install/EFI"
LABEL = b"Sequoia Recovery - INSTALL"


def payload(root):
    result = {}
    for folder in ("EFI", "com.apple.recovery.boot"):
        current = root / folder
        if not current.is_dir():
            raise ValueError(f"Missing media directory: {current}")
        for path in current.rglob("*"):
            if path.is_file():
                result[path.relative_to(root).as_posix()] = sha256(path)
    return result


def stage():
    if not (INSTALL_EFI / "OC/config.plist").is_file():
        raise ValueError("Assemble the installation EFI first")
    if STAGE.resolve() != STAGE or STAGE.exists():
        raise ValueError("Preserve or move the previous build/recovery-media before restaging")
    verify_recovery()
    STAGE.mkdir(parents=True)
    shutil.copytree(INSTALL_EFI, STAGE / "EFI")
    media_recovery = STAGE / "com.apple.recovery.boot"
    media_recovery.mkdir()
    for name in ("BaseSystem.dmg", "BaseSystem.chunklist"):
        shutil.copy2(RECOVERY / name, media_recovery / name)
    (media_recovery / ".contentDetails").write_bytes(LABEL)
    print(f"Staged {len(payload(STAGE))} files at {STAGE}")


def verify(root):
    wanted = payload(STAGE)
    actual = payload(root)
    if wanted != actual:
        mismatches = sorted(name for name in actual.keys() | wanted.keys() if actual.get(name) != wanted.get(name))
        raise ValueError("Media SHA-256 or file list mismatch: " + ", ".join(mismatches))
    validator = OPENCORE / "Utilities/ocvalidate/ocvalidate.exe"
    subprocess.run([str(validator), str(root / "EFI/OC/config.plist")], check=True)
    print(f"Verified {len(wanted)} files against the staged medium")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("stage")
    check = commands.add_parser("verify")
    check.add_argument("destination", type=Path)
    args = parser.parse_args()
    if args.command == "stage":
        stage()
    else:
        verify(args.destination.resolve())


if __name__ == "__main__":
    main()
