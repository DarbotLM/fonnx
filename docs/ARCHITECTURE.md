# FONNX Architecture

**FONNX** (Foundry / Foundation / Forward ONNX) is DarbotLM's native **Python 3.15 (`cp315`)** ONNX Runtime & ONNX distribution, build framework, and Python SDK.

## Why FONNX Exists

Upstream PyPI releases of `onnxruntime` and `onnxruntime-gpu` (`1.32.0`) do not ship `cp315` wheels (`microsoft/onnxruntime#33271`), forcing Python 3.15 speech and agent stacks to fall back to isolated Python 3.14 sidecar environments. FONNX closes that gap across the entire DarbotLM stack (`kokoro-onnx`, `kokoro`, `misaki`, `gen-audio`, `Yumlog`, `a2swe`, and `bitnet-voice`) by:

1. **Native `cp315` ABI wheels**: Building `onnxruntime 1.33.0` (`pybind11 3.1.0`), `onnx 1.24.0` (`nanobind 3.1.0`), `thinc 10.0.0`, and uncapped `sympy 1.14.0` directly against CPython 3.15.2 and NumPy 2.5.5.
2. **Lean, LTO, telemetry-free production binaries**: Compiling ONNX Runtime with `--enable_lto`, `onnxruntime_USE_TELEMETRY=OFF`, and `onnxruntime_BUILD_UNIT_TESTS=OFF`, shrinking the production `cp315` CPU wheel to **16.9 MB** with full Release optimization.
3. **Selectable execution providers (`fonnx.runtime`)**: `load_session()` defaults to hardware-first selection with CPU fallback. For strict operation, `require_provider()` and `load_session(..., strict=True)` refuse silent CPU fallback whenever a GPU/DirectML/NPU execution provider is requested but unavailable, matching the production guarantees of `DarbotLM/kokoro-onnx` and `DarbotLM/gen-audio`.
4. **Verified multi-node wheelhouse (`fonnx.wheelhouse`)**: Every published wheel carries a recorded SHA-256 in `SHA256SUMS.txt` and build metadata in `provenance.json`, validated by `fonnx verify`.

## Package Layout

```text
fonnx/
├── pyproject.toml              # PEP 621 package metadata + `fonnx` CLI entry point
├── src/fonnx/
│   ├── __init__.py             # Public Python SDK exports
│   ├── runtime.py              # inspect_runtime, require_provider, load_session, preload_cuda_dlls, run_doctor
│   ├── wheelhouse.py           # SHA256 verification, release catalog, pip --find-links installer
│   ├── cli.py                  # `fonnx info | doctor | verify | catalog | install`
│   └── __main__.py             # `python -m fonnx` entry point
├── scripts/
│   ├── build-fonnx-cpu.ps1     # Reproducible Windows x64 cp315 CPU LTO wheel build
│   ├── build-fonnx-dml.ps1     # Windows x64 DirectML wheel build
│   ├── native-build.ps1        # Shared compiler discovery and exact wheel selection
│   ├── build-onnx-cp315.ps1    # Reproducible Windows x64 cp315 onnx 1.24.0 wheel build
│   └── verify-fonnx.ps1        # End-to-end runtime + live inference + SHA-256 verifier
├── build-fonnx-gpu.ps1         # Reproducible Windows x64 cp315 CUDA 13 + cuDNN 9 GPU wheel build
├── docs/
│   ├── ARCHITECTURE.md
│   ├── BUILDING.md
│   ├── COMPATIBILITY.md
│   └── CLI_AND_SDK.md
├── provenance.json             # Exact compiler, CMake, Ninja, pybind11, NumPy, and flag provenance
├── SHA256SUMS.txt              # Cryptographic wheelhouse digests
└── CHANGELOG.md
```
