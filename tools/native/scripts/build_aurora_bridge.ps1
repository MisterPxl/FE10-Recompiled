# Configures and builds Aurora's Windows x64 dependencies and the FE10 Aurora bridge
# (native-port/aurora -> fe10_aurora.dll + libfe10_aurora.dll.a) using LLVM-MinGW + Ninja.
#
# Resolves defaults from tools/native/scripts/native_env.ps1 (explicit params > env vars >
# .local/native-config.ps1 > repo-relative defaults).
#
# Examples:
#   .\tools\native\scripts\build_aurora_bridge.ps1                 # full deps + bridge build
#   .\tools\native\scripts\build_aurora_bridge.ps1 -SkipAuroraDeps # rebuild bridge only
#   .\tools\native\scripts\build_aurora_bridge.ps1 -DryRun         # print commands only

[CmdletBinding()]
param(
    [string]$AuroraSource = '',
    [string]$AuroraBuildDir = '',
    [string]$BridgeBuildDir = '',
    [string]$LlvmMingwBin = '',
    [string]$Cmake = '',
    [string]$Ninja = '',
    [switch]$SkipAuroraDeps,
    [switch]$DryRun
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

[string]$root = (Resolve-Path "$PSScriptRoot\..\..\..").Path
. "$PSScriptRoot\native_env.ps1"
[hashtable]$cfg = Get-FE10NativeConfig -RepoRoot $root

function Convert-ToCMakePath {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Path
    )
    return ($Path -replace '\\', '/')
}

function Format-CommandLine {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Executable,
        [Parameter(Mandatory = $true)]
        [string[]]$Arguments
    )
    [string[]]$parts = @($Executable) + $Arguments
    [string[]]$quoted = foreach ($part in $parts) {
        if ($part -match '[\s"]') {
            '"' + ($part -replace '"', '\"') + '"'
        } else {
            $part
        }
    }
    return ($quoted -join ' ')
}

function Invoke-ExternalCommand {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Executable,
        [Parameter(Mandatory = $true)]
        [string[]]$Arguments,
        [switch]$DryRunMode
    )
    [string]$formatted = Format-CommandLine -Executable $Executable -Arguments $Arguments
    if ($DryRunMode) {
        Write-Host "[dry-run] $formatted"
        return
    }
    Write-Host "> $formatted"
    & $Executable @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "Command failed with exit code ${LASTEXITCODE}: $formatted"
    }
}

function Resolve-ToolBinary {
    param(
        [string]$ExplicitPath,
        [string]$EnvName,
        [string[]]$Candidates,
        [string]$CommandName,
        [string]$NotFoundMessage
    )
    if ($ExplicitPath) {
        [string]$resolved = Resolve-FE10Path -RepoRoot $root -Path $ExplicitPath
        if (-not (Test-Path $resolved)) {
            throw "Specified $CommandName binary does not exist: $resolved"
        }
        return $resolved
    }
    [string]$envValue = if ($EnvName) { [Environment]::GetEnvironmentVariable($EnvName) } else { '' }
    if ($envValue) {
        [string]$resolvedEnv = Resolve-FE10Path -RepoRoot $root -Path $envValue
        if (-not (Test-Path $resolvedEnv)) {
            throw "$EnvName points to a missing binary: $resolvedEnv"
        }
        return $resolvedEnv
    }
    foreach ($candidate in $Candidates) {
        if ($candidate -and (Test-Path $candidate)) {
            return $candidate
        }
    }
    $cmd = Get-Command $CommandName -ErrorAction SilentlyContinue
    if ($cmd -and $cmd.Source) {
        return [string]$cmd.Source
    }
    throw $NotFoundMessage
}

function Get-AuroraNodVersion {
    param(
        [Parameter(Mandatory = $true)]
        [string]$AuroraSourceDir
    )
    [string]$versionsFile = Join-Path $AuroraSourceDir 'cmake\AuroraDependencyVersions.cmake'
    if (Test-Path $versionsFile) {
        [string]$content = Get-Content -Path $versionsFile -Raw
        if ($content -match '_aurora_dependency_version\s*\(\s*AURORA_NOD_VERSION\s+"([^"]+)"') {
            return [string]$Matches[1]
        }
    }
    return 'v2.0.0-alpha.12'
}

# Resolve source and build directories.
[string]$auroraSrcRaw = if ($AuroraSource) { $AuroraSource } else { [string]$cfg.AuroraSource }
[string]$auroraSrc = Resolve-FE10Path -RepoRoot $root -Path $auroraSrcRaw

