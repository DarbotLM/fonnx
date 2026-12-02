<#
.SYNOPSIS
    Build the DarbotLM FONNX ONNX (onnx 1.24.0) cp315 Windows x64 wheel
    using nanobind 3.1.0, CMake 4.5.1, Ninja 1.13.2, and Visual Studio 18 Insiders.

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
    [string]$VsVars = "C:\Program Files\Microsoft Visual Studio\18\Insiders\VC\Auxiliary\Build\vcvars64.bat"
)

$ErrorActionPreference = "Stop"

foreach ($req in @($OnnxSource, $PythonExe, $CmakeDir, $NinjaDir, $VsVars)) {
    if (-not (Test-Path $req)) {
        throw "Required path not found: $req"
    }
}

New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
$pyDir = Split-Path -Parent $PythonExe

$cmd = @(
    "call `"$VsVars`" >nul",
    "set `"PATH=$pyDir;$CmakeDir;$NinjaDir;!PATH!`"",
    "set `"CMAKE_ARGS=-G Ninja -DCMAKE_POLICY_VERSION_MINIMUM=3.5`"",
    "cd /d `"$OnnxSource`"",
    "python -m pip wheel . --no-build-isolation --no-deps -w `"$OutDir`""
) -join " && "

& $env:ComSpec /v:on /c $cmd
if ($LASTEXITCODE -ne 0) {
    throw "FONNX ONNX cp315 wheel build failed with exit code $LASTEXITCODE"
}

$whl = Get-ChildItem $OutDir -Filter "onnx-*-cp315-*.whl" | Sort-Object LastWriteTime -Descending | Select-Object -First 1
if (-not $whl) {
    throw "No onnx-*-cp315-*.whl found in $OutDir"
}
$sha = (Get-FileHash -Algorithm SHA256 $whl.FullName).Hash.ToLowerInvariant()
Write-Host "Built FONNX ONNX wheel: $($whl.Name) ($($whl.Length) bytes) SHA256=$sha"
