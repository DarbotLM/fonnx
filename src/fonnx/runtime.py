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


DEFAULT_PROVIDER_ORDER: tuple[str, ...] = (
    "DmlExecutionProvider",
    "CUDAExecutionProvider",
    "CPUExecutionProvider",
)


def configure_dml_session_options(sess_options: Any) -> Any:
    """Apply required ONNX Runtime SessionOptions for DirectML execution.

    DirectML requires ``enable_mem_pattern = False`` and ``ORT_SEQUENTIAL``
    execution mode to avoid allocator conflicts and GPU sync errors on Windows.
    """
    import onnxruntime as ort

    sess_options.enable_mem_pattern = False
    sess_options.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
    return sess_options


def resolve_providers(
    *,
    provider: str | None = None,
    providers: Sequence[str] | None = None,
    available: Sequence[str] | None = None,
    strict: bool = False,
    dml_device_id: int = 0,
    dml_disable_metacommands: bool = False,
) -> list[str | tuple[str, dict[str, Any]]]:
    """Resolve an ordered ONNX Runtime provider list with DirectML options.

    By default (``strict=False``), prefers available hardware providers
    (``DmlExecutionProvider`` -> ``CUDAExecutionProvider`` -> ``CPUExecutionProvider``)
    and gracefully falls back to ``CPUExecutionProvider`` when a requested
    accelerator is unavailable on the host. Pass ``strict=True`` to raise
    :class:`ProviderUnavailableError` instead of falling back.
    """
    if provider is not None and providers is not None:
        raise ValueError("Pass either 'provider' or 'providers', not both.")

    if available is None:
        import onnxruntime as ort

        available = ort.get_available_providers()
    avail_list = list(available)

    if provider is not None:
        requested = [provider]
    elif providers is not None:
        requested = list(providers)
    else:
        requested = [p for p in DEFAULT_PROVIDER_ORDER if p in avail_list] or ["CPUExecutionProvider"]

    if strict:
        for item in requested:
            require_provider(item, available=avail_list)
        chosen = list(requested)
    else:
        chosen = [p for p in requested if p in avail_list]
        if "CPUExecutionProvider" in avail_list and "CPUExecutionProvider" not in chosen:
            chosen.append("CPUExecutionProvider")
        if not chosen:
            chosen = avail_list[:1] or ["CPUExecutionProvider"]

    formatted: list[str | tuple[str, dict[str, Any]]] = []
    for name in chosen:
        if name == "DmlExecutionProvider":
            dml_opts: dict[str, Any] = {"device_id": int(dml_device_id)}
            if dml_disable_metacommands:
                dml_opts["disable_metacommands"] = True
            formatted.append(("DmlExecutionProvider", dml_opts))
        else:
            formatted.append(name)
    return formatted


def load_session(
    model_path: str | Path,
    *,
    provider: str | None = None,
    providers: Sequence[str] | None = None,
    strict: bool = False,
    sess_options: Any = None,
    dml_device_id: int = 0,
    dml_disable_metacommands: bool = False,
    intra_op_num_threads: int | None = None,
    inter_op_num_threads: int | None = None,
):
    """Create an ``onnxruntime.InferenceSession`` with DirectML & fallback support.

    Defaults to graceful hardware-first selection (``strict=False``):
    ``DmlExecutionProvider`` -> ``CUDAExecutionProvider`` -> ``CPUExecutionProvider``,
    automatically configuring DirectML's required ``enable_mem_pattern=False``
    and ``ORT_SEQUENTIAL`` session options when DirectML is active.
    Pass ``strict=True`` to fail closed when a requested provider is unavailable.
    """
    import onnxruntime as ort

    available = ort.get_available_providers()
    selected = resolve_providers(
        provider=provider,
        providers=providers,
        available=available,
        strict=strict,
        dml_device_id=dml_device_id,
        dml_disable_metacommands=dml_disable_metacommands,
    )
    selected_names = [p[0] if isinstance(p, tuple) else p for p in selected]

    if "CUDAExecutionProvider" in selected_names:
        preload_cuda_dlls(cuda=True, cudnn=True)

    opts = sess_options if sess_options is not None else ort.SessionOptions()
    if "DmlExecutionProvider" in selected_names:
        configure_dml_session_options(opts)
    if intra_op_num_threads is not None:
        opts.intra_op_num_threads = intra_op_num_threads
    if inter_op_num_threads is not None:
        opts.inter_op_num_threads = inter_op_num_threads

    session = ort.InferenceSession(str(model_path), sess_options=opts, providers=selected)
    if strict and selected_names and selected_names[0] not in session.get_providers():
        raise ProviderUnavailableError(
            f"Session failed to bind requested provider {selected_names[0]!r}; "
            f"active providers={session.get_providers()}"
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

    if not (3, 15, 2) <= sys.version_info[:3] < (3, 16):
        errors.append(f"CPython 3.15.2 through 3.15.x required for FONNX; active={info.python_version}")
    if info.onnxruntime_version is None:
        errors.append("onnxruntime is not importable in the active Python environment")
        return DoctorResult(False, info, None, None, tuple(errors))

    target_provider = provider or next(
        (p for p in DEFAULT_PROVIDER_ORDER if p in info.available_providers),
        "CPUExecutionProvider",
    )
    if info.onnx_version is None:
        errors.append("onnx is required to validate and execute the diagnostic graph")
        return DoctorResult(False, info, None, None, tuple(errors))

    try:
        resolved = resolve_providers(
            provider=target_provider,
            available=info.available_providers,
            strict=provider is not None,
        )
        resolved_names = [p[0] if isinstance(p, tuple) else p for p in resolved]
        import onnxruntime as ort

        model_bytes = _build_smoke_model_bytes()
        opts = ort.SessionOptions()
        if "DmlExecutionProvider" in resolved_names:
            configure_dml_session_options(opts)
        sess = ort.InferenceSession(model_bytes, sess_options=opts, providers=resolved)
        if provider is not None and sess.get_providers()[0] != provider:
            raise ProviderUnavailableError(
                f"Requested provider {provider!r}; session activated {sess.get_providers()}"
            )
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
