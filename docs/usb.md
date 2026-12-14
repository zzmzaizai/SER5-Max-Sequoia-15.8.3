# U 盘安装

## 路线 A · 在 Win10 制作联网 Recovery U 盘

1. 完成 [共同准备](preparation.md)，得到 `build/recovery-media`。准备有数据备份的 U 盘，建议 8 GiB 或以上。用磁盘管理确认 U 盘设备、容量和盘符。优先用空 U 盘的新 FAT32 卷，每次格式化前重新确认所选磁盘。Windows 图形界面不给大 U 盘提供 FAT32 时，可在 U 盘上新建一个 3–16 GiB 的 FAT32 分区。
2. 把 `build/recovery-media` 内的 **`EFI`** 和 **`com.apple.recovery.boot`** 复制到 U 盘根目录。不要把整个 `recovery-media` 外层目录复制进去。运行 `py -3 tools/media.py verify X:\`，把 `X:` 换为 U 盘盘符。 [Dortania Windows 制作指南](https://dortania.github.io/OpenCore-Install-Guide/installer-guide/windows-install.html)
3. 接有线网，重启连按 **F7**，选带 U 盘型号的 UEFI 项。在菜单选 **`Sequoia Recovery - INSTALL (dmg)`**。如果 U 盘没有 UEFI 项，核对 FAT32 文件系统、USB 接口及 `EFI\BOOT\BOOTx64.efi`。也可进入内置 EFI Shell，用 `map -r` 和 `vol fsN:` 定位 U 盘，再运行 `fsN:\EFI\BOOT\BOOTx64.efi`。
4. 在 Recovery 验证显示的是 **重新安装 macOS Sequoia**，能用网线并打开目标选择页。先验证可回 Windows，再进入 [正式安装](install.md)。安装的中途重启继续从 U 盘进入 OpenCore，优先选 `macOS Installer`，完成后选新系统。

## 路线 B · 从可用 macOS 制作完整安装 U 盘

已有能运行 Apple `createinstallmedia` 的 macOS 时可用此路线。准备至少 32 GB 的 U 盘，备份内容后确认盘名。在 Windows 按需运行 `py -3 tools/prepare_assets.py --efi-only --with-full-installer`，从 Apple 下载并校验 `downloads/InstallAssistant-Sequoia-15.8.3-24H241.pkg`。将下载的包交给 macOS，运行 `pkgutil --check-signature` 确认 Apple 签名，打开包以得到 `/Applications/Install macOS Sequoia.app`。也可在 Apple 仍提供该版本时用 `softwareupdate --fetch-full-installer --full-installer-version 15.8.3`。

```sh
sudo '/Applications/Install macOS Sequoia.app/Contents/Resources/createinstallmedia' --volume '/Volumes/你的U盘卷名'
```

命令会抹掉选定的 U 盘卷。制作完成后用 `diskutil list` 核对 USB 的物理盘和 EFI 分区，挂载该 **USB 自己的 ESP**，把 `build/efi/install/EFI` 复制到该 ESP 根目录。重启用 **F7** 选 USB，在 OpenCore 选 **Install macOS Sequoia**。继续使用 [正式安装](install.md) 的选盘和重启原则。完整包超过 FAT32 单文件上限，Windows 制作 Recovery U 盘时只用 Recovery 文件对。 [Apple 可引导安装器](https://support.apple.com/en-us/101578)

两条 U 盘路线都以项目的安装版 EFI 为基础。实际 USB 枚举、联网与冷启动仍需在目标机验证。
