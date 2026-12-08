# Runs a game executable under lldb, with the bench environment, for audio investigations.
# -Report: folder under .local/diagnostics, which holds lldb.cmds; lldb.out and lldb.err are written next to it.
# -Exe: executable to run (default: the private copy .local/snd-bin/snd-main.exe, with its own
#        fe10_aurora.dll beside it: it does not hold the bridge DLL while others rebuild it).
# -Env: extra variables, "NAME=value;NAME2=value".
param(
    [Parameter(Mandatory = $true)]
    [string]$Report,
    [int]$Seconds = 40,
    [int]$Watchdog = 20,
    [string]$Exe = '',
    [string]$Env = '',
    [string]$Disc = '',
    [string]$Dol = '',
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
$exePath = Resolve-FE10Path -RepoRoot $root -Path (if ($Exe) { $Exe } else { '.local\snd-bin\snd-main.exe' })
$auroraDep = Resolve-FE10Path -RepoRoot $root -Path (if ($AuroraDeps) { $AuroraDeps } else { $cfg.AuroraDeps })
$llvmBin = if ($LlvmMingwBin) { $LlvmMingwBin } else { $cfg.LlvmMingwBin }
$lldb = if ($llvmBin) { Join-Path $llvmBin 'lldb.exe' } else { $cfg.Lldb }

$env:FE10_AURORA_USER_DIR = "$rep\aurora-user"
$env:FE10_DISC = $discPath
$env:FE10_DOL = $dolPath
$env:FE10_FONT_FILE = $cfg.FontFile
$env:FE10_WATCHDOG_SECONDS = "$Watchdog"
foreach ($pair in ($Env -split ';')) {
    if ($pair -match '^([^=]+)=(.*)$') {
        Set-Item -Path "env:$($Matches[1])" -Value $Matches[2]
    }
}

$pathEntries = @()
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

$p = Start-Process -FilePath $lldb `
    -ArgumentList @('-b', '-s', "$rep\lldb.cmds", '--', $exePath, ('"' + $env:FE10_DISC + '"')) `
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
