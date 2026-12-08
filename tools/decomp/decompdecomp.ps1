$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$env:DECOMP_HOME = Join-Path $projectRoot '.local/decompdecomp'
# Enable background permutation by default; set DECOMP_PERMUTER=0 to opt out.
if (-not $env:DECOMP_PERMUTER) { $env:DECOMP_PERMUTER = '1' }
$env:DECOMPNET_TOOLCHAINS = Join-Path $projectRoot '.tools/decomp-toolchains'
$python = Join-Path $projectRoot '.tools/decompdecomp/.venv/Scripts/python.exe'
# Explorer does not inherit the PATH supplied to terminals inside the Codex app.
# Find the bundled CLI again on each launch, since updates change its directory.
$codexCommand = Get-Command codex -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
if ($codexCommand) {
    $codexDirectory = Split-Path $codexCommand.Source -Parent
} else {
    $codexBin = Join-Path $env:LOCALAPPDATA 'OpenAI/Codex/bin'
    $codexExecutable = Get-ChildItem -LiteralPath $codexBin -Directory -ErrorAction SilentlyContinue |
        Sort-Object LastWriteTime -Descending |
        ForEach-Object { Join-Path $_.FullName 'codex.exe' } |
        Where-Object { Test-Path -LiteralPath $_ -PathType Leaf } |
        Select-Object -First 1
    if (-not $codexExecutable) {
        throw 'Codex CLI not found. Check that the Codex application is installed.'
    }
    $codexDirectory = Split-Path $codexExecutable -Parent
}
$env:PATH = $codexDirectory + [IO.Path]::PathSeparator + (Split-Path $python -Parent) + [IO.Path]::PathSeparator + $env:PATH
if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
    throw "decompdecomp Python not found: $python"
}
Start-Process -FilePath $python -ArgumentList '-m', 'decompnet.app.cli' -WorkingDirectory $projectRoot -WindowStyle Hidden
