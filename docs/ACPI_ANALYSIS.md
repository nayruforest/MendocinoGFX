# Analyse ACPI — ASUS Vivobook Go E1504FA (BIOS E1504FA.320)

Source : relevé Windows du 2026-12-18 (`captures/mgfx-acpi-20261218-144043.zip`), décompilé avec
iasl 20230628. Fichiers `.dsl` dans `captures/acpi-windows-20261218/`.
Complété le 2026-12-18 par le relevé Linux live : les 18 SSDT, décompilées dans `captures/linux-20261218/acpi/`
(SSDT10, qui ne concerne que le Wi-Fi, ne se décompile pas isolément : doublon `\_SB.PCI0.GPP2.WLAN._STA`).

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
| `\_SB.I2CA.TPDD` | ASUP1200 (_CID PNP0C50) | **Pavé tactile** I2C-HID (SSDT11) | VoodooI2C + VoodooI2CHID, sans SSDT (voir constat 6) |
| `\_SB.PLTF.P000..P007` | ACPI0007 | 8 processeurs (SSDT2 « CPUSSDT ») | **SSDT-CPUR** (objets `Processor`) |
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

4. **Processeurs déclarés en `Device (ACPI0007)`** sous `\_SB.PLTF` (SSDT2), sans objet `Processor`.
   macOS en a besoin : **SSDT-CPUR** en déclare 8 (Processor ID 0x01 à 0x08, d'après la MADT),
   visibles uniquement sous macOS.

5. **VBIOS de la puce graphique** (table VFCT) : PCI 03:00.0, `1002:1506`, 44 544 octets,
   « Mendocino Generic VBIOS », ATOMBIOS 032.020.000.006 (102-MENDOCINO-006, 26/09/2022).
   Contient les tables ATOM (affichage eDP, mémoire réservée, horloges) utiles aux phases 3 et 4.

6. **Pavé tactile** (SSDT11) : `\_SB.I2CA.TPDD`, _HID `ASUP1200` (car `TCTP = 0x40`), _CID `PNP0C50`,
   adresse I2C **0x15** à 400 kHz, interruption **GpioInt sur la broche 8** de `\_SB.GPIO` (niveau, active basse).
   `_STA` renvoie toujours 0x0F et `_DSM` fournit le descripteur HID : définition standard, **aucune SSDT
   nécessaire a priori**. Le mode interruption GPIO dépend du support AMD de VoodooI2C ; à défaut, il
   fonctionne en mode polling (moins fluide). Une SSDT forçant le polling n'est à écrire que si le
   pavé tactile ne répond pas.

## SSDT produites

| Fichier | Rôle | État |
|---|---|---|
| `acpi/SSDT-EC-USBX.dsl/.aml` | EC factice + alimentation USB | compilé (iasl : 0 erreur, 0 avertissement) |
| `acpi/SSDT-CPUR.dsl/.aml` | 8 objets `Processor` pour macOS | compilé (0 erreur ; 8 avertissements « Processor() historique », attendus) |

## À faire
- [x] Relevé Linux live : les 18 SSDT
- [ ] SSDT du pavé tactile seulement si VoodooI2C ne le fait pas fonctionner tel quel
- [ ] Touches Fn : étudier les notifications de `\_SB.ATKD`
- [ ] SSDT-PNLF : seulement quand un pilote graphique gère le rétroéclairage
