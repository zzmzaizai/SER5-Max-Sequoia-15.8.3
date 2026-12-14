# Beelink SER5 Max · Double démarrage avec macOS Sequoia

[简体中文](README.md) · [English](README.en.md) · [日本語](README.ja.md) · **Français**

Préparez le support depuis Windows 10, installez Sequoia en ligne via la récupération Apple, puis choisissez votre système au démarrage dans OpenCore. **Vous pouvez démarrer depuis une clé USB ou depuis le disque interne.** Le gestionnaire de démarrage Windows conserve une entrée indépendante pour revenir à Windows.

- **Machine testée** Beelink SER5 Max · Ryzen 7 5800H · Circuit graphique Vega intégré · Intel AX200 · Realtek RTL8168
- **Versions testées** macOS Sequoia 15.8.3 (24H241) · Windows 10 · OpenCore 1.0.8 RELEASE

## Choisir votre méthode d’installation

| Ce dont vous disposez | Par où commencer |
| --- | --- |
| Windows 10 et une clé USB | [Installation avec clé USB (en chinois)](docs/usb.md). Créez le support de démarrage en FAT32 sous Windows, puis lancez l’installation avec une connexion Ethernet depuis la récupération. |
| Windows 10 et un volume de données NTFS interne que vous pouvez réduire | [Installation sans clé USB (en chinois)](docs/no-usb.md). Créez un volume FAT32 temporaire sur le disque GPT interne, puis récupérez cet espace après avoir testé les deux systèmes. |

Suivez le [guide de préparation (en chinois)](docs/preparation.md) pour vérifier le processeur, les cartes réseau, le codec audio et les ports USB. Sauvegardez aussi votre EFI et les entrées de démarrage UEFI. La configuration matérielle peut varier pour un même modèle. Les deux méthodes nécessitent une connexion Ethernet aux serveurs d’Apple.

## Démarrage rapide

Installez Git et Python 3.10 ou une version plus récente sous Windows. Clonez le projet, puis exécutez les commandes de préparation à la racine du dépôt. [Projet sur GitHub](https://github.com/zzmzaizai/SER5-Max-Sequoia-15.8.3)

```powershell
git clone https://github.com/zzmzaizai/SER5-Max-Sequoia-15.8.3.git
Set-Location SER5-Max-Sequoia-15.8.3
py -3 tools/prepare_assets.py --with-heliport
py -3 tools/generate_smbios.py
py -3 tools/assemble_efi.py
py -3 tools/media.py stage
```

Les deux méthodes utilisent `build/recovery-media`. Utilisez `build/efi/install/EFI` pour l’installation et `build/efi/daily/EFI` pour les démarrages courants. Le script vérifie les kexts, leurs dépendances et la configuration OpenCore. Si tous les fichiers requis sont déjà en cache, ajoutez `--offline` à la première commande. Si vous reconstruisez l’EFI de la même machine, réutilisez `private/smbios.json` et passez l’étape de génération. Avant de préparer un nouveau support, déplacez le répertoire `build/recovery-media` existant vers un emplacement de sauvegarde local.

Au premier redémarrage, sélectionnez **`Sequoia Recovery - INSTALL (dmg)`** dans OpenCore. Vérifiez que l’environnement de récupération propose **Réinstaller macOS Sequoia**. Le [guide d’installation et de finalisation (en chinois)](docs/install.md) détaille le choix du volume APFS, les redémarrages pendant l’installation et la vérification du démarrage des deux systèmes, y compris l’accès direct à Windows.

## Récupération et programme d’installation complet en option

La procédure standard récupère l’image de récupération signée par Apple et les fichiers de démarrage nécessaires à l’installation en ligne. L’image de base est en **15.4.1 (24E263)**. La machine de test a reçu **15.8.3 (24H241)** lors de l’installation en ligne. La version proposée dépend du service Apple. Vérifiez-la avec `sw_vers` depuis macOS.

Si vous avez besoin de cette version précise ou souhaitez [créer une clé d’installation complète depuis un macOS opérationnel (en chinois)](docs/usb.md), exécutez la commande ci-dessous sous Windows lorsque vous en avez besoin. Le script télécharge `InstallAssistant` depuis Apple, soit environ **15,67 Go**, puis vérifie sa taille et son empreinte SHA-256 à l’aide du [fichier de verrouillage des versions](assets.lock.json).

```powershell
py -3 tools/prepare_assets.py --efi-only --with-full-installer
```

## Résultats sur la machine de test

- L’installation sans clé USB a abouti dans le conteneur APFS existant. Le menu OpenCore a permis de démarrer Sequoia et Windows 10. Windows 10 a redémarré après la récupération de l’espace du volume temporaire. Les deux méthodes USB restent à tester sur la machine. [Compte rendu des essais (en chinois)](docs/retrospective.md)
- La carte AX200 utilise `itlwm` et HeliPort pour le Wi-Fi. Vérifiez également le Bluetooth, chaque sortie audio, la mise en veille et la sortie de veille sur votre machine. [Vérifications après installation (en chinois)](docs/install.md)
- Git contient les guides, les outils et les références des versions. Les images Apple, les binaires tiers, les EFI générées et les identifiants de la machine restent dans des répertoires locaux ignorés par Git. [Sources et distribution (en chinois)](THIRD_PARTY.md)
- Pour préparer, vérifier ou entretenir l’installation avec un agent IA, consultez [AGENTS.md](AGENTS.md) et le [guide d’utilisation du skill](.agents/skills/ser5-max-sequoia/SKILL.md).
