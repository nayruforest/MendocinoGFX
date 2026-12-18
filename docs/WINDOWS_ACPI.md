# Récupérer les tables ACPI depuis Windows

Durée : 2 minutes. Le script ne fait que lire les tables du firmware via l'API Windows
(`GetSystemFirmwareTable`) : rien à installer, rien de modifié.

Ces tables (surtout la **DSDT**) servent à écrire les SSDT de l'EFI OpenCore (phase 0) :
contrôleur embarqué, batterie, pavé tactile I2C, touches Fn. La table **VFCT** contient le VBIOS
de la puce graphique.

## Procédure
1. Sur GitHub, ouvrez `tools/collect_acpi_windows.ps1` → bouton **Download raw file**.
2. Ouvrez le dossier **Téléchargements**, faites **Maj + clic droit** dans une zone vide →
   **Ouvrir dans le Terminal** (ou « Ouvrir la fenêtre PowerShell ici »).
3. Lancez :

```bash
powershell -ExecutionPolicy Bypass -File .\collect_acpi_windows.ps1
```

`-ExecutionPolicy Bypass` ne s'applique qu'à ce lancement : la politique de sécurité de Windows
n'est pas modifiée.

4. Le script affiche la liste des tables et crée sur le **Bureau** :
   - `mgfx-acpi-AAAAMMJJ-HHMMSS\` : un fichier `.aml` par table et `resume.txt` ;
   - `mgfx-acpi-AAAAMMJJ-HHMMSS.zip` : l'archive.
5. Collez `resume.txt` dans la conversation et déposez le `.zip` dans le dépôt GitHub
   (page d'accueil du dépôt → **Add file → Upload files** → **Commit changes**).

## Confidentialité
La table **MSDM** contient la clé de produit Windows du PC. Le script la liste mais ne l'enregistre
jamais (même chose pour SLIC). Si vous avez une archive produite par une version plus ancienne du
script, supprimez `MSDM.aml` avant de la partager.

## Limite
Quand une signature existe en plusieurs exemplaires (souvent **SSDT**), Windows ne donne accès
qu'au premier. Le script le signale. La DSDT, la plus importante, est toujours complète.
La clé Linux live ([LINUX_LIVE.md](LINUX_LIVE.md)) récupère toutes les tables.

## En cas de problème
| Symptôme | Que faire |
|---|---|
| « l'exécution de scripts est désactivée » | Vérifiez que vous avez bien tapé `-ExecutionPolicy Bypass` |
| « EnumSystemFirmwareTables a échoué » | Relancez le Terminal **en tant qu'administrateur** |
| Antivirus qui bloque le script | Ouvrez le fichier dans le Bloc-notes pour vérifier son contenu, puis autorisez-le |
