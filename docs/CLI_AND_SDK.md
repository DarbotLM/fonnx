# FONNX CLI & Python SDK Reference

## CLI Commands

Install `fonnx` into your Python 3.15 environment:

```powershell
python -m pip install --find-links G:\dist\wheels-cp315 fonnx
```

### `fonnx info [--json]`
Reports active Python version, executable path, `onnxruntime` version & binary path, `onnx` version, `numpy` version, and all registered execution providers.

### `fonnx doctor [--provider NAME] [--json]`
Constructs a real ONNX graph (`y = x * 2 + 1`), validates it with `onnx.checker`, runs it inside `onnxruntime.InferenceSession` on the selected provider (refusing silent CPU fallback), and verifies `max_abs_error <= 1e-5`. Exits `0` on pass, `1` on failure.

### `fonnx verify <wheel_dir> [--manifest SHA256SUMS.txt] [--json]`
Hashes every wheel in `<wheel_dir>` and verifies cryptographic SHA-256 equality against `SHA256SUMS.txt`.

### `fonnx catalog [--json]`
Lists the pinned DarbotLM Python 3.15 ecosystem packages, versions, repositories, and release tags.

### `fonnx install --wheel-dir <dir> [--profile core|speech] [--no-index]`
Uses the same package pins as `fonnx catalog`. Installs either the `core` ONNX stack (`onnxruntime`, `onnx`, `sympy`, `mpmath`, `numpy`) or the full `speech` stack (`misaki`, `kokoro`, `kokoro-onnx`, `gen-audio`) from a local wheelhouse.

## Python SDK

`load_session()` defaults to hardware-first selection with CPU fallback. Set `strict=True` to require the selected provider. DirectML sessions receive the required sequential execution and memory-pattern settings. `doctor --provider NAME` always requires that provider; without `--provider`, it selects an available provider. ONNX must be installed for the live diagnostic graph.

```python
from fonnx import inspect_runtime, load_session, require_provider, run_doctor, verify_wheelhouse

# Inspect active Python 3.15 + ONNX Runtime installation
info = inspect_runtime()
print(info.onnxruntime_version, info.available_providers)

# Fail-closed session loading (raises ProviderUnavailableError instead of silent CPU fallback)
session = load_session("kokoro-v1.0.onnx", provider="CPUExecutionProvider", strict=True)

# Run live self-diagnostics
diag = run_doctor()
assert diag.ok, diag.errors

# Verify downloaded cp315 wheelhouse before deploy
report = verify_wheelhouse("G:/dist/wheels-cp315")
assert report.ok, (report.missing, report.mismatched)
```
