#!/usr/bin/env bash
# MendocinoGFX — collecte des informations GPU sous Linux (session live, lecture seule)
#
# Usage :  sudo bash collect_linux.sh [dossier_de_sortie]
#
# Ne modifie rien sur la machine : lit /sys, /proc, debugfs et le journal du noyau.
# Produit :
#   <sortie>/resume.txt          résumé court, à coller dans la conversation
#   <sortie>/...                 fichiers bruts (tables ACPI, discovery, firmware…)
#   <sortie>.tar.gz              archive de l'ensemble

set -u
OUT="${1:-$(pwd)/mgfx-linux-$(date +%Y%m%d-%H%M%S)}"
mkdir -p "$OUT"/{acpi,sysfs,debugfs}
SUM="$OUT/resume.txt"

if [ "$(id -u)" -ne 0 ]; then
	echo "Relancez avec sudo : sudo bash $0 $*" >&2
	exit 1
fi

say() { echo "$*" | tee -a "$SUM"; }
cmd() { echo "\$ $*" >>"$OUT/commandes.txt"; "$@" >>"$OUT/commandes.txt" 2>&1; echo >>"$OUT/commandes.txt"; }

say "=== MendocinoGFX — collecte Linux ($(date -Iseconds)) ==="
say "Noyau : $(uname -r)"
[ -r /etc/os-release ] && say "Distribution : $(. /etc/os-release; echo "$PRETTY_NAME")"
say "Machine : $(cat /sys/class/dmi/id/sys_vendor 2>/dev/null) $(cat /sys/class/dmi/id/product_name 2>/dev/null), BIOS $(cat /sys/class/dmi/id/bios_version 2>/dev/null)"
say "Secure Boot : $(mokutil --sb-state 2>/dev/null || echo inconnu)"

# --- Trouver la carte AMD 1002:1506 -----------------------------------------
CARD=""
for c in /sys/class/drm/card[0-9]*; do
	[ -e "$c/device/vendor" ] || continue
	case "$c" in *-*) continue ;; esac
	if [ "$(cat "$c/device/vendor")" = "0x1002" ]; then CARD="$c"; break; fi
done
if [ -z "$CARD" ]; then
	say "!! Aucune carte AMD trouvée dans /sys/class/drm (amdgpu non chargé ?)"
else
	DEV=$(readlink -f "$CARD/device")
	say "Carte : $CARD -> $DEV"
	say "PCI : $(cat "$DEV/vendor"):$(cat "$DEV/device") subsys $(cat "$DEV/subsystem_vendor"):$(cat "$DEV/subsystem_device") rev $(cat "$DEV/revision")"
	for f in mem_info_vram_total mem_info_vis_vram_total mem_info_gtt_total; do
		[ -r "$DEV/$f" ] && say "$f : $(( $(cat "$DEV/$f") / 1048576 )) Mo"
	done
	cp "$DEV/resource" "$OUT/sysfs/pci_resource.txt" 2>/dev/null

	# --- Table IP discovery (sysfs) ------------------------------------------
	IPD="$DEV/ip_discovery/die"
	if [ -d "$IPD" ]; then
		say ""
		say "--- Blocs IP (sysfs ip_discovery) ---"
		printf "%-10s %-5s %-10s %-8s %s\n" bloc inst version harvest base_addr | tee -a "$SUM"
		for die in "$IPD"/*/; do
			for ip in "$die"*/; do
				name=$(basename "$ip")
				case "$name" in *[!0-9]*) ;; *) continue ;; esac   # ignore les doublons numériques (hw_id)
				for inst in "$ip"*/; do
					[ -r "$inst/major" ] || continue
					ver="$(cat "$inst/major").$(cat "$inst/minor").$(cat "$inst/revision")"
					harv=$(cat "$inst/harvest" 2>/dev/null || echo -)
					base=$(tr '\n' ' ' <"$inst/base_addr" 2>/dev/null)
					printf "%-10s %-5s %-10s %-8s %s\n" "$name" "$(basename "$inst")" "$ver" "$harv" "$base" | tee -a "$SUM"
				done
			done
		done
		cp -r "$DEV/ip_discovery" "$OUT/sysfs/" 2>/dev/null
	else
		say "!! Pas de $IPD (noyau trop ancien ?)"
	fi
