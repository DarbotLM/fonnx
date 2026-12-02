<#
.SYNOPSIS
    Verify a local FONNX Python 3.15 environment and wheelhouse end-to-end.
#>
param(
    [string]$PythonExe = "G:\gen-audio\.venv-kokoro-onnx\Scripts\python.exe",
    [string]$WheelDir = "G:\dist\wheels-cp315"
)

$ErrorActionPreference = "Stop"

if (-not (Test-Path $PythonExe)) {
    throw "Python executable not found: $PythonExe"
}

Write-Host "=== 1. FONNX Runtime Info ==="
& $PythonExe -m fonnx info
if ($LASTEXITCODE -ne 0) { throw "fonnx info failed" }

Write-Host "`n=== 2. FONNX Live Inference Doctor ==="
& $PythonExe -m fonnx doctor
if ($LASTEXITCODE -ne 0) { throw "fonnx doctor failed" }

if (Test-Path $WheelDir) {
    Write-Host "`n=== 3. Wheelhouse SHA-256 Verification ($WheelDir) ==="
    & $PythonExe -m fonnx verify $WheelDir --manifest (Join-Path $PSScriptRoot "..\SHA256SUMS.txt")
    if ($LASTEXITCODE -ne 0) { throw "fonnx verify failed" }
}
