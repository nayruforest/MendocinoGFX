# Relever les informations de la puce depuis une clé Linux live

Durée : environ 15 minutes. **Rien n'est installé ni modifié sur le portable** : Linux tourne
depuis la clé USB, et le script ne fait que lire.

Ce qu'on récupère :
- la table **IP discovery** (versions exactes des blocs GC, DCN, PSP, SMU, VCN…) ;
- la liste des **firmwares** que le pilote Linux `amdgpu` charge pour votre puce ;
- la **taille de la mémoire réservée** à la puce ;
- les **tables ACPI** du portable (DSDT, VFCT…), qui serviront aussi pour l'EFI OpenCore de la phase 0.

## Ce qu'il faut
- une clé USB de **8 Go ou plus** (elle sera effacée) ;
- **[Ventoy](https://www.ventoy.net)** (gratuit) : la clé garde alors une partition lisible sous Windows
  et sous Linux, ce qui permet d'y déposer le script et d'y récupérer les résultats ;
- l'ISO **Ubuntu 24.04 LTS** (ou plus récent) : [ubuntu.com/download/desktop](https://ubuntu.com/download/desktop).

## 0. Précaution BitLocker (Windows)
Les PC portables sous Windows 11 ont souvent BitLocker activé. Démarrer sur une clé ne pose
normalement aucun problème, mais **récupérez votre clé de récupération BitLocker avant de commencer** :
[account.microsoft.com/devices/recoverykey](https://account.microsoft.com/devices/recoverykey).
Ne modifiez pas les réglages de Secure Boot pour cette étape : ce n'est pas nécessaire.

## 1. Préparer la clé (sous Windows)
1. Installez Ventoy sur la clé (`Ventoy2Disk.exe` → choisir la clé → **Install**). Laissez « Secure Boot
   Support » **coché** (menu *Option*).
2. Copiez le fichier ISO d'Ubuntu sur la clé (simple copier-coller dans l'Explorateur).
3. Sur GitHub, ouvrez `tools/collect_linux.sh` dans le dépôt → bouton **Download raw file**, et copiez
   le fichier sur la clé, à côté de l'ISO.

## 2. Démarrer sur la clé
1. Éteignez complètement le portable, branchez la clé.
2. Allumez en appuyant plusieurs fois sur **Échap** : le menu de démarrage ASUS s'affiche. Choisissez la clé
   (souvent l'entrée « UEFI: … »).
3. **Premier démarrage Ventoy avec Secure Boot** : un écran bleu « Verification failed » peut apparaître.
   C'est normal : choisissez **Enroll key from disk** → `VTOYEFI` → `ENROLL_THIS_KEY_IN_MOKMANAGER.cer`
   → **Continue** → **Yes** → **Reboot**, puis redémarrez sur la clé. (Cela n'est fait qu'une fois et ne
   désactive pas Secure Boot.)
4. Dans le menu Ventoy, choisissez l'ISO Ubuntu, puis **Boot in normal mode**, puis
   **Try or Install Ubuntu**. Au premier écran d'Ubuntu, choisissez **Try Ubuntu** (essayer, sans installer).

## 3. Lancer la collecte
Ouvrez le **Terminal** (touche Windows, tapez « terminal »), puis copiez le script depuis la clé
et lancez-le dans votre dossier personnel :

```bash
cp /media/ubuntu/Ventoy/collect_linux.sh ~/ && cd ~
```

```bash
sudo bash collect_linux.sh
```

Si `/media/ubuntu/Ventoy` n'existe pas, ouvrez d'abord la clé « Ventoy » dans le gestionnaire de
fichiers pour qu'elle soit montée, puis réessayez. Si Ubuntu refuse de la monter (cela arrive avec
Ventoy, la clé étant déjà utilisée par le système), ouvrez Firefox et téléchargez le script depuis
GitHub (connectez-vous, ouvrez `tools/collect_linux.sh`, **Download raw file**), puis :

```bash
cp ~/Téléchargements/collect_linux.sh ~/ 2>/dev/null || cp ~/Downloads/collect_linux.sh ~/; cd ~
```

Le script affiche un résumé et écrit dans votre dossier personnel :
- `mgfx-linux-AAAAMMJJ-HHMMSS/resume.txt` : le résumé ;
- `mgfx-linux-AAAAMMJJ-HHMMSS.tar.gz` : l'archive complète.

Facultatif : vérifiez que la puce est bien prise en charge par Linux :

```bash
glxinfo -B | grep -i renderer
```

(si la commande manque : `sudo apt install -y mesa-utils`)

## 4. Renvoyer les résultats (avant d'éteindre : la session live ne garde rien)
Le plus simple, **depuis Ubuntu**, avec Firefox :
1. Ouvrez `resume.txt` (double-clic dans le dossier personnel), copiez tout, et collez-le dans la
   conversation avec Claude (claude.ai).
2. Déposez l'archive `.tar.gz` dans le dépôt GitHub : page d'accueil du dépôt → **Add file → Upload
   files**, glissez l'archive, puis **Commit changes**. Je la rangerai ensuite.

Autre possibilité : copiez le dossier et l'archive sur la clé « Ventoy » si elle est montée, ou sur
une seconde clé USB, puis envoyez-les depuis Windows.

## En cas de problème
| Symptôme | Que faire |
|---|---|
| Écran noir au démarrage d'Ubuntu | Dans le menu GRUB d'Ubuntu, choisissez **Ubuntu (safe graphics)** et notez-le : c'est une information utile pour nous |
| « Aucune carte AMD trouvée » | Envoyez quand même le résumé et `dmesg_amdgpu.txt` : c'est le cas à diagnostiquer |
| Le portable démarre directement sous Windows | Utilisez **Échap** dès l'allumage, ou désactivez *Fast Boot* dans le BIOS (**F2**) |
| BitLocker demande la clé de récupération au retour sous Windows | Saisissez la clé récupérée à l'étape 0 |
