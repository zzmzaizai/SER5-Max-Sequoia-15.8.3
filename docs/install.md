# 安装、日常部署和清理

## 安装到确认的 APFS

1. 从 U 盘或临时 FAT32 的 OpenCore 进 **`Sequoia Recovery - INSTALL (dmg)`**。确认工具列表写着 **重新安装 macOS Sequoia**，有线联网并能打开安装选盘页。菜单如果写 Ventura 或其他大版本，退出重启，检查选择的是哪份 Recovery。旧本地 Recovery 可能与临时 DMG 同时出现。
2. 如果已经明确要清除旧 macOS，打开 **磁盘工具 → 显示 → 显示所有设备**，展开已核对的 APFS 容器，选旧**系统卷**。在原机容器约 129.39 GB，旧系统卷为 `MacOS`。用 **抹掉 → APFS → 抹掉卷宗组**，名称可填 `Sequoia`。观察对话框的作用范围。顶层 NVMe、Windows 分区、整个 APFS 容器及临时 FAT32 都不在本次抹除范围内。找不到预期卷时，Recovery 终端的 `diskutil list`、`diskutil apfs list`、`diskutil info <确认的 Physical Store>` 可辅助核对。 [Apple APFS 卷宗组说明](https://support.apple.com/guide/disk-utility/dskua9e6a110/mac)
3. 若是新盘且没有 APFS，先确认独立 macOS 目标分区。仅将这个预留目标格式化为 APFS，再进入安装器。双系统单盘上保留其他分区。全新磁盘布局与原机回收流程分开验收。
4. 退出磁盘工具，选 **重新安装 macOS Sequoia**，目标选新 APFS 卷。重启时按 **F7** 回同一个安装介质的 OpenCore，优先选 **`macOS Installer`**。该项消失后选新系统卷进入设置助理。实体机菜单标签以安装卷系统名为准。需要时用空格显示辅助项。 [Apple Recovery 安装](https://support.apple.com/en-us/102655)

## 版本确认

```sh
sw_vers
```

目标是 `ProductVersion 15.8.3` 和 `BuildVersion 24H241`。较早的 15.x 已能启动时，可在 Windows 按需运行 `py -3 tools/prepare_assets.py --efi-only --with-full-installer`，从 Apple 下载并校验 `downloads/InstallAssistant-Sequoia-15.8.3-24H241.pkg`，再用它更新。把文件放在可由 macOS 读取的 NTFS 或 exFAT 卷上，先用 `pkgutil --check-signature` 验证 Apple 签名，再打开包，并在“应用程序”启动完整安装器。当前安装已经高于目标时，保留可启动系统并重新评估兼容性。 [Apple 下载与安装](https://support.apple.com/en-us/102662)

## 部署日常版到独立 FAT32

1. 先以安装版验证 Sequoia 桌面和 Windows 独立回退。保留临时介质，并备份长期 OpenCore 卷上已有的 `EFI`。在 Windows 给长期卷分配例如 `O:` 的临时盘符，核对其 GPT GUID、偏移及大小。把 `build/efi/daily/EFI` 复制到长期卷暂存目录后比对哈希，`ocvalidate` 通过后成对替换 `EFI\BOOT`、`EFI\OC`。有旧 EFI 时先把两目录移动到卷上的非活动备份位置，再换入整套，避免把两版本的 kext 混在一起。永久卷保持与 Windows ESP 分开。
2. 核实 Windows Boot Manager 仍是当前正常启动的第一项。管理员 PowerShell 指定刚部署盘符和其 GPT GUID。日常入口直接指向 **`\EFI\OC\OpenCore.efi`**，首次用 `BootNext` 试启，同时保留可供 F7 选的 **`OpenCore - Sequoia`**。后续可在固件或 BCD 按**现场查得的**标识调整默认优先级。

   ```powershell
   py -3 tools/uefi.py register --drive O --guid <OPENCORE实际GUID> --variant daily
   ```

3. 手工重启从日常版选 Sequoia 系统卷，再重启 **F7 → OpenCore - Sequoia → Windows**。另外测试 **F7 → Windows Boot Manager**。失败就用独立的 Windows 入口回来，保留安装介质与旧 EFI。打开 macOS 下载目录的 `HeliPort.dmg`，把 HeliPort 放进应用程序，用菜单栏连接 AX200 的 Wi‑Fi。 `itlwm` 配 `HeliPort`，蓝牙由 `IntelBluetoothFirmware`、`IntelBTPatcher`、`BlueToolFixup` 负责。 [HeliPort 1.5.0](https://github.com/OpenIntelWireless/HeliPort/releases/tag/v1.5.0)

## 日常验收与清理

| 验收项 | 通过标准 |
| --- | --- |
| 双系统 | 记录选中的固件入口与 OpenCore 条目，两个系统都进桌面，独立 Windows 入口也能启动 |
| Sequoia 版本 | `sw_vers` 与目标构建一致，保留实际结果 |
| 外设与网络 | 有线、Wi‑Fi、蓝牙配对和重连、键鼠与每个需要的 USB 口可用 |
| 图形、声音和睡眠 | 核对 Metal、分辨率、实际使用的声音输出、睡眠唤醒、冷启动和往返时钟 |
| 本地 Recovery | 在 OpenCore 中选 APFS 自带 Recovery，确认进入工具页。与临时 `(dmg)` 路径分开验收 |

双系统通过后，才按授权清理。先备份并校验 Windows ESP 的 `EFI\OC` 和旧 `EFI\BOOT\bootx64.efi`。如现场确定是重复 OpenCore，保留 Windows ESP 内的 `EFI\Microsoft`、BCD 和独立 Windows 启动项，将重复 `EFI\OC` 移至离线备份，并将已验证微软签名的 `EFI\Microsoft\Boot\bootmgfw.efi` **复制**到 `EFI\BOOT\bootx64.efi`，确认两个文件 SHA-256 相同。原机 Windows ESP 与长期 OpenCore 分区有不同 GUID。

有 U 盘时拔出 U 盘再复测。无 U 盘时按 [回收临时卷](no-usb.md#3-回收临时卷) 撤销临时分区。按设备路径和实际 GPT GUID 删除临时、重复的 Boot 项。BCDEdit 的 GUID 不是 GPT GUID，勿使用别台机器的值。若主板反复给长期卷的 `EFI\BOOT\BOOTx64.efi` 生成重复 `UEFI OS`，在**确认直接入口工作后**，可把这份备用文件归档到非活动目录，保留直接的 `EFI\OC\OpenCore.efi`。网络启动和 EFI Shell 属于固件工具，可保留。

固件优先级改动以重启后的读回为准。Windows 若又排在第一位，用 **F7 → OpenCore - Sequoia** 进双系统菜单或在固件界面调整顺序。进行一次清理后的 `MacOS`、`Windows` 启动复测。恢复时先从独立 Windows Boot Manager 进 Windows，再用保存的 EFI 及固件记录处理。 [Microsoft UEFI 启动设置](https://learn.microsoft.com/en-us/windows-hardware/manufacture/desktop/bcd-system-store-settings-for-uefi)
