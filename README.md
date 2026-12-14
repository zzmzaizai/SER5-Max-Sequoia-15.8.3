# Beelink SER5 Max · macOS Sequoia 双系统

**简体中文** · [English](README.en.md) · [日本語](README.ja.md) · [Français](README.fr.md)

从现有的 Windows 10 准备安装介质，用 Apple Recovery 联网安装 Sequoia，再通过 OpenCore 在两个系统之间切换。**有 U 盘可以装，没有 U 盘也能从内置磁盘开始。** Windows Boot Manager 的独立入口可作为回退。

- **实机型号** Beelink SER5 Max · Ryzen 7 5800H · Vega 核显 · Intel AX200 · Realtek RTL8168
- **实机版本** macOS Sequoia 15.8.3（24H241）· Windows 10 · OpenCore 1.0.8 RELEASE

## 选择安装方式

| 你手头有 | 从这里开始 |
| --- | --- |
| Windows 10 和一个 U 盘 | [U 盘安装](docs/usb.md)。在 Windows 制作 FAT32 启动盘，进 Recovery 后用网线安装。 |
| Windows 10 和可缩容的内置 NTFS 数据卷 | [无 U 盘安装](docs/no-usb.md)。在内置 GPT 磁盘建临时 FAT32 安装卷，双系统验证后回收空间。 |

先按 [共同准备](docs/preparation.md) 核对 CPU、网卡、声卡及 USB 拓扑，并备份 EFI 和固件启动项。同名机型也可能有硬件差异。两个路线都需要有线网络连接 Apple 服务。

## 快速开始

在 Windows 安装 Git 和 Python 3.10 或更新版本。克隆项目后，在仓库根目录运行组装命令。 [GitHub 项目主页](https://github.com/zzmzaizai/SER5-Max-Sequoia-15.8.3)

```powershell
git clone https://github.com/zzmzaizai/SER5-Max-Sequoia-15.8.3.git
Set-Location SER5-Max-Sequoia-15.8.3
py -3 tools/prepare_assets.py --with-heliport
py -3 tools/generate_smbios.py
py -3 tools/assemble_efi.py
py -3 tools/media.py stage
```

`build/recovery-media` 是两条路线共用的介质文件。`build/efi/install/EFI` 用于安装，`build/efi/daily/EFI` 用于日常启动。组装脚本会检查 kext、依赖和 OpenCore 配置。已有完整缓存时，第一条可加 `--offline`。同一台机器重建时，复用 `private/smbios.json` 并跳过生成步骤。需要重新暂存介质时，先把已有的 `build/recovery-media` 移到本地备份位置。

首次重启从 OpenCore 选 **`Sequoia Recovery - INSTALL (dmg)`**，确认 Recovery 显示“重新安装 macOS Sequoia”。接着按 [安装与收尾](docs/install.md) 选择 APFS 目标、处理安装期间的重启，并验证日常版与 Windows 的独立回退。

## Recovery 与可选完整安装器

默认流程只获取联网安装所需的 Apple Recovery 和引导资产，不下载完整系统。Recovery 基础镜像为 **15.4.1（24E263）**。这台机器联网安装后得到 **15.8.3（24H241）**。实际可用的安装版本由 Apple 服务决定，进桌面后用 `sw_vers` 确认。

若需要固定版本的安装包，或计划在可用的 macOS 上制作 [完整安装 U 盘](docs/usb.md)，可在 Windows 按需运行以下命令。脚本从 Apple 下载约 **15.67 GB** 的 `InstallAssistant`，按 [资产锁](assets.lock.json) 校验大小和 SHA-256。

```powershell
py -3 tools/prepare_assets.py --efi-only --with-full-installer
```

## 实机验证与维护

- 原机用无 U 盘路线装到原 APFS，随后用日常版 OpenCore 进入 Sequoia 和 Win10。回收临时卷后，Win10 已再次启动。物理 U 盘与完整安装 U 盘仍待实机验证。 [实机复盘](docs/retrospective.md)
- AX200 的 Wi‑Fi 由 `itlwm` 和 HeliPort 提供。无线、蓝牙、各音频输出和睡眠唤醒按验收清单逐项测试。 [日常验收](docs/install.md#日常验收与清理)
- Git 跟踪文档、工具和固定版本索引。Apple 镜像、第三方二进制、生成的 EFI 及机器身份保存在本地忽略目录。 [来源与分发](THIRD_PARTY.md)
- 用 AI Agent 做准备、核对或维护时，从 [AGENTS.md](AGENTS.md) 与 [项目 skill](.agents/skills/ser5-max-sequoia/SKILL.md) 开始。
