# Beelink SER5 Max · macOS Sequoia Dual Boot

[简体中文](README.md) · **English** · [日本語](README.ja.md) · [Français](README.fr.md)

Prepare your installation media from Windows 10, install Sequoia over the network with Apple Recovery, then switch between the two systems in OpenCore. **Start with a USB drive or use your internal disk.** The separate Windows Boot Manager entry gives you a way back into Windows.

- **Test machine** Beelink SER5 Max · Ryzen 7 5800H · Vega integrated graphics · Intel AX200 · Realtek RTL8168
- **Tested versions** macOS Sequoia 15.8.3 (24H241) · Windows 10 · OpenCore 1.0.8 RELEASE

## Choose your installation route

| What you have | Where to start |
| --- | --- |
| Windows 10 and a USB drive | [USB installation (Chinese)](docs/usb.md). Create a FAT32 startup drive in Windows and use Ethernet to install from Recovery. |
| Windows 10 and an internal NTFS data volume you can shrink | [Installation without USB (Chinese)](docs/no-usb.md). Create a temporary FAT32 volume on the internal GPT disk and reclaim its space after testing both systems. |

Use the [preparation guide (Chinese)](docs/preparation.md) to check the CPU, network adapters, audio codec, and USB layout, and to back up your EFI files and firmware boot entries. Hardware can vary within the same model. Both routes use Ethernet to reach Apple's servers.

## Quick start

Install Git and Python 3.10 or later on Windows. Clone the project, then run the build commands from the repository root. [Project on GitHub](https://github.com/zzmzaizai/SER5-Max-Sequoia-15.8.3)

```powershell
git clone https://github.com/zzmzaizai/SER5-Max-Sequoia-15.8.3.git
Set-Location SER5-Max-Sequoia-15.8.3
py -3 tools/prepare_assets.py --with-heliport
py -3 tools/generate_smbios.py
py -3 tools/assemble_efi.py
py -3 tools/media.py stage
```

Both routes use `build/recovery-media`. Use `build/efi/install/EFI` for installation and `build/efi/daily/EFI` for everyday booting. The build checks kexts, their dependencies, and the OpenCore configuration. Add `--offline` to the first command if all required files are cached. If you are rebuilding for the same machine, reuse `private/smbios.json` and skip the generation command. Before staging a new copy, move any existing `build/recovery-media` directory to a local backup location.

On the first reboot, choose **`Sequoia Recovery - INSTALL (dmg)`** in OpenCore and confirm that Recovery offers **Reinstall macOS Sequoia**. The [installation and cleanup guide (Chinese)](docs/install.md) covers selecting the right APFS target, handling installer reboots, and verifying everyday boot and the independent Windows fallback.

## Recovery and the optional full installer

The standard workflow fetches the signed Apple Recovery image and the boot files for a network installation. The Recovery base image is **15.4.1 (24E263)**. The test machine installed **15.8.3 (24H241)** over the network. Apple determines the version offered at installation time, so check the result with `sw_vers` from the macOS desktop.

If you need the exact installer build or want to [make a full USB installer on a working macOS installation (Chinese)](docs/usb.md), run the command below on Windows when you need the package. The script downloads the roughly **15.67 GB** `InstallAssistant` from Apple and checks its size and SHA-256 against the [asset lockfile](assets.lock.json).

```powershell
py -3 tools/prepare_assets.py --efi-only --with-full-installer
```

## What was tested

- The internal-disk route installed Sequoia to the existing APFS container. The everyday OpenCore menu booted both Sequoia and Windows 10. Windows 10 booted again after the temporary volume was reclaimed. Both USB routes still need physical testing. [Test report (Chinese)](docs/retrospective.md)
- AX200 Wi-Fi uses `itlwm` and HeliPort. Follow the checklist to test Wi-Fi, Bluetooth, each audio output, and sleep and wake on your own machine. [Post-install checklist (Chinese)](docs/install.md)
- Git tracks the guides, tools, and pinned asset metadata. Apple images, third-party binaries, generated EFIs, and machine identifiers are kept in ignored local directories. [Sources and distribution (Chinese)](THIRD_PARTY.md)
- For AI-assisted preparation, checks, or maintenance, start with [AGENTS.md](AGENTS.md) and the [project skill](.agents/skills/ser5-max-sequoia/SKILL.md).
