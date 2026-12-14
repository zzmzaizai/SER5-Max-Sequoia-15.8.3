# 无 U 盘安装

这条路线用内置磁盘上的独立 FAT32 卷启动 OpenCore 和 Apple Recovery，适用于已有正常 Win10、可缩容 NTFS 数据分区和可辨认的 macOS 安装目标的机器。先完成 [共同准备](preparation.md) 并备份分区数据。保留 Windows Boot Manager 第一位，等日常版双系统都通过再收尾。

## 1. 建临时 FAT32

1. 在管理员 PowerShell 读取数据分区的 GUID、盘符、偏移和**原大小（字节）**，记到私有记录。用 `Get-PartitionSupportedSize -DriveLetter D` 查范围，实际执行使用该机数据盘的盘符。确认至少有 3 GiB 可缩空间，磁盘为基础 GPT 且 NTFS 正常。若不足，改用 U 盘路线。
2. 打开 Windows 磁盘管理，缩小已核对的数据卷 **3072 MiB**。在刚腾出的连续未分配空间新建简单卷，选 **FAT32**、标签 **`SEQRECOVERY`**，临时用 `R:` 或其他空闲盘符。确认临时卷的开头等于数据卷新尾端、大小约 3 GiB。记录 `R:` 自己的 GPT GUID、容量和偏移。
3. 复制 `build/recovery-media` 内两目录到临时卷根，运行 `py -3 tools/media.py verify R:\`。该命令检查每个已复制文件和 OpenCore 配置。

## 2. 一次性进入 Recovery

管理员 PowerShell 中先检查 `Get-Partition -DriveLetter R`，将实际 GUID 粘贴到下面命令。命令会读校验主备 GPT 和介质文件，为该 FAT32 分区建立一次性启动，并在 `private/` 保存原固件变量。

```powershell
py -3 tools/uefi.py register --drive R --guid <SEQRECOVERY实际GUID> --variant recovery
```

手动重启。这次会从临时卷进 OpenCore，选 **`Sequoia Recovery - INSTALL (dmg)`**。如果开机一次性项已消耗，之后可用 **F7** 直接选已辨认的临时卷。主板可能把名称显示为 **UEFI OS** 或磁盘型号加分区号。遇到两个同名项时，从 **F7 → UEFI: Built-in EFI Shell** 启动，并通过目录识别卷。

```text
map -r
vol fsN:
ls fsN:\com.apple.recovery.boot\
ls fsN:\EFI\OC\OpenCore.efi
fsN:\EFI\BOOT\BOOTx64.efi
```

用 `map -r` 每次重新确定真实 `fsN:`。只有同时看见临时恢复文件和 EFI 的 FAT32 卷才执行最后一行。首次进 Recovery 先看 **重新安装 macOS Sequoia** 标题，验证有线能联网、能到目标选择页，再回 Win10 验证固件的 Windows Boot Manager。安装期启动仍用临时卷，步骤见 [安装和收尾](install.md)。

## 3. 回收临时卷

日常版从长期 OpenCore 卷完成两条桌面启动后，再用磁盘管理处理临时卷。删除前以 GPT GUID、`SEQRECOVERY` 标签、3072 MiB 大小和保存的偏移共同定位。备份该介质的有效文件或确认有匹配的本地暂存树及下载缓存。

1. 在磁盘管理删除确认过的临时 `R:`，检查新空闲区紧邻原数据卷尾部。
2. 将数据卷扩回第 1 节记录的原容量。在管理员 PowerShell 可对校对后的数据盘运行 `Resize-Partition -DriveLetter D -Size <原始字节数>`。执行前确认 `Get-PartitionSupportedSize` 的 `SizeMax` 足够。完毕核对分区大小、NTFS 健康、原 macOS 和 OpenCore 分区的 GUID 及边界。
3. 重新运行 `tools/uefi.py inspect`。如果长期 OpenCore 分区的原始 GPT 槽位发生变化，按新槽位重新建立长期入口。清理指向已删除临时卷的固件项，核对 `Windows Boot Manager` 和日常 OpenCore 仍可用。 [Microsoft Resize-Partition](https://learn.microsoft.com/en-us/powershell/module/storage/resize-partition)