fi

# --- debugfs : discovery brute, firmware, VBIOS -------------------------------
mountpoint -q /sys/kernel/debug || mount -t debugfs none /sys/kernel/debug 2>/dev/null
for d in /sys/kernel/debug/dri/*/; do
	[ -e "$d/amdgpu_firmware_info" ] || continue
	say ""
	say "--- debugfs $(basename "$d") ---"
	cp "$d/amdgpu_firmware_info" "$OUT/debugfs/" 2>/dev/null
	for f in amdgpu_discovery amdgpu_vbios; do
		[ -e "$d/$f" ] && cat "$d/$f" >"$OUT/debugfs/$f.bin" 2>/dev/null && say "$f : $(stat -c %s "$OUT/debugfs/$f.bin") octets copiés"
	done
	say "Firmware chargés (amdgpu_firmware_info) :"
	sed 's/^/  /' "$d/amdgpu_firmware_info" | tee -a "$SUM" >/dev/null
	break
done

# --- Journal du noyau : firmware demandés, init amdgpu ------------------------
dmesg >"$OUT/dmesg.txt" 2>/dev/null
say ""
say "--- Firmware demandés par amdgpu (dmesg) ---"
grep -oE 'amdgpu/[A-Za-z0-9_./-]+\.bin' "$OUT/dmesg.txt" | sort -u | tee -a "$SUM" >/dev/null
grep -iE 'amdgpu|drm' "$OUT/dmesg.txt" >"$OUT/dmesg_amdgpu.txt"
grep -iE 'firmware|discovery|vram|gart|smu|psp|dmub|dcn|error|fail' "$OUT/dmesg_amdgpu.txt" | head -60 | sed 's/^/  /' >>"$SUM"
# Les fichiers firmware présents sur la clé live (noms utiles pour la phase 3)
ls /lib/firmware/amdgpu/ 2>/dev/null | grep -E '^(gc_10_3_7|psp_13_0_8|dcn_3_1_6|vcn_3_1_2|sdma_5_2_7|yellow_carp)' >"$OUT/firmware_disponibles.txt"

# --- Tables ACPI (utiles pour les SSDT de la phase 0) -------------------------
# MSDM / SLIC contiennent la clé de produit Windows : jamais copiées.
for t in /sys/firmware/acpi/tables/*; do
	case "$(basename "$t")" in MSDM*|SLIC*) say "$(basename "$t") : non copiée (clé de produit Windows)"; continue ;; esac
	[ -f "$t" ] && cp "$t" "$OUT/acpi/" 2>/dev/null
done
say "SSDT trouvées : $(ls /sys/firmware/acpi/tables/ | grep -c '^SSDT')"
for t in /sys/firmware/acpi/tables/*/*; do
	[ -f "$t" ] && cp "$t" "$OUT/acpi/$(basename "$(dirname "$t")")_$(basename "$t")" 2>/dev/null
done
say ""
say "Tables ACPI copiées : $(ls "$OUT/acpi" | wc -l) (dont DSDT : $([ -f "$OUT/acpi/DSDT" ] && echo oui || echo non), VFCT : $([ -f "$OUT/acpi/VFCT" ] && echo oui || echo non))"

# --- Inventaire complémentaire -------------------------------------------------
cmd lspci -nnk
cmd lsusb
cmd cat /proc/cpuinfo
cmd ls -la /sys/class/drm/
command -v dmidecode >/dev/null && cmd dmidecode -t bios -t system -t baseboard

# --- Archive -------------------------------------------------------------------
tar -czf "$OUT.tar.gz" -C "$(dirname "$OUT")" "$(basename "$OUT")" 2>/dev/null
chmod -R a+rX "$OUT" "$OUT.tar.gz" 2>/dev/null
say ""
say "=== Terminé ==="
say "Résumé  : $SUM"
say "Archive : $OUT.tar.gz"
