#!/usr/bin/env python3
"""
Génère efi/config.plist pour l'ASUS Vivobook Go E1504FA (Ryzen 5 7520U) — phase 0.

Entrées :
  --sample      Docs/Sample.plist d'OpenCorePkg (même version que l'OpenCore utilisé)
  --vanilla     patches.plist d'AMD_Vanilla
  --platform    efi/platforminfo.json (identité SMBIOS)
  --out         chemin du config.plist à écrire

Réglages : guide Dortania « AMD Zen » (desktop), adaptés au portable (voir docs/EFI.md).
"""
import argparse
import copy
import json
import plistlib
import unicodedata

CORE_COUNT = 4  # cœurs physiques du Ryzen 5 7520U

# Kexts, dans l'ordre de chargement. (BundlePath, ExecutablePath, Enabled, commentaire)
KEXTS = [
    ("Lilu.kext", "Contents/MacOS/Lilu", True, "Base des correctifs"),
    ("VirtualSMC.kext", "Contents/MacOS/VirtualSMC", True, "Émulation SMC"),
    ("SMCBatteryManager.kext", "Contents/MacOS/SMCBatteryManager", True, "Batterie"),
    ("VoodooPS2Controller.kext", "Contents/MacOS/VoodooPS2Controller", True, "Clavier PS/2"),
    ("VoodooPS2Controller.kext/Contents/PlugIns/VoodooPS2Keyboard.kext",
     "Contents/MacOS/VoodooPS2Keyboard", True, "Clavier PS/2"),
    ("VoodooI2C.kext/Contents/PlugIns/VoodooGPIO.kext", "Contents/MacOS/VoodooGPIO", True, "GPIO (pavé tactile)"),
    ("VoodooI2C.kext/Contents/PlugIns/VoodooI2CServices.kext",
     "Contents/MacOS/VoodooI2CServices", True, "I2C"),
    ("VoodooI2C.kext/Contents/PlugIns/VoodooInput.kext", "Contents/MacOS/VoodooInput", True, "Gestes"),
    ("VoodooI2C.kext", "Contents/MacOS/VoodooI2C", True, "Contrôleurs I2C AMD"),
    ("VoodooI2CHID.kext", "Contents/MacOS/VoodooI2CHID", True, "Pavé tactile ASUP1200 (I2C-HID)"),
    ("NVMeFix.kext", "Contents/MacOS/NVMeFix", True, "SSD NVMe"),
    ("AppleALC.kext", "Contents/MacOS/AppleALC", True, "Audio ALC897"),
    ("AMDRyzenCPUPowerManagement.kext", "Contents/MacOS/AMDRyzenCPUPowerManagement", False,
     "Gestion d'énergie CPU — à activer après la première installation"),
    ("SMCAMDProcessor.kext", "Contents/MacOS/SMCAMDProcessor", False,
     "Capteurs CPU (nécessite AMDRyzenCPUPowerManagement)"),
    ("MendocinoProbe.kext", "Contents/MacOS/MendocinoProbe", False,
     "MendocinoGFX phase 1 — sonde en lecture seule, à activer après l'installation"),
]

ACPI = [
    ("SSDT-EC-USBX.aml", "EC factice + alimentation USB"),
    ("SSDT-CPUR.aml", "Objets Processor pour macOS"),
]

DRIVERS = ["OpenRuntime.efi", "OpenHfsPlus.efi", "ResetNvramEntry.efi"]
TOOLS = ["OpenShell.efi"]

BOOT_ARGS = "-v keepsyms=1 debug=0x100 npci=0x3000 alcid=11"
APPLE_NVRAM = "7C436110-AB2A-4BBB-A880-FE41995C9F82"


def ascii(text):
    """OpenCore n'accepte que l'ASCII dans les champs Comment."""
    text = text.replace("\u2014", "-").replace("\u2019", "'")
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()


