# DarbotLM FONNX

**FONNX** (Foundry / Foundation / Forward ONNX) is DarbotLM's native **Python 3.15 (`cp315`)** ONNX Runtime & ONNX distribution and foundation runtime stack.

## `py315-2026.12.02` Production Wheels (Windows x64, CPython 3.15.2)

- **`onnxruntime-1.33.0-cp315-cp315-win_amd64.whl`** — Built from ONNX Runtime `1.33.0` with `pybind11 3.1.0`, `CMake 4.5.1`, `Ninja 1.13.2`, MSVC 18 Insiders, **LTO (`--enable_lto`)**, **telemetry disabled (`onnxruntime_USE_TELEMETRY=OFF`)**, and **C++ unit-test targets omitted (`onnxruntime_BUILD_UNIT_TESTS=OFF`)**, targeting `numpy>=2.5.5`.
- **`onnx-1.24.0-cp315-cp315-win_amd64.whl`** — Built natively for `cp315` with `nanobind 3.1.0`, `CMake 4.5.1`, `Ninja 1.13.2`, and `numpy>=2.5.5`.
- **`thinc-10.0.0-cp315-cp315-win_amd64.whl`** — Built natively for `cp315` against `preshed 4.0.0`, `numpy 2.5.5`, and `cython 3.3.2`.
- **`sympy-1.14.0-py3-none-any.whl`** — Rebuilt with the `mpmath<1.4` upper-bound cap removed so `mpmath 1.4.1` resolves cleanly with `torch 2.15.0`.

## Quick Install

Download the release assets and `SHA256SUMS.txt` from [Releases](https://github.com/DarbotLM/fonnx/releases), verify SHA-256 checksums, and install with `--find-links`:

```powershell
python -m pip install --find-links .\wheels-cp315 onnxruntime==1.33.0 onnx==1.24.0
```
