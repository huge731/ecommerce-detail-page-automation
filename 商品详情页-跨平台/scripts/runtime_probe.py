#!/usr/bin/env python3
"""Probe the detail-page Skill specification, gates, and execution runtime."""
from __future__ import annotations

import argparse
import fnmatch
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import design_system

_OPEN_SOURCE_FONT_PATTERNS = (
    "NotoSansCJK*",
    "NotoSerifCJK*",
    "SourceHanSans*",
    "SourceHanSerif*",
    "NotoSansSC*",
    "NotoSerifSC*",
)
_OPEN_SOURCE_FONT_DIRS = (
    Path("/usr/share/fonts/opentype/noto"),
    Path("/usr/share/fonts/truetype/noto"),
    Path("/usr/share/fonts/opentype/source-han"),
    Path("/usr/share/fonts/truetype/source-han"),
)
_RESTRICTED_FONT_NAMES = {
    "msyh.ttc",
    "msyhbd.ttc",
    "msyhl.ttc",
    "pingfang.ttc",
    "simsun.ttc",
    "simsunb.ttf",
    "stsong.ttf",
}
_FONT_SUFFIXES = {".ttf", ".otf", ".ttc"}


def _default_restricted_font_candidates() -> tuple[Path, ...]:
    candidates: list[Path] = []
    windir = os.environ.get("WINDIR", "").strip()
    if windir:
        win_fonts = Path(windir) / "Fonts"
        for name in ("msyh.ttc", "msyhbd.ttc", "msyhl.ttc", "simsun.ttc", "simsunb.ttf", "stsong.ttf"):
            candidates.append(win_fonts / name)
    candidates.append(Path("/System/Library/Fonts/PingFang.ttc"))
    return tuple(candidates)


_RESTRICTED_FONT_CANDIDATES: tuple[Path, ...] = _default_restricted_font_candidates()


def _is_open_source_font(path: Path) -> bool:
    if path.suffix.lower() not in _FONT_SUFFIXES:
        return False
    name_lower = path.name.lower()
    return any(fnmatch.fnmatch(name_lower, pattern.lower()) for pattern in _OPEN_SOURCE_FONT_PATTERNS)


def probe_import(module_name: str) -> dict[str, object]:
    try:
        module = __import__(module_name)
        return {"available": True, "path": str(getattr(module, "__file__", ""))}
    except Exception as exc:
        return {"available": False, "error": f"{type(exc).__name__}: {exc}"}


def probe_chromium() -> dict[str, object]:
    try:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 320, "height": 240})
            page.set_content("<html><body><p>runtime probe</p></body></html>")
            page.screenshot(type="png")
            browser.close()
        return {"available": True}
    except Exception as exc:
        return {"available": False, "error": f"{type(exc).__name__}: {exc}"}


def _append_unique_path(target: list[str], seen: set[str], path: Path) -> None:
    try:
        key = str(path.resolve())
    except OSError:
        key = str(path)
    if key not in seen:
        seen.add(key)
        target.append(key)


