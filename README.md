# DarbotLM FONNX

**FONNX** is the home of native F# ONNX execution for DarbotLM. Start with
[Runtime.fs](src/Fonnx.Native/Runtime.fs) and the [Windows device profiles](src/Fonnx.Native/profiles.windows.json).

Develop Python ONNX packages and wheels in [PONNX](https://github.com/DarbotLM/ponnx).
Use [PowerTorch](https://github.com/DarbotLM/PowerTorch) for PowerShell automation across both projects.

## Existing Python distribution

The existing `fonnx` package and release assets remain available for compatibility.

It provides:
- **Installable `fonnx` Python SDK & CLI** (`fonnx info`, `fonnx doctor`, `fonnx verify`, `fonnx catalog`, `fonnx install`) with hardware-first provider selection with CPU fallback, optional strict enforcement (`require_provider`, `load_session(..., strict=True)`), and live ONNX graph self-diagnostics.
- **Native Windows x64 `cp315` production wheels** (`onnxruntime 1.33.0` with LTO + telemetry disabled, `onnx 1.24.0`, `thinc 10.0.0`, and uncapped `sympy 1.14.0`).
- **Reproducible PowerShell build & verification scripts** for CPU (`scripts/build-fonnx-cpu.ps1`), CUDA 13 + cuDNN 9 GPU (`build-fonnx-gpu.ps1`), DirectML (`scripts/build-fonnx-dml.ps1`), ONNX (`scripts/build-onnx-cp315.ps1`), and live verification (`scripts/verify-fonnx.ps1`).

## Documentation

[Published documentation](https://darbotlm.github.io/fonnx/) · [Download FONNX 0.9.5](https://github.com/DarbotLM/fonnx/releases/tag/v0.9.5)

- [Architecture](docs/ARCHITECTURE.md) — why FONNX exists, fail-closed provider contract, and package layout
- [Building from Source](docs/BUILDING.md) — complete MSVC x64 toolchain, CMake 4.5.1, Ninja 1.13.2, `pybind11 3.1.0`, `nanobind 3.1.0`, CPU & CUDA 13 GPU builds
- [Compatibility Matrix](docs/COMPATIBILITY.md) — verified Python 3.15.2 wheel pins across all DarbotLM repos
- [CLI & Python SDK Reference](docs/CLI_AND_SDK.md) — full `fonnx` CLI and Python API guide
- [Changelog](CHANGELOG.md) — release history

## Quickstart (Python 3.15.2)

```powershell
gh release download v0.9.5 --repo DarbotLM/fonnx --dir .\fonnx-0.9.5
python -m pip install --find-links .\fonnx-0.9.5 "fonnx[onnx]==0.9.5"
fonnx verify .\fonnx-0.9.5
fonnx doctor --provider CPUExecutionProvider
```

```python
from fonnx import inspect_runtime, load_session, run_doctor

info = inspect_runtime()
diag = run_doctor()
assert diag.ok, diag.errors

# Refuses silent CPU fallback if requested provider is unavailable
session = load_session("kokoro-v1.0.onnx", provider="CPUExecutionProvider", strict=True)
```

## Locked source builds

The Windows x64 lock uses published wheels for CPython 3.15.2–3.15.x. In a standalone clone, run `uv sync --locked --extra onnx` and `uv run --locked --extra onnx fonnx doctor --provider CPUExecutionProvider`. For the speech dependencies, use `uv sync --locked --extra speech`. The lock uses the official PyTorch CPU index and the tagged DarbotLM distributions.

## 0.9.5 production wheels (Windows x64, CPython 3.15.2 & Free-Threaded 3.15.2t)

- **`onnxruntime-1.33.0-cp315-cp315-win_amd64.whl`** & **`onnxruntime-1.33.0-cp315-cp315t-win_amd64.whl`** — Built from ONNX Runtime `1.33.0` with `pybind11 3.1.0`, `CMake 4.5.1`, `Ninja 1.13.2`, MSVC 18 Insiders, **LTO (`--enable_lto`)**, **telemetry disabled (`onnxruntime_USE_TELEMETRY=OFF`)**, **`py::mod_gil_not_used()`** (`GIL=False` verified on `3.15.2t`), and **C++ unit-test targets omitted**, targeting `numpy>=2.5.5`.
- **`onnx-1.24.0-cp315-cp315-win_amd64.whl`** & **`onnx-1.24.0-cp315-cp315t-win_amd64.whl`** — Built natively for both `cp315` and free-threaded `cp315t` with `nanobind 3.1.0`, `CMake 4.5.1`, `Ninja 1.13.2`, and `numpy>=2.5.5`.
- **`ml_dtypes-0.7.0-cp315-cp315t-win_amd64.whl`** — Native free-threaded `cp315t` `ml_dtypes` wheel for `onnx 1.24.0`.
- **`thinc-10.0.0-cp315-cp315-win_amd64.whl`** & **`spacy-3.8.20-cp315-cp315-win_amd64.whl`** — Latest Thinc `10.0.0` + spaCy `3.8.20` (`explosion/spaCy master`) compiled natively for `cp315`, unlocking full `misaki[trf]` (`trf=True`) support alongside **`curated_tokenizers-0.0.9-cp315-cp315-win_amd64.whl`**, **`curated_transformers-0.1.1-py2.py3-none-any.whl`**, and **`spacy_curated_transformers-0.3.1-py2.py3-none-any.whl`**.
- **`sympy-1.14.0-py3-none-any.whl`** — Rebuilt with the `mpmath<1.4` upper-bound cap removed so `mpmath 1.4.1` resolves cleanly with `torch 2.15.0`.
- **`fonnx-0.9.5-py3-none-any.whl`** — Python SDK, strict provider enforcement, wheelhouse verifier, and `fonnx` CLI.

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

## Speech profile

The release includes Kokoro-ONNX 0.9.5 and Gen-Audio 0.9.5. The PyTorch-based Kokoro 0.9.4 wheel requires Misaki 0.9.4+py315.2. Both pinned wheels are included. Install the profile into the same Windows x64 CPython environment used for the core setup.

```powershell
fonnx install --profile speech --wheel-dir .\fonnx-0.9.5
```

The wheelhouse carries the native and DarbotLM-specific distributions. Pip downloads additional Python packages from their indexes. An offline installation also needs those packages available locally.
