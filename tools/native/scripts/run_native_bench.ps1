# Reruns the check_native_main_after_display.py bench (see docs/porting-notes.md, section 2.5).
# -Report: name of the folder under .local/diagnostics.
param(
    [Parameter(Mandatory = $true)]
    [string]$Report,
    [Parameter(Mandatory = $true)]
    [string]$Sources,
    [Parameter(Mandatory = $true)]
    [string]$Link,
    [string]$Disc = '',
    [string]$Python = '',
    [string]$Dol = '',
    [string]$Fallbacks = '',
    [string]$MainObject = '',
    [string]$AuroraSource = '',
    [string]$AuroraBridge = '',
    [string]$AuroraImportLibrary = '',
    [string]$AuroraDeps = ''
)

$root = (Resolve-Path "$PSScriptRoot\..\..\..").Path
Set-Location $root
. "$PSScriptRoot\native_env.ps1"
$cfg = Get-FE10NativeConfig -RepoRoot $root

$py = if ($Python) { $Python } else { $cfg.Python }
$discPath = Resolve-FE10DiscPath -Disc $Disc -Config $cfg
$dolPath = if ($Dol) { $Dol } else { $cfg.Dol }
$fallbackPath = if ($Fallbacks) { $Fallbacks } else { $cfg.FallbackLot }
$mainObj = if ($MainObject) { $MainObject } else { "$fallbackPath/obj/main.obj" }
$auroraSrc = if ($AuroraSource) { $AuroraSource } else { $cfg.AuroraSource }
$auroraBr = if ($AuroraBridge) { $AuroraBridge } else { $cfg.AuroraBridge }
$auroraLib = if ($AuroraImportLibrary) { $AuroraImportLibrary } else { $cfg.AuroraImportLibrary }
$auroraDep = if ($AuroraDeps) { $AuroraDeps } else { $cfg.AuroraDeps }
$runtimeDirs = Get-FE10AuroraRuntimeDirs -AuroraBridge $auroraBr -AuroraDeps $auroraDep

$argsList = @(
    'tools/native/checks/check_native_main_after_display.py',
    '--sources', $Sources,
    '--link-report', $Link,
    '--dol', $dolPath,
    '--main-object', $mainObj,
    '--aurora-source', $auroraSrc,
    '--aurora-import-library', $auroraLib
)
foreach ($r in $runtimeDirs) {
    $argsList += @('--runtime-dir', $r)
}
$argsList += @('--disc', $discPath, '--report', ".local/diagnostics/$Report")

$ErrorActionPreference = 'Continue'
& $py @argsList 2>&1 | Select-Object -Last 45
