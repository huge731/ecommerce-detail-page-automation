#!/usr/bin/env python3
"""Validate an installed detail-page skill directory."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path, PurePosixPath, PureWindowsPath


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--skill-root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    root = args.skill_root.resolve()
    errors: list[str] = []
    manifest_path = root / "skill-manifest.json"
    if not manifest_path.exists():
        errors.append("missing skill-manifest.json")
        print(json.dumps({"valid": False, "errors": errors}, ensure_ascii=False, indent=2))
        return 1
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if not isinstance(manifest, dict):
            raise ValueError("manifest must be a JSON object")
    except (OSError, UnicodeError, ValueError) as error:
        print(json.dumps({"valid": False, "errors": [f"invalid skill-manifest.json: {error}"]}, ensure_ascii=False, indent=2))
        return 1
    version = str(manifest.get("version", ""))
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        errors.append("invalid manifest version")
    if not isinstance(manifest.get("skill_id"), str) or not manifest["skill_id"].strip():
        errors.append("missing or invalid skill_id")
    required = manifest.get("required_files", [])
    if not isinstance(required, list) or not required:
        errors.append("required_files must be a non-empty list")
        required = []
    for item in required:
        if (not isinstance(item, str) or not item.strip() or "\\" in item
                or PurePosixPath(item).is_absolute() or PureWindowsPath(item).drive
                or ".." in PurePosixPath(item).parts):
            errors.append(f"invalid required file path: {item!r}")
        elif not (root / item).is_file():
            errors.append(f"missing {item}")
    try:
        skill_text = (root / "SKILL.md").read_text(encoding="utf-8")
    except (OSError, UnicodeError) as error:
        skill_text = ""
        errors.append(f"cannot read SKILL.md: {error}")
    if f'version: "{version}"' not in skill_text:
        errors.append("SKILL.md version mismatch")
    chart = root / f"流程图-v{version}.md"
    if not chart.exists():
        errors.append(f"missing current flowchart {chart.name}")
    if len(list(root.glob("流程图-v*.md"))) != 1:
        errors.append("skill directory must contain exactly one flowchart version")
    if "流程图-v" not in skill_text:
        errors.append("SKILL.md does not point to a flowchart")
    result = {
        "valid": not errors,
        "skill_id": manifest.get("skill_id"),
        "version": version,
        "required_file_count": len(required),
        "errors": errors,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
