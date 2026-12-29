#!/usr/bin/env python3
"""Deterministic HTML/CSS + Playwright renderer for detail-page screens."""
from __future__ import annotations

import argparse
import base64
from html import escape, unescape
import hashlib
import json
import math
import mimetypes
import re
import shutil
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

_SCRIPT_DIR = str(Path(__file__).resolve().parent)
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

from design_system import design_system_css, resolve_font_paths

_FORBIDDEN_TAG_RE = re.compile(r"<\s*(?:iframe|object)\b", re.IGNORECASE)
_URL_ATTR_RE = re.compile(
    r"""\b(src|srcset|href|xlink:href|data|poster)\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+))""",
    re.IGNORECASE,
)
_CSS_URL_RE = re.compile(
    r"""url\s*\(\s*(?:"([^"]*)"|'([^']*)'|([^)]*))\s*\)""",
    re.IGNORECASE,
)
_CSS_IMPORT_RE = re.compile(
    r"""@import\s+(?:url\s*\(\s*)?(?:"([^"]*)"|'([^']*)'|([^\s;)]+))""",
    re.IGNORECASE,
)
_DISALLOWED_SCHEME_RE = re.compile(r"^\s*(?:https?:|file:|//)", re.IGNORECASE)
_ASSET_PLACEHOLDER_RE = re.compile(r"\{\{\s*asset:([^{}\s]+)\s*\}\}")
_FILE_PLACEHOLDER_RE = re.compile(r"\{\{\s*file:([^{}]+?)\s*\}\}")
_HEAD_CLOSE_RE = re.compile(r"</head>", re.IGNORECASE)


def _scan_disallowed_external_refs(raw_html: str) -> None:
    decoded = unescape(raw_html)
    for text in (raw_html, decoded):
        if _FORBIDDEN_TAG_RE.search(text):
            raise ValueError("custom html must not contain <iframe> or <object> tags")
        for match in _URL_ATTR_RE.finditer(text):
            attr = match.group(1).lower()
            val = next(g for g in match.groups()[1:] if g is not None).strip()
            if attr == "srcset":
                candidates = [part.strip().split()[0] for part in val.split(",") if part.strip()]
            else:
                candidates = [val]
            for item in candidates:
                if _DISALLOWED_SCHEME_RE.match(item):
                    raise ValueError("custom html must use {{asset:...}} or {{file:...}} placeholders, not external/file URLs")
        for match in _CSS_URL_RE.finditer(text):
            val = next(g for g in match.groups() if g is not None).strip()
            if _DISALLOWED_SCHEME_RE.match(val):
                raise ValueError("custom html must use {{asset:...}} or {{file:...}} placeholders, not external/file URLs")
        for match in _CSS_IMPORT_RE.finditer(text):
            val = next(g for g in match.groups() if g is not None).strip()
            if _DISALLOWED_SCHEME_RE.match(val):
                raise ValueError("custom html must use {{asset:...}} or {{file:...}} placeholders, not external/file URLs")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def safe_path(root: Path, value: str) -> Path:
    path = (root / value).resolve()
    if root.resolve() not in path.parents and path != root.resolve():
        raise ValueError(f"asset path escapes project root: {value}")
    if not path.is_file():
        raise FileNotFoundError(value)
    return path


def asset_uri(path: Path) -> str:
    mime = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    return f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode("ascii")


def validate_assets(root: Path, spec: dict) -> None:
    assets = spec.get("assets", {})
    front = assets.get("box_front")
    if front:
        safe_path(root, front)
    needs_back = any(
        image.get("role") == "back_label"
        for screen in spec.get("screens", [])
        for image in screen.get("images", [])
    )
    back = assets.get("back_label")
    if needs_back and not back:
        raise ValueError("back_label asset is required by render-spec")
    if back:
        back_path = safe_path(root, back)
        if front and sha256(back_path) == sha256(safe_path(root, front)):
            raise ValueError("back_label must not reuse box_front")
    for screen in spec.get("screens", []):
        for image in screen.get("images", []):
            path = safe_path(root, image["path"])
            if image.get("role") == "back_label" and front and sha256(path) == sha256(safe_path(root, front)):
                raise ValueError(f"{screen.get('id')}: back_label reuses box_front")


