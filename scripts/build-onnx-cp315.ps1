<#
.SYNOPSIS
    Build the DarbotLM FONNX ONNX (onnx 1.24.0) cp315 Windows x64 wheel
    using nanobind 3.1.0, CMake 4.5.1, Ninja 1.13.2, and a complete Visual Studio C++ toolset.

.EXAMPLE
    .\scripts\build-onnx-cp315.ps1 `
        -OnnxSource G:\onnx `
        -PythonExe G:\kokoro-onnx\.venv\Scripts\python.exe `
        -OutDir G:\dist\wheels-cp315
#>
param(
    [Parameter(Mandatory = $true)][string]$OnnxSource,
    [Parameter(Mandatory = $true)][string]$PythonExe,
    [string]$OutDir = "G:\dist\wheels-cp315",
    [string]$CmakeDir = "G:\onnxruntime-master\tools-bin\cmake-4.5.1-windows-x86_64\bin",
    [string]$NinjaDir = "G:\onnxruntime-master\tools-bin\ninja-1.13.2",
    [string]$VsVars = ""
)

$ErrorActionPreference = 'Stop'
$OnnxSource = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($OnnxSource)
$PythonExe = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($PythonExe)
$OutDir = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($OutDir)
$CmakeDir = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($CmakeDir)
$NinjaDir = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($NinjaDir)
. (Join-Path $PSScriptRoot 'native-build.ps1')
if (-not (Test-Path -LiteralPath $OnnxSource -PathType Container)) { throw "ONNX source directory not found: $OnnxSource" }
Initialize-FonnxBuildTools -PythonExe $PythonExe -CmakeExe (Join-Path $CmakeDir 'cmake.exe') -NinjaDir $NinjaDir -VsVars $VsVars
$wheelName = Get-FonnxWheelName -Package 'onnx' -SourceRoot $OnnxSource -PythonExe $PythonExe
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
$previousCmakeArgs = $env:CMAKE_ARGS
$startedAt = Get-Date
Push-Location -LiteralPath $OnnxSource
try {
    $env:CMAKE_ARGS = '-G Ninja -DCMAKE_POLICY_VERSION_MINIMUM=3.5'
    & $PythonExe -m pip wheel . --no-build-isolation --no-deps -w $OutDir
    if ($LASTEXITCODE -ne 0) { throw "FONNX ONNX wheel build failed ($LASTEXITCODE)." }
} finally {
    $env:CMAKE_ARGS = $previousCmakeArgs
    Pop-Location
}
Complete-FonnxWheelBuild -WheelDir $OutDir -WheelName $wheelName -OutDir $OutDir -StartedAt $startedAt
