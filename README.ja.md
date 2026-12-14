# Beelink SER5 Max · macOS Sequoia デュアルブート

[简体中文](README.md) · [English](README.en.md) · **日本語** · [Français](README.fr.md)

Windows 10 でインストールメディアを準備し、Apple Recovery から Sequoia をオンラインでインストールします。その後は OpenCore のメニューから両方の OS を起動できます。**USB メモリがあっても、内蔵ディスクだけでも始められます。** Windows Boot Manager の独立した起動項目も残せます。

- **検証機** Beelink SER5 Max · Ryzen 7 5800H · 内蔵 Vega グラフィックス · Intel AX200 · Realtek RTL8168
- **検証済みバージョン** macOS Sequoia 15.8.3（24H241）· Windows 10 · OpenCore 1.0.8 RELEASE

## インストール方法を選ぶ

| 手元の環境 | 手順 |
| --- | --- |
| Windows 10 と USB メモリ | [USB を使う方法（中国語）](docs/usb.md)。Windows で FAT32 の起動メディアを作成し、Recovery を起動して有線 LAN でインストールします。 |
| Windows 10 と、縮小できる内蔵 NTFS データボリューム | [USB を使わない方法（中国語）](docs/no-usb.md)。内蔵の GPT ディスクに一時的な FAT32 ボリュームを作り、両方の OS の起動を確認した後に領域を戻します。 |

最初に [準備ガイド（中国語）](docs/preparation.md) で CPU、ネットワークアダプター、オーディオコーデック、USB ポート構成を確認し、EFI ファイルとファームウェアの起動項目をバックアップしてください。同じ型番でも構成が異なる場合があります。どちらの方法でも Apple のサーバーへ接続できる有線 LAN が必要です。

## クイックスタート

Windows に Git と Python 3.10 以降をインストールします。プロジェクトをクローンしたら、リポジトリのルートで組み立て用のコマンドを実行します。 [GitHub のプロジェクトページ](https://github.com/zzmzaizai/SER5-Max-Sequoia-15.8.3)

```powershell
git clone https://github.com/zzmzaizai/SER5-Max-Sequoia-15.8.3.git
Set-Location SER5-Max-Sequoia-15.8.3
py -3 tools/prepare_assets.py --with-heliport
py -3 tools/generate_smbios.py
py -3 tools/assemble_efi.py
py -3 tools/media.py stage
```

どちらの方法でも `build/recovery-media` を使います。`build/efi/install/EFI` はインストール用、`build/efi/daily/EFI` は通常起動用です。組み立て時に kext と依存関係、OpenCore の設定を検証します。必要なファイルがすべてキャッシュ済みなら、最初のコマンドに `--offline` を追加できます。同じ PC で作り直す場合は `private/smbios.json` を再利用し、生成コマンドを省略します。メディアを再作成する前に、既存の `build/recovery-media` をローカルのバックアップ先へ移してください。

初回再起動では OpenCore で **`Sequoia Recovery - INSTALL (dmg)`** を選び、Recovery に **「macOS Sequoia を再インストール」** が表示されることを確認します。APFS のインストール先の確認、インストール中の再起動、通常起動と Windows の独立した起動経路の確認は、[インストールと後処理（中国語）](docs/install.md) を参照してください。

## Recovery とオプションのフルインストーラ

標準手順では、オンラインインストールに必要な Apple 署名付き Recovery イメージと起動用ファイルを取得します。Recovery のベースイメージは **15.4.1（24E263）** です。検証機ではオンラインで **15.8.3（24H241）** がインストールされました。提供されるバージョンは Apple のサービスによって決まるため、インストール後に `sw_vers` で確認してください。

特定のビルドが必要な場合や、動作する macOS で [フルインストール用 USB を作る場合（中国語）](docs/usb.md) は、必要なときに Windows で次のコマンドを実行できます。スクリプトは約 **15.67 GB** の `InstallAssistant` を Apple から取得し、ファイルサイズと SHA-256 を [バージョン・ハッシュ一覧](assets.lock.json) と照合します。

```powershell
py -3 tools/prepare_assets.py --efi-only --with-full-installer
```

## 実機で確認したこと

- 内蔵ディスクだけで既存の APFS コンテナに Sequoia をインストールし、通常起動用 OpenCore から Sequoia と Windows 10 の両方を起動しました。一時ボリュームを回収した後も Windows 10 の起動を確認済みです。USB を使う両手順は実機検証が未実施です。 [実機検証レポート（中国語）](docs/retrospective.md)
- AX200 の Wi-Fi には `itlwm` と HeliPort を使います。Wi-Fi、Bluetooth、各オーディオ出力、スリープと復帰は、手元の機種でチェックしてください。 [インストール後の確認項目（中国語）](docs/install.md)
- Git で管理するのは手順、ツール、バージョンとハッシュの一覧です。Apple のイメージ、サードパーティ製バイナリ、生成した EFI、機器固有の識別情報は Git の対象外のローカルディレクトリに置きます。 [入手元と配布情報（中国語）](THIRD_PARTY.md)
- AI エージェントで準備、点検、保守を行う場合は、[AGENTS.md](AGENTS.md) と [プロジェクトのスキル](.agents/skills/ser5-max-sequoia/SKILL.md) を参照してください。
