# DarbotLM FONNX

**FONNX** (Foundry / Foundation / Forward ONNX) is DarbotLM's native **Python 3.15 (`cp315`)** ONNX Runtime & ONNX distribution, build framework, and Python SDK/CLI.

It provides:
- **Installable `fonnx` Python SDK & CLI** (`fonnx info`, `fonnx doctor`, `fonnx verify`, `fonnx catalog`, `fonnx install`) with fail-closed execution-provider enforcement (`require_provider`, `load_session(..., strict=True)`) and live ONNX graph self-diagnostics.
- **Native Windows x64 `cp315` production wheels** (`onnxruntime 1.33.0` with LTO + telemetry disabled, `onnx 1.24.0`, `thinc 10.0.0`, and uncapped `sympy 1.14.0`).
- **Reproducible PowerShell build & verification scripts** for CPU (`scripts/build-fonnx-cpu.ps1`), CUDA 13 + cuDNN 9 GPU (`build-fonnx-gpu.ps1`), ONNX (`scripts/build-onnx-cp315.ps1`), and live verification (`scripts/verify-fonnx.ps1`).

## Documentation

- [Architecture](docs/ARCHITECTURE.md) — why FONNX exists, fail-closed provider contract, and package layout
- [Building from Source](docs/BUILDING.md) — MSVC 18 Insiders, CMake 4.5.1, Ninja 1.13.2, `pybind11 3.1.0`, `nanobind 3.1.0`, CPU & CUDA 13 GPU builds
- [Compatibility Matrix](docs/COMPATIBILITY.md) — verified Python 3.15.2 wheel pins across all DarbotLM repos
- [CLI & Python SDK Reference](docs/CLI_AND_SDK.md) — full `fonnx` CLI and Python API guide
- [Changelog](CHANGELOG.md) — release history (`v0.2.0`, `py315-2026.12.02`)

## Quickstart (Python 3.15.2)

```powershell
# 1. Install FONNX + native cp315 ONNX Runtime / ONNX from a local or downloaded wheelhouse
python -m pip install --find-links G:\dist\wheels-cp315 fonnx onnxruntime==1.33.0 onnx==1.24.0

# 2. Verify runtime, live ONNX inference, and wheelhouse SHA-256 checksums
fonnx info
fonnx doctor
fonnx verify G:\dist\wheels-cp315
```

```python
from fonnx import inspect_runtime, load_session, run_doctor

info = inspect_runtime()
diag = run_doctor()
assert diag.ok, diag.errors

# Refuses silent CPU fallback if requested provider is unavailable
session = load_session("kokoro-v1.0.onnx", provider="CPUExecutionProvider", strict=True)
```

## `py315-2026.12.02` Production Wheels (Windows x64, CPython 3.15.2 & Free-Threaded 3.15.2t)

- **`onnxruntime-1.33.0-cp315-cp315-win_amd64.whl`** & **`onnxruntime-1.33.0-cp315-cp315t-win_amd64.whl`** — Built from ONNX Runtime `1.33.0` with `pybind11 3.1.0`, `CMake 4.5.1`, `Ninja 1.13.2`, MSVC 18 Insiders, **LTO (`--enable_lto`)**, **telemetry disabled (`onnxruntime_USE_TELEMETRY=OFF`)**, **`py::mod_gil_not_used()`** (`GIL=False` verified on `3.15.2t`), and **C++ unit-test targets omitted**, targeting `numpy>=2.5.5`.
- **`onnx-1.24.0-cp315-cp315-win_amd64.whl`** & **`onnx-1.24.0-cp315-cp315t-win_amd64.whl`** — Built natively for both `cp315` and free-threaded `cp315t` with `nanobind 3.1.0`, `CMake 4.5.1`, `Ninja 1.13.2`, and `numpy>=2.5.5`.
- **`ml_dtypes-0.7.0-cp315-cp315t-win_amd64.whl`** — Native free-threaded `cp315t` `ml_dtypes` wheel for `onnx 1.24.0`.
- **`thinc-10.0.0-cp315-cp315-win_amd64.whl`** & **`spacy-3.8.20-cp315-cp315-win_amd64.whl`** — Latest Thinc `10.0.0` + spaCy `3.8.20` (`explosion/spaCy master`) compiled natively for `cp315`, unlocking full `misaki[trf]` (`trf=True`) support alongside **`curated_tokenizers-0.0.9-cp315-cp315-win_amd64.whl`**, **`curated_transformers-0.1.1-py2.py3-none-any.whl`**, and **`spacy_curated_transformers-0.3.1-py2.py3-none-any.whl`**.
- **`sympy-1.14.0-py3-none-any.whl`** — Rebuilt with the `mpmath<1.4` upper-bound cap removed so `mpmath 1.4.1` resolves cleanly with `torch 2.15.0`.
- **`fonnx-0.2.0-py3-none-any.whl`** — Python SDK, strict provider enforcement, wheelhouse verifier, and `fonnx` CLI.

## `fonnx-gpu` (`onnxruntime-gpu` CUDA 13 + cuDNN 9)

`fonnx-gpu` preserves full `onnxruntime-gpu[cuda,cudnn]` parity (CUDA 13.x + cuDNN 9.x runtime extras, `preload_cuda_dlls()`, and explicit provider checks) on native CPython `3.15.2`. On any GPU build node with CUDA 13 Toolkit and cuDNN 9 installed:

```powershell
.\build-fonnx-gpu.ps1 `
    -OrtSource G:\onnxruntime-master\onnxruntime-master `
    -PythonExe G:\onnxruntime-master\.venv-cp315\Scripts\python.exe `
    -CudaHome "C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v13.0" `
    -CudnnHome "C:\Program Files\NVIDIA\CUDNN\v9.x" `
    -OutDir G:\dist\wheels-cp315
```

## Multi-Node Quick Deploy

Download the `py315-2026.12.02` release assets from [DarbotLM/fonnx](https://github.com/DarbotLM/fonnx/releases/tag/py315-2026.12.02), [DarbotLM/misaki](https://github.com/DarbotLM/misaki/releases/tag/py315-2026.12.02), [DarbotLM/kokoro](https://github.com/DarbotLM/kokoro/releases/tag/py315-2026.12.02), [DarbotLM/kokoro-onnx](https://github.com/DarbotLM/kokoro-onnx/releases/tag/py315-2026.12.02), [DarbotLM/gen-audio](https://github.com/DarbotLM/gen-audio/releases/tag/v0.8.0), and [DarbotLM/bitnet-voice](https://github.com/DarbotLM/bitnet-voice/releases/tag/py315-2026.12.02), verify `SHA256SUMS.txt`, and install into a CPython 3.15.2 environment:

```powershell
python -m pip install --find-links .\wheels-cp315 `
    fonnx==0.2.0 onnxruntime==1.33.0 onnx==1.24.0 sympy==1.14.0 mpmath==1.4.1 `
    misaki[en]==0.9.4+py315.2 kokoro==0.9.4 kokoro-onnx==0.6.1 gen-audio==0.8.0
```
