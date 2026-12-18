# Analyse ACPI — ASUS Vivobook Go E1504FA (BIOS E1504FA.320)

Source : relevé Windows du 2026-12-18 (`captures/mgfx-acpi-20261218-144043.zip`), décompilé avec
iasl 20230628. Fichiers `.dsl` dans `captures/acpi-windows-20261218/`.
**Manquent : 17 des 18 SSDT** (limite de Windows) → à compléter avec la clé Linux live.

## Périphériques clés

| Chemin ACPI | _HID | Rôle | Pour macOS |
|---|---|---|---|
| `\_SB.PCI0.SBRG.EC0` | PNP0C09 | Contrôleur embarqué | Ne pas renommer. EC factice ajouté par **SSDT-EC-USBX** |
| `\_SB.PCI0.BAT0` | PNP0C0A | Batterie (`_BIF`, `_BST` → `EC0.BS_L/BS_P`) | SMCBatteryManager. **ECEnabler probablement inutile** (voir plus bas) |
| `\_SB.PCI0.AC0` | ACPI0003 | Secteur | natif |
| `\_SB.LID` | PNP0C0D | Couvercle | natif |
| `\_SB.PCI0.PS2K` | MSFT0001 / PNP0303 | Clavier PS/2 | VoodooPS2Controller |
| `\_SB.GPIO` | AMDI0030 | Contrôleur GPIO AMD | requis par VoodooI2C (interruptions du pavé tactile) |
| `\_SB.I2CA` … `I2CD` | AMDI0010 | Contrôleurs I2C AMD | VoodooI2C |
| (SSDT manquante) | ASUP1200 | **Pavé tactile** | défini dans une SSDT non lisible sous Windows → clé Linux |
| `\_SB.ATKD` | PNP0C14, _UID "ATK" | WMI ASUS (touches Fn) | AsusSMC ou équivalent, à évaluer |
| `\_SB.ASUP` | ASUS2018 | Bouton « mode avion » ASUS | sans importance |
| `\_SB.PCI0.GPP2.BTH0` | QCOM6390 | Bluetooth Qualcomm (variante non montée sur votre machine) | ignorer |
| `\_SB.PCI0.XHC0/1/2` | — | Contrôleurs USB (19 `_UPC`) | USBToolBox + UTBMap |
| `\HPET`, `RTC0`, `TMR` | PNP0103 / PNP0B00 / PNP0100 | Horloges | IRQ classiques (0 / 8) : SSDT-HPET seulement si l'audio échoue |

## Constats

1. **Contrôleur embarqué en accès mémoire.** Aucune `OperationRegion` de type `EmbeddedControl` :
   l'EC est lu via des zones `SystemMemory` (0xFEFF0380, 0xFEFF0700, 0xFEFF0CF0). Les champs de plus
   de 8 bits n'y posent pas de problème sous macOS : pas de patch de batterie à prévoir a priori.
   À confirmer au premier démarrage (pourcentage de batterie affiché ?).

2. **I2C et GPIO restent actifs sous macOS.** Leur `_STA` exige `TSOS >= 0x70`. `TSOS` vaut 0x75 par
   défaut et n'est abaissé que si `_OSI("Windows 2009")` répond vrai sans `_OSI("Windows 2015")`.
   macOS ne répondant à aucune chaîne Windows, `TSOS` reste à 0x75. **SSDT-XOSI non nécessaire pour cela.**

3. **Pas de veille S3.** Le DSDT ne définit que `_S0`, `_S4`, `_S5`, et la FACP déclare
   « Low Power S0 Idle » (Modern Standby). macOS ne gère pas le S0ix sur plateforme AMD :
   **la mise en veille ne fonctionnera pas**. À désactiver sous macOS (`pmset`), couvercle compris.

4. **Objets processeur absents** du DSDT et de la seule SSDT lue : ils sont dans une SSDT manquante.
   Avec les correctifs AMD Vanilla et `ProvideCurrentCpuInfo`, ce n'est pas bloquant ; à vérifier
   avec le relevé Linux (SSDT-CPUR éventuelle).

5. **VBIOS de la puce graphique** (table VFCT) : PCI 03:00.0, `1002:1506`, 44 544 octets,
   « Mendocino Generic VBIOS », ATOMBIOS 032.020.000.006 (102-MENDOCINO-006, 26/09/2022).
   Contient les tables ATOM (affichage eDP, mémoire réservée, horloges) utiles aux phases 3 et 4.

## SSDT produites

| Fichier | Rôle | État |
|---|---|---|
| `acpi/SSDT-EC-USBX.dsl/.aml` | EC factice + alimentation USB | compilé (iasl : 0 erreur, 0 avertissement) |

## À faire
- [ ] Relevé Linux live : les 17 SSDT manquantes (pavé tactile ASUP1200, processeurs)
- [ ] SSDT du pavé tactile si VoodooI2C l'exige (mode GPIO ou polling)
- [ ] Touches Fn : étudier les notifications de `\_SB.ATKD`
- [ ] SSDT-PNLF : seulement quand un pilote graphique gère le rétroéclairage
