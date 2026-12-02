# Compatibility Matrix

## Runtime Support

| Target | Status | Notes |
| --- | --- | --- |
| Windows 11 x64 + CPython 3.15.2 (CPU) | **Verified Production** | `onnxruntime 1.33.0` LTO wheel (`16.9 MB`), `onnx 1.24.0`, `numpy 2.5.5` |
| Windows 11 x64 + CPython 3.15.2 (CUDA 13 + cuDNN 9) | **Supported via `build-fonnx-gpu.ps1`** | Preserves `onnxruntime-gpu[cuda,cudnn]` parity & `preload_dlls()` |
| Python 3.14 or older | **Not targeted** | Use historical `py314-2026.11.22` archive releases on legacy environments |

## Unified DarbotLM `py315-2026.12.02` Ecosystem Matrix

| Package | Version | Repository & Tag | ABI |
| --- | --- | --- | --- |
| `fonnx` | `0.2.0` | [`DarbotLM/fonnx`](https://github.com/DarbotLM/fonnx/releases/tag/py315-2026.12.02) | `py3-none-any` |
| `onnxruntime` | `1.33.0` | [`DarbotLM/fonnx@py315-2026.12.02`](https://github.com/DarbotLM/fonnx/releases/tag/py315-2026.12.02) | `cp315-win_amd64` |
| `onnx` | `1.24.0` | [`DarbotLM/fonnx@py315-2026.12.02`](https://github.com/DarbotLM/fonnx/releases/tag/py315-2026.12.02) | `cp315-win_amd64` |
| `thinc` | `10.0.0` | [`DarbotLM/fonnx@py315-2026.12.02`](https://github.com/DarbotLM/fonnx/releases/tag/py315-2026.12.02) | `cp315-win_amd64` |
| `sympy` | `1.14.0` | [`DarbotLM/fonnx@py315-2026.12.02`](https://github.com/DarbotLM/fonnx/releases/tag/py315-2026.12.02) | `py3-none-any` (uncapped `mpmath>=1.4.1`) |
| `misaki` | `0.9.4+py315.1` | [`DarbotLM/misaki@py315-2026.12.02`](https://github.com/DarbotLM/misaki/releases/tag/py315-2026.12.02) | `py3-none-any` |
| `kokoro` | `0.9.4` | [`DarbotLM/kokoro@py315-2026.12.02`](https://github.com/DarbotLM/kokoro/releases/tag/py315-2026.12.02) | `py3-none-any` |
| `kokoro-onnx` | `0.6.1` | [`DarbotLM/kokoro-onnx@py315-2026.12.02`](https://github.com/DarbotLM/kokoro-onnx/releases/tag/py315-2026.12.02) | `py3-none-any` |
| `gen-audio` | `0.8.0` | [`DarbotLM/gen-audio@v0.8.0`](https://github.com/DarbotLM/gen-audio/releases/tag/v0.8.0) | `py3-none-any` + Windows x64 native |
