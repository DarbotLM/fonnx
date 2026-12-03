"""DarbotLM FONNX — Python 3.15+ ONNX Runtime foundation SDK and CLI."""

from fonnx.runtime import (
    DEFAULT_PROVIDER_ORDER,
    DoctorResult,
    ProviderUnavailableError,
    RuntimeInfo,
    configure_dml_session_options,
    inspect_runtime,
    load_session,
    preload_cuda_dlls,
    require_provider,
    resolve_providers,
    run_doctor,
)
from fonnx.wheelhouse import (
    DEFAULT_RELEASE_TAG,
    WHEELHOUSE_PACKAGES,
    VerificationReport,
    install_stack,
    load_sha256_manifest,
    verify_wheelhouse,
)

__version__ = "0.3.0"

__all__ = [
    "DEFAULT_PROVIDER_ORDER",
    "DEFAULT_RELEASE_TAG",
    "DoctorResult",
    "ProviderUnavailableError",
    "RuntimeInfo",
    "VerificationReport",
    "WHEELHOUSE_PACKAGES",
    "__version__",
    "configure_dml_session_options",
    "inspect_runtime",
    "install_stack",
    "load_session",
    "load_sha256_manifest",
    "preload_cuda_dlls",
    "require_provider",
    "resolve_providers",
    "run_doctor",
    "verify_wheelhouse",
]