[string]$defaultAuroraBuild = '.local/aurora-win64'
if ($cfg.AuroraDeps -and ($cfg.AuroraDeps -match '[/\\]_deps$')) {
    $defaultAuroraBuild = Split-Path -Path ([string]$cfg.AuroraDeps) -Parent
}
[string]$auroraBuildRaw = if ($AuroraBuildDir) { $AuroraBuildDir } else { $defaultAuroraBuild }
[string]$auroraBuild = Resolve-FE10Path -RepoRoot $root -Path $auroraBuildRaw
[string]$auroraDepsDir = Join-Path $auroraBuild '_deps'
[string]$nodRoot = Join-Path $auroraDepsDir 'nod_prebuilt-src'

[string]$bridgeSrc = Join-Path $root 'native-port\aurora'
[string]$bridgeBuildRaw = if ($BridgeBuildDir) { $BridgeBuildDir } else { [string]$cfg.AuroraBridge }
[string]$bridgeBuild = Resolve-FE10Path -RepoRoot $root -Path $bridgeBuildRaw

# Resolve LLVM-MinGW toolchain.
[string]$llvmBinRaw = if ($LlvmMingwBin) { $LlvmMingwBin } else { [string]$cfg.LlvmMingwBin }
if (-not $llvmBinRaw -and $cfg.Clang -and ([System.IO.Path]::IsPathRooted([string]$cfg.Clang))) {
    $llvmBinRaw = Split-Path -Path ([string]$cfg.Clang) -Parent
}
if (-not $llvmBinRaw) {
    throw 'LLVM-MinGW bin directory not found. Unpack LLVM-MinGW under .tools/llvm-mingw/, set $env:FE10_LLVM_MINGW_BIN, or pass -LlvmMingwBin.'
}
[string]$llvmBin = Resolve-FE10Path -RepoRoot $root -Path $llvmBinRaw
[string]$clangExe = Join-Path $llvmBin 'clang.exe'
[string]$clangxxExe = Join-Path $llvmBin 'clang++.exe'
if (-not (Test-Path $clangExe) -or -not (Test-Path $clangxxExe)) {
    throw "clang.exe / clang++.exe not found in LLVM-MinGW bin directory: $llvmBin"
}

# Resolve CMake and Ninja binaries.
[string]$cmakeExe = Resolve-ToolBinary `
    -ExplicitPath $Cmake `
    -EnvName 'FE10_CMAKE' `
    -Candidates @(
        (Join-Path $root '.local\aurora-build-tools\cmake\data\bin\cmake.exe'),
        (Join-Path $root '.venv\Scripts\cmake.exe'),
        (Join-Path $root '.tools\decompdecomp\.venv\Scripts\cmake.exe')
    ) `
    -CommandName 'cmake' `
    -NotFoundMessage 'CMake 3.25+ not found. Install CMake on PATH, pass -Cmake <path>, or install with: pip install --target .local/aurora-build-tools cmake ninja'

[string]$ninjaExe = Resolve-ToolBinary `
    -ExplicitPath $Ninja `
    -EnvName 'FE10_NINJA' `
    -Candidates @(
        (Join-Path $root '.local\aurora-build-tools\bin\ninja.exe'),
        (Join-Path $root '.venv\Scripts\ninja.exe'),
        (Join-Path $root '.tools\decompdecomp\.venv\Scripts\ninja.exe')
    ) `
    -CommandName 'ninja' `
    -NotFoundMessage 'Ninja not found. Install Ninja on PATH, pass -Ninja <path>, or install with: pip install -r requirements.txt'

# Validate source checkouts.
if (-not (Test-Path (Join-Path $bridgeSrc 'CMakeLists.txt'))) {
    throw "FE10 Aurora bridge CMakeLists.txt not found at: $bridgeSrc"
}
if (-not (Test-Path (Join-Path $auroraSrc 'CMakeLists.txt'))) {
    throw "Aurora source checkout not found at: $auroraSrc. Clone https://github.com/encounter/aurora and check out commit f77492f74b0a81895511220bafa6bdc7e8bb9734."
}

[string]$nodVersion = Get-AuroraNodVersion -AuroraSourceDir $auroraSrc
[string]$nodUrl = "https://github.com/encounter/nod/releases/download/$nodVersion/libnod-windows-x86_64.tar.gz"

