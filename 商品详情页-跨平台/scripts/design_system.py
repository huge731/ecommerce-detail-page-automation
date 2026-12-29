#!/usr/bin/env python3
"""Shared commercial design-system CSS tokens and local font resolver."""
from __future__ import annotations

import os
import re
from pathlib import Path

_SAFE_COLOR_RE = re.compile(
    r"^(?:"
    r"#[0-9a-fA-F]{3,4}"
    r"|#[0-9a-fA-F]{6}"
    r"|#[0-9a-fA-F]{8}"
    r"|[a-zA-Z]{3,24}"
    r"|(?:rgb|rgba|hsl|hsla)\(\s*[0-9.%\s,/]+\)"
    r")$"
)


def _validate_color(name: str, value: object) -> str:
    if not isinstance(value, str):
        raise ValueError(f"unsafe theme color for '{name}': {value!r}")
    cleaned = value.strip()
    if not _SAFE_COLOR_RE.fullmatch(cleaned):
        raise ValueError(f"unsafe theme color for '{name}': {value!r}")
    return cleaned

SERIF_FALLBACK_STACK = "'NF', 'Noto Serif SC', 'Source Han Serif SC', serif"
SANS_FALLBACK_STACK = "'NS', 'Noto Sans SC', 'Source Han Sans SC', sans-serif"

_SERIF_CANDIDATES = (
    "NotoSerifSC-VF.ttf",
    "NotoSerifSC-Regular.ttf",
    "NotoSerifCJKsc-Regular.otf",
)
_SANS_CANDIDATES = (
    "NotoSansSC-VF.ttf",
    "NotoSansSC-Regular.ttf",
    "NotoSansCJKsc-Regular.otf",
)


def _first_existing_file(paths: list[Path]) -> Path | None:
    for candidate in paths:
        try:
            if candidate.is_file():
                return candidate.resolve()
        except OSError:
            continue
    return None


def _candidate_font_dirs() -> list[Path]:
    here = Path(__file__).resolve()
    dirs: list[Path] = [
        here.parent / "fonts",
        here.parents[1] / "fonts",
        here.parents[1] / "assets" / "fonts",
    ]
    for parent in list(here.parents)[2:5]:
        dirs.append(parent / "fonts")
        dirs.append(parent / "shared" / "fonts")
        dirs.append(parent / "assets" / "fonts")
    windir = os.environ.get("WINDIR")
    if windir:
        dirs.append(Path(windir) / "Fonts")
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        dirs.append(Path(local_app_data) / "Microsoft" / "Windows" / "Fonts")
    dirs.extend([
        Path("/usr/share/fonts"),
        Path("/usr/local/share/fonts"),
    ])
    seen: set[Path] = set()
    unique: list[Path] = []
    for directory in dirs:
        if directory not in seen:
            seen.add(directory)
            unique.append(directory)
    return unique


def _resolve_single_font(env_var: str, filenames: tuple[str, ...]) -> Path | None:
    env_value = os.environ.get(env_var, "").strip()
    if env_value:
        env_path = Path(env_value)
        if env_path.is_file():
            return env_path.resolve()
    candidates: list[Path] = []
    for directory in _candidate_font_dirs():
        for name in filenames:
            candidates.append(directory / name)
    return _first_existing_file(candidates)


def resolve_font_paths() -> tuple[Path | None, Path | None]:
    """Resolve optional local (serif_path, sans_path) font files."""
    serif_path = _resolve_single_font("DETAIL_SKILL_FONT_SERIF", _SERIF_CANDIDATES)
    sans_path = _resolve_single_font("DETAIL_SKILL_FONT_SANS", _SANS_CANDIDATES)
    return serif_path, sans_path


def _font_face_block(family: str, path: Path | None) -> str:
    """Emit @font-face referencing a local font file:// URI.

    Note: generated _html/*.html files inline local file:// font URIs for
    offline rendering only and must not be redistributed as standalone templates.
    """
    if path is None:
        return ""
    uri = path.resolve().as_uri()
    suffix = path.suffix.lower()
    fmt = "opentype" if suffix == ".otf" else "truetype"
    return (
        f"@font-face {{\n"
        f"  font-family: '{family}';\n"
        f"  src: url('{uri}') format('{fmt}');\n"
        f"  font-weight: 100 900;\n"
        f"  font-style: normal;\n"
        f"  font-display: block;\n"
        f"}}\n"
    )


def design_system_css(theme: dict | None = None) -> str:
    """Return shared commercial design-system CSS for custom html_file screens."""
    palette = theme or {}
    base = _validate_color("base", palette.get("base", "#f8f1e6"))
    primary = _validate_color("primary", palette.get("primary", "#7a1930"))
    accent = _validate_color("accent", palette.get("accent", "#b06b2d"))
    serif_path, sans_path = resolve_font_paths()
    font_faces = _font_face_block("NF", serif_path) + _font_face_block("NS", sans_path)
    return f"""{font_faces}:root {{
  --base: {base};
  --primary: {primary};
  --accent: {accent};
  --font-serif: {SERIF_FALLBACK_STACK};
  --font-sans: {SANS_FALLBACK_STACK};
  --font-title: 68px;
  --font-eyebrow: 19px;
  --font-body: 23px;
  --font-footnote: 15px;
}}
* {{ box-sizing: border-box; }}
html, body {{ margin: 0; padding: 0; background: var(--base); }}
body {{
  font-family: var(--font-sans);
  color: var(--primary);
  -webkit-font-smoothing: antialiased;
  text-rendering: optimizeLegibility;
}}
.canvas, .screen {{
  width: 1024px;
  position: relative;
  overflow: hidden;
  background: var(--base);
}}
.serif {{ font-family: var(--font-serif); }}
.sans {{ font-family: var(--font-sans); }}
.num {{ font-variant-numeric: tabular-nums; }}
.eyebrow-bar {{
  display: inline-flex;
  align-items: center;
  gap: 12px;
  font-size: var(--font-eyebrow);
  font-weight: 600;
  letter-spacing: 0.08em;
  color: var(--accent);
}}
.kpi-card {{
  padding: 24px 28px;
  border-radius: 14px;
  background: rgba(255, 255, 255, 0.86);
  border: 1px solid rgba(0, 0, 0, 0.08);
}}
.dtag {{
  display: inline-block;
  padding: 6px 14px;
  border-radius: 999px;
  font-size: var(--font-eyebrow);
  font-weight: 600;
  background: rgba(176, 107, 45, 0.14);
  color: var(--primary);
}}
.qa-card {{
  padding: 22px 26px;
  border-radius: 14px;
  background: rgba(255, 255, 255, 0.9);
  border-left: 4px solid var(--accent);
}}
.compare-grid {{
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 20px;
}}
.scene-card {{
  position: relative;
  overflow: hidden;
  border-radius: 16px;
  background: #ffffff;
}}
.foot-strip {{
  padding: 16px 24px;
  font-size: var(--font-footnote);
  line-height: 1.5;
  opacity: 0.78;
}}
.closing-bar {{
  padding: 28px 36px;
  border-radius: 16px;
  background: var(--primary);
  color: #fff8ee;
}}
"""
