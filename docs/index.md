---
title: DarbotLM FONNX 0.9.5
---

# DarbotLM FONNX 0.9.5

FONNX runs ONNX models from Python on Windows x64. The release includes the SDK, command-line tools and native ONNX Runtime 1.33.0 and ONNX 1.24.0 wheels for CPython 3.15.2. CPU inference works with the standard and free-threaded interpreters. Use the standard interpreter for the combined speech profile.

## Install and verify

```powershell
gh release download v0.9.5 --repo DarbotLM/fonnx --dir .\fonnx-0.9.5
python -m pip install --find-links .\fonnx-0.9.5 "fonnx[onnx]==0.9.5"
fonnx verify .\fonnx-0.9.5
fonnx doctor --provider CPUExecutionProvider
```

The doctor runs an ONNX graph and compares its output with the expected values. The release checksum file covers each distributed artifact.

- [Download the 0.9.5 release](https://github.com/DarbotLM/fonnx/releases/tag/v0.9.5)
- [Runtime and package compatibility](COMPATIBILITY.html)
- [CLI and SDK](CLI_AND_SDK.html)
- [Build from source](BUILDING.html)
- [Architecture](ARCHITECTURE.html)
- [Source repository](https://github.com/DarbotLM/fonnx)
