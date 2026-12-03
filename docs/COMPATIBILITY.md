# Compatibility Matrix

## Runtime Support

| Target | Status | Notes |
| --- | --- | --- |
| Windows 11 x64 + CPython 3.15.2 (CPU, GIL-enabled `cp315`) | **Verified Production** | `onnxruntime 1.33.0` LTO (`16.9 MB`), `onnx 1.24.0`, `spacy 3.8.20` + `thinc 10.0.0`, `curated-tokenizers 0.0.9`, `numpy 2.5.5` |
| Windows 11 x64 + CPython 3.15.2t (CPU, Free-Threaded `cp315t`, `GIL=False`) | **Verified Production** | `onnxruntime 1.33.0` LTO (`16.97 MB`, `py::mod_gil_not_used()`), `onnx 1.24.0`, `ml_dtypes 0.7.0`, `numpy 2.5.5` — `fonnx doctor` `max_abs_err=0.0` with `GIL=False` |
| Windows 11 x64 + CPython 3.15.2 (CUDA 13 + cuDNN 9) | **Supported via `build-fonnx-gpu.ps1`** | Preserves `onnxruntime-gpu[cuda,cudnn]` parity & `preload_dlls()` |
| Python 3.14 or older | **Not supported** | Upgrade to CPython 3.15.2 (`py315-2026.12.02`) |

## Current Source and Wheelhouse Versions

| Package | Version | Repository & Tag | ABI |
| --- | --- | --- | --- |
| `fonnx` | `0.9.5` | [`DarbotLM/fonnx`](https://github.com/DarbotLM/fonnx) | `py3-none-any` |
| `onnxruntime` | `1.33.0` | [`DarbotLM/fonnx@v0.9.5`](https://github.com/DarbotLM/fonnx/releases/tag/v0.9.5) | `cp315-win_amd64` |
| `onnx` | `1.24.0` | [`DarbotLM/fonnx@v0.9.5`](https://github.com/DarbotLM/fonnx/releases/tag/v0.9.5) | `cp315-win_amd64` |
| `thinc` | `10.0.0` | [`DarbotLM/fonnx@v0.9.5`](https://github.com/DarbotLM/fonnx/releases/tag/v0.9.5) | `cp315-win_amd64` |
| `sympy` | `1.14.0` | [`DarbotLM/fonnx@v0.9.5`](https://github.com/DarbotLM/fonnx/releases/tag/v0.9.5) | `py3-none-any` (uncapped `mpmath>=1.4.1`) |
| `misaki` | `0.9.4+py315.2` | [`DarbotLM/misaki@py315-2026.12.02`](https://github.com/DarbotLM/misaki/releases/tag/py315-2026.12.02) | `py3-none-any` |
| `kokoro` | `0.9.4` | [`DarbotLM/kokoro@py315-2026.12.02`](https://github.com/DarbotLM/kokoro/releases/tag/py315-2026.12.02) | `py3-none-any` |
| `kokoro-onnx` | `0.9.5` | [`DarbotLM/kokoro-onnx@v0.9.5`](https://github.com/DarbotLM/kokoro-onnx/releases/tag/v0.9.5) | `py3-none-any` |
| `gen-audio` | `0.9.5` | [`DarbotLM/gen-audio@v0.9.5`](https://github.com/DarbotLM/gen-audio/releases/tag/v0.9.5) | `py3-none-any` + Windows x64 native |

The table lists the current source catalog; individual release tags and locally rebuilt wheel hashes can differ. The Windows CPU stack is verified locally. CUDA and DirectML require their own built wheels, installed runtimes, and provider-specific diagnostics. They are not covered by a CPU build passing.

Kokoro 0.9.4 requires the exact Misaki build shown above. Standalone [Misaki 0.9.5](https://github.com/DarbotLM/misaki/releases/tag/v0.9.5) has a separate release.

## Speech profile verification

A clean Windows CPython 3.15.2 installation of the locked speech profile passed dependency checks and imported Kokoro, Kokoro-ONNX, Gen-Audio, Misaki, spaCy, Thinc, and PyTorch CPU. FONNX’s CPU inference diagnostic returned zero numerical error.

The native spaCy stack emitted a Cython runtime warning when loading `preshed.maps.PreshMap` with preshed 3.0.15. Compiled code expected a size of 32 bytes and the installed type reported 40. The successful import and inference checks do not establish binary compatibility for all spaCy operations. The standard and free-threaded core CPU profiles both passed their checks without this warning.