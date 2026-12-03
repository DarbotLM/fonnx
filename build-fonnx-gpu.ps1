<#
.SYNOPSIS
    Build the DarbotLM FONNX GPU (onnxruntime-gpu) cp315 Windows x64 wheel
    with pybind11 3.1.0, CMake 4.5.1, Ninja 1.13.2, LTO, and telemetry disabled.

.EXAMPLE
    .\build-fonnx-gpu.ps1 -OrtSource G:\onnxruntime-master\onnxruntime-master `
        -PythonExe G:\onnxruntime-master\.venv-cp315\Scripts\python.exe `
        -CudaHome "C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v13.0" `
        -CudnnHome "C:\Program Files\NVIDIA\CUDNN\v9.x" `
        -OutDir G:\dist\wheels-cp315
#>
param(
    [Parameter(Mandatory = $true)][string]$OrtSource,
    [Parameter(Mandatory = $true)][string]$PythonExe,
    [Parameter(Mandatory = $true)][string]$CudaHome,
    [Parameter(Mandatory = $true)][string]$CudnnHome,
    [string]$BuildDir = "G:\onnxruntime-master\build-cp315-gpu",
    [string]$OutDir = "G:\dist\wheels-cp315",
    [string]$CmakeExe = "G:\onnxruntime-master\tools-bin\cmake-4.5.1-windows-x86_64\bin\cmake.exe",
    [string]$NinjaDir = "G:\onnxruntime-master\tools-bin\ninja-1.13.2",
    [string]$VsVars = "",
    [string]$CudaVersion = "13.0"
)

$ErrorActionPreference = 'Stop'
$OrtSource = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($OrtSource)
$PythonExe = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($PythonExe)
$BuildDir = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($BuildDir)
$OutDir = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($OutDir)
$CmakeExe = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($CmakeExe)
$NinjaDir = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($NinjaDir)
$CudaHome = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($CudaHome)
$CudnnHome = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($CudnnHome)
. (Join-Path $PSScriptRoot 'scripts/native-build.ps1')
foreach ($required in @($OrtSource, $CudaHome, $CudnnHome)) {
    if (-not (Test-Path -LiteralPath $required -PathType Container)) { throw "Required source/toolkit directory not found: $required" }
}
Initialize-FonnxBuildTools -PythonExe $PythonExe -CmakeExe $CmakeExe -NinjaDir $NinjaDir -VsVars $VsVars
$wheelName = Get-FonnxWheelName -Package 'onnxruntime_gpu' -SourceRoot $OrtSource -PythonExe $PythonExe
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
$buildArgs = @(
    'tools/ci_build/build.py', '--build_dir', $BuildDir, '--config', 'Release',
    '--build_wheel', '--parallel', '--enable_lto', '--skip_tests', '--skip_pip_install',
    '--skip_submodule_sync', '--cmake_generator', 'Ninja', '--cmake_path', $CmakeExe,
    '--cmake_extra_defines', 'CMAKE_POLICY_VERSION_MINIMUM=3.5',
    'onnxruntime_BUILD_UNIT_TESTS=OFF', 'onnxruntime_USE_TELEMETRY=OFF',
    '--compile_no_warning_as_error', '--update', '--build'
)
$env:PATH = "$CudaHome\bin;$CudnnHome\bin;$env:PATH"
$buildArgs += @('--wheel_name_suffix', 'gpu', '--use_cuda', '--cuda_version', $CudaVersion, '--cuda_home', $CudaHome, '--cudnn_home', $CudnnHome)
$startedAt = Get-Date
Push-Location -LiteralPath $OrtSource
try {
    & $PythonExe @buildArgs
    if ($LASTEXITCODE -ne 0) { throw "FONNX GPU wheel build failed ($LASTEXITCODE)." }
} finally { Pop-Location }
Complete-FonnxWheelBuild -WheelDir (Join-Path $BuildDir 'Release/dist') -WheelName $wheelName -OutDir $OutDir -StartedAt $startedAt
