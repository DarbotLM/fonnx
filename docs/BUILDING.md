# Building FONNX Wheels for Python 3.15

This guide documents the exact reproducible Windows x64 toolchain used to build DarbotLM's `py315-2026.12.02` production wheels.

## Verified Toolchain

| Component | Verified Version | Notes |
| --- | --- | --- |
| Python | CPython `3.15.2` (x64) | Native `cp315` ABI |
| MSVC | Visual Studio 18 Insiders (`14.50`) for the published native wheels | Builders discover a complete x64 compiler, headers, and desktop libraries; `-VsVars` overrides discovery |
| CMake | `4.5.1` | Pass `CMAKE_POLICY_VERSION_MINIMUM=3.5` for legacy bundled subprojects |
| Ninja | `1.13.2` | Parallel native build generator |
| pybind11 | `3.1.0` | Required in ONNX Runtime `cmake/deps.txt` & `cmake/external/pybind11.cmake` for CPython 3.15 |
| nanobind | `3.1.0` | Required for `onnx 1.24.0` on CPython 3.15 |
| NumPy | `2.5.5` | Built against CPython 3.15 ABI |

The builders use the explicitly supplied Python executable. Output selection checks the source `VERSION_NUMBER`, interpreter ABI (`cp315` or `cp315t`), Windows x64 tag, and build timestamp, so an older wheel cannot be mistaken for the new artifact. Keep build directories separate for each Python ABI.

## 1. Build `onnxruntime 1.33.0` CPU Wheel (`cp315`)

Ensure `pybind11` is bumped to `3.1.0` in your ONNX Runtime source tree (`cmake/deps.txt`, `cmake/external/pybind11.cmake`), then run:

```powershell
.\scripts\build-fonnx-cpu.ps1 `
    -OrtSource G:\onnxruntime-master\onnxruntime-master `
    -PythonExe G:\onnxruntime-master\.venv-cp315\Scripts\python.exe `
    -OutDir G:\dist\wheels-cp315
```

This builds with `--config Release --enable_lto --skip_tests`, `onnxruntime_BUILD_UNIT_TESTS=OFF`, and `onnxruntime_USE_TELEMETRY=OFF`, producing `onnxruntime-1.33.0-cp315-cp315-win_amd64.whl` (~16.9 MB).

## 2. Build `onnxruntime-gpu` CUDA 13 + cuDNN 9 Wheel (`cp315`)

On a Windows x64 node with CUDA 13.x Toolkit and cuDNN 9.x installed:

```powershell
.\build-fonnx-gpu.ps1 `
    -OrtSource G:\onnxruntime-master\onnxruntime-master `
    -PythonExe G:\onnxruntime-master\.venv-cp315\Scripts\python.exe `
    -CudaHome "C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v13.0" `
    -CudnnHome "C:\Program Files\NVIDIA\CUDNN\v9.x" `
    -OutDir G:\dist\wheels-cp315
```

## 3. Build `onnx 1.24.0` Wheel (`cp315`)

```powershell
.\scripts\build-onnx-cp315.ps1 `
    -OnnxSource G:\onnx `
    -PythonExe G:\kokoro-onnx\.venv\Scripts\python.exe `
    -OutDir G:\dist\wheels-cp315
```

## 4. Build the `fonnx` Python SDK Wheel

```powershell
uv build --out-dir dist/v0.9.5
```

## 5. End-to-End Verification

```powershell
.\scripts\verify-fonnx.ps1 -PythonExe .\.venv\Scripts\python.exe -WheelDir .\dist\v0.9.5
```

## DirectML

Use `scripts/build-fonnx-dml.ps1` with the same `-OrtSource`, `-PythonExe`, and `-OutDir` arguments as the CPU builder. Its default build folder is separate from CPU and CUDA. Pass `-DmlPath` only when supplying an existing DirectML SDK directory. Building a provider does not prove it is available on the target machine; verify the installed wheel with `fonnx doctor --provider DmlExecutionProvider`.
