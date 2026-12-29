#!/usr/bin/env python3
"""Objective pixel color-energy check for detail-page screens (v1.12.x, zero cloud cost).

Measures Hasler-Susstrunk Colorfulness (CF), HSV saturation mean, vivid pixel
ratio (S > 30%), muted/greyish pixel ratio (S < 12%), brightness (V), and
luminance contrast (std). Flags consecutive >=2 non-audit screens that fall
into washed-out greyish territory (CF < 26 and muted_pct > 65%).

Requires Pillow + numpy (already present in typical rendering environments).
Purely additive — does not modify any v1.11.x scripts or workflows.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image


def measure_image(path: Path) -> dict[str, Any]:
    with Image.open(path) as raw:
        w, h = raw.size
        thumb_w = 256
        thumb_h = max(1, round(h * thumb_w / max(1, w)))
        im = raw.convert("RGB").resize((thumb_w, thumb_h), Image.Resampling.BILINEAR)
    arr = np.array(im, dtype=np.float32)
    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
    rg = np.abs(r - g)
    yb = np.abs(0.5 * (r + g) - b)
    cf = float(np.sqrt(rg.std() ** 2 + yb.std() ** 2) + 0.3 * np.sqrt(rg.mean() ** 2 + yb.mean() ** 2))
    hsv = np.array(im.convert("HSV"), dtype=np.float32)
    sat = hsv[:, :, 1] / 255.0
    val = hsv[:, :, 2] / 255.0
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    return {
        "file": path.name,
        "sat_mean": round(float(sat.mean() * 100), 1),
        "vivid_pct": round(float((sat > 0.30).mean() * 100), 1),
        "muted_pct": round(float((sat < 0.12).mean() * 100), 1),
        "val_mean": round(float(val.mean() * 100), 1),
        "contrast": round(float(lum.std()), 1),
        "colorfulness": round(cf, 1),
    }


def list_images(folder: Path) -> list[Path]:
    exts = {".png", ".jpg", ".jpeg", ".webp"}
    return sorted(p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in exts)


def summarize(rows: list[dict[str, Any]]) -> dict[str, float]:
    if not rows:
        return {}
    keys = ("sat_mean", "vivid_pct", "muted_pct", "val_mean", "contrast", "colorfulness")
    return {k: round(sum(float(r[k]) for r in rows) / len(rows), 1) for k in keys}


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--screens-dir", type=Path, required=True, help="Directory of exported detail-page screens.")
    parser.add_argument("--ref-dir", type=Path, default=None, help="Optional benchmark slice directory to compare averages.")
    parser.add_argument("--cf-min", type=float, default=26.0, help="Low colorfulness threshold (default: 26.0).")
    parser.add_argument("--muted-max", type=float, default=65.0, help="High greyish/muted pixel threshold %% (default: 65.0).")
    parser.add_argument("--audit-skip", type=str, default="09,audit,trust,back", help="Comma-separated substrings to exempt audit screen.")
    args = parser.parse_args()

    if not args.screens_dir.is_dir():
        print(json.dumps({"passed": False, "error": f"screens dir not found: {args.screens_dir}"}, ensure_ascii=False, indent=2))
        return 1

    skip_tokens = [t.strip().lower() for t in args.audit_skip.split(",") if t.strip()]
    rows = [measure_image(p) for p in list_images(args.screens_dir)]
    warnings: list[str] = []
    streak = 0
    bad_screens: list[str] = []
    for row in rows:
        is_audit = any(tok in row["file"].lower() for tok in skip_tokens)
        row["is_audit"] = is_audit
        is_grey = (not is_audit) and (row["colorfulness"] < args.cf_min) and (row["muted_pct"] > args.muted_max)
        row["grey_flag"] = is_grey
        if is_grey:
            bad_screens.append(row["file"])
            streak += 1
            if streak >= 2:
                warnings.append(f"连续 {streak} 屏偏灰寡淡（至 {row['file']}：CF={row['colorfulness']}, muted={row['muted_pct']}%）")
        else:
            streak = 0

    avg = summarize(rows)
    ref_avg: dict[str, float] | None = None
    if args.ref_dir and args.ref_dir.is_dir():
        ref_rows = [measure_image(p) for p in list_images(args.ref_dir)]
        ref_avg = summarize(ref_rows)
        if ref_avg and avg.get("colorfulness", 0) < ref_avg.get("colorfulness", 0) * 0.78:
            warnings.append(
                f"整体鲜活分低于标杆均值 78%（本品 CF={avg['colorfulness']} vs 标杆 CF={ref_avg['colorfulness']}）"
            )

    passed = not warnings
    out = {
        "passed": passed,
        "screens_dir": str(args.screens_dir),
        "thresholds": {"cf_min": args.cf_min, "muted_max": args.muted_max},
        "average": avg,
        "benchmark_average": ref_avg,
        "grey_flagged_screens": bad_screens,
        "warnings": warnings,
        "screens": rows,
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
