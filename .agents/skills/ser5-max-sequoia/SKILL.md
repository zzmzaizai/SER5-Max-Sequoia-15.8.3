---
name: ser5-max-sequoia
description: 在 Beelink SER5 Max 5800H 上准备、检查或维护 OpenCore 1.0.8 与 Sequoia 15.8.3、Win10 双系统。用于本仓库的 U 盘或无 U 盘安装、EFI 组装和启动清理，也用于硬件适配与 Git 发布前审查。
---

# SER5 Max 双系统

从仓库根目录工作。先读相关文档，再按用户当前授权推进。

| 工作 | 读取 |
| --- | --- |
| 下载、SMBIOS、组装和校验 | [共同准备](../../../docs/preparation.md) · [资产锁](../../../assets.lock.json) |
| 有 U 盘 | [U 盘方案](../../../docs/usb.md) |
| 仅 Win10 和内置磁盘 | [无 U 盘方案](../../../docs/no-usb.md) |
| 日常版、启动验收、回收分区 | [安装与收尾](../../../docs/install.md) |
| 实机对照或准备发布 | [实机复盘](../../../docs/retrospective.md) · [来源](../../../THIRD_PARTY.md) |

## 实施顺序

1. 核对 5800H、AX200、RTL8168 和 APFS 目标。Win10 管理员权限下运行 `Get-Partition`、`bcdedit /enum firmware /v` 和 `py -3 tools/uefi.py inspect --disk <实际号>`，把记录留在 `private/`。核对 GPT GUID、实际槽位、偏移及范围。盘符和 `UEFI OS` 标签只能辅助定位。
2. 先校验缓存或获取锁定的 Recovery 及引导资产，再组装安装版和日常版。仅在用户需要固定版本安装器或完整安装 U 盘时，使用 `--with-full-installer` 下载完整包。复用现役机器的 SMBIOS，其它机器在 `private/` 生成独立身份。检查两个 EFI 的 `ocvalidate` 和介质复制后的哈希。在线 Recovery 基础镜像与最终安装构建分别验证。
3. 保持 Windows 独立引导，待用户报告实际 Sequoia Recovery 标题和选盘结果。只在旧卷组范围明确、数据处置已授权时清除旧 macOS。安装重启阶段先选 `macOS Installer`，之后选新系统。
4. 日常版经独立 FAT32 的 `EFI\OC\OpenCore.efi` 引导。清理前验证日常版 `MacOS` 与 `Windows` 都到桌面。回收临时卷后重新读 GPT 和固件路径。固件重启后可能重排 Windows 优先级，确认 F7 的 `OpenCore - Sequoia` 和 `Windows Boot Manager` 都能区分。

## 交付证据

交付时说明校验所处阶段。读回 BootOrder 只证明写入值，实际菜单与持久优先级以重启后观察为准。用户只负责按键时，记录第一个需要手工执行的步骤，给出当前菜单名称与独立 Windows 回退。发布前用 `git ls-files` 和 `git status --ignored --short` 检查索引；只留项目文档、代码、skill 与资产锁。
