#!/usr/bin/env python3
"""Build the deterministic technical review pack for rendered screens."""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--screens-dir", type=Path, required=True)
    parser.add_argument("--report-dir", type=Path, required=True)
    parser.add_argument("--expected-count", type=int, required=True)
    args = parser.parse_args()
    if args.report_dir.exists():
        raise FileExistsError(f"report directory must be new: {args.report_dir}")
    args.report_dir.parent.mkdir(parents=True, exist_ok=True)
    command = [
        sys.executable,
        str(ROOT / "scripts" / "check_detail_output.py"),
        "--screens-dir", str(args.screens_dir),
        "--report-dir", str(args.report_dir),
        "--expected-count", str(args.expected_count),
        "--width", "1024", "--height", "0", "--stitch",
        "--geometry-json", str(args.screens_dir.parent / "geometry.json"),
    ]
    result = subprocess.run(command, cwd=ROOT, check=False)
    report = {"technical_exit": result.returncode, "report_dir": str(args.report_dir)}
    report["sha256"] = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                        for p in sorted(args.report_dir.iterdir()) if p.is_file()}
    (args.report_dir / "review-pack.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
