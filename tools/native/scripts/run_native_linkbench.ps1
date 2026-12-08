# Links an existing native compile (-Src <compile>) and runs the bench (-N <name>).
param(
    [Parameter(Mandatory = $true)]
    [string]$N,
    [Parameter(Mandatory = $true)]
    [string]$Src,
    [string]$Disc = '',
    [string]$Python = '',
    [string]$Fallbacks = '',
    [string]$Dol = '',
    [string]$DolInventory = '',
    [string]$DolLayouts = '',
    [string]$DolRelocationLayouts = '',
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
$fallbackPath = if ($Fallbacks) { $Fallbacks } else { $cfg.FallbackLot }
$dolInv = if ($DolInventory) { $DolInventory } else { $cfg.DolInventory }
$dolLay = if ($DolLayouts) { $DolLayouts } else { $cfg.DolLayouts }
$dolRel = if ($DolRelocationLayouts) { $DolRelocationLayouts } else { $cfg.DolRelocationLayouts }
$auroraLib = if ($AuroraImportLibrary) { $AuroraImportLibrary } else { $cfg.AuroraImportLibrary }

$o2 = & $py tools/native/native_link_public.py `
    --sources ".local/diagnostics/native-public-$Src" `
    --fallbacks $fallbackPath `
    --report ".local/diagnostics/native-link-$N" `
    --dol-inventory $dolInv `
    --dol-layouts $dolLay `
    --dol-relocations `
    --dol-relocation-layouts $dolRel `
    --aurora-import-library $auroraLib 2>&1 | Out-String
($o2 -split "`n") | Select-Object -Last 6

$benchParams = @{
    Report  = "check-$N"
    Sources = ".local/diagnostics/native-public-$Src"
    Link    = ".local/diagnostics/native-link-$N"
}
if ($Disc) { $benchParams.Disc = $Disc }
if ($Python) { $benchParams.Python = $Python }
if ($Fallbacks) { $benchParams.Fallbacks = $Fallbacks }
if ($Dol) { $benchParams.Dol = $Dol }
if ($AuroraSource) { $benchParams.AuroraSource = $AuroraSource }
if ($AuroraBridge) { $benchParams.AuroraBridge = $AuroraBridge }
if ($AuroraImportLibrary) { $benchParams.AuroraImportLibrary = $AuroraImportLibrary }
if ($AuroraDeps) { $benchParams.AuroraDeps = $AuroraDeps }

$o = & "$root\tools\native\scripts\run_native_bench.ps1" @benchParams 2>&1 | Out-String
($o -split "`n") | Where-Object { $_ -match '^(CRASH|FIXTURE)|"crash"|first_blocking|"state"|"watchdog"' } | Select-Object -First 10
