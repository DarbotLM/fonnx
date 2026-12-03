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
param(
    [Parameter(Mandatory = $true)][string]$OrtSource,
    [Parameter(Mandatory = $true)][string]$PythonExe,
    [string]$BuildDir = "G:\onnxruntime-master\build-cp315-dml",
    [string]$OutDir = "G:\dist\wheels-cp315",
    [string]$DmlPath = "",
    [string]$CmakeExe = "G:\onnxruntime-master\tools-bin\cmake-4.5.1-windows-x86_64\bin\cmake.exe",
    [string]$NinjaDir = "G:\onnxruntime-master\tools-bin\ninja-1.13.2",
    [string]$VsVars = "C:\Program Files\Microsoft Visual Studio\18\Insiders\VC\Auxiliary\Build\vcvars64.bat"
)

$ErrorActionPreference = "Stop"

foreach ($req in @($OrtSource, $PythonExe, $CmakeExe, $VsVars)) {
    if (-not (Test-Path $req)) {
        throw "Required path not found: $req"
    }
}

New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
$pyDir = Split-Path -Parent $PythonExe
$cmakeDir = Split-Path -Parent $CmakeExe
$dmlArg = if ($DmlPath) { "--dml_path `"$DmlPath`"" } else { "" }

$cmd = @(
    "call `"$VsVars`" >nul",
    "set `"PATH=$pyDir;$cmakeDir;$NinjaDir;!PATH!`"",
    "cd /d `"$OrtSource`"",
    "python tools\ci_build\build.py --build_dir `"$BuildDir`" --config Release --build_wheel --wheel_name_suffix directml --use_dml $dmlArg --parallel --enable_lto --skip_tests --skip_pip_install --skip_submodule_sync --cmake_generator Ninja --cmake_path `"$CmakeExe`" --cmake_extra_defines CMAKE_POLICY_VERSION_MINIMUM=3.5 onnxruntime_BUILD_UNIT_TESTS=OFF onnxruntime_USE_TELEMETRY=OFF --compile_no_warning_as_error --update --build"
) -join " && "

& $env:ComSpec /v:on /c $cmd
if ($LASTEXITCODE -ne 0) {
    throw "FONNX DirectML wheel build failed with exit code $LASTEXITCODE"
}

$whl = Get-ChildItem (Join-Path $BuildDir "Release\dist") -Filter "onnxruntime_directml-*.whl" | Select-Object -First 1
if (-not $whl) {
    throw "No onnxruntime_directml-*.whl found in $BuildDir\Release\dist"
}
Copy-Item -Force $whl.FullName $OutDir
$sha = (Get-FileHash -Algorithm SHA256 $whl.FullName).Hash.ToLowerInvariant()
Write-Host "Built FONNX DirectML wheel: $($whl.Name) ($($whl.Length) bytes) SHA256=$sha"
