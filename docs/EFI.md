# Phase 0 : installer macOS Sonoma sur un SSD externe

Objectif : faire démarrer Sonoma sur le Vivobook, **sans toucher au disque interne (Windows)**,
en affichage de base (sans accélération graphique). C'est le banc d'essai des phases suivantes.

> ⚠️ Lisez tout avant de commencer. Les étapes 2 (BIOS) et 6 (choix du disque) demandent de l'attention.

## Ce qu'il faut
| Matériel | Rôle |
|---|---|
| **Clé USB 4 à 32 Go** (effacée) | OpenCore + programme de récupération de macOS |
| **SSD USB externe**, 128 Go ou plus (effacé) | Disque où macOS sera installé |
| **Adaptateur USB-C → Ethernet** (puce Realtek RTL8153 ou ASIX) + câble | Internet pendant l'installation (le Wi-Fi ne marchera pas) |
| **Clé de récupération BitLocker** | Windows la demandera peut-être après le passage dans le BIOS |
| **Python 3** sous Windows | Télécharger le programme de récupération (`winget install Python.Python.3.12`) |

## Contenu de l'EFI (généré par GitHub Actions)
- **OpenCore 1.0.8 DEBUG** (journal de démarrage détaillé), pilotes `OpenRuntime`, `OpenHfsPlus`, `ResetNvramEntry`
- **ACPI** : `SSDT-EC-USBX`, `SSDT-CPUR` (voir [ACPI_ANALYSIS.md](ACPI_ANALYSIS.md))
- **Correctifs noyau AMD Vanilla**, réglés sur **4 cœurs**
- **Kexts actifs** : Lilu, VirtualSMC, SMCBatteryManager, VoodooPS2 (clavier), VoodooI2C + VoodooI2CHID (pavé tactile), NVMeFix, AppleALC (`alcid=11`)
- **Kexts présents mais désactivés** (à activer après l'installation) : AMDRyzenCPUPowerManagement, SMCAMDProcessor, **MendocinoProbe**
- **SMBIOS** MacBookPro16,3 (identité fictive générée par macserial, dans `efi/platforminfo.json`)
- `boot-args` : `-v keepsyms=1 debug=0x100 npci=0x3000 alcid=11` (démarrage en mode texte, pour voir ce qui se passe)
- Clavier français (AZERTY), SIP activé, Apple Secure Boot désactivé
- Validé par `ocvalidate` 1.0.8 : « No issues found »

Les réglages viennent du guide Dortania « AMD Zen ». Le générateur est `tools/make_config.py`.

## 1. Télécharger l'EFI
Dépôt GitHub → onglet **Actions** → dernier build réussi → section **Artifacts** →
**EFI-phase0-…** Décompressez : vous obtenez `EFI/` et `Utilities/macrecovery/`.

## 2. Régler le BIOS
Allumez en appuyant sur **F2**, puis (mode avancé : **F7**) :
- **Secure Boot** : **Disabled** (onglet *Security* → *Secure Boot* → *Secure Boot Control*)
- **Fast Boot** : **Disabled** (onglet *Boot*)
- Enregistrez (**F10**)

Au prochain démarrage de Windows, **BitLocker peut demander la clé de récupération** : c'est normal
après la désactivation de Secure Boot. Saisissez-la. Vous pourrez réactiver Secure Boot plus tard
pour Windows (OpenCore, lui, ne démarre pas avec Secure Boot actif).

## 3. Préparer la clé USB (sous Windows)
1. Formatez la clé en **FAT32** : clic droit sur la clé dans l'Explorateur → **Formater** →
   Système de fichiers **FAT32**. (Au-delà de 32 Go, Windows ne propose pas FAT32 : utilisez une clé plus
   petite ou Rufus.)
2. Copiez le dossier **`EFI`** à la racine de la clé.
3. Ouvrez un Terminal dans `Utilities\macrecovery` et téléchargez la récupération de **Sonoma** :

```bash
py macrecovery.py -b Mac-226CB3C6A851A671 -m 00000000000000000 download
```

4. Le script crée `com.apple.recovery.boot` (environ 800 Mo). Copiez ce **dossier** à la racine de la clé.

La clé doit contenir : `EFI\` et `com.apple.recovery.boot\` (avec `BaseSystem.dmg` et `BaseSystem.chunklist`).

## 4. Démarrer sur la clé
1. Branchez la clé, le SSD externe et l'adaptateur Ethernet (câble branché).
2. Allumez en appuyant sur **Échap** → choisissez la clé (entrée **UEFI: …**).
3. Le menu OpenCore s'affiche. Choisissez **macOS Base System (dmg)** ou équivalent
   (appuyez sur **Espace** s'il n'apparaît pas).
4. Du texte défile (mode verbeux) pendant plusieurs minutes. C'est normal.

**Photographiez l'écran** si le défilement s'arrête plus de 5 minutes ou si le portable redémarre :
la dernière ligne lisible est ce qui m'aide.

## 5. Si tout va bien : la récupération de macOS s'ouvre
Langue : Français.

## 6. Effacer le SSD externe — attention au choix du disque
1. **Utilitaire de disque** → menu **Présentation → Afficher tous les appareils**.
2. Sélectionnez **le SSD USB externe** (taille et nom de votre SSD).
   **Ne touchez pas** au disque **INTEL SSDPEKNU512GZ (512 Go)** : c'est Windows.
3. **Effacer** → Nom : `Sonoma`, Format : **APFS**, Schéma : **Table de partition GUID**.
4. Fermez l'Utilitaire de disque.

## 7. Installer
**Réinstaller macOS Sonoma** → choisir le disque `Sonoma` (le SSD externe). L'installation télécharge
environ 13 Go et redémarre plusieurs fois.

**À chaque redémarrage**, appuyez sur **Échap**, choisissez la clé USB, puis dans OpenCore :
- d'abord **macOS Installer** (sur `Sonoma`) tant qu'il apparaît ;
- puis **Sonoma** quand l'installation est terminée.

## 8. Premier démarrage
Configuration de base (pas de compte iCloud pour l'instant), puis dans le Terminal :

```bash
sudo pmset -a sleep 0 disksleep 0 hibernatemode 0 standby 0 autopoweroff 0
```

```bash
sudo pmset -a disablesleep 1
```

La veille ne peut pas fonctionner sur cette machine (pas de S3, voir ACPI_ANALYSIS.md) : ces commandes
évitent que macOS essaie et se bloque.

À vérifier et me signaler :
- [ ] clavier ; [ ] pavé tactile (et s'il est fluide) ; [ ] pourcentage de batterie ;
- [ ] son ; [ ] tous les ports USB ; [ ] Ethernet ; [ ] résolution de l'écran.

## En cas de problème
| Symptôme | Cause probable | Que faire |
|---|---|---|
| Pas d'entrée « UEFI: … » pour la clé | Clé pas en FAT32, ou Secure Boot actif | Reformater en FAT32, vérifier le BIOS |
| OpenCore s'arrête sur une erreur rouge | Configuration | Photo de l'écran |
| Arrêt après `EB|#LOG:EXITBS:START` | Carte mémoire (Booter) | Photo ; on essaiera `SetupVirtualMap = false` |
| Redémarrage en boucle dès le début du texte | Correctifs AMD / noyau | Photo |
| `Still waiting for root device` | USB (ports non mappés) | Photo ; on fera la carte des ports USB avec USBToolBox |
| Écran noir après le texte | Passage à l'affichage de base | Attendre 2 minutes ; sinon photo |
| Le pavé tactile ne marche pas | VoodooI2C sur contrôleurs AMD | Souris USB ; on traitera après l'installation |