def css(theme: dict) -> str:
    ds_css = design_system_css(theme)
    return ds_css + """
    .screen { min-height:640px; }
    .bg { position:absolute; inset:0; width:100%; height:100%; object-fit:cover; z-index:0; }
    .scrim { position:absolute; inset:0; background:linear-gradient(#fff6e9,#fff6e9ed 25%,transparent 65%); }
    .content { position:relative; padding:68px; min-height:720px; white-space:pre-line; }
    .title { font-family:var(--font-serif); font-size:68px; line-height:1.2; font-weight:700; text-wrap:balance; }
    .subtitle { margin-top:20px; font-size:26px; line-height:1.5; font-weight:500; }
    .module { margin-top:22px; font-size:24px; line-height:1.5; font-weight:500; }
    .module p { margin:0; }
    .caption { margin-top:24px; font-size:16px; line-height:1.45; font-weight:500; opacity:0.88; }
    .visuals { display:flex; align-items:end; justify-content:center; gap:32px; margin-top:36px; }
    .product { display:block; max-width:46%; max-height:540px; object-fit:contain; filter:drop-shadow(5px 14px 12px #49100238); }
    .hero,.closeup,.scene,.metrics { color:#fff7e5; }
    .hero .caption,.formula .caption,.metrics .caption,.scene .caption,.portable .caption { font-size:16px; font-weight:500; color:#ffe7af; }
    .hero .content { min-height:1360px; }
    .hero .scrim { background:linear-gradient(155deg,#45050dfc 3%,#540914f5 26%,transparent 54%),linear-gradient(0deg,#370804ef,transparent 20%); }
    .hero .title { font-size:72px; color:#ffe5ad; }
    .hero .subtitle { font-size:26px; line-height:1.5; }
    .hero .visuals { justify-content:flex-end; margin-top:268px; }
    .hero .product { max-height:464px; }
    .hero .bg { object-position:15% center; }
    .hero .caption,.metrics .caption,.formula .caption { position:absolute; bottom:58px; left:68px; right:68px; }
    .ingredients .content,.portable .content { min-height:890px; text-align:right; }
    .ingredients .bg,.portable .bg { object-position:left bottom; height:auto; top:auto; }
    .ingredients .scrim { background:linear-gradient(260deg,#fff5e3 3%,#fff5e3fa 31%,transparent 47%),linear-gradient(#fff5e3 25%,transparent 41%); }
    .ingredients .caption { position:absolute; right:68px; bottom:70px; text-align:right; }
    .ingredients .subtitle { font-size:26px; line-height:1.55; }
    .formula .content { min-height:1310px; }
    .formula .title { font-size:66px; }
    .formula .scrim { background:linear-gradient(#ffe7cc 12%,#ffe7cce6 24%,transparent 40%,transparent 78%,#4b0914 96%); }
    .formula .visuals { justify-content:flex-start; margin-top:204px; }
    .formula .product { max-width:34%; }
    .formula .caption { color:#fff3cf; }
    .metrics .content { min-height:1000px; padding-bottom:158px; text-align:right; }
    .metrics .bg { object-position:left; }
    .metrics .scrim { background:linear-gradient(270deg,#580818 0%,#580818fc 40%,transparent 66%),linear-gradient(#580818ee,transparent 32%,transparent 76%,#520814 98%); }
    .metrics .subtitle { font-size:26px; }
    .metrics .title { font-size:64px; }
    .metrics .module { margin-top:24px; font-size:26px; }
    .module strong { display:block; color:var(--accent); font-size:1.12em; font-weight:700; }
    .metrics strong { color:#ffdf9e; font-size:40px; }
    .portable .scrim { background:linear-gradient(#fff5e3 28%,transparent 52%),linear-gradient(transparent 71%,#3c1008fc 95%); }
    .portable .caption { color:white; }
    .portable .visuals { justify-content:flex-start; margin:64px 0 0 100px; }
    .portable .product { max-height:418px; transform:none; filter:drop-shadow(0 6px 6px rgba(56,16,6,0.34)) drop-shadow(0 20px 26px rgba(56,16,6,0.22)); }
    .closeup .content,.scene .content { padding-top:540px; }
    .closeup .scrim,.scene .scrim { background:linear-gradient(transparent 35%,#480813e8 57%,#480813 100%); }
    .closeup .title { color:#ffe0a3; font-size:68px; }
    .scene .content { text-align:center; }
    .scene .bg { object-position:center top; }
    .action .content { padding:0 0 68px; background:transparent; }
    .action .scrim { z-index:1; pointer-events:none; background:linear-gradient(180deg, rgba(255,246,233,0.92) 0%, rgba(255,246,233,0.68) 28%, rgba(255,246,233,0) 56%); }
    .action .visuals { position:relative; z-index:0; margin:0; }
    .action .product { width:100%; max-width:none; max-height:none; filter:none; }
    .action .title,.action .subtitle { position:absolute; left:6%; width:48%; z-index:2; }
    .action .title { top:7%; font-size:60px; }
    .action .subtitle { top:23%; font-size:26px; margin:0; }
    .action .module { position:relative; z-index:2; padding:0 6%; }
    .action .caption { position:relative; z-index:2; margin:0 6%; padding:26px 0; text-align:center; background:var(--base); }
    .desk .content { min-height:960px; }
    .desk .scrim { background:linear-gradient(#fff6e9 0%,#fff6e9f5 25%,transparent 52%),linear-gradient(transparent 76%,#fff5e3 99%); }
    .desk .visuals { justify-content:flex-end; margin:225px 128px 0 0; }
    .desk .product { max-height:365px; transform:none; filter:drop-shadow(0 6px 6px rgba(56,16,6,0.34)) drop-shadow(0 20px 26px rgba(56,16,6,0.22)); }
    .label .scrim { background:linear-gradient(110deg,#ffe9cfc9,#fff6e8 54%); }
    .label .visuals { float:none; width:100%; margin:36px 0 28px; justify-content:center; }
    .label .product { width:92%; max-width:92%; max-height:none; }
    .label .module { margin-top:24px; font-size:24px; }
    .label .caption { margin-top:24px; }
    """


