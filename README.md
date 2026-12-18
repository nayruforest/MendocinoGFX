# MendocinoGFX

Projet expérimental : faire fonctionner l'iGPU **AMD Radeon 610M** (Mendocino, RDNA 2, PCI `1002:1506`)
sous **macOS Sonoma** sur un ASUS Vivobook Go E1504FA (Ryzen 5 7520U).

> ⚠️ Projet de recherche. Aucune garantie de résultat. À tester uniquement sur une installation
> macOS **séparée** (SSD USB externe), jamais sur un disque contenant des données importantes.

## État actuel

| Phase | Objectif | État |
|---|---|---|
| 0 | Banc d'essai : Sonoma démarré en framebuffer GOP, réseau USB Ethernet | **EFI prêt (artefact « EFI-phase0 »), à tester** — [docs/EFI.md](docs/EFI.md) |
| 1 | `MendocinoProbe.kext` : sonde en lecture seule, dump de la table IP discovery | **code prêt, à tester** |
| 2 | Cartographie des kexts Apple `AMDRadeonX6000*` et de l'approche NootedRed / NootRX | à faire |
| 3 | Initialisation : mémoire partagée (UMA), firmware PSP/SMU | à faire |
| 4 | Affichage : DCN 3.0 → DCN 3.1.x | à faire |
| 5 | Accélération : GFX, QE/CI, Metal | à faire |

Détails : [docs/ROADMAP.md](docs/ROADMAP.md) · relevé sous Linux live : [docs/LINUX_LIVE.md](docs/LINUX_LIVE.md) · tables ACPI depuis Windows : [docs/WINDOWS_ACPI.md](docs/WINDOWS_ACPI.md) · analyse ACPI : [docs/ACPI_ANALYSIS.md](docs/ACPI_ANALYSIS.md) · procédure de test : [docs/TESTING.md](docs/TESTING.md) · journal : [docs/JOURNAL.md](docs/JOURNAL.md)

## Compilation

Automatique via GitHub Actions (onglet **Actions** → dernier build → artefact `MendocinoProbe-…`).

En local sur un Mac :

```bash
git clone --depth 1 https://github.com/acidanthera/MacKernelSDK.git ../MacKernelSDK
make SDK=../MacKernelSDK
```

Vérification de syntaxe seule (fonctionne aussi sous Linux avec clang) : `make syntax SDK=…`

## Ce que fait MendocinoProbe

- s'attache au GPU `1002:1506` (désactivable avec l'argument de démarrage `-mgfxoff`) ;
- publie dans l'IORegistry : identifiants PCI, BARs, taille de la mémoire réservée (`RCC_CONFIG_MEMSIZE`) ;
- lit la table **IP discovery** en fin de mémoire vidéo (même méthode que `amdgpu` sous Linux) et la
  publie dans la propriété `MGFX-IPDiscovery` ;
- n'écrit **que** dans les registres d'index `MM_INDEX` / `MM_INDEX_HI` (fenêtre de lecture mémoire).

`tools/parse_ipdiscovery.py` décode ensuite cette table : versions exactes des blocs GC, DCN, PSP, SMU,
VCN, etc., et leurs adresses de registres.

## Références

- Linux `drivers/gpu/drm/amd/amdgpu` (amdgpu_discovery.c, discovery.h, soc15_hw_ip.h)
- [MacKernelSDK](https://github.com/acidanthera/MacKernelSDK), [Lilu](https://github.com/acidanthera/Lilu)
- [NootedRed](https://github.com/ChefKissInc/NootedRed) (iGPU Vega) — vérifier sa licence avant toute réutilisation de code
- [Dortania OpenCore Install Guide](https://dortania.github.io/OpenCore-Install-Guide/), [AMD Vanilla](https://github.com/AMD-OSX/AMD_Vanilla)
