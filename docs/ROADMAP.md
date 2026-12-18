# Feuille de route

## Cible matérielle

| Élément | Valeur |
|---|---|
| Machine | ASUS Vivobook Go E1504FA, BIOS E1504FA.320 |
| CPU | AMD Ryzen 5 7520U (Mendocino, Zen 2, 4C/8T) |
| iGPU | Radeon 610M, PCI `1002:1506`, subsys `1043:282D`, rev `C1` |
| RAM | 2 × 8 Go DDR5-5500 (mémoire partagée avec l'iGPU) |
| Blocs IP (**confirmés**, relevé Linux 2026-12-18) | GC 10.3.7 · DMU/DCN 3.1.6 · MP0/PSP 13.0.8 · MP1/SMU 13.0.8 · VCN (UVD) 3.1.1 · SDMA 5.2.7 · MMHUB/ATHUB 2.4.0 · HDP 5.2.0 · OSSSYS 5.2.1 · NBIF 7.5.1 · SMUIO 13.0.9 · UMC 10.0.1 · DF 3.0.3 · ACP 6.0.0 |
| Mémoire réservée (carveout UMA) | 512 Mo (VRAM visible 512 Mo), GTT 7 627 Mo |
| Position PCI | 0000:03:00.0, derrière le pont 00:08.1 |

## Phase 0 — Banc d'essai
- [ ] SSD USB externe + adaptateur USB-C → Ethernet (RTL8153)
- [x] Script d'extraction des tables ACPI sous Windows (`tools/collect_acpi_windows.ps1`)
- [x] Tables ACPI récupérées (DSDT) et décompilées — voir docs/ACPI_ANALYSIS.md
- [x] SSDT-EC-USBX
- [x] SSDT manquantes analysées : SSDT-CPUR écrite, pavé tactile sans SSDT a priori
- [x] EFI OpenCore 1.0.8 : AMD Vanilla (4 cœurs), quirks Zen, SMBIOS MacBookPro16,3, VoodooPS2, VoodooI2C — généré par `tools/make_config.py`, assemblé et validé (`ocvalidate` : aucun problème) par la CI
- [ ] Carte des ports USB (USBToolBox) si nécessaire
- [ ] Sonoma installé, démarrage en framebuffer GOP (sans accélération)
- [ ] Journal de démarrage verbeux (`-v keepsyms=1 debug=0x100`) récupéré

## Phase 1 — Sonde (MendocinoProbe)
- [x] Kext IOKit : attache PCI, infos PCI, mappage BAR5
- [x] Dump de la table IP discovery dans l'IORegistry
- [x] Décodeur Python
- [x] Script de relevé sous Linux live (`tools/collect_linux.sh`, voir LINUX_LIVE.md)
- [x] Relevé Linux live effectué : versions des blocs confirmées, 18 SSDT, table discovery brute (10 240 o), VBIOS
- [x] Analyse de l'archive Linux : firmwares chargés, SSDT pavé tactile / processeurs
- [x] Décodeur validé sur la vraie table (v1.1, 1 076 o, checksum OK, 32 blocs identiques au sysfs)
- [ ] Test de MendocinoProbe sur la machine, comparaison avec le relevé Linux
- [ ] Si la lecture VRAM échoue : lecture de la table via ACPI (`_DSM`) ou via le BAR0

## Phase 2 — Cartographie
- [ ] Extraire de Sonoma : `AMDRadeonX6000.kext`, `AMDRadeonX6000Framebuffer.kext`, `AMDRadeonX6000HWServices.kext`, `AMDRadeonX6000HWLibs.kext`
- [ ] Lister les ASIC pris en charge (Navi 21/23…), les tables de firmware, les chemins d'init
- [ ] Étudier comment NootedRed (Vega iGPU) gère l'UMA et comment NootRX gère un ASIC Navi non prévu
- [ ] Décider : quel ASIC Apple « imiter », que remplacer par nos propres fonctions

## Phase 3 — Initialisation
- [ ] Kext Lilu : routage des fonctions clés de X6000HWLibs
- [ ] Mémoire : remplacer la gestion VRAM par la mémoire réservée (carveout UMA)
- [ ] Firmware : charger les binaires Mendocino. Liste confirmée par le relevé Linux :
  - GC 10.3.7 : `gc_10_3_7_{pfp,me,ce,mec,mec2,rlc}` (PFP 0x0a, ME 0x04, CE 0x02, MEC/MEC2 0x0d, RLC 0x12)
  - PSP 13.0.8 : `psp_13_0_8_{toc,asd,ta}` (TOC 7, ASD 0x210000f3, TA HDCP/DTM)
  - SDMA 5.2.7 : `sdma_5_2_7` (0x09) · DCN 3.1.6 : `dcn_3_1_6_dmcub` (0x06001900, chargé via PSP)
  - VCN : `vcn_3_1_2` (ENC 1.33, DEC 4)
  - SMU : 90.49.0, **chargé par le BIOS** (pas de fichier à fournir)
- [ ] Mémoire : VRAM (carveout) 512 Mo à 0xF400000000, GART 1 Go, PSP TMR 10 Mo réservés à 0xF41E000000
- [ ] PSP / SMU : séquence d'initialisation, sans modifier les réglages d'alimentation

## Phase 4 — Affichage
- [ ] Adapter le framebuffer DCN 3.0 d'Apple au DCN 3.1.6 (offsets, DMUB, horloges)
- [ ] Écran interne eDP à la résolution native, rétroéclairage
- [ ] Sortie HDMI

## Phase 5 — Accélération
- [ ] Anneau GFX, SDMA
- [ ] QE/CI, puis Metal
