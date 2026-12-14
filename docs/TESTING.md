# Tester MendocinoProbe (phase 1)

Prérequis : Sonoma démarre sur le portable via OpenCore (phase 0).

## 1. Installer le kext via OpenCore
1. Téléchargez l'artefact du dernier build (onglet **Actions** du dépôt) et décompressez `MendocinoProbe.kext.zip`.
2. Copiez `MendocinoProbe.kext` dans `EFI/OC/Kexts/`.
3. Dans `config.plist` → `Kernel` → `Add`, ajoutez une entrée :
   - `BundlePath` = `MendocinoProbe.kext`
   - `ExecutablePath` = `Contents/MacOS/MendocinoProbe`
   - `PlistPath` = `Contents/Info.plist`
   - `Enabled` = `True`, `MinKernel` = `23.0.0`
4. Gardez un second choix de démarrage sans le kext, ou ajoutez `-mgfxoff` aux boot-args pour le désactiver.

## 2. Récupérer les résultats
Dans le Terminal de macOS :

```bash
ioreg -l -w0 -r -c MendocinoProbe > ~/Desktop/probe.txt
log show --last boot --predicate 'eventMessage CONTAINS "MendocinoProbe"' > ~/Desktop/probe-log.txt
python3 parse_ipdiscovery.py ~/Desktop/probe.txt
```

Envoyez les deux fichiers `probe.txt` et `probe-log.txt` (et la sortie du script).

## 3. En cas de problème
- **Panique au démarrage** : redémarrez avec `-mgfxoff`, puis récupérez le rapport dans
  `/Library/Logs/DiagnosticReports/` (fichier `*.panic`).
- **Le kext ne se charge pas** : `kextstat | grep -i mendocino` et le journal OpenCore
  (`Misc` → `Debug` → `Target` = `67` avec la version DEBUG d'OpenCore).
- **`MGFX-Status` = `discovery-failed`** : normal possible sur APU ; envoyez `probe.txt`, on passera
  à la lecture via ACPI ou BAR0.
