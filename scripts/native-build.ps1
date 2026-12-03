# Shared compiler discovery and wheel selection for the native Windows builders.
function Initialize-FonnxBuildTools {
    param(
        [string]$PythonExe,
        [string]$CmakeExe,
        [string]$NinjaDir,
        [string]$VsVars
    )
    foreach ($required in @($PythonExe, $CmakeExe, (Join-Path $NinjaDir 'ninja.exe'))) {
        if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
            throw "Required build tool not found: $required"
        }
    }

    $candidates = if ($VsVars) {
        @((Resolve-Path -LiteralPath $VsVars).Path)
    } else {
        $vswhere = Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio\Installer\vswhere.exe'
        if (-not (Test-Path -LiteralPath $vswhere)) { throw 'Visual Studio Installer (vswhere.exe) was not found.' }
        $installations = & $vswhere -all -prerelease -products '*' -format json | ConvertFrom-Json
        @($installations | Sort-Object { [version]$_.installationVersion } -Descending | ForEach-Object {
            Join-Path $_.installationPath 'VC\Auxiliary\Build\vcvars64.bat'
        })
    }

    $selected = $null
    foreach ($candidate in $candidates) {
        if (-not (Test-Path -LiteralPath $candidate -PathType Leaf)) { continue }
        $toolsRoot = [IO.Path]::GetFullPath((Join-Path (Split-Path $candidate -Parent) '..\..\Tools\MSVC'))
        if (-not (Test-Path -LiteralPath $toolsRoot)) { continue }
        foreach ($toolset in (Get-ChildItem -LiteralPath $toolsRoot -Directory | Sort-Object Name -Descending)) {
            $complete = $true
            foreach ($relative in @('bin\Hostx64\x64\cl.exe', 'bin\Hostx64\x64\link.exe', 'include\vcruntime.h', 'lib\x64\msvcrt.lib', 'lib\x64\libcmt.lib')) {
                if (-not (Test-Path -LiteralPath (Join-Path $toolset.FullName $relative))) { $complete = $false; break }
            }
            if ($complete) { $selected = @{ Vcvars = $candidate; Version = $toolset.Name }; break }
        }
        if ($selected) { break }
    }
    if (-not $selected) { throw 'No complete x64 MSVC toolset found. Install the C++ build tools and Windows SDK, or pass -VsVars.' }

    $command = '"{0}" -vcvars_ver={1} >nul && set' -f $selected.Vcvars, $selected.Version
    $environment = & $env:ComSpec /d /s /c $command
    if ($LASTEXITCODE -ne 0) { throw "MSVC environment initialization failed ($LASTEXITCODE)." }
    foreach ($line in $environment) {
        if ($line -match '^([^=]+)=(.*)$') { [Environment]::SetEnvironmentVariable($matches[1], $matches[2], 'Process') }
    }
    $env:PATH = "$(Split-Path $PythonExe -Parent);$(Split-Path $CmakeExe -Parent);$NinjaDir;$env:PATH"
    Write-Host "Using MSVC $($selected.Version): $($selected.Vcvars)"
}

function Get-FonnxWheelName {
    param([string]$Package, [string]$SourceRoot, [string]$PythonExe)
    $version = (Get-Content -LiteralPath (Join-Path $SourceRoot 'VERSION_NUMBER') -Raw).Trim()
    $tag = & $PythonExe -c 'import sys, sysconfig; assert (3, 15, 2) <= sys.version_info[:3] < (3, 16) and sysconfig.get_platform() == "win-amd64", "CPython 3.15.2+ Windows x64 is required"; print("cp315-cp315" + ("t" if sysconfig.get_config_var("Py_GIL_DISABLED") else "") + "-win_amd64")'
    if ($LASTEXITCODE -ne 0) { throw 'Could not determine the supported Python wheel ABI.' }
    return "${Package}-${version}-$($tag.Trim()).whl"
}

function Complete-FonnxWheelBuild {
    param([string]$WheelDir, [string]$WheelName, [string]$OutDir, [datetime]$StartedAt)
    $wheel = Get-Item -LiteralPath (Join-Path $WheelDir $WheelName) -ErrorAction Stop
    if ($wheel.LastWriteTimeUtc -lt $StartedAt.ToUniversalTime()) {
        throw "Build did not produce a fresh wheel: $($wheel.FullName)"
    }
    $destination = [IO.Path]::GetFullPath((Join-Path $OutDir $WheelName))
    if ($wheel.FullName -ne $destination) { Copy-Item -LiteralPath $wheel.FullName -Destination $destination -Force }
    $sha = (Get-FileHash -LiteralPath $destination -Algorithm SHA256).Hash.ToLowerInvariant()
    Write-Host "Built $WheelName ($($wheel.Length) bytes) SHA256=$sha"
}
