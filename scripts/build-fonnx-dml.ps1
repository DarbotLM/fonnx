<#
.SYNOPSIS
    Build the DarbotLM FONNX DirectML (onnxruntime-directml 1.33.0) cp315 Windows x64 wheel
    with pybind11 3.1.0, CMake 4.5.1, Ninja 1.13.2, LTO, and telemetry disabled.

.EXAMPLE
    .\scripts\build-fonnx-dml.ps1 `
        -OrtSource G:\onnxruntime-master\onnxruntime-master `
        -PythonExe G:\onnxruntime-master\.venv-cp315\Scripts\python.exe `
        -OutDir G:\dist\wheels-cp315
#>
[CmdletBinding(DefaultParameterSetName = 'Wheel')]
param(
    [Parameter(Mandatory = $true, ParameterSetName = 'Native')][switch]$Native,
    [Parameter(Mandatory = $true, ParameterSetName = 'Wheel')][string]$OrtSource,
    [Parameter(Mandatory = $true, ParameterSetName = 'Wheel')][string]$PythonExe,
    [string]$BuildDir = "G:\onnxruntime-master\build-cp315-dml",
    [string]$OutDir = "G:\dist\wheels-cp315",
    [string]$DmlPath = "",
    [string]$CmakeExe = "G:\onnxruntime-master\tools-bin\cmake-4.5.1-windows-x86_64\bin\cmake.exe",
    [string]$NinjaDir = "G:\onnxruntime-master\tools-bin\ninja-1.13.2",
    [string]$VsVars = ""
)

$ErrorActionPreference = 'Stop'
if ($Native) {
    dotnet build (Join-Path $PSScriptRoot '..\src\Fonnx.Native\Fonnx.Native.fsproj') -c Release
    if ($LASTEXITCODE -ne 0) { throw "FONNX native build failed ($LASTEXITCODE)." }
    return
}
$OrtSource = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($OrtSource)
$PythonExe = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($PythonExe)
$BuildDir = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($BuildDir)
$OutDir = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($OutDir)
$CmakeExe = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($CmakeExe)
$NinjaDir = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($NinjaDir)
if ($DmlPath) { $DmlPath = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($DmlPath) }
. (Join-Path $PSScriptRoot 'native-build.ps1')
foreach ($required in @($OrtSource)) {
    if (-not (Test-Path -LiteralPath $required -PathType Container)) { throw "Required source/toolkit directory not found: $required" }
}
if ($DmlPath -and -not (Test-Path -LiteralPath $DmlPath -PathType Container)) { throw "DirectML directory not found: $DmlPath" }
Initialize-FonnxBuildTools -PythonExe $PythonExe -CmakeExe $CmakeExe -NinjaDir $NinjaDir -VsVars $VsVars
$wheelName = Get-FonnxWheelName -Package 'onnxruntime_directml' -SourceRoot $OrtSource -PythonExe $PythonExe
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
$buildArgs = @(
    'tools/ci_build/build.py', '--build_dir', $BuildDir, '--config', 'Release',
    '--build_wheel', '--parallel', '--enable_lto', '--skip_tests', '--skip_pip_install',
    '--skip_submodule_sync', '--cmake_generator', 'Ninja', '--cmake_path', $CmakeExe,
    '--cmake_extra_defines', 'CMAKE_POLICY_VERSION_MINIMUM=3.5',
    'onnxruntime_BUILD_UNIT_TESTS=OFF', 'onnxruntime_USE_TELEMETRY=OFF',
    '--compile_no_warning_as_error', '--update', '--build'
)
$buildArgs += @('--wheel_name_suffix', 'directml', '--use_dml')
if ($DmlPath) { $buildArgs += @('--dml_path', $DmlPath) }
$startedAt = Get-Date
Push-Location -LiteralPath $OrtSource
try {
    & $PythonExe @buildArgs
    if ($LASTEXITCODE -ne 0) { throw "FONNX DirectML wheel build failed ($LASTEXITCODE)." }
} finally { Pop-Location }
Complete-FonnxWheelBuild -WheelDir (Join-Path $BuildDir 'Release/dist') -WheelName $wheelName -OutDir $OutDir -StartedAt $startedAt
