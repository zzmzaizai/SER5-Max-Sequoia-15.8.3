# 实机复盘 · 2026-12-14

## 结论和证据

| 阶段 | 实测结果 |
| --- | --- |
| 盘面调查 | Win10 重装后仍有旧 macOS 的 APFS。Windows ESP 上的回退文件为旧 OpenCore，另有一份 `EFI\OC`。原独立 `OPENCORE` 卷和 Windows ESP 上的旧 OpenCore 版本分别是 0.9.5 和 0.9.4。 |
| 无 U 盘恢复 | 在数据盘尾部缩出 3 GiB 的 FAT32，Recovery 与 Apple 签名清单 85 块通过校验。首次试启动到 Ventura 相关选盘页并回 Win10，随后核对了 DMG 内部版本并给 Sequoia Recovery 加了可辨认的名字。 |
| 联网安装 | 内置临时卷上的 Recovery 为 15.4.1（24E263）。用户进入新系统桌面。Windows 侧从目标 APFS `Preboot` 的 `SystemVersion.plist` 独立读到 **15.8.3（24H241）**，引导标签为 `MacOS`。 |
| 日常版 | 成对替换长期 `OPENCORE` 卷的 `BOOT` 和 `OC`。OpenCore 1.0.8 日常 EFI 的 41 个文件读回一致，`ocvalidate` 通过。用户实机从该菜单进入 Sequoia，并从同一菜单正常回 Win10 19045。 |
| 收尾 | 回收临时卷给数据盘，精确归还 3,221,225,472 字节。Windows ESP 的重复 OC 移出并备份，标准回退文件与已签名的 `bootmgfw.efi` 哈希一致。四条临时或重复固件项清理。日常直接入口和独立 Windows Boot Manager 均保留。 |
| 清理后 | 用户确认 Win10 正常。复盘时读取固件，Windows Boot Manager 排第一，`OpenCore - Sequoia` 排第二。日常入口仍指向原 `OPENCORE` 卷。清理后的 Sequoia 再启动、Wi‑Fi／蓝牙、睡眠以及物理 U 盘仍无本项目的验收记录。 |

## 可复用的经验

- **核对引导链的每一跳。** `UEFI OS` 在这台主板可被自动生成或改名。仅改名会让旧描述消失，后续 BIOS 扫描仍可能再建一项。独立入口指到实际 `EFI\OC\OpenCore.efi`，并保留固件的 Windows Boot Manager 回退。
- **分区 GUID 与 GPT 槽位都要读回。** 加入临时卷时，Windows 报告的分区号和磁盘上的原始 GPT 槽位一度不同。删临时卷后，OpenCore 分区扇区范围及 GUID 保持一致，实际槽位从 6 变 5。固件设备路径中的 GPT 槽位也随之更新。
- **不要用选盘页的卷名猜安装版本。** Recovery DMG 里读取到的版本、恢复工具里的安装器标题、APFS 的最终系统版本是三个不同观察点。能从菜单进入 Recovery 还需要人工确认进的是哪一份。
- **分期替换。** 安装版用 `SecureBootModel=Disabled` 和 `DmgLoading=Signed`，日常版用 `Default`。保留 RTL8168 有线和准确的 PCI `built-in`，AX200 驱动放在日常版。日常版验证了两条桌面路径之后，升级 Windows 回退文件、删临时 FAT32，分区操作后再校验固件及文件。
- **区分实机验证和可复现验证。** 项目里的缓存校验、依赖检查、`ocvalidate` 和介质哈希用于防止构建漂移。安装用无 U 盘路径有实机证据，U 盘采用同一文件载荷。上线新驱动或固件后重新验收，不能沿用旧报告代替测试。

## 发布目录中的资产

项目通过锁定工具和上游提交复现原安装版、日常版。历史 EFI、GPT 原始备份、机器 SMBIOS、原始固件变量、Windows BCD 导出均属于现场私有材料。Git 交付包括资产索引、可移植脚本、文档和 Agent 指南。Recovery 与上游引导资产下载后保存在 Git 忽略的本地缓存。联网安装由 Recovery 完成，完整 Apple 安装包可另行按需下载。

最初整理时用本地缓存重新验证了全部资产，包括当时用于核验的完整 Apple 包的 SHA-256。两份 EFI 分别产生 33、41 个文件，除四个 SMBIOS 身份字段外均与原验证版一致。两份配置均通过原版 `ocvalidate`，安装介质副本的 36 个文件通过读回校验。测试身份和生成样本留在忽略目录，正式安装时重新生成或在私有目录复用现役身份。项目的 UEFI 工具做了本机只读检查，整理期间没有写固件或磁盘启动区。
