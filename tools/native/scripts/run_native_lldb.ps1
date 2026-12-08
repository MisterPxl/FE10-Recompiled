# Runs the linked bench executable under lldb using commands from <report>/lldb.cmds.
param(
    [Parameter(Mandatory = $true)]
    [string]$Report,
    [int]$Seconds = 25,
    [int]$Watchdog = 14,
    [string]$Disc = '',
    [string]$Dol = '',
    [string]$Exe = '',
    [string]$AuroraBridge = '',
    [string]$AuroraDeps = '',
    [string]$LlvmMingwBin = ''
)

$root = (Resolve-Path "$PSScriptRoot\..\..\..").Path
. "$PSScriptRoot\native_env.ps1"
$cfg = Get-FE10NativeConfig -RepoRoot $root

$rep = "$root\.local\diagnostics\$Report"
New-Item -ItemType Directory -Force "$rep\aurora-user" | Out-Null

$discPath = Resolve-FE10DiscPath -Disc $Disc -Config $cfg
$dolPath = Resolve-FE10Path -RepoRoot $root -Path (if ($Dol) { $Dol } else { $cfg.Dol })
$exePath = Resolve-FE10Path -RepoRoot $root -Path (if ($Exe) { $Exe } else { '.local\bin\check-main-after-display.exe' })
$auroraBr = Resolve-FE10Path -RepoRoot $root -Path (if ($AuroraBridge) { $AuroraBridge } else { $cfg.AuroraBridge })
$auroraDep = Resolve-FE10Path -RepoRoot $root -Path (if ($AuroraDeps) { $AuroraDeps } else { $cfg.AuroraDeps })
$llvmBin = if ($LlvmMingwBin) { $LlvmMingwBin } else { $cfg.LlvmMingwBin }
$lldb = if ($llvmBin) { Join-Path $llvmBin 'lldb.exe' } else { $cfg.Lldb }

$env:FE10_AURORA_USER_DIR = "$rep\aurora-user"
$env:FE10_DISC = $discPath
$env:FE10_DOL = $dolPath
$env:FE10_FONT_FILE = $cfg.FontFile
$env:FE10_WATCHDOG_SECONDS = "$Watchdog"

$pathEntries = @($auroraBr)
if ($llvmBin) { $pathEntries += $llvmBin }
$pathEntries += @(
    "$auroraDep\dawn_prebuilt-src\bin",
    "$auroraDep\nod_prebuilt-src\bin",
    "$auroraDep\sdl3_prebuilt-src\bin",
    "$auroraDep\png-build",
    "$auroraDep\zlib-build",
    $env:PATH
)
$env:PATH = $pathEntries -join ';'

$cmds = "$rep\lldb.cmds"
$p = Start-Process -FilePath $lldb `
    -ArgumentList @('-b', '-s', $cmds, '--', $exePath, ('"' + $env:FE10_DISC + '"')) `
    -WorkingDirectory $rep `
    -RedirectStandardOutput "$rep\lldb.out" `
    -RedirectStandardError "$rep\lldb.err" `
    -PassThru -NoNewWindow
$name = [System.IO.Path]::GetFileNameWithoutExtension($exePath)
if (-not $p.WaitForExit($Seconds * 1000)) {
    'killing'
    Stop-Process -Id $p.Id -Force
    Get-Process $name -ErrorAction SilentlyContinue | Stop-Process -Force
} else {
    'exit ' + $p.ExitCode
}
