# DarbotLM FONNX

**FONNX** (Foundry / Foundation / Forward ONNX) is DarbotLM's native **Python 3.15 (`cp315`)** ONNX Runtime & ONNX distribution and foundation runtime stack.

## `py315-2026.12.02` Production Wheels (Windows x64, CPython 3.15.2)

- **`onnxruntime-1.33.0-cp315-cp315-win_amd64.whl`** — Built from ONNX Runtime `1.33.0` with `pybind11 3.1.0`, `CMake 4.5.1`, `Ninja 1.13.2`, MSVC 18 Insiders, **LTO (`--enable_lto`)**, **telemetry disabled (`onnxruntime_USE_TELEMETRY=OFF`)**, and **C++ unit-test targets omitted (`onnxruntime_BUILD_UNIT_TESTS=OFF`)**, targeting `numpy>=2.5.5`.
- **`onnx-1.24.0-cp315-cp315-win_amd64.whl`** — Built natively for `cp315` with `nanobind 3.1.0`, `CMake 4.5.1`, `Ninja 1.13.2`, and `numpy>=2.5.5`.
- **`thinc-10.0.0-cp315-cp315-win_amd64.whl`** — Built natively for `cp315` against `preshed 4.0.0`, `numpy 2.5.5`, and `cython 3.3.2`.
- **`sympy-1.14.0-py3-none-any.whl`** — Rebuilt with the `mpmath<1.4` upper-bound cap removed so `mpmath 1.4.1` resolves cleanly with `torch 2.15.0`.

## `fonnx-gpu` (`onnxruntime-gpu` CUDA 13 + cuDNN 9)

`fonnx-gpu` preserves full `onnxruntime-gpu[cuda,cudnn]` parity (CUDA 13.x + cuDNN 9.x runtime extras, `rt.preload_dlls()`, and explicit provider checks) on native CPython `3.15.2`. On any GPU build node with CUDA 13 Toolkit and cuDNN 9 installed, build the LTO `cp315` GPU wheel with:

```powershell
.\build-fonnx-gpu.ps1 `
    -OrtSource G:\onnxruntime-master\onnxruntime-master `
    -PythonExe G:\onnxruntime-master\.venv-cp315\Scripts\python.exe `
    -CudaHome "C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v13.0" `
    -CudnnHome "C:\Program Files\NVIDIA\CUDNN\v9.x" `
    -OutDir G:\dist\wheels-cp315
```

## Multi-Node Quick Deploy

Download the `py315-2026.12.02` release assets from [DarbotLM/fonnx](https://github.com/DarbotLM/fonnx/releases/tag/py315-2026.12.02), [DarbotLM/misaki](https://github.com/DarbotLM/misaki/releases/tag/py315-2026.12.02), [DarbotLM/kokoro](https://github.com/DarbotLM/kokoro/releases/tag/py315-2026.12.02), [DarbotLM/kokoro-onnx](https://github.com/DarbotLM/kokoro-onnx/releases/tag/py315-2026.12.02), [DarbotLM/gen-audio](https://github.com/DarbotLM/gen-audio/releases/tag/py315-2026.12.02), and [DarbotLM/bitnet-voice](https://github.com/DarbotLM/bitnet-voice/releases/tag/py315-2026.12.02), verify `SHA256SUMS.txt`, and install into a CPython 3.15.2 environment:

```powershell
python -m pip install --find-links .\wheels-cp315 `
    onnxruntime==1.33.0 onnx==1.24.0 sympy==1.14.0 mpmath==1.4.1 `
    misaki[en]==0.9.4+py315.1 kokoro==0.9.4 kokoro-onnx==0.6.1 gen-audio==0.7.0
```
