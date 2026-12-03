# Changelog

All notable changes to **DarbotLM FONNX** are documented in this file.

## [0.9.5] - 2026-12-03

- Released the FONNX SDK and CLI for CPython 3.15.2–3.15.x and updated the Windows wheel catalog to Kokoro-ONNX 0.9.5 and Gen-Audio 0.9.5.
- Pinned the speech profile to the published Kokoro and compatible Misaki wheels. The source lock resolves wheels from public releases and the PyTorch CPU index.
- Native build scripts select the installed MSVC toolchain, check the target Python ABI and require a fresh wheel.
- The CPU diagnostic now reports missing model support and errors when strict provider binding fails.

## [0.3.0] - 2026-12-02

### Changed
- Replaced mandatory fail-closed provider selection in `load_session()` with graceful hardware-first ordering (`DmlExecutionProvider` -> `CUDAExecutionProvider` -> `CPUExecutionProvider`, `strict=False` default; `strict=True` remains opt-in).
- Added proper DirectML session configuration (`configure_dml_session_options`: `enable_mem_pattern = False`, `ORT_SEQUENTIAL`, `device_id`, `disable_metacommands`) and `resolve_providers()`.
- Added `scripts/build-fonnx-dml.ps1` for building native `onnxruntime-directml 1.33.0` `cp315` Windows x64 wheels.
- Updated wheelhouse catalog to `kokoro-onnx==0.9.4` and `gen-audio==0.9.4`.

## [0.2.0] - 2026-12-02

### Added
- Installable `fonnx` Python 3.15+ SDK and CLI (`pyproject.toml`, `src/fonnx/`):
  - `fonnx.runtime`: `inspect_runtime()`, `require_provider()`, `load_session(..., strict=True)`, `preload_cuda_dlls()`, and live ONNX graph verification via `run_doctor()`.
  - `fonnx.wheelhouse`: SHA-256 verification (`verify_wheelhouse()`), ecosystem release catalog (`WHEELHOUSE_PACKAGES`), and local wheelhouse installer (`install_stack()`).
  - `fonnx` console CLI (`info`, `doctor`, `verify`, `catalog`, `install`).
- Reproducible build and verification scripts under `scripts/`:
  - `scripts/build-fonnx-cpu.ps1` (Windows x64 `cp315` CPU LTO wheel)
  - `scripts/build-onnx-cp315.ps1` (Windows x64 `cp315` `onnx 1.24.0` wheel)
  - `scripts/verify-fonnx.ps1` (end-to-end runtime, live inference, and wheelhouse verification)
- Complete documentation suite under `docs/`: `ARCHITECTURE.md`, `BUILDING.md`, `COMPATIBILITY.md`, and `CLI_AND_SDK.md`.

### Changed
- Updated wheelhouse catalog and quickstart pins to `gen-audio==0.8.0` (`v0.8.0`) alongside the unified `py315-2026.12.02` speech wheels.

## [0.1.0] - 2026-12-02 (`py315-2026.12.02`)

### Added
- Initial Windows x64 CPython 3.15.2 (`cp315`) production wheel release:
  - `onnxruntime-1.33.0-cp315-cp315-win_amd64.whl` (LTO, telemetry disabled, `pybind11 3.1.0`, `numpy 2.5.5`)
  - `onnx-1.24.0-cp315-cp315-win_amd64.whl` (`nanobind 3.1.0`)
  - `thinc-10.0.0-cp315-cp315-win_amd64.whl`
  - `sympy-1.14.0-py3-none-any.whl` (uncapped `mpmath>=1.4.1`)
- `build-fonnx-gpu.ps1` for CUDA 13 + cuDNN 9 GPU build nodes, `provenance.json`, and `SHA256SUMS.txt`.
