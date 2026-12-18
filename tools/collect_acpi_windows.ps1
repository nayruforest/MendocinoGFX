# MendocinoGFX - extraction des tables ACPI sous Windows (lecture seule)
#
# Usage (PowerShell, dans le dossier du script) :
#   powershell -ExecutionPolicy Bypass -File .\collect_acpi_windows.ps1
#
# Utilise uniquement l'API Windows GetSystemFirmwareTable : aucun outil a installer,
# aucune modification du systeme. Compatible Windows PowerShell 5.1 et PowerShell 7.
#
# Limite connue de l'API Windows : pour une signature presente plusieurs fois
# (typiquement SSDT), seule la premiere table est renvoyee. La cle Linux live
# (tools/collect_linux.sh) recupere toutes les tables.

$ErrorActionPreference = 'Stop'

Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public static class MgfxFirmware {
    [DllImport("kernel32.dll", SetLastError = true)]
    public static extern uint EnumSystemFirmwareTables(uint provider, byte[] buffer, uint size);
    [DllImport("kernel32.dll", SetLastError = true)]
    public static extern uint GetSystemFirmwareTable(uint provider, uint tableId, byte[] buffer, uint size);
}
'@

# 'ACPI' en big-endian, comme l'attend l'API
$ACPI = [uint32]0x41435049

$stamp  = Get-Date -Format 'yyyyMMdd-HHmmss'
$outDir = Join-Path ([Environment]::GetFolderPath('Desktop')) "mgfx-acpi-$stamp"
New-Item -ItemType Directory -Path $outDir -Force | Out-Null
$summary = Join-Path $outDir 'resume.txt'

function Say([string]$text) {
    Write-Host $text
    Add-Content -Path $summary -Value $text -Encoding UTF8
}

function Get-Ascii([byte[]]$bytes, [int]$offset, [int]$count) {
    return ([System.Text.Encoding]::ASCII.GetString($bytes, $offset, $count)).Trim([char]0, ' ')
}

Say "=== MendocinoGFX - tables ACPI Windows ($(Get-Date -Format s)) ==="
try {
    $cs   = Get-CimInstance Win32_ComputerSystem
    $bios = Get-CimInstance Win32_BIOS
    Say "Machine : $($cs.Manufacturer) $($cs.Model), BIOS $($bios.SMBIOSBIOSVersion)"
} catch { Say "Machine : (informations WMI indisponibles)" }

# --- Liste des tables --------------------------------------------------------
$size = [MgfxFirmware]::EnumSystemFirmwareTables($ACPI, $null, 0)
if ($size -eq 0) {
    Say "!! EnumSystemFirmwareTables a echoue (code $([Runtime.InteropServices.Marshal]::GetLastWin32Error())). Relancez PowerShell en administrateur."
    exit 1
}
$list = New-Object byte[] $size
[void][MgfxFirmware]::EnumSystemFirmwareTables($ACPI, $list, $size)

$ids = @()
for ($i = 0; $i + 4 -le $list.Length; $i += 4) {
    $ids += [BitConverter]::ToUInt32($list, $i)
}

# La DSDT et la FACS ne figurent pas dans la liste renvoyee par Windows (elles sont
# referencees par la FACP, pas par la XSDT) : on les demande explicitement.
foreach ($extra in @('DSDT', 'FACS')) {
    $extraId = [BitConverter]::ToUInt32([System.Text.Encoding]::ASCII.GetBytes($extra), 0)
    if ($ids -notcontains $extraId) { $ids += $extraId }
}

# Tables jamais enregistrees : MSDM contient la cle de produit Windows du PC.
$private = @('MSDM', 'SLIC')

# Secours pour la DSDT : copie conservee par Windows dans le registre
function Get-DsdtFromRegistry {
    try {
        $root = 'HKLM:\HARDWARE\ACPI\DSDT'
        $oemKey = Get-ChildItem $root | Select-Object -First 1
        $tableKey = Get-ChildItem $oemKey.PSPath | Select-Object -First 1
        $revKey = Get-ChildItem $tableKey.PSPath | Select-Object -First 1
        return [byte[]](Get-ItemProperty -Path $revKey.PSPath -Name '00000000').'00000000'
    } catch { return $null }
}

Say ""
Say ("{0,-6} {1,8} {2,4} {3,-8} {4,-10} {5}" -f 'Table', 'Octets', 'Rev', 'OEM', 'OEM table', 'Checksum')

$seen = @{}
foreach ($id in $ids) {
    $sig = [System.Text.Encoding]::ASCII.GetString([BitConverter]::GetBytes($id))
    if ($seen.ContainsKey($sig)) {
        $seen[$sig]++
        continue   # l'API renverrait encore la premiere instance
    }
    $seen[$sig] = 1

    $len = [MgfxFirmware]::GetSystemFirmwareTable($ACPI, $id, $null, 0)
    $buf = $null
    if ($len -gt 0) {
        $buf = New-Object byte[] $len
        [void][MgfxFirmware]::GetSystemFirmwareTable($ACPI, $id, $buf, $len)
    } elseif ($sig -eq 'DSDT') {
        $buf = Get-DsdtFromRegistry
        if ($buf) { Say "(DSDT lue depuis le registre Windows)" }
    }
    if (-not $buf) { Say ("{0,-6} illisible" -f $sig); continue }

    if ($private -contains $sig) {
        Say ("{0,-6} {1,8}  non enregistree (contient la cle de produit Windows)" -f $sig, $buf.Length)
        continue
    }

    $file = Join-Path $outDir ($sig + '.aml')
    [IO.File]::WriteAllBytes($file, $buf)

    $rev = '-'; $oem = '-'; $oemTable = '-'; $check = '-'
    if ($buf.Length -ge 36) {
        $rev      = $buf[8]
        $oem      = Get-Ascii $buf 10 6
        $oemTable = Get-Ascii $buf 16 8
        $sum = 0
        foreach ($b in $buf) { $sum = ($sum + $b) -band 0xFF }
        if ($sum -eq 0) { $check = 'OK' } else { $check = "ecart 0x{0:X2}" -f $sum }
    }
    Say ("{0,-6} {1,8} {2,4} {3,-8} {4,-10} {5}" -f $sig, $buf.Length, $rev, $oem, $oemTable, $check)
}

$dups = $seen.GetEnumerator() | Where-Object { $_.Value -gt 1 }
if ($dups) {
    Say ""
    foreach ($d in $dups) {
        Say ("Note : {0} tables {1} presentes, seule la premiere est lisible depuis Windows." -f $d.Value, $d.Key)
    }
}

Say ""
Say ("DSDT : {0}   VFCT (VBIOS de la puce graphique) : {1}" -f `
    ($(if (Test-Path (Join-Path $outDir 'DSDT.aml')) { 'oui' } else { 'non' })), `
    ($(if (Test-Path (Join-Path $outDir 'VFCT.aml')) { 'oui' } else { 'non' })))

# --- Archive -----------------------------------------------------------------
$zip = "$outDir.zip"
Compress-Archive -Path (Join-Path $outDir '*') -DestinationPath $zip -Force
Say ""
Say "=== Termine ==="
Say "Dossier : $outDir"
Say "Archive : $zip"
