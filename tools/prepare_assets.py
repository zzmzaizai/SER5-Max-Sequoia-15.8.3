"""Fetch and verify the pinned upstream material in the local downloads directory."""

import argparse
import hashlib
import io
import json
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile


ROOT = Path(__file__).resolve().parents[1]
DOWNLOADS = ROOT / "downloads"
OPENCORE = DOWNLOADS / "OC-1.0.8"
RECOVERY = DOWNLOADS / "com.apple.recovery.boot"
MAX_EFI = DOWNLOADS / "refs" / "max" / "EFI"
PRO_CONFIG = DOWNLOADS / "refs" / "pro" / "config.plist"
LOCK = ROOT / "assets.lock.json"


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def verify_file(path, asset):
    if not path.is_file() or path.stat().st_size != asset["bytes"] or sha256(path) != asset["sha256"]:
        raise ValueError(f"Missing or different from assets.lock.json: {path.relative_to(ROOT)}")


def asset_path(relative):
    destination = DOWNLOADS / relative
    if destination.resolve() != destination or not destination.is_relative_to(DOWNLOADS):
        raise ValueError(f"Invalid asset location: {relative}")
    return destination


def fetch(asset, offline):
    target = asset_path(asset["file"])
    if target.exists() or offline:
        verify_file(target, asset)
    else:
        target.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=target.parent) as scratch:
            temporary = Path(scratch) / target.name
            request = urllib.request.Request(asset["url"], headers={"User-Agent": "SER5-Max-Sequoia-assets/1"})
            with urllib.request.urlopen(request, timeout=60) as response, temporary.open("xb") as output:
                shutil.copyfileobj(response, output)
            verify_file(temporary, asset)
            temporary.replace(target)
    print(f"Verified {asset['file']}", flush=True)


def extract_file(archive, name, target):
    target = asset_path(target.relative_to(DOWNLOADS))
    target.parent.mkdir(parents=True, exist_ok=True)
    with archive.open(name) as source, target.open("wb") as destination:
        shutil.copyfileobj(source, destination)


def unpack_build_inputs():
    with zipfile.ZipFile(DOWNLOADS / "OpenCore-1.0.8-RELEASE.zip") as archive:
        for name in archive.namelist():
            if name.startswith(("Docs/", "X64/EFI/", "Utilities/")) and not name.endswith("/"):
                extract_file(archive, name, OPENCORE / name)

    with zipfile.ZipFile(DOWNLOADS / "kexts/cgartlab-SER5-Max-4e81e96.zip") as archive:
        for name in archive.namelist():
            _, _, relative = name.partition("/EFI/OC/")
            if relative and not relative.endswith("/") and relative.startswith(("config.plist", "ACPI/", "Kexts/")):
                extract_file(archive, name, MAX_EFI / "OC" / relative)

    with zipfile.ZipFile(DOWNLOADS / "kexts/zer0bytz-SER5-Pro-96e4797.zip") as archive:
        nested, = [name for name in archive.namelist() if name.endswith("Sequoia 15.5.zip")]
        with zipfile.ZipFile(io.BytesIO(archive.read(nested))) as efi:
            extract_file(efi, "EFI/OC/config.plist", PRO_CONFIG)


def verify_recovery():
    data = json.loads(LOCK.read_text(encoding="utf-8"))
    for asset in data["assets"]:
        if asset["group"] == "recovery":
            verify_file(asset_path(asset["file"]), asset)
    verifier = runpy.run_path(str(OPENCORE / "Utilities/macrecovery/macrecovery.py"))["verify_image"]
    verifier(RECOVERY / "BaseSystem.dmg", RECOVERY / "BaseSystem.chunklist")


def prepare_recovery(assets, recovery, offline):
    missing = []
    for asset in assets:
        target = asset_path(asset["file"])
        if target.exists() or offline:
            verify_file(target, asset)
        else:
            missing.append(asset)
    if missing:
        with tempfile.TemporaryDirectory(dir=DOWNLOADS) as scratch:
            tool = OPENCORE / "Utilities/macrecovery/macrecovery.py"
            subprocess.run([sys.executable, str(tool), "-b", recovery["boardId"],
                            "-m", "00000000000000000", "-os", recovery["osType"], "-n", "BaseSystem",
                            "-o", scratch, "download"], check=True)
            for asset in assets:
                verify_file(Path(scratch) / Path(asset["file"]).name, asset)
            for asset in missing:
                target = asset_path(asset["file"])
                target.parent.mkdir(parents=True, exist_ok=True)
                (Path(scratch) / target.name).replace(target)
    verify_recovery()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true", help="verify only the local cached assets")
    parser.add_argument("--efi-only", action="store_true", help="skip the Recovery payload")
    parser.add_argument("--with-heliport", action="store_true")
    parser.add_argument("--with-full-installer", action="store_true")
    args = parser.parse_args()
    data = json.loads(LOCK.read_text(encoding="utf-8"))
    groups = {"efi"}
    if args.with_heliport:
        groups.add("extras")
    if args.with_full_installer:
        groups.add("full")
    for asset in data["assets"]:
        if asset["group"] in groups:
            fetch(asset, args.offline)
    unpack_build_inputs()
    if not args.efi_only:
        assets = [asset for asset in data["assets"] if asset["group"] == "recovery"]
        prepare_recovery(assets, data["recovery"], args.offline)


if __name__ == "__main__":
    main()
