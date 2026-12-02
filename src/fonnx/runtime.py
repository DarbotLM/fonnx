"""Runtime inspection, strict execution-provider enforcement, and live diagnostics."""

from __future__ import annotations

import platform
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Sequence

import numpy as np


class ProviderUnavailableError(RuntimeError):
    """Raised when a requested ONNX Runtime execution provider is unavailable."""


@dataclass(frozen=True)
class RuntimeInfo:
    fonnx_version: str
    python_version: str
    python_executable: str
    platform: str
    machine: str
    numpy_version: str
    onnxruntime_version: str | None
    onnxruntime_path: str | None
    onnx_version: str | None
    available_providers: tuple[str, ...]
    cuda_available: bool
    directml_available: bool
    cpu_available: bool

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["available_providers"] = list(self.available_providers)
        return data


@dataclass(frozen=True)
class DoctorResult:
    ok: bool
    runtime: RuntimeInfo
    inference_provider: str | None
    inference_max_abs_error: float | None
    errors: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "runtime": self.runtime.to_dict(),
            "inference_provider": self.inference_provider,
            "inference_max_abs_error": self.inference_max_abs_error,
            "errors": list(self.errors),
        }


def inspect_runtime() -> RuntimeInfo:
    """Inspect the active Python, NumPy, ONNX Runtime, and ONNX installation."""
    from fonnx import __version__

    ort_ver: str | None = None
    ort_path: str | None = None
    providers: tuple[str, ...] = ()
    try:
        import onnxruntime as ort

        ort_ver = getattr(ort, "__version__", None)
        ort_path = str(Path(ort.__file__).resolve()) if getattr(ort, "__file__", None) else None
        providers = tuple(ort.get_available_providers())
    except Exception:
        pass

    onnx_ver: str | None = None
    try:
        import onnx

        onnx_ver = getattr(onnx, "__version__", None)
    except Exception:
        pass

    return RuntimeInfo(
        fonnx_version=__version__,
        python_version=platform.python_version(),
        python_executable=sys.executable,
        platform=platform.platform(),
        machine=platform.machine(),
        numpy_version=np.__version__,
        onnxruntime_version=ort_ver,
        onnxruntime_path=ort_path,
        onnx_version=onnx_ver,
        available_providers=providers,
        cuda_available="CUDAExecutionProvider" in providers,
        directml_available="DmlExecutionProvider" in providers,
        cpu_available="CPUExecutionProvider" in providers,
    )


def preload_cuda_dlls(cuda: bool = True, cudnn: bool = True) -> bool:
    """Invoke ``onnxruntime.preload_dlls`` when available on GPU builds."""
    import onnxruntime as ort

    fn = getattr(ort, "preload_dlls", None)
    if callable(fn):
        fn(cuda=cuda, cudnn=cudnn)
        return True
    return False


def require_provider(provider: str, *, available: Sequence[str] | None = None) -> str:
    """Validate that ``provider`` is available; refuse silent CPU fallback."""
    if available is None:
        import onnxruntime as ort

        available = ort.get_available_providers()
    avail_list = list(available)
    if provider not in avail_list:
        raise ProviderUnavailableError(
            f"Requested ONNX Runtime provider {provider!r} is unavailable. "
            f"Available providers: {avail_list}. Silent CPU fallback is disabled."
        )
    return provider


def load_session(
    model_path: str | Path,
    *,
    provider: str | None = None,
    providers: Sequence[str] | None = None,
    strict: bool = True,
    sess_options: Any = None,
    intra_op_num_threads: int | None = None,
    inter_op_num_threads: int | None = None,
):
    """Create an ``onnxruntime.InferenceSession`` with strict provider checks.

    When ``strict=True`` (default), requesting an unavailable execution provider
    raises :class:`ProviderUnavailableError` instead of silently falling back to CPU.
    """
    import onnxruntime as ort

    available = ort.get_available_providers()
    if provider is not None and providers is not None:
        raise ValueError("Pass either 'provider' or 'providers', not both.")

    if provider is not None:
        selected = [require_provider(provider, available=available)] if strict else [provider]
    elif providers is not None:
        selected = list(providers)
        if strict:
            for item in selected:
                require_provider(item, available=available)
    else:
        selected = ["CPUExecutionProvider"]

    if "CUDAExecutionProvider" in selected:
        preload_cuda_dlls(cuda=True, cudnn=True)

    opts = sess_options if sess_options is not None else ort.SessionOptions()
    if intra_op_num_threads is not None:
        opts.intra_op_num_threads = intra_op_num_threads
    if inter_op_num_threads is not None:
        opts.inter_op_num_threads = inter_op_num_threads

    session = ort.InferenceSession(str(model_path), sess_options=opts, providers=selected)
    if strict:
        active = session.get_providers()
        if selected and selected[0] not in active:
            raise ProviderUnavailableError(
                f"Session failed to bind requested provider {selected[0]!r}; active providers={active}"
            )
    return session


def _build_smoke_model_bytes() -> bytes:
    """Build a minimal valid ONNX graph computing ``y = x * 2.0 + 1.0``."""
    import onnx
    from onnx import TensorProto, helper

    x = helper.make_tensor_value_info("x", TensorProto.FLOAT, [1, 4])
    y = helper.make_tensor_value_info("y", TensorProto.FLOAT, [1, 4])
    two = helper.make_tensor("two", TensorProto.FLOAT, [1], [2.0])
    one = helper.make_tensor("one", TensorProto.FLOAT, [1], [1.0])
    mul = helper.make_node("Mul", ["x", "two"], ["z"])
    add = helper.make_node("Add", ["z", "one"], ["y"])
    graph = helper.make_graph([mul, add], "fonnx_doctor_smoke", [x], [y], [two, one])
    model = helper.make_model(graph, opset_imports=[helper.make_opsetid("", 17)])
    model.ir_version = 10
    onnx.checker.check_model(model)
    return model.SerializeToString()


def run_doctor(*, provider: str | None = None) -> DoctorResult:
    """Run live Python 3.15 + ONNX Runtime + NumPy inference diagnostics."""
    info = inspect_runtime()
    errors: list[str] = []

    if sys.version_info < (3, 15):
        errors.append(f"Python >= 3.15 required for FONNX cp315 stack; active={info.python_version}")
    if info.onnxruntime_version is None:
        errors.append("onnxruntime is not importable in the active Python environment")
        return DoctorResult(False, info, None, None, tuple(errors))

    target_provider = provider or ("CUDAExecutionProvider" if info.cuda_available else "CPUExecutionProvider")
    try:
        require_provider(target_provider, available=info.available_providers)
    except ProviderUnavailableError as exc:
        errors.append(str(exc))
        return DoctorResult(False, info, None, None, tuple(errors))

    if info.onnx_version is None:
        return DoctorResult(len(errors) == 0, info, target_provider, None, tuple(errors))

    try:
        import onnxruntime as ort

        model_bytes = _build_smoke_model_bytes()
        sess = ort.InferenceSession(model_bytes, providers=[target_provider])
        x = np.array([[1.0, 2.5, -3.0, 4.25]], dtype=np.float32)
        expected = x * 2.0 + 1.0
        (actual,) = sess.run(["y"], {"x": x})
        max_err = float(np.max(np.abs(actual - expected)))
        if max_err > 1e-5:
            errors.append(f"Numerical mismatch in smoke inference: max_abs_error={max_err}")
        return DoctorResult(len(errors) == 0, info, sess.get_providers()[0], max_err, tuple(errors))
    except Exception as exc:
        errors.append(f"Live ONNX inference check failed: {exc}")
        return DoctorResult(False, info, target_provider, None, tuple(errors))
