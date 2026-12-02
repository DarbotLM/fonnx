"""Command-line interface for DarbotLM FONNX."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Sequence

from fonnx import __version__
from fonnx.runtime import inspect_runtime, run_doctor
from fonnx.wheelhouse import WHEELHOUSE_PACKAGES, install_stack, verify_wheelhouse


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="fonnx",
        description="DarbotLM FONNX — Python 3.15+ ONNX Runtime & wheelhouse diagnostics and tooling",
    )
    parser.add_argument("--version", action="version", version=f"fonnx {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    info_p = sub.add_parser("info", help="Print active Python, ONNX Runtime, ONNX, and provider details")
    info_p.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output")

    doc_p = sub.add_parser("doctor", help="Run live ONNX graph + InferenceSession verification")
    doc_p.add_argument("--provider", help="Require a specific execution provider (e.g. CUDAExecutionProvider)")
    doc_p.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output")

    ver_p = sub.add_parser("verify", help="Verify wheelhouse SHA-256 checksums against SHA256SUMS.txt")
    ver_p.add_argument("wheel_dir", type=Path, help="Directory containing downloaded cp315 wheels")
    ver_p.add_argument("--manifest", type=Path, help="Optional explicit SHA256SUMS.txt path")
    ver_p.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output")

    cat_p = sub.add_parser("catalog", help="List pinned DarbotLM Python 3.15 ecosystem release packages")
    cat_p.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output")

    inst_p = sub.add_parser("install", help="Install FONNX core or speech stack from a local wheelhouse")
    inst_p.add_argument("--wheel-dir", type=Path, required=True, help="Directory containing cp315 wheels")
    inst_p.add_argument("--profile", choices=("core", "speech"), default="core", help="Package set to install")
    inst_p.add_argument("--no-index", action="store_true", help="Install strictly offline from --wheel-dir")

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.command == "info":
        info = inspect_runtime()
        if args.as_json:
            print(json.dumps(info.to_dict(), indent=2))
        else:
            print(f"FONNX {info.fonnx_version} | Python {info.python_version} ({info.machine})")
            print(f"  Executable : {info.python_executable}")
            print(f"  onnxruntime: {info.onnxruntime_version or 'not installed'} ({info.onnxruntime_path or '-'})")
            print(f"  onnx       : {info.onnx_version or 'not installed'}")
            print(f"  numpy      : {info.numpy_version}")
            print(f"  providers  : {', '.join(info.available_providers) or 'none'}")
        return 0

    if args.command == "doctor":
        result = run_doctor(provider=args.provider)
        if args.as_json:
            print(json.dumps(result.to_dict(), indent=2))
        else:
            status = "PASS" if result.ok else "FAIL"
            print(f"FONNX doctor: {status}")
            print(f"  Python     : {result.runtime.python_version}")
            print(f"  onnxruntime: {result.runtime.onnxruntime_version}")
            print(f"  onnx       : {result.runtime.onnx_version}")
            print(f"  provider   : {result.inference_provider}")
            if result.inference_max_abs_error is not None:
                print(f"  max_abs_err: {result.inference_max_abs_error:.2e}")
            for err in result.errors:
                print(f"  ERROR      : {err}", file=sys.stderr)
        return 0 if result.ok else 1

    if args.command == "verify":
        report = verify_wheelhouse(args.wheel_dir, args.manifest)
        if args.as_json:
            print(json.dumps(report.to_dict(), indent=2))
        else:
            status = "PASS" if report.ok else "FAIL"
            print(f"FONNX verify ({status}): {len(report.verified)} verified, {len(report.missing)} missing, {len(report.mismatched)} mismatched")
            for item in report.verified:
                print(f"  OK  {item}")
            for item in report.missing:
                print(f"  MISS {item}", file=sys.stderr)
            for item in report.mismatched:
                print(f"  BAD  {item}", file=sys.stderr)
        return 0 if report.ok else 1

    if args.command == "catalog":
        if args.as_json:
            print(json.dumps(list(WHEELHOUSE_PACKAGES), indent=2))
        else:
            for pkg in WHEELHOUSE_PACKAGES:
                print(f"{pkg['name']:14s} {pkg['version']:15s} {pkg['repo']}@{pkg['tag']}")
        return 0

    if args.command == "install":
        pkgs = (
            [
                "onnxruntime==1.33.0",
                "onnx==1.24.0",
                "sympy==1.14.0",
                "mpmath>=1.4.1",
                "misaki[en]==0.9.4+py315.2",
                "kokoro==0.9.4",
                "kokoro-onnx==0.6.1",
                "gen-audio==0.8.0",
            ]
            if args.profile == "speech"
            else None
        )
        return install_stack(args.wheel_dir, packages=pkgs, no_index=args.no_index)

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
