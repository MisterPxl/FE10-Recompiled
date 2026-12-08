# Shared local configuration resolver for the native Windows x64 launchers.
#
# Precedence (highest to lowest):
#   1. Explicit parameter passed to the launcher script
#   2. Environment variable (FE10_DISC, FE10_PYTHON, FE10_LLVM_MINGW_BIN, ...)
#   3. Optional git-ignored .local/native-config.ps1 setting $FE10Config = @{ ... }
#   4. Auto-discovery / repo-relative defaults

function Get-FE10NativeConfig {
    param(
        [Parameter(Mandatory = $true)]
        [string]$RepoRoot
    )

    $localConfig = @{}
    $configPath = Join-Path $RepoRoot '.local\native-config.ps1'
    if (Test-Path $configPath) {
        $FE10Config = @{}
        . $configPath
        if ($FE10Config -is [hashtable]) {
            $localConfig = $FE10Config
        }
    }

    function Resolve-Setting {
        param(
            [string]$EnvName,
            [string]$ConfigKey,
            [string]$DefaultValue = ''
        )
        $envValue = if ($EnvName) { [Environment]::GetEnvironmentVariable($EnvName) } else { $null }
        if ($envValue) { return $envValue }
        if ($ConfigKey -and $localConfig.ContainsKey($ConfigKey) -and $localConfig[$ConfigKey]) {
            return [string]$localConfig[$ConfigKey]
        }
        return $DefaultValue
    }

    # Python: env / config -> .venv -> .tools/decompdecomp/.venv -> python on PATH.
    $python = Resolve-Setting -EnvName 'FE10_PYTHON' -ConfigKey 'Python'
    if (-not $python) {
        $candidates = @(
            (Join-Path $RepoRoot '.venv\Scripts\python.exe'),
            (Join-Path $RepoRoot '.tools\decompdecomp\.venv\Scripts\python.exe')
        )
        $found = $candidates | Where-Object { Test-Path $_ } | Select-Object -First 1
        $python = if ($found) { $found } else { 'python' }
    }

    # LLVM-MinGW bin directory: env / config -> first .tools/llvm-mingw/*/bin with clang.exe.
    $llvmBin = Resolve-Setting -EnvName 'FE10_LLVM_MINGW_BIN' -ConfigKey 'LlvmMingwBin'
    if (-not $llvmBin) {
        $llvmRoot = Join-Path $RepoRoot '.tools\llvm-mingw'
        if (Test-Path $llvmRoot) {
            $binDir = Get-ChildItem -Path $llvmRoot -Directory |
                Sort-Object Name -Descending |
                ForEach-Object { Join-Path $_.FullName 'bin' } |
                Where-Object { Test-Path (Join-Path $_ 'clang.exe') } |
                Select-Object -First 1
            if ($binDir) { $llvmBin = $binDir }
        }
    }

    $clang = Resolve-Setting -EnvName 'FE10_CLANG' -ConfigKey 'Clang'
    if (-not $clang) {
        $clang = if ($llvmBin) { Join-Path $llvmBin 'clang.exe' } else { 'clang.exe' }
    }

    $lldb = Resolve-Setting -EnvName 'FE10_LLDB' -ConfigKey 'Lldb'
    if (-not $lldb) {
        $lldb = if ($llvmBin) { Join-Path $llvmBin 'lldb.exe' } else { 'lldb.exe' }
    }

    $fallbacks = Resolve-Setting -EnvName 'FE10_FALLBACK_LOT' -ConfigKey 'FallbackLot' `
        -DefaultValue '.local/native-fallbacks/rd-rev1-windows-20261206-x64-gfx-thp-3'

    $auroraBridge = Resolve-Setting -EnvName 'FE10_AURORA_BRIDGE' -ConfigKey 'AuroraBridge' `
        -DefaultValue '.local/aurora-bridge-win64'

    $auroraDeps = Resolve-Setting -EnvName 'FE10_AURORA_DEPS' -ConfigKey 'AuroraDeps' `
        -DefaultValue '.local/aurora-win64/_deps'

    return @{
        RepoRoot              = $RepoRoot
        Python                = $python
        LlvmMingwBin          = $llvmBin
        Clang                 = $clang
        Lldb                  = $lldb
        Tree                  = Resolve-Setting -EnvName 'FE10_TREE' -ConfigKey 'Tree' -DefaultValue '.local/retarget/rd-rev1'
        Dol                   = Resolve-Setting -EnvName 'FE10_DOL' -ConfigKey 'Dol' -DefaultValue '.local/orig-rev1/RFEE01/sys/main.dol'
        Disc                  = Resolve-Setting -EnvName 'FE10_DISC' -ConfigKey 'Disc' -DefaultValue ''
        FallbackLot           = $fallbacks
        DolInventory          = Resolve-Setting -EnvName 'FE10_DOL_INVENTORY' -ConfigKey 'DolInventory' -DefaultValue '.local/diagnostics/native-link-20261205-x64-single-owner/labels-dol.tsv'
        DolLayouts            = Resolve-Setting -EnvName 'FE10_DOL_LAYOUTS' -ConfigKey 'DolLayouts' -DefaultValue '.local/diagnostics/native-link-20261205-x64-dol-data/layouts.json'
        DolRelocationLayouts  = Resolve-Setting -EnvName 'FE10_DOL_RELOCATION_LAYOUTS' -ConfigKey 'DolRelocationLayouts' -DefaultValue '.local/diagnostics/native-link-20261205-x64-dialogue/relocation-layouts.json'
        AuroraSource          = Resolve-Setting -EnvName 'FE10_AURORA_SOURCE' -ConfigKey 'AuroraSource' -DefaultValue '.local/references/aurora'
        AuroraBridge          = $auroraBridge
        AuroraImportLibrary   = Resolve-Setting -EnvName 'FE10_AURORA_IMPORT_LIB' -ConfigKey 'AuroraImportLibrary' -DefaultValue "$auroraBridge/libfe10_aurora.dll.a"
        AuroraDeps            = $auroraDeps
        FontFile              = Resolve-Setting -EnvName 'FE10_FONT_FILE' -ConfigKey 'FontFile' -DefaultValue (Join-Path $RepoRoot 'native-port\fonts\Roboto-Medium.ttf')
    }
}

function Resolve-FE10DiscPath {
    param(
        [string]$Disc,
        [hashtable]$Config
    )
    $resolved = if ($Disc) { $Disc } else { $Config.Disc }
    if (-not $resolved) {
        throw 'No disc image configured. Pass -Disc <path>, set $env:FE10_DISC, or set Disc in .local/native-config.ps1.'
    }
    return $resolved
}

function Resolve-FE10Path {
    param(
        [Parameter(Mandatory = $true)]
        [string]$RepoRoot,
        [Parameter(Mandatory = $true)]
        [string]$Path
    )
    if ([System.IO.Path]::IsPathRooted($Path)) {
        return $Path
    }
    return Join-Path $RepoRoot $Path
}

function Get-FE10AuroraRuntimeDirs {
    param(
        [string]$AuroraBridge,
        [string]$AuroraDeps
    )
    return @(
        $AuroraBridge,
        "$AuroraDeps/dawn_prebuilt-src/bin",
        "$AuroraDeps/nod_prebuilt-src/bin",
        "$AuroraDeps/sdl3_prebuilt-src/bin",
        "$AuroraDeps/png-build",
        "$AuroraDeps/zlib-build"
    )
}