def kext_entry(template, bundle, exe, enabled, comment):
    e = copy.deepcopy(template)
    e.update({
        "Arch": "x86_64", "BundlePath": bundle, "Comment": ascii(comment), "Enabled": enabled,
        "ExecutablePath": exe, "MaxKernel": "", "MinKernel": "23.0.0" if "Mendocino" in bundle else "",
        "PlistPath": "Contents/Info.plist",
    })
    return e


def set_quirks(section, values):
    for k, v in values.items():
        if k not in section:
            raise KeyError(f"quirk inconnu dans cette version d'OpenCore : {k}")
        section[k] = v


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sample", required=True)
    ap.add_argument("--vanilla", required=True)
    ap.add_argument("--platform", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    c = plistlib.load(open(a.sample, "rb"))
    vanilla = plistlib.load(open(a.vanilla, "rb"))["Kernel"]["Patch"]
    plat = json.load(open(a.platform))

    # --- ACPI ---------------------------------------------------------------
    acpi_tpl = c["ACPI"]["Add"][0]
    c["ACPI"]["Add"] = []
    for path, comment in ACPI:
        e = copy.deepcopy(acpi_tpl)
        e.update({"Comment": ascii(comment), "Enabled": True, "Path": path})
        c["ACPI"]["Add"].append(e)
    c["ACPI"]["Delete"] = []
    c["ACPI"]["Patch"] = []
    for k in c["ACPI"]["Quirks"]:
        c["ACPI"]["Quirks"][k] = False
    c["ACPI"]["Quirks"]["ResetLogoStatus"] = True

    # --- Booter (Dortania Zen) ------------------------------------------------
    c["Booter"]["MmioWhitelist"] = []
    c["Booter"]["Patch"] = []
    set_quirks(c["Booter"]["Quirks"], {
        "AvoidRuntimeDefrag": True, "DevirtualiseMmio": False, "EnableSafeModeSlide": True,
        "EnableWriteUnprotector": False, "ProvideCustomSlide": True, "RebuildAppleMemoryMap": True,
        "ResizeAppleGpuBars": -1, "SetupVirtualMap": True, "SyncRuntimePermissions": True,
    })

    # --- DeviceProperties : rien pour l'instant (pas de pilote graphique) ------
    c["DeviceProperties"]["Add"] = {}
    c["DeviceProperties"]["Delete"] = {}

    # --- Kernel -----------------------------------------------------------------
    k_tpl = c["Kernel"]["Add"][0]
    c["Kernel"]["Add"] = [kext_entry(k_tpl, *k) for k in KEXTS]
    c["Kernel"]["Block"] = []
    c["Kernel"]["Force"] = []
    c["Kernel"]["Emulate"]["DummyPowerManagement"] = True

    patches = copy.deepcopy(vanilla)
    n = 0
    for p in patches:
        if "Force cpuid_cores_per_package" in p["Comment"]:
            r = bytearray(p["Replace"])
            r[1] = CORE_COUNT
            p["Replace"] = bytes(r)
            n += 1
    if n != 4:
        raise SystemExit(f"attendu 4 patchs cpuid_cores_per_package, trouvé {n}")
    c["Kernel"]["Patch"] = patches

    set_quirks(c["Kernel"]["Quirks"], {
        "AppleCpuPmCfgLock": False, "AppleXcpmCfgLock": False, "AppleXcpmExtraMsrs": False,
        "CustomSMBIOSGuid": False, "DisableIoMapper": False, "DisableLinkeditJettison": True,
        "DisableRtcChecksum": False, "ExtendBTFeatureFlags": False, "LapicKernelPanic": False,
        "LegacyCommpage": False, "PanicNoKextDump": True, "PowerTimeoutKernelPanic": True,
        "ProvideCurrentCpuInfo": True, "XhciPortLimit": False,  # cassé depuis macOS 11.3
    })

    # --- Misc ------------------------------------------------------------------
    set_quirks(c["Misc"]["Boot"], {"HideAuxiliary": True, "ShowPicker": True, "Timeout": 5,
                                  "PickerMode": "Builtin", "LauncherOption": "Disabled"})
    set_quirks(c["Misc"]["Debug"], {"AppleDebug": True, "ApplePanic": True,
                                   "DisableWatchDog": True, "Target": 67})
    set_quirks(c["Misc"]["Security"], {
        "AllowSetDefault": True, "BlacklistAppleUpdate": True, "ScanPolicy": 0,
        "SecureBootModel": "Disabled",  # kexts expérimentaux et débogage : pas d'Apple Secure Boot
        "Vault": "Optional", "ExposeSensitiveData": 6,
    })
    tool_tpl = c["Misc"]["Tools"][0]
    c["Misc"]["Tools"] = []
    for t in TOOLS:
        e = copy.deepcopy(tool_tpl)
        e.update({"Name": t.replace(".efi", ""), "Path": t, "Enabled": True, "Comment": t})
        c["Misc"]["Tools"].append(e)
    c["Misc"]["Entries"] = []

    # --- NVRAM -----------------------------------------------------------------
    nv = c["NVRAM"]["Add"][APPLE_NVRAM]
    nv["boot-args"] = BOOT_ARGS
    nv["csr-active-config"] = bytes(4)          # SIP activé
    nv["prev-lang:kbd"] = "fr-FR:1"              # français, clavier AZERTY
    c["NVRAM"]["WriteFlash"] = True

    # --- PlatformInfo ------------------------------------------------------------
    c["PlatformInfo"]["Automatic"] = True
    g = c["PlatformInfo"]["Generic"]
    g.update({
        "SystemProductName": plat["SystemProductName"],
        "SystemSerialNumber": plat["SystemSerialNumber"],
        "MLB": plat["MLB"],
        "SystemUUID": plat["SystemUUID"],
        "ROM": bytes.fromhex(plat["ROM"]),
        "SpoofVendor": True, "ProcessorType": 0, "SystemMemoryStatus": "Auto",
        "AdviseFeatures": False, "MaxBIOSVersion": False,
    })
    c["PlatformInfo"]["UpdateDataHub"] = True
    c["PlatformInfo"]["UpdateNVRAM"] = True
    c["PlatformInfo"]["UpdateSMBIOS"] = True
    c["PlatformInfo"]["UpdateSMBIOSMode"] = "Create"

    # --- UEFI ------------------------------------------------------------------
    d_tpl = c["UEFI"]["Drivers"][0]
    c["UEFI"]["Drivers"] = []
    for d in DRIVERS:
        e = copy.deepcopy(d_tpl)
        e.update({"Path": d, "Enabled": True, "LoadEarly": False, "Arguments": "", "Comment": d})
        c["UEFI"]["Drivers"].append(e)
    c["UEFI"]["ConnectDrivers"] = True
    set_quirks(c["UEFI"]["Quirks"], {"ReleaseUsbOwnership": True, "RequestBootVarRouting": True,
                                    "ResizeGpuBars": -1, "UnblockFsConnect": False})
    c["UEFI"]["Output"]["ProvideConsoleGop"] = True

    def check_ascii(node, where="config"):
        if isinstance(node, dict):
            for k, v in node.items():
                check_ascii(v, f"{where}->{k}")
        elif isinstance(node, list):
            for i, v in enumerate(node):
                check_ascii(v, f"{where}[{i}]")
        elif isinstance(node, str) and not node.isascii():
            raise SystemExit(f"caractère non ASCII : {where} = {node!r}")
    check_ascii(c)

    with open(a.out, "wb") as f:
        plistlib.dump(c, f, sort_keys=True)
    print(f"OK : {a.out} ({len(c['Kernel']['Add'])} kexts, {len(patches)} patchs AMD, cœurs = {CORE_COUNT})")


if __name__ == "__main__":
    main()
