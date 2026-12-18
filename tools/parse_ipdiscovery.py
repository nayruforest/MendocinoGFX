#!/usr/bin/env python3
"""
Décode la table « IP discovery » d'un GPU AMD.

Entrées acceptées :
  - un fichier binaire brut (.bin)
  - la sortie texte de `ioreg -l -w0 -r -c MendocinoProbe` (la propriété
    MGFX-IPDiscovery y est extraite automatiquement)

Usage :
  ioreg -l -w0 -r -c MendocinoProbe > probe.txt
  python3 parse_ipdiscovery.py probe.txt

Format d'après linux/drivers/gpu/drm/amd/include/discovery.h
"""
import re
import struct
import sys

BINARY_SIGNATURE = 0x28211407
DISCOVERY_TABLE_SIGNATURE = 0x53445049  # "IPDS"

# soc15_hw_ip.h (extrait)
HW_IDS = {
    1: "MP1 (SMU)", 2: "MP2", 3: "THM", 4: "SMUIO", 5: "FUSE", 6: "CLKA",
    10: "PWR", 11: "GC (graphique)", 12: "VCN (vidéo)", 13: "AUDIO_AZ", 14: "ACP",
    15: "DCI", 16: "DCO", 17: "XDMA", 18: "DCEAZ", 20: "NTB", 24: "IOHC",
    28: "L2IMU", 32: "VCE", 34: "MMHUB", 35: "ATHUB", 36: "DBGU_NBIO", 37: "DFX",
    38: "DBGU0", 39: "DBGU1", 40: "OSSSYS", 41: "HDP", 42: "SDMA0", 43: "SDMA1",
    44: "ISP", 45: "DBGU_IO", 46: "DF", 47: "CLKB", 48: "FCH", 49: "DFX_DAP",
    68: "SDMA2", 69: "SDMA3", 70: "PCIE", 108: "NBIF", 150: "UMC (mémoire)", 216: "XGBE",
    255: "MP0 (PSP)",
    271: "DMU (affichage DCN)", 272: "DIO", 274: "DAZ",
}


def load(path):
    raw = open(path, "rb").read()
    m = re.search(rb'"MGFX-IPDiscovery"\s*=\s*<([0-9a-fA-F]+)>', raw)
    if m:
        return bytes.fromhex(m.group(1).decode())
    return raw


def parse(data):
    out = []
    sig, vmaj, vmin, csum, size = struct.unpack_from("<IHHHH", data, 0)
    if sig != BINARY_SIGNATURE:
        raise SystemExit(f"Signature binaire inattendue : 0x{sig:08x} (attendu 0x{BINARY_SIGNATURE:08x})")
    out.append(f"Binaire discovery v{vmaj}.{vmin}, taille {size} octets, checksum 0x{csum:04x}")
    # Comme amdgpu : somme des octets situés après le champ binary_checksum (offset 10)
    calc = sum(data[10:size]) & 0xFFFF if size <= len(data) else None
    if calc is not None:
        out.append(f"  checksum recalculé : 0x{calc:04x} {'OK' if calc == csum else '(différent, à vérifier)'}")

    ip_off, _ = struct.unpack_from("<HH", data, 12)  # table_list[0] = IP_DISCOVERY
    tsig, tver, tsize, tid, ndies = struct.unpack_from("<IHHIH", data, ip_off)
    if tsig != DISCOVERY_TABLE_SIGNATURE:
        raise SystemExit(f"Signature de table IP inattendue : 0x{tsig:08x}")
    out.append(f"Table IP v{tver}, {ndies} die(s)")

    die_infos = [struct.unpack_from("<HH", data, ip_off + 14 + i * 4) for i in range(16)]
    flags = data[ip_off + 14 + 16 * 4]
    base64 = tver >= 4 and (flags & 1)

    for die_id, die_off in die_infos[:ndies]:
        d_id, num_ips = struct.unpack_from("<HH", data, die_off)
        out.append(f"\nDie {d_id} : {num_ips} blocs IP")
        out.append(f"  {'bloc':<22} {'inst':>4} {'version':>10}  harvest  adresses de base")
        p = die_off + 4
        for _ in range(num_ips):
            hw_id, inst, nbase, maj, mnr, rev, last = struct.unpack_from("<HBBBBBB", data, p)
            harvest = last & 0x0F
            sub_rev = (last >> 4) & 0x0F if tver >= 3 else 0
            p += 8
            fmt, step = ("<Q", 8) if base64 else ("<I", 4)
            bases = [struct.unpack_from(fmt, data, p + i * step)[0] for i in range(nbase)]
            p += nbase * step
            name = HW_IDS.get(hw_id, f"hw_id {hw_id}")
            ver = f"{maj}.{mnr}.{rev}" + (f"/{sub_rev}" if sub_rev else "")
            out.append(f"  {name:<22} {inst:>4} {ver:>10}  {harvest:>7}  " +
                       " ".join(f"0x{b:x}" for b in bases))
    return "\n".join(out)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    print(parse(load(sys.argv[1])))
