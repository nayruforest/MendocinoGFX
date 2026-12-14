# Journal de bord

## 2026-12-14
- Inventaire matériel (voir ROADMAP.md). Composants bloquants identifiés : iGPU RDNA 2 (aucun pilote),
  Wi-Fi Realtek RTL8821CE, Bluetooth Realtek.
- NootedRed ne gère que les iGPU Vega ; RDNA non pris en charge. → projet MendocinoGFX.
- Phase 1 : squelette de `MendocinoProbe.kext` (sonde lecture seule) + décodeur `tools/parse_ipdiscovery.py`.
  Vérifié : syntaxe du kext contre MacKernelSDK (clang 18), décodeur testé sur une table synthétique.
  Non vérifié : compilation/édition de liens complète (nécessite le runner macOS), comportement sur la machine.
