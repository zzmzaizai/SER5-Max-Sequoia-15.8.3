# 共同准备

## 硬件和现有系统

- 实机是 SER5 Max Ryzen 7 5800H，8 个物理核心，Vega `1002:1638`，Intel AX200 `8086:2723`，其蓝牙 `8087:0029`，RTL8168 有线网和 ALC897 音频。以网线连接能访问 Apple 服务的路由器进行 Recovery 安装。
- Windows 以 UEFI 模式从 GPT 磁盘启动。确认固件里现有的 **Windows Boot Manager** 能正常启动。记录每块盘的容量、每个分区的 GUID、偏移和大小。磁盘号、盘符和 GPT 条目槽位都可能变化。
- 实机使用关闭的主板 UEFI Secure Boot。改变固件设置前先检查 BitLocker 和恢复密钥。OpenCore 的 `SecureBootModel` 是 Apple 安全启动模型，安装版为 `Disabled`，日常版为 `Default`，两者与主板设置分开。
- 确认备份了 Windows 数据及要保留的 macOS 数据。系统卷组抹掉后旧系统和数据卷会一起清除。先确定日常 OpenCore 将使用现有的独立 FAT32 卷或计划中的独立卷，给 Windows ESP 保留独立的微软引导链。

管理员 PowerShell 采集现状。以下命令用于读取和核对。

```powershell
Get-Disk | Format-Table Number, FriendlyName, PartitionStyle, Size, HealthStatus
Get-Partition | Sort-Object DiskNumber, Offset | Format-Table DiskNumber, PartitionNumber, DriveLetter, Guid, GptType, Offset, Size
Get-Volume | Format-Table DriveLetter, FileSystemLabel, FileSystem, HealthStatus, Size
bcdedit /enum firmware /v
manage-bde -status
Confirm-SecureBootUEFI
```

额外用 `py -3 tools/uefi.py inspect --disk <磁盘号>` 读主／备 GPT CRC、固件顺序和每项实际设备路径。把现场磁盘号替换到命令，输出中有本机 GUID，存到 `private/`。如 Windows `PartitionNumber` 与原始 GPT 槽位不同，构造固件设备路径时采用原始 GPT 的槽位，并匹配 GUID 和扇区范围。

## 备份和 Windows 设置

1. 建立独立备份位置，导出 `bcdedit /export <备份目录>\BCD.bak`、`bcdedit /enum all /v`、`bcdedit /enum firmware /v` 和原分区表。临时给已确认的 Windows ESP 挂载 `S:`，给日常 OpenCore 卷挂载 `O:`，完整保存两份 `EFI` 目录。挂载 Windows ESP 可用 `mountvol S: /S`，用 `mountvol S: /L` 和分区 GUID 确认。卸载可用 `mountvol S: /D`。
2. 给文件备份记录相对路径、容量和 SHA-256，至少比对 `bootmgfw.efi`、`BOOTx64.efi`、`OpenCore.efi`、`config.plist`。把重要的备份带到异机或可靠存储。用生成的 EFI 替换原引导前确认可独立进 Windows。
3. 双系统使用完整关机和统一的硬件时钟时，可在管理员 PowerShell 执行 `powercfg /h off`，同时关闭休眠和快速启动并移除 `hiberfil.sys`。Windows 使用 UTC 时把 `HKLM\SYSTEM\CurrentControlSet\Control\TimeZoneInformation` 的 `RealTimeIsUniversal` 设为 DWORD `1`，保留实际本地时区，往返两个系统后检查本地时间。保留原值便于还原。

## 固定下载和私有身份

先按 [README 的快速开始](../README.md#快速开始) 从 GitHub 克隆项目。在仓库根目录运行以下命令。

```powershell
py -3 tools/prepare_assets.py --with-heliport
py -3 tools/generate_smbios.py
py -3 tools/assemble_efi.py
py -3 tools/media.py stage
```

- `prepare_assets.py` 用 [资产锁](../assets.lock.json) 校验每个资产的字节数和 SHA-256。Recovery 由同版 OpenCore 的 `macrecovery.py` 从 Apple 取得，再独立核对锁定的镜像与 chunklist、Apple 签名和分块哈希。Apple 可能换在线载荷。如果哈希变化，先保留旧缓存、验证新镜像及大版本，再决定是否更新锁。`macrecovery.py verify` 用于核验 MLB，镜像校验用 `verify_image`。
- 本地缓存完整时加 `--offline`。联网 Recovery 是默认安装方式，自带完整安装器的 `.pkg` 仅按需从 Apple 下载。确实需要时运行 `py -3 tools/prepare_assets.py --efi-only --with-full-installer`，预计下载约 15.67 GB。网络环境阻拦某个分发地址时，按资产锁从原渠道保存到 `downloads/` 的对应相对路径，然后走离线校验。
- `generate_smbios.py` 调用锁定版 `macserial` 生成 iMac20,1 序列号、MLB，再生成本机固定 UUID 与单播 ROM。也可使用 GenSMBIOS 的 `Generate SMBIOS` 选 iMac20,1 后，将结果填写进 `private/smbios.json`。字段是 `Model`、`SystemSerialNumber`、`MLB`、`SystemUUID`、`ROM`，ROM 写 12 个十六进制字符。对已安装的同一台机器，复用原身份。 [GenSMBIOS](https://github.com/corpnewt/GenSMBIOS)
- 组装分别校验安装版 11 个和日常版 15 个 kext 的路径、可执行文件、依赖和 OpenCore 1.0.8 配置。若同机型的 RTL8168 PCI 支路不同，复查 `设备管理器 → 位置路径`，再调整 `tools/assemble_efi.py` 的 `built-in` 注入。USB 映射和声卡同样需要按实机验证。

## 介质文件树

```text
build/recovery-media/
├── EFI/BOOT/BOOTx64.efi
├── EFI/OC/OpenCore.efi
├── EFI/OC/config.plist
└── com.apple.recovery.boot/
    ├── BaseSystem.dmg
    ├── BaseSystem.chunklist
    └── .contentDetails
```

上图省略了 ACPI、驱动和 kext。复制到介质根目录后，用 `py -3 tools/media.py verify X:\` 逐项核对，实际执行时把 `X:` 换成已确认盘符。注意保留 `.contentDetails`。两个目录在介质根目录并列。