def probe_fonts() -> dict[str, object]:
    open_source_fonts: list[str] = []
    unverified_fonts: list[str] = []
    restricted_fonts: list[str] = []
    seen_open: set[str] = set()
    seen_unverified: set[str] = set()
    seen_restricted: set[str] = set()

    for resolved in design_system.resolve_font_paths():
        if resolved is None or not resolved.is_file():
            continue
        if resolved.name.lower() in _RESTRICTED_FONT_NAMES:
            _append_unique_path(restricted_fonts, seen_restricted, resolved)
        elif _is_open_source_font(resolved):
            _append_unique_path(open_source_fonts, seen_open, resolved)
        else:
            _append_unique_path(unverified_fonts, seen_unverified, resolved)

    scan_dirs: list[Path] = []
    seen_dirs: set[Path] = set()
    for directory in (*design_system._candidate_font_dirs(), *_OPEN_SOURCE_FONT_DIRS):
        if directory not in seen_dirs:
            seen_dirs.add(directory)
            scan_dirs.append(directory)

    for directory in scan_dirs:
        if not directory.is_dir():
            continue
        for pattern in _OPEN_SOURCE_FONT_PATTERNS:
            try:
                matches = sorted(directory.glob(pattern))
            except OSError:
                continue
            for match in matches:
                if match.is_file() and match.suffix.lower() in _FONT_SUFFIXES:
                    if match.name.lower() in _RESTRICTED_FONT_NAMES:
                        _append_unique_path(restricted_fonts, seen_restricted, match)
                    elif _is_open_source_font(match):
                        _append_unique_path(open_source_fonts, seen_open, match)

    for path in _RESTRICTED_FONT_CANDIDATES:
        if path.is_file():
            _append_unique_path(restricted_fonts, seen_restricted, path)

    candidates = [*open_source_fonts, *unverified_fonts, *restricted_fonts]
    commercial_ready = bool(open_source_fonts)
    warning: str | None = None
    if not commercial_ready:
        if unverified_fonts and restricted_fonts:
            warning = (
                "FONT_LICENSE_WARNING: 未检测到商用安全开源 CJK 字体（Noto/Source Han，SIL OFL-1.1）；"
                "检测到未验证授权自定义字体与受限系统字体，请人工核验商用授权后再导出商用成稿。"
            )
        elif unverified_fonts:
            warning = (
                "FONT_LICENSE_WARNING: 未检测到商用安全开源 CJK 字体（Noto/Source Han，SIL OFL-1.1）；"
                "检测到未验证授权自定义字体，请人工核验商用授权后再导出商用成稿。"
            )
        elif restricted_fonts:
            warning = (
                "FONT_LICENSE_WARNING: 未检测到商用安全开源 CJK 字体（Noto/Source Han，SIL OFL-1.1）；"
                "仅检测到受限系统字体（如 Microsoft YaHei / SimSun / STSong / PingFang），"
                "请勿在未确认授权下导出商用成稿。"
            )
        else:
            warning = (
                "FONT_LICENSE_WARNING: 未检测到可用 CJK 字体（开源 Noto/Source Han 与系统字体均缺失）。"
            )
    return {
        "available": bool(candidates),
        "candidates": candidates,
        "commercial_ready": commercial_ready,
        "open_source_fonts": open_source_fonts,
        "unverified_fonts": unverified_fonts,
        "restricted_fonts": restricted_fonts,
        "warning": warning,
    }


def probe_gate_scripts() -> dict[str, object]:
    required = [
        "check_plan_gate.py",
        "check_copy_text.py",
        "check_detail_output.py",
        "check_whitespace_gate.py",
        "check_color_energy.py",
    ]
    missing = [name for name in required if not (SCRIPTS / name).is_file()]
    return {"available": not missing, "missing": missing}


def probe_runtime_files() -> dict[str, object]:
    required = ["render_detail_page.py", "detail_pipeline.py"]
    missing = [name for name in required if not (SCRIPTS / name).is_file()]
    return {"available": not missing, "missing": missing}


def run_probe(strict: bool = False) -> tuple[dict[str, object], int]:
    spec = {
        "skill_file": (ROOT / "SKILL.md").is_file(),
        "flow_file": any(ROOT.glob("流程图-v*.md")),
        "manifest": (ROOT / "skill-manifest.json").is_file(),
    }
    gates = probe_gate_scripts()
    cjk_fonts = probe_fonts()
    commercial_cjk_fonts: dict[str, object] = {
        "available": bool(cjk_fonts.get("available")),
        "commercial_ready": bool(cjk_fonts.get("commercial_ready")),
        "open_source_fonts": list(cjk_fonts.get("open_source_fonts", [])),
        "unverified_fonts": list(cjk_fonts.get("unverified_fonts", [])),
        "restricted_fonts": list(cjk_fonts.get("restricted_fonts", [])),
        "warning": cjk_fonts.get("warning"),
    }
    warnings: list[str] = []
    if commercial_cjk_fonts["warning"]:
        warnings.append(str(commercial_cjk_fonts["warning"]))
    runtime = {
        "playwright": probe_import("playwright"),
        "pillow": probe_import("PIL"),
        "numpy": probe_import("numpy"),
        "chromium_smoke": probe_chromium(),
        "cjk_fonts": cjk_fonts,
        "commercial_cjk_fonts": commercial_cjk_fonts,
        "native_executors": probe_runtime_files(),
    }
    runtime_ok = all(
        bool(runtime[key].get("available"))
        for key in ("playwright", "pillow", "numpy", "chromium_smoke", "cjk_fonts", "native_executors")
    )
    result = {
        "SPEC": {"status": "PASS" if all(spec.values()) else "FAIL", **spec},
        "GATE": {"status": "PASS" if gates["available"] else "FAIL", **gates},
        "RUNTIME": {"status": "PASS" if runtime_ok else "FAIL", **runtime},
        "warnings": warnings,
        "status": "PASS" if runtime_ok else "EXECUTION_RUNTIME_MISSING",
    }
    return result, 0 if (runtime_ok or not strict) else 2


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args()
    result, code = run_probe(strict=args.strict)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