def render_html(root: Path, output: Path, screen: dict, theme: dict) -> tuple[str, dict]:
    screen_id = screen["id"]
    bg = screen.get("background")
    bg_html = f'<img class="bg" src="{asset_uri(safe_path(root, bg))}" />' if bg else ""
    layout = screen.get("layout", "standard")
    if layout not in ("standard", "hero", "ingredients", "formula", "metrics", "portable", "closeup", "scene", "desk", "label", "action"):
        raise ValueError(f"unsupported layout: {layout}")
    html = f"<!doctype html><html><head><meta charset='utf-8'><style>{css(theme)}</style></head><body>"
    html += f'<section class="screen {layout}" id="{escape(screen_id)}">{bg_html}<div class="scrim"></div><div class="content">'
    for key in ("title", "subtitle"):
        if screen.get(key):
            html += f'<div class="{key}" id="{key}">{escape(screen[key])}</div>'
    images = []
    for item in screen.get("images", []):
        path = safe_path(root, item["path"])
        images.append(f'<img class="product" data-role="{escape(item.get("role", "image"))}" src="{asset_uri(path)}" />')
    if images:
        html += '<div class="visuals">' + "".join(images) + '</div>'
    for index, item in enumerate(screen.get("modules", []), 1):
        text = item.get("text", "")
        label = item.get("label", "")
        if not label and text == screen.get("subtitle"):
            continue
        html += f'<div class="module" id="module-{index}">'
        if label:
            html += f'<strong>{escape(label)}</strong>'
        html += f'<p>{escape(text)}</p></div>'
    if screen.get("caption"):
        html += f'<div class="caption" id="caption">{escape(screen["caption"])}</div>'
    html += "</div></section></body></html>"
    html_path = output / "_html" / f"{screen_id}.html"
    html_path.parent.mkdir(parents=True, exist_ok=True)
    html_path.write_text(html, encoding="utf-8")
    return html, {"screen_id": screen_id, "html": html_path}


