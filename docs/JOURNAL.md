# Journal de bord

## 2026-12-14
- Inventaire matériel (voir ROADMAP.md). Composants bloquants identifiés : iGPU RDNA 2 (aucun pilote),
  Wi-Fi Realtek RTL8821CE, Bluetooth Realtek.
- NootedRed ne gère que les iGPU Vega ; RDNA non pris en charge. → projet MendocinoGFX.
- Phase 1 : squelette de `MendocinoProbe.kext` (sonde lecture seule) + décodeur `tools/parse_ipdiscovery.py`.
  Vérifié : syntaxe du kext contre MacKernelSDK (clang 18), décodeur testé sur une table synthétique.
  Non vérifié : compilation/édition de liens complète (nécessite le runner macOS), comportement sur la machine.

## 2026-12-18
- Une VM ne peut pas exposer l'iGPU (pas de passthrough d'iGPU sous VMware/Hyper-V) : référence choisie =
  le pilote Linux `amdgpu` sur la vraie machine, depuis une clé live.
- Ajout de `tools/collect_linux.sh` (lecture seule : sysfs ip_discovery, debugfs firmware/discovery/VBIOS,
  dmesg, tables ACPI) et de la procédure `docs/LINUX_LIVE.md`.
  Vérifié : syntaxe bash, exécution sans GPU AMD (dégradation propre), lecture d'une arborescence
  ip_discovery factice. Non vérifié : exécution sur le portable.
- WSL2 écarté : pas de pilote amdgpu (GPU paravirtualisé via /dev/dxg), tables ACPI d'Hyper-V.
- Ajout de `tools/collect_acpi_windows.ps1` (API GetSystemFirmwareTable, sans outil externe) et de
  `docs/WINDOWS_ACPI.md`. Vérifié : analyse syntaxique PowerShell 7, décodage d'en-tête et checksum
  sur une table factice. Non vérifié : exécution sous Windows (API kernel32 indisponible ici).
- Premier lancement sous Windows : 16 tables lues, 18 SSDT présentes (une seule lisible), **DSDT absente**
  de l'énumération Windows. Correctif : demande explicite de DSDT/FACS, secours par le registre
  (`HKLM\HARDWARE\ACPI\DSDT`). MSDM (clé de produit Windows) n'est plus enregistrée.
- Relevé ACPI Windows reçu (DSDT 77 Ko, 1 SSDT sur 18, VFCT). Analyse dans ACPI_ANALYSIS.md :
  EC en accès mémoire (pas d'ECEnabler a priori), I2C/GPIO actifs sous macOS (TSOS reste 0x75),
  **pas de S3** (Modern Standby seulement → pas de veille sous macOS), pavé tactile et processeurs
  dans des SSDT manquantes. VBIOS Mendocino identifié dans la VFCT. Première SSDT : SSDT-EC-USBX.
- `collect_linux.sh` : MSDM/SLIC (clé de produit Windows) ne sont plus copiées ; affiche le nombre de SSDT.
- Relevé Linux live (distribution « Pond », noyau 7.3.8) : blocs IP confirmés (GC 10.3.7, DCN 3.1.6,
  PSP/SMU 13.0.8, SDMA 5.2.7) ; **VCN 3.1.1** (et non 3.1.2 supposé). Carveout UMA 512 Mo.
  `amdgpu_discovery` (10 240 o) et `amdgpu_vbios` (44 544 o) disponibles dans debugfs.
- Script : la liste des firmwares et l'extrait dmesg ne s'affichaient que dans resume.txt, pas à l'écran (corrigé).
- Archive Linux analysée. amdgpu initialise toute la puce sans erreur (PSP, SMU 90.49.0, DCN 3.1.6/DMUB,
  GFX, SDMA, VCN). Décodeur `parse_ipdiscovery.py` validé sur la vraie table (checksum OK, 32 blocs).
  Liste des firmwares établie (ROADMAP phase 3). SSDT11 : pavé tactile `\_SB.I2CA.TPDD` (I2C 0x15,
  GPIO 8). SSDT2 : processeurs en ACPI0007 → **SSDT-CPUR** écrite et compilée.

## 2026-12-18 (suite) — EFI de la phase 0
- Valeurs vérifiées dans le guide Dortania (AMD/zen.md) : identifiant de récupération Sonoma
  `Mac-226CB3C6A851A671` (et non celui supposé de mémoire), 4 patchs `cpuid_cores_per_package`.
- `tools/make_config.py` génère config.plist depuis le Sample.plist d'OpenCore 1.0.8 + patches AMD_Vanilla
  (cœurs = 4). SMBIOS MacBookPro16,3 via macserial compilé depuis les sources.
- `tools/assemble_efi.py` (CI) télécharge OpenCore et les kexts aux versions de `efi/components.json`,
  vérifie chaque chemin du config.plist, lance ocvalidate 1.0.8 : « No issues found ».
  Corrections en route : asset VoodooI2C (DEBUG/RELEASE), SMCAMDProcessor publié sous 0.7.2f1,
  commentaires non ASCII refusés par ocvalidate.
- Non vérifié : démarrage réel sur la machine.
