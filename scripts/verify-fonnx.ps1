<#
.SYNOPSIS
    Verify a local FONNX Python 3.15 environment and wheelhouse end-to-end.
#>
param(
    [string]$PythonExe = "python",
    [string]$WheelDir = (Join-Path $PSScriptRoot "..\dist\v0.9.5")
)

$ErrorActionPreference = "Stop"

$PythonExe = (Get-Command $PythonExe -CommandType Application -ErrorAction Stop).Source
if (!(Test-Path -LiteralPath $WheelDir -PathType Container)) { throw "Wheelhouse directory not found: $WheelDir" }

Write-Host "=== 1. FONNX Runtime Info ==="
& $PythonExe -m fonnx info
if ($LASTEXITCODE -ne 0) { throw "fonnx info failed" }

Write-Host "`n=== 2. FONNX Live Inference Doctor ==="
& $PythonExe -m fonnx doctor
if ($LASTEXITCODE -ne 0) { throw "fonnx doctor failed" }

Write-Host "Checking wheelhouse SHA-256 checksums in $WheelDir"
$manifest = Join-Path $WheelDir "SHA256SUMS.txt"
if (!(Test-Path -LiteralPath $manifest)) { $manifest = Join-Path $PSScriptRoot "..\SHA256SUMS.txt" }
& $PythonExe -m fonnx verify $WheelDir --manifest $manifest
if ($LASTEXITCODE -ne 0) { throw "fonnx verify failed" }