def resolve_custom_html(root: Path, screen: dict, assets: dict, theme: dict) -> str:
    html_path = safe_path(root, screen["html_file"])
    raw_html = html_path.read_text(encoding="utf-8")
    _scan_disallowed_external_refs(raw_html)

    front = assets.get("box_front")
    front_hash = sha256(safe_path(root, front)) if front else None

    def _replace_asset(match: re.Match[str]) -> str:
        role = match.group(1).strip()
        if role not in assets or not assets[role]:
            raise ValueError(f"{screen.get('id')}: unknown asset role '{role}'")
        asset_path = safe_path(root, assets[role])
        if role == "back_label" and front_hash is not None and sha256(asset_path) == front_hash:
            raise ValueError(f"{screen.get('id')}: back_label reuses box_front")
        return asset_uri(asset_path)

    def _replace_file(match: re.Match[str]) -> str:
        rel_path = match.group(1).strip()
        file_path = safe_path(root, rel_path)
        return asset_uri(file_path)

    parts = re.split(r"(<!--.*?-->)", raw_html, flags=re.DOTALL)
    for idx in range(0, len(parts), 2):
        segment = _ASSET_PLACEHOLDER_RE.sub(_replace_asset, parts[idx])
        parts[idx] = _FILE_PLACEHOLDER_RE.sub(_replace_file, segment)
    resolved = "".join(parts)

    ds_css = design_system_css(theme)
    if "/* DESIGN_SYSTEM */" in resolved:
        resolved = resolved.replace("/* DESIGN_SYSTEM */", ds_css, 1)
    elif _HEAD_CLOSE_RE.search(resolved):
        resolved = _HEAD_CLOSE_RE.sub(lambda _: f"<style>{ds_css}</style></head>", resolved, count=1)
    else:
        resolved = f"<style>{ds_css}</style>\n" + resolved
    return resolved