[string]$auroraSrcCmake = Convert-ToCMakePath -Path $auroraSrc
[string]$auroraBuildCmake = Convert-ToCMakePath -Path $auroraBuild
[string]$auroraDepsCmake = Convert-ToCMakePath -Path $auroraDepsDir
[string]$nodRootCmake = Convert-ToCMakePath -Path $nodRoot
[string]$bridgeSrcCmake = Convert-ToCMakePath -Path $bridgeSrc
[string]$bridgeBuildCmake = Convert-ToCMakePath -Path $bridgeBuild
[string]$clangCmake = Convert-ToCMakePath -Path $clangExe
[string]$clangxxCmake = Convert-ToCMakePath -Path $clangxxExe
[string]$ninjaCmake = Convert-ToCMakePath -Path $ninjaExe

Write-Host "Aurora source   : $auroraSrc"
Write-Host "Aurora build    : $auroraBuild"
Write-Host "Aurora deps     : $auroraDepsDir"
Write-Host "Bridge source   : $bridgeSrc"
Write-Host "Bridge build    : $bridgeBuild"
Write-Host "LLVM-MinGW bin  : $llvmBin"
Write-Host "CMake           : $cmakeExe"
Write-Host "Ninja           : $ninjaExe"
Write-Host "nod version     : $nodVersion ($nodRoot)"

