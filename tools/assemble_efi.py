#!/usr/bin/env python3
"""
Assemble le dossier EFI complet (phase 0) à partir de :
  - efi/components.json   : versions d'OpenCore et des kexts (téléchargés depuis GitHub Releases)
  - efi/config.plist      : configuration générée par tools/make_config.py
  - acpi/*.aml            : SSDT compilées
  - build/MendocinoProbe.kext (optionnel) : sonde de la phase 1

Puis vérifie que chaque fichier référencé par config.plist existe, et lance ocvalidate.

Usage (CI) : GITHUB_TOKEN=... python3 tools/assemble_efi.py --out dist
"""
import argparse
import io
import json
import os
import plistlib
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def api(url):
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json"})
    tok = os.environ.get("GITHUB_TOKEN")
    if tok:
        req.add_header("Authorization", f"Bearer {tok}")
    with urllib.request.urlopen(req) as r:
        return json.load(r)


def download_asset(repo, tag, pattern):
    try:
        rel = api(f"https://api.github.com/repos/{repo}/releases/tags/{tag}")
    except urllib.error.HTTPError as e:
        if e.code != 404:
            raise
        rel = api(f"https://api.github.com/repos/{repo}/releases/latest")
        print(f"  ! {repo} : pas de release publiée pour le tag {tag}, "
              f"utilisation de la dernière release ({rel['tag_name']})")
    assets = [a for a in rel["assets"] if re.search(pattern, a["name"])]
    if len(assets) != 1:
        names = [a["name"] for a in rel["assets"]]
        raise SystemExit(f"{repo} {tag} : {len(assets)} fichier(s) pour /{pattern}/ parmi {names}")
    a = assets[0]
    print(f"  {repo} {tag} -> {a['name']}")
    with urllib.request.urlopen(a["browser_download_url"]) as r:
        return zipfile.ZipFile(io.BytesIO(r.read())), a["name"]


def extract(zf, dest):
    for m in zf.infolist():
        name = m.filename
        if name.startswith("/") or ".." in name.split("/"):
            raise SystemExit(f"chemin suspect dans l'archive : {name}")
        if "__MACOSX" in name:
            continue
        zf.extract(m, dest)
        # conserver les bits exécutables
        mode = (m.external_attr >> 16) & 0o777
        if mode:
            os.chmod(os.path.join(dest, name), mode)


def find_top_kext(base, name):
    """Chemin d'un .kext de ce nom qui n'est pas inclus dans un autre .kext."""
    hits = []
    for dirpath, dirnames, _ in os.walk(base):
        rel = os.path.relpath(dirpath, base)
        if any(p.endswith(".kext") for p in rel.split(os.sep) if p != "."):
            dirnames[:] = []
            continue
        if name in dirnames:
            hits.append(os.path.join(dirpath, name))
    if len(hits) != 1:
        raise SystemExit(f"{name} : {len(hits)} emplacement(s) trouvé(s) {hits}")
    return hits[0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="dist")
    a = ap.parse_args()

    comp = json.load(open(os.path.join(ROOT, "efi", "components.json")))
    work = os.path.join(a.out, "_work")
    shutil.rmtree(a.out, ignore_errors=True)
    os.makedirs(work)

    # --- OpenCore ----------------------------------------------------------------
    print("OpenCore :")
    oc = comp["opencore"]
    zf, _ = download_asset(oc["repo"], oc["tag"], oc["asset"])
    ocdir = os.path.join(work, "OpenCore")
    extract(zf, ocdir)
    efi = os.path.join(a.out, "EFI")
    shutil.copytree(os.path.join(ocdir, "X64", "EFI"), efi)
    shutil.copytree(os.path.join(ocdir, "Utilities", "macrecovery"),
                    os.path.join(a.out, "Utilities", "macrecovery"))
    ocv = os.path.join(ocdir, "Utilities", "ocvalidate", "ocvalidate.linux")

    cfg = plistlib.load(open(os.path.join(ROOT, "efi", "config.plist"), "rb"))
    want_drivers = {d["Path"] for d in cfg["UEFI"]["Drivers"]}
    want_tools = {t["Path"] for t in cfg["Misc"]["Tools"]}
    for sub, keep in (("Drivers", want_drivers), ("Tools", want_tools)):
        d = os.path.join(efi, "OC", sub)
        for f in os.listdir(d):
            if f not in keep:
                os.remove(os.path.join(d, f))

    # --- Kexts -------------------------------------------------------------------
    print("Kexts :")
    kdir = os.path.join(efi, "OC", "Kexts")
    os.makedirs(kdir, exist_ok=True)
    for k in comp["kexts"]:
        zf, asset = download_asset(k["repo"], k["tag"], k["asset"])
        dest = os.path.join(work, asset)
        extract(zf, dest)
        for name in k["kexts"]:
            shutil.copytree(find_top_kext(dest, name), os.path.join(kdir, name), symlinks=True)

    probe = os.path.join(ROOT, "build", "MendocinoProbe.kext")
    if os.path.isdir(probe):
        shutil.copytree(probe, os.path.join(kdir, "MendocinoProbe.kext"))
        print("  MendocinoProbe.kext (compilé dans ce dépôt)")

    # --- ACPI + config -----------------------------------------------------------
    adir = os.path.join(efi, "OC", "ACPI")
    os.makedirs(adir, exist_ok=True)
    for e in cfg["ACPI"]["Add"]:
        shutil.copy(os.path.join(ROOT, "acpi", e["Path"]), adir)
    shutil.copy(os.path.join(ROOT, "efi", "config.plist"), os.path.join(efi, "OC", "config.plist"))

    # --- Vérifications -------------------------------------------------------------
    print("Vérifications :")
    missing = []
    for e in cfg["Kernel"]["Add"]:
        b = os.path.join(kdir, e["BundlePath"])
        for rel in (e["ExecutablePath"], e["PlistPath"]):
            if rel and not os.path.exists(os.path.join(b, rel)):
                missing.append(f"Kext {e['BundlePath']}/{rel}")
    for p in want_drivers:
        if not os.path.exists(os.path.join(efi, "OC", "Drivers", p)):
            missing.append(f"Driver {p}")
    for p in want_tools:
        if not os.path.exists(os.path.join(efi, "OC", "Tools", p)):
            missing.append(f"Tool {p}")
    if missing:
        print("  MANQUANT :\n   " + "\n   ".join(missing))
        sys.exit(1)
    print("  tous les fichiers référencés par config.plist sont présents")

    os.chmod(ocv, 0o755)
    r = subprocess.run([ocv, os.path.join(efi, "OC", "config.plist")], capture_output=True, text=True)
    print(r.stdout.strip())
    if r.returncode != 0:
        print(r.stderr.strip())
        sys.exit(r.returncode)

    shutil.rmtree(work)
    print(f"OK : {efi}")


if __name__ == "__main__":
    main()