def render(spec_path: Path, only: set[str] | None = None) -> dict:
    root = spec_path.parent.resolve()
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    output = (root / spec.get("output_dir", ".")).resolve()
    screens_dir = output / "screens"
    screens_dir.mkdir(parents=True, exist_ok=True)
    validate_assets(root, spec)
    all_screens = spec.get("screens", [])
    selected = [s for s in all_screens if not only or s["id"] in only]
    geometry_path = output / "geometry.json"
    geometry = json.loads(geometry_path.read_text(encoding="utf-8")) if (only and geometry_path.exists()) else {"screens": {}}
    screen_map = {}
    allowed_font_uris = {p.resolve().as_uri() for p in resolve_font_paths() if p is not None}
    active_html_uri: dict[str, str | None] = {"uri": None}
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1024, "height": 800}, device_scale_factor=1)

        def _offline_route(route) -> None:
            url = route.request.url
            if url.startswith("data:"):
                route.continue_()
            elif url.startswith("file:"):
                if url == active_html_uri["uri"] or url in allowed_font_uris:
                    route.continue_()
                else:
                    route.abort()
            else:
                route.abort()

        page.route("**/*", _offline_route)
        for screen in selected:
            is_custom = bool(screen.get("html_file"))
            if is_custom:
                html = resolve_custom_html(root, screen, spec.get("assets", {}), spec.get("theme", {}))
                html_path = output / "_html" / f"{screen['id']}.html"
                html_path.parent.mkdir(parents=True, exist_ok=True)
                html_path.write_text(html, encoding="utf-8")
            else:
                _, meta = render_html(root, output, screen, spec.get("theme", {}))
                html_path = meta["html"]
            html_uri = html_path.resolve().as_uri()
            active_html_uri["uri"] = html_uri
            page.goto(html_uri, wait_until="load")
            page.evaluate("document.fonts && document.fonts.ready")
            page.wait_for_load_state("networkidle")
            locator = page.locator(".screen, .canvas").first
            box = locator.bounding_box()
            if not box:
                raise RuntimeError(f"cannot measure {screen['id']}")
            module_boxes = []
            for idx, module in enumerate(page.locator(".module, [data-module]").all(), 1):
                mb = module.bounding_box()
                if mb and mb["width"] > 0 and mb["height"] > 0:
                    mid = module.get_attribute("id") or module.get_attribute("data-module") or f"module-{idx}"
                    module_boxes.append({"id": mid, "bbox": [mb["x"], mb["y"], mb["x"] + mb["width"], mb["y"] + mb["height"]]})
            text_boxes = page.locator(
                '.title,.subtitle,.module strong,.module p,.caption,'
                '[data-role="title"],[data-role="heading"],[data-role="subtitle"],'
                '[data-role="body"],[data-role="caption"],[data-role="footnote"]'
            ).evaluate_all("""
                nodes => {
                    const isVisible = el => {
                        const rect = el.getBoundingClientRect();
                        if (rect.width <= 0 || rect.height <= 0) return false;
                        let cur = el;
                        while (cur && cur.nodeType === 1) {
                            const st = getComputedStyle(cur);
                            if (st.display === 'none' || st.visibility === 'hidden' || parseFloat(st.opacity) === 0) {
                                return false;
                            }
                            cur = cur.parentElement;
                        }
                        return true;
                    };
                    return nodes.map((el,i) => {
                        if (!isVisible(el)) return null;
                        const rect = el.getBoundingClientRect();
                        const box = r => [r.left,r.top,r.right,r.bottom];
                        const range = document.createRange();
                        range.selectNodeContents(el);
                        const mod = el.closest('.module, [data-module]');
                        return {id:el.id || 'body-'+i, role:el.dataset.role || el.id || 'body',
                            module_id:mod ? (mod.id || mod.getAttribute('data-module') || null) : null,
                            font_px:parseFloat(getComputedStyle(el).fontSize),
                            bbox:box(rect),
                            line_boxes:Array.from(range.getClientRects()).filter(r=>r.width>0).map(box)};
                    }).filter(Boolean);
                }""")
            if is_custom:
                title_fonts = [b["font_px"] for b in text_boxes if b["role"] in ("title", "heading")]
                body_fonts = [b["font_px"] for b in text_boxes if b["role"] in ("subtitle", "body")]
                foot_fonts = [b["font_px"] for b in text_boxes if b["role"] in ("caption", "footnote")]
                if not title_fonts:
                    raise ValueError(f"{screen['id']}: custom html missing visible title/heading text")
                if not body_fonts:
                    raise ValueError(f"{screen['id']}: custom html missing visible subtitle/body text")
                if foot_fonts and max(foot_fonts) > 22.0:
                    raise ValueError(f"{screen['id']}: footnote/caption font_px {max(foot_fonts)} exceeds 22px commercial limit")
                min_body_font = min(body_fonts)
                if not math.isfinite(min_body_font) or min_body_font <= 0:
                    raise ValueError(f"{screen['id']}: invalid body font_px {min_body_font}")
                if max(title_fonts) / min_body_font < 1.8:
                    raise ValueError(f"{screen['id']}: typography hierarchy too flat ({max(title_fonts)}/{min_body_font} < 1.8)")
            screen_name = f"{all_screens.index(screen) + 1:02d}.png"
            png = screens_dir / screen_name
            locator.screenshot(path=str(png))
            screen_map[screen["id"]] = {"png": f"screens/{screen_name}", "render_spec_index": all_screens.index(screen), "sha256": sha256(png)}
            geometry["screens"][png.name] = {"sha256": sha256(png), "module_boxes": module_boxes, "text_boxes": text_boxes}
        browser.close()
    geometry_path.write_text(json.dumps(geometry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    map_path = output / "screen-map.json"
    existing = json.loads(map_path.read_text(encoding="utf-8")) if (only and map_path.exists()) else {}
    existing.update(screen_map)
    map_path.write_text(json.dumps(existing, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"screens": len(selected), "screens_dir": str(screens_dir), "geometry": str(geometry_path), "screen_map": str(map_path)}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--spec", type=Path, required=True)
    parser.add_argument("--only-screens", nargs="*")
    args = parser.parse_args()
    print(json.dumps(render(args.spec, set(args.only_screens or [])), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