[string]$savedPath = $env:PATH
try {
    if (-not $DryRun) {
        $env:PATH = "$llvmBin;$savedPath"
    } else {
        Write-Host "[dry-run] Prepend to PATH: $llvmBin"
    }

    if (-not $SkipAuroraDeps) {
        Write-Host ''
        Write-Host '=== Step 1: Aurora dependencies (FetchContent + zlib/libpng + nod) ==='

        # 1a. Ensure prebuilt nod package (bin/nod.dll, lib/nod.lib, include/nod.h) is extracted.
        [string]$nodDll = Join-Path $nodRoot 'bin\nod.dll'
        [string]$nodLib = Join-Path $nodRoot 'lib\nod.lib'
        [string]$nodHeader = Join-Path $nodRoot 'include\nod.h'
        [bool]$nodReady = (Test-Path $nodDll) -and (Test-Path $nodLib) -and (Test-Path $nodHeader)

        if ($nodReady) {
            Write-Host "nod package already present at $nodRoot"
        } else {
            [string]$nodArchive = Join-Path $auroraDepsDir "libnod-windows-x86_64-$nodVersion.tar.gz"
            if ($DryRun) {
                Write-Host "[dry-run] New-Item -ItemType Directory -Force -Path $nodRoot"
                Write-Host "[dry-run] Invoke-WebRequest -Uri $nodUrl -OutFile $nodArchive"
                Invoke-ExternalCommand -Executable 'tar' -Arguments @('-xzf', $nodArchive, '-C', $nodRoot) -DryRunMode
                Write-Host "[dry-run] Remove-Item -Force $nodArchive"
            } else {
                New-Item -ItemType Directory -Force -Path $nodRoot | Out-Null
                [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
                Write-Host "> Downloading $nodUrl -> $nodArchive"
                Invoke-WebRequest -Uri $nodUrl -OutFile $nodArchive -UseBasicParsing
                try {
                    Invoke-ExternalCommand -Executable 'tar' -Arguments @('-xzf', $nodArchive, '-C', $nodRoot)
                } finally {
                    if (Test-Path $nodArchive) {
                        Remove-Item -Force $nodArchive
                    }
                }
            }
        }

        # 1b. Configure standalone Aurora with AURORA_ENABLE_DVD=OFF (nod is supplied directly to the
        # bridge via FE10_NOD_ROOT because nodConfig.cmake expects MinGW libnod.* filenames) to
        # populate _deps/ (Dawn, SDL3, zlib-ng, libpng, abseil, fmt, freetype, imgui, sqlite3, ...).
        [string[]]$auroraConfigureArgs = @(
            '-S', $auroraSrcCmake,
            '-B', $auroraBuildCmake,
            '-G', 'Ninja',
            "-DCMAKE_MAKE_PROGRAM=$ninjaCmake",
            '-DCMAKE_BUILD_TYPE=Release',
            "-DCMAKE_C_COMPILER=$clangCmake",
            "-DCMAKE_CXX_COMPILER=$clangxxCmake",
            '-DAURORA_RVL=ON',
            '-DAURORA_ENABLE_EXAMPLES=OFF',
            '-DAURORA_ENABLE_TESTS=OFF',
            '-DAURORA_ENABLE_CARD=OFF',
            '-DAURORA_ENABLE_THP=OFF',
            '-DAURORA_ENABLE_DVD=OFF',
            '-DAURORA_CACHE_USE_ZSTD=OFF',
            '-DTRACY_ENABLE=OFF'
        )
        Invoke-ExternalCommand -Executable $cmakeExe -Arguments $auroraConfigureArgs -DryRunMode:$DryRun

        # 1c. Build the two compiled runtime DLL dependencies (libzlib1.dll and libpng16.dll).
        [string[]]$auroraBuildArgs = @(
            '--build', $auroraBuildCmake,
            '--target', 'zlib-ng', 'png_shared'
        )
        Invoke-ExternalCommand -Executable $cmakeExe -Arguments $auroraBuildArgs -DryRunMode:$DryRun
    } else {
        Write-Host ''
        Write-Host '=== Step 1: Skipped (-SkipAuroraDeps) ==='
        if (-not $DryRun) {
            [string]$nodDll = Join-Path $nodRoot 'bin\nod.dll'
            [string]$nodLib = Join-Path $nodRoot 'lib\nod.lib'
            if (-not (Test-Path $nodDll) -or -not (Test-Path $nodLib)) {
                throw "nod package not found under $nodRoot (expected bin/nod.dll and lib/nod.lib). Re-run without -SkipAuroraDeps."
            }
        }
    }

    Write-Host ''
    Write-Host '=== Step 2: FE10 Aurora bridge (fe10_aurora.dll + libfe10_aurora.dll.a) ==='

    [string[]]$bridgeConfigureArgs = @(
        '-S', $bridgeSrcCmake,
        '-B', $bridgeBuildCmake,
        '-G', 'Ninja',
        "-DCMAKE_MAKE_PROGRAM=$ninjaCmake",
        '-DCMAKE_BUILD_TYPE=Release',
        "-DCMAKE_C_COMPILER=$clangCmake",
        "-DCMAKE_CXX_COMPILER=$clangxxCmake",
        "-DFE10_AURORA_SOURCE=$auroraSrcCmake",
        "-DFE10_NOD_ROOT=$nodRootCmake",
        "-DFETCHCONTENT_BASE_DIR=$auroraDepsCmake",
        '-DAURORA_CACHE_USE_ZSTD=OFF',
        '-DAURORA_ENABLE_CARD=ON',
        '-DAURORA_ENABLE_THP=ON'
    )
    Invoke-ExternalCommand -Executable $cmakeExe -Arguments $bridgeConfigureArgs -DryRunMode:$DryRun

    [string[]]$bridgeBuildArgs = @(
        '--build', $bridgeBuildCmake,
        '--target', 'fe10_aurora'
    )
    Invoke-ExternalCommand -Executable $cmakeExe -Arguments $bridgeBuildArgs -DryRunMode:$DryRun

    if (-not $DryRun) {
        Write-Host ''
        Write-Host '=== Step 3: Verify outputs and runtime DLLs ==='
        [string[]]$expectedFiles = @(
            (Join-Path $bridgeBuild 'fe10_aurora.dll'),
            (Join-Path $bridgeBuild 'libfe10_aurora.dll.a'),
            (Join-Path $auroraDepsDir 'dawn_prebuilt-src\bin\webgpu_dawn.dll'),
            (Join-Path $auroraDepsDir 'dawn_prebuilt-src\bin\dxcompiler.dll'),
            (Join-Path $auroraDepsDir 'dawn_prebuilt-src\bin\dxil.dll'),
            (Join-Path $auroraDepsDir 'nod_prebuilt-src\bin\nod.dll'),
            (Join-Path $auroraDepsDir 'sdl3_prebuilt-src\bin\SDL3.dll'),
            (Join-Path $auroraDepsDir 'png-build\libpng16.dll'),
            (Join-Path $auroraDepsDir 'zlib-build\libzlib1.dll')
        )
        [string[]]$missing = @($expectedFiles | Where-Object { -not (Test-Path $_) })
        if ($missing.Count -gt 0) {
            throw "Build completed but expected artifacts are missing:`n  - " + ($missing -join "`n  - ")
        }
        Write-Host "OK: Built $bridgeBuild\fe10_aurora.dll and verified all runtime DLLs under $auroraDepsDir."
    }
} finally {
    $env:PATH = $savedPath
}
