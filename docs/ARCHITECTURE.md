# FONNX Architecture

**FONNX** owns provider selection and execution evidence. There are two independent
ABIs: `src/Fonnx.Native` (.NET 11 / F#) and the Python 3.15 distribution.

## Native Windows profile

Run `.\scripts\build-fonnx-dml.ps1 -Native`. Wingen consumes the same project
by reference. The binding version is 3.9.1; the native DirectML NuGet runtime
is 1.24.4, distinct from the 1.33.0 Python wheel. No Python host or wheel
loader is used on this path.

`Runtime` owns a profiled session per workload. `Finish()` requires a real
node event on the requested provider. CPU is the explicit reference profile;
DirectML is strict unless the caller permits mixed execution. CPU node counts
include shape/control work, and are not a percentage of elapsed time. GPU
memory is the sampled peak of process dedicated bytes during inference, not
shared UMA capacity. Missing counters are null. Precision lists initializer
types, not a claim that all kernels run at that precision.

Speech graph inspection is opt-in for inline models up to 1 GiB. On DirectML,
1D ConvTranspose with explicit nonnegative end crop and no output shape or auto
padding uses the equivalent `end_crop = pads_end - output_padding`. Adaptations
are recorded by node name and serialized only in memory. CPU uses the original
graph. Wingen owns speech preprocessing, signal analysis and the execution
Bitcube; PowerTorch owns tensor generation.
ROCm, CUDA and NPU are not providers in this Windows binding.
`Runtime.Profiles` exposes the embedded `profiles.windows.json` capability
catalog. Profiles without a provider reject execution rather than falling back.
The binding calls Windows `dxgi.dll` directly and resolves the DirectML device
index in `IDXGIFactory::EnumAdapters` order. CPU mode does not load DXGI.
`amd-windows` requires AMD vendor ID `0x1002` before model loading.

`SpeechGraph` binds an existing profiled session. It reads an explicit vocabulary
or a unique embedded configuration, selects named waveform and duration outputs,
and converts padded frame durations to sample boundaries. Wingen owns the
pronunciation, voice archive, window joining and publication policy. Call
`Runtime.Finish()` after the final window, before publishing any audio.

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
