#!/usr/bin/env python3
"""Objective whitespace & empty-wall gate for detail-page screens (v1.12.x, zero cloud cost).

Catches two recurring failure modes missed by layout-only checks:
1. flat_band: contiguous low-variance horizontal bands (e.g. hardcoded CSS
   height leaving a blank white/solid bottom wall between content and footnote).
2. empty_wall: contiguous low-edge-density horizontal bands (e.g. source photo
   baked with a huge featureless wall or soft shadow streak above the subject).

Requires Pillow + numpy. Purely additive — does not modify any v1.11.x scripts
or workflows.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image


def _contiguous_runs(mask: np.ndarray, min_len: int, scale_y: float = 1.0) -> list[dict[str, Any]]:
    runs: list[dict[str, Any]] = []
    start: int | None = None
    for idx, flag in enumerate(mask):
        if flag and start is None:
            start = idx
        elif not flag and start is not None:
            px = round((idx - start) * scale_y)
            if px >= min_len:
                runs.append({"y_start": round(start * scale_y), "y_end": round(idx * scale_y), "height_px": px})
            start = None
    if start is not None:
        px = round((len(mask) - start) * scale_y)
        if px >= min_len:
            runs.append({"y_start": round(start * scale_y), "y_end": round(len(mask) * scale_y), "height_px": px})
    return runs


def measure_whitespace(
    path: Path,
    flat_std_max: float = 12.0,
    flat_min_px: int = 120,
    flat_min_pct: float = 12.0,
    wall_edge_max: float = 2.0,
    wall_min_px: int = 200,
    wall_min_pct: float = 15.0,
) -> dict[str, Any]:
    with Image.open(path) as raw:
        w, h = raw.size
        arr_full = np.array(raw.convert("RGB"), dtype=np.float32)

    margin_x = min(40, max(0, w // 20))
    interior = arr_full[:, margin_x : w - margin_x, :]
    row_std = interior.std(axis=(1, 2))
    flat_threshold_px = min(flat_min_px, round(h * flat_min_pct / 100.0)) if flat_min_pct > 0 else flat_min_px
    flat_runs = _contiguous_runs(row_std < flat_std_max, max(1, flat_threshold_px), scale_y=1.0)
    # Keep only bands meeting BOTH >= flat_min_px AND >= flat_min_pct% of screen height
    flat_runs = [
        r for r in flat_runs
        if r["height_px"] >= flat_min_px and (r["height_px"] * 100.0 / max(1, h)) >= flat_min_pct
    ]
    for r in flat_runs:
        r["pct"] = round(r["height_px"] * 100.0 / max(1, h), 1)

    # Low-edge-density empty wall detector (handles soft window shadows & gradients)
    work_w = min(512, w)
    scale_y = h / max(1, round(h * work_w / max(1, w)))
    work_h = max(2, round(h / scale_y))
    with Image.open(path) as raw:
        gray = np.array(raw.convert("L").resize((work_w, work_h), Image.Resampling.BILINEAR), dtype=np.float32)
    gm = min(20, max(0, work_w // 25))
    g_int = gray[:, gm : work_w - gm]
    gx = np.abs(np.diff(g_int, axis=1))
    gy = np.abs(np.diff(g_int, axis=0))
    # Align gx/gy to (work_h - 1, cols - 1)
    edge_row = gx[:-1, :].mean(axis=1) + gy[:, :-1].mean(axis=1)
    wall_runs = _contiguous_runs(edge_row < wall_edge_max, wall_min_px, scale_y=scale_y)
    wall_runs = [r for r in wall_runs if (r["height_px"] * 100.0 / max(1, h)) >= wall_min_pct]
    for r in wall_runs:
        r["pct"] = round(r["height_px"] * 100.0 / max(1, h), 1)

    # Deduplicate wall_runs that are completely covered by an already-flagged flat_run
    extra_walls = [
        wr for wr in wall_runs
        if not any(fr["y_start"] <= wr["y_start"] + 16 and fr["y_end"] >= wr["y_end"] - 16 for fr in flat_runs)
    ]

    max_flat_px = max((r["height_px"] for r in flat_runs), default=0)
    max_wall_px = max((r["height_px"] for r in wall_runs), default=0)
    flagged = bool(flat_runs or extra_walls)
    return {
        "file": path.name,
        "width": w,
        "height": h,
        "flagged": flagged,
        "max_flat_px": max_flat_px,
        "max_wall_px": max_wall_px,
        "flat_bands": flat_runs,
        "empty_walls": extra_walls,
    }


def list_images(folder: Path) -> list[Path]:
    exts = {".png", ".jpg", ".jpeg", ".webp"}
    return sorted(p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in exts)


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--screens-dir", type=Path, required=True, help="Directory of exported detail-page screens.")
    parser.add_argument("--flat-std-max", type=float, default=12.0, help="Row RGB std threshold for flat band (default: 12.0).")
    parser.add_argument("--flat-min-px", type=int, default=120, help="Min height px to flag flat band (default: 120).")
    parser.add_argument("--flat-min-pct", type=float, default=12.0, help="Min screen height %% to flag flat band (default: 12.0).")
    parser.add_argument("--wall-edge-max", type=float, default=2.0, help="Row edge energy threshold for empty wall (default: 2.0).")
    parser.add_argument("--wall-min-px", type=int, default=200, help="Min height px to flag empty wall (default: 200).")
    parser.add_argument("--wall-min-pct", type=float, default=15.0, help="Min screen height %% to flag empty wall (default: 15.0).")
    parser.add_argument("--skip", type=str, default="", help="Optional comma-separated substrings to exempt specific screens.")
    args = parser.parse_args()

    if not args.screens_dir.is_dir():
        print(json.dumps({"passed": False, "error": f"screens dir not found: {args.screens_dir}"}, ensure_ascii=False, indent=2))
        return 1

    skip_tokens = [t.strip().lower() for t in args.skip.split(",") if t.strip()]
    results: list[dict[str, Any]] = []
    flagged_screens: list[str] = []
    warnings: list[str] = []

    for img_path in list_images(args.screens_dir):
        if any(tok in img_path.name.lower() for tok in skip_tokens):
            continue
        item = measure_whitespace(
            img_path,
            flat_std_max=args.flat_std_max,
            flat_min_px=args.flat_min_px,
            flat_min_pct=args.flat_min_pct,
            wall_edge_max=args.wall_edge_max,
            wall_min_px=args.wall_min_px,
            wall_min_pct=args.wall_min_pct,
        )
        results.append(item)
        if item["flagged"]:
            flagged_screens.append(item["file"])
            for fb in item["flat_bands"]:
                warnings.append(
                    f"{item['file']}: 纯平空白带 {fb['height_px']}px（y={fb['y_start']}..{fb['y_end']}，占屏高 {fb['pct']}%）"
                )
            for ew in item["empty_walls"]:
                warnings.append(
                    f"{item['file']}: 低纹理空墙 {ew['height_px']}px（y={ew['y_start']}..{ew['y_end']}，占屏高 {ew['pct']}%）"
                )

    out = {
        "passed": len(flagged_screens) == 0,
        "screens_dir": str(args.screens_dir),
        "thresholds": {
            "flat_std_max": args.flat_std_max,
            "flat_min_px": args.flat_min_px,
            "flat_min_pct": args.flat_min_pct,
            "wall_edge_max": args.wall_edge_max,
            "wall_min_px": args.wall_min_px,
            "wall_min_pct": args.wall_min_pct,
        },
        "flagged_screens": flagged_screens,
        "warnings": warnings,
        "screens": results,
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0 if out["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
