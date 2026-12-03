"""Wheelhouse verification and multi-node installation helpers for FONNX."""

from __future__ import annotations

import hashlib
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Sequence

DEFAULT_RELEASE_TAG = "v0.9.5"

WHEELHOUSE_PACKAGES: tuple[dict[str, str], ...] = (
    {"name": "onnxruntime", "version": "1.33.0", "repo": "DarbotLM/fonnx", "tag": DEFAULT_RELEASE_TAG},
    {"name": "onnx", "version": "1.24.0", "repo": "DarbotLM/fonnx", "tag": DEFAULT_RELEASE_TAG},
    {"name": "thinc", "version": "10.0.0", "repo": "DarbotLM/fonnx", "tag": DEFAULT_RELEASE_TAG},
    {"name": "sympy", "version": "1.14.0", "repo": "DarbotLM/fonnx", "tag": DEFAULT_RELEASE_TAG},
    {"name": "misaki", "version": "0.9.4+py315.2", "repo": "DarbotLM/misaki", "tag": "py315-2026.12.02"},
    {"name": "kokoro", "version": "0.9.4", "repo": "DarbotLM/kokoro", "tag": "py315-2026.12.02"},
    {"name": "kokoro-onnx", "version": "0.9.5", "repo": "DarbotLM/kokoro-onnx", "tag": "v0.9.5"},
    {"name": "gen-audio", "version": "0.9.5", "repo": "DarbotLM/gen-audio", "tag": "v0.9.5"},
)


def stack_requirements(profile: str = "core") -> list[str]:
    """Resolve install profiles from the same versions shown by ``catalog``."""
    if profile not in ("core", "speech"):
        raise ValueError(f"Unknown stack profile: {profile}")
    versions = {pkg["name"]: pkg["version"] for pkg in WHEELHOUSE_PACKAGES}
    requirements = [f"{name}=={versions[name]}" for name in ("onnxruntime", "onnx", "sympy")]
    requirements.extend(("mpmath>=1.4.1", "numpy>=2.5.5"))
    if profile == "speech":
        requirements.append(f"misaki[en]=={versions['misaki']}")
        requirements.extend(f"{name}=={versions[name]}" for name in ("kokoro", "kokoro-onnx", "gen-audio"))
    return requirements


@dataclass(frozen=True)
class VerificationReport:
    ok: bool
    wheel_dir: str
    manifest: str
    verified: tuple[str, ...]
    missing: tuple[str, ...]
    mismatched: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "wheel_dir": self.wheel_dir,
            "manifest": self.manifest,
            "verified": list(self.verified),
            "missing": list(self.missing),
            "mismatched": list(self.mismatched),
        }


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest().lower()


def load_sha256_manifest(manifest_path: str | Path) -> dict[str, str]:
    """Parse a ``SHA256SUMS.txt`` manifest into ``{filename: sha256}``."""
    entries: dict[str, str] = {}
    for raw in Path(manifest_path).read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        if len(parts) < 2:
            continue
        digest = parts[0].lower()
        name = parts[-1].lstrip("*")
        entries[name] = digest
    return entries


def verify_wheelhouse(
    wheel_dir: str | Path,
    manifest_path: str | Path | None = None,
) -> VerificationReport:
    """Verify every wheel listed in ``SHA256SUMS.txt`` inside ``wheel_dir``."""
    wdir = Path(wheel_dir).resolve()
    mpath = Path(manifest_path).resolve() if manifest_path else (wdir / "SHA256SUMS.txt")
    if not mpath.exists():
        repo_manifest = Path(__file__).resolve().parents[2] / "SHA256SUMS.txt"
        if repo_manifest.exists():
            mpath = repo_manifest
        else:
            raise FileNotFoundError(f"SHA256SUMS.txt not found at {mpath}")

    expected = load_sha256_manifest(mpath)
    verified: list[str] = []
    missing: list[str] = []
    mismatched: list[str] = []

    for filename, expected_hash in sorted(expected.items()):
        candidate = wdir / filename
        if not candidate.exists():
            missing.append(filename)
            continue
        actual_hash = sha256_file(candidate)
        if actual_hash != expected_hash:
            mismatched.append(f"{filename}: expected {expected_hash}, got {actual_hash}")
        else:
            verified.append(filename)

    return VerificationReport(
        ok=(not missing and not mismatched and len(verified) > 0),
        wheel_dir=str(wdir),
        manifest=str(mpath),
        verified=tuple(verified),
        missing=tuple(missing),
        mismatched=tuple(mismatched),
    )


def install_stack(
    wheel_dir: str | Path,
    *,
    python_exe: str | Path | None = None,
    packages: Sequence[str] | None = None,
    no_index: bool = False,
) -> int:
    """Install the FONNX Python 3.15 wheel stack from a local wheelhouse."""
    py = str(python_exe or sys.executable)
    wdir = Path(wheel_dir).resolve()
    if not wdir.is_dir():
        raise FileNotFoundError(f"Wheelhouse directory not found: {wdir}")

    pkgs = list(packages) if packages else stack_requirements()
    cmd = [py, "-m", "pip", "install", "--find-links", str(wdir)]
    if no_index:
        cmd.append("--no-index")
    cmd.extend(pkgs)
    completed = subprocess.run(cmd, check=False)
    return completed.returncode
