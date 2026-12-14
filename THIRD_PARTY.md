# 来源与分发

本仓库通过 [assets.lock.json](assets.lock.json) 固定下载物的来源、SHA-256 和大小。工具保留上游文件和许可证在本地缓存。生成 EFI 所用的驱动、二进制、Apple 文件和下载归档由各上游分发。

| 用途 | 来源 |
| --- | --- |
| OpenCore 本体、ocvalidate、macrecovery、macserial | [OpenCorePkg 1.0.8 RELEASE](https://github.com/acidanthera/OpenCorePkg/releases/tag/1.0.8) |
| Max 5800H 的 ACPI、USB 映射、自定义 AppleALC 及其他随附 kext | [cgartlab 固定提交](https://github.com/cgartlab/Beelink-SER5-Max-Hackintosh/tree/4e81e96ca84f1dc19d22936100045bf7205fef7f) |
| Darwin 24 的 AMD 补丁配置参考 | [zer0bytz 固定提交](https://github.com/zer0bytz/Beelink-SER5-Pro-MacOS15.5/tree/96e47977b9759b87d8e711f4d34d259c3263c33f) · [AMD Vanilla 对照提交](https://github.com/AMD-OSX/AMD_Vanilla/tree/eaf52ef292abf4ebec899df6d48626569ba50cc6) |
| HFS+ UEFI 驱动 | [OcBinaryData 固定提交](https://github.com/acidanthera/OcBinaryData/tree/c97da35bc2e0f3905c70a99c9e0ff22435cbf0a7) |
| Lilu、VirtualSMC、BlueToolFixup | [Lilu](https://github.com/acidanthera/Lilu) · [VirtualSMC](https://github.com/acidanthera/VirtualSMC) · [BrcmPatchRAM](https://github.com/acidanthera/BrcmPatchRAM) |
| Vega、Realtek 有线网 | [NootedRed](https://github.com/ChefKissInc/NootedRed) · [RTL8111 驱动](https://github.com/Mieze/RTL8111_driver_for_OS_X) |
| Intel AX200 Wi‑Fi、蓝牙和菜单栏工具 | [itlwm](https://github.com/OpenIntelWireless/itlwm) · [IntelBluetoothFirmware](https://github.com/OpenIntelWireless/IntelBluetoothFirmware) · [HeliPort](https://github.com/OpenIntelWireless/HeliPort) |
| SMBIOS 的可选 UI | [GenSMBIOS](https://github.com/corpnewt/GenSMBIOS) |
| Recovery、InstallAssistant | [Apple 安装指南](https://support.apple.com/en-us/102662) · [OpenCore macrecovery 下载说明](https://github.com/acidanthera/OpenCorePkg/blob/1.0.8/Utilities/macrecovery/recovery_urls.txt) |

项目脚本从 Max 底稿迁移到 OpenCore 1.0.8 schema，再用 Pro 参考配置的 Kernel 补丁组，并保留 Max 的硬件参数。AMD Vanilla 用于核对补丁来源和 8 核配置。原参考包和其附带二进制不会被纳入本仓库提交。
