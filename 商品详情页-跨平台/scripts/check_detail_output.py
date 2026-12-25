#!/usr/bin/env python3
"""Offline structural checks for exported detail-page PNGs.

This tool does not OCR, verify product claims, or approve aesthetics. A passing
technical report must never be treated as authorization to publish.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw

MAX_TOTAL_PIXELS = 120_000_000
MAX_SCREEN_PIXELS = 20_000_000
NUMBERED = re.compile(r"^(\d+)(?:[-_.].+)?\.png$", re.IGNORECASE)
MANUAL = [
    "Read back exact copy, packaging facts and evidence.",
    "Check actual mobile legibility, scene anchors and product consistency.",
    "Check commercial composition, screen rhythm and seams visually.",
]


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_rgb(path: Path) -> Image.Image:
    with Image.open(path) as image:
        if image.format != "PNG":
            raise ValueError("not a decoded PNG")
        if image.width * image.height > MAX_SCREEN_PIXELS:
            raise ValueError("screen exceeds pixel limit")
        image.load()
        if image.mode in {"RGBA", "LA"} or "transparency" in image.info:
            rgba = image.convert("RGBA")
            if rgba.getchannel("A").getextrema() != (255, 255):
                raise ValueError("contains transparent pixels; flatten intentionally")
        return image.convert("RGB")


def box(value, w, h):
    if not isinstance(value, list) or len(value) != 4 or any(not isinstance(n, (int, float)) or isinstance(n, bool) for n in value):
        raise ValueError("bbox must contain four numeric coordinates")
    x0, y0, x1, y1 = value
    if not (0 <= x0 < x1 <= w and 0 <= y0 < y1 <= h):
        raise ValueError("bbox outside screen or empty")
    return x0, y0, x1, y1


def geometry_checks(path, files):
    if path is None:
        return {"status": "NOT_RUN", "reason": "no renderer/OCR bounding-box evidence supplied"}
    errors = []
    warnings = []
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        evidence = payload["screens"]
        if not isinstance(evidence, dict):
            raise ValueError("screens must be an object")
        if set(evidence) != set(files):
            errors.append("geometry filenames must match all final screens exactly")
        for name, (digest, w, h) in files.items():
            record = evidence.get(name)
            if not isinstance(record, dict):
                errors.append(f"{name}: missing geometry")
                continue
            if record.get("sha256") != digest:
                errors.append(f"{name}: geometry belongs to a different image version")
                continue
            texts = record.get("text_boxes")
            if not isinstance(texts, list) or not texts:
                errors.append(f"{name}: missing text boxes; visual inspection still required")
                continue
            def validate_item(item, name):
                if not isinstance(item, dict):
                    raise ValueError("box record must be an object")
                return box(item.get("bbox"), w, h)
            try:
                modules = {}
                for module in record.get("module_boxes", []):
                    mid = module["id"]
                    if not isinstance(mid, str) or not mid or mid in modules:
                        raise ValueError("module ids must be unique strings")
                    modules[mid] = validate_item(module, name)
                margin = w * .05
                normalized = []
                for item in texts:
                    x0, y0, x1, y1 = validate_item(item, name)
                    tid = str(item.get("id", "text"))
                    if min(x0, y0, w-x1, h-y1) < margin:
                        errors.append(f"{name}/{tid}: text outside default 5% safe margin")
                    if item.get("module_id") is not None:
                        mid = item["module_id"]
                        if mid not in modules:
                            errors.append(f"{name}/{tid}: unknown module")
                        else:
                            a,b,c,d = modules[mid]
                            if not (a <= x0 < x1 <= c and b <= y0 < y1 <= d):
                                errors.append(f"{name}/{tid}: crosses assigned module boundary")
                    for other, (a,b,c,d) in normalized:
                        if min(x1,c)>max(x0,a) and min(y1,d)>max(y0,b):
                            errors.append(f"{name}: overlapping boxes {other} and {tid}")
                    normalized.append((tid,(x0,y0,x1,y1)))
                    if item.get("role") in {"title","heading"} and item.get("line_boxes"):
                        font = item.get("font_px")
                        if not isinstance(font,(int,float)) or isinstance(font,bool) or font <= 0:
                            raise ValueError("heading line evidence requires positive font_px")
                        # Renderers may return multiple separate fragments on one line.
                        # Group by vertical center before measuring the line's extent.
                        groups=[]
                        for line in sorted((box(b,w,h) for b in item["line_boxes"]),key=lambda z:(z[1]+z[3])/2):
                            a,b,c,d=line; center=(b+d)/2
                            if groups and abs(center-groups[-1][0]) <= font*.35:
                                g=groups[-1]; g[1]=min(g[1],a); g[2]=max(g[2],c)
                            else:
                                groups.append([center,a,c])
                        if len(groups)>1:
                            for line_no,(_,a,c) in enumerate(groups,1):
                                if c-a < font*1.5:
                                    warnings.append(f"{name}/{tid}: unusually short heading line {line_no}; inspect for orphan characters")
            except (KeyError, TypeError, ValueError) as error:
                errors.append(f"{name}: {error}")
    except (OSError, ValueError, KeyError, TypeError) as error:
        errors.append(f"invalid geometry input: {error}")
    return {"status": "FAIL" if errors else "REVIEW" if warnings else "PASS", "errors": errors, "warnings": warnings, "scope": "supplied geometry only; actual pixel/text readback remains manual"}


def main() -> int:
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--screens-dir", type=Path, required=True)
    p.add_argument("--report-dir", type=Path, required=True, help="new, separate output directory")
    p.add_argument("--expected-count", type=int, required=True)
    p.add_argument("--allow-extra-pngs", action="store_true", help="ignore and list non-numbered PNGs in mixed export folders")
    p.add_argument("--width", type=int, default=1024)
    p.add_argument("--height", type=int, default=1536, help="0 permits variable heights")
    p.add_argument("--geometry-json", type=Path)
    mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--stitch", action="store_true", help="write exact vertical composition in report directory")
    mode.add_argument("--long-image", type=Path, help="verify pixel-exact vertical composition")
    mode.add_argument("--module-only", action="store_true", help="do not create a long image")
    p.add_argument("--max-long-height", type=int, default=0, help="0 means no assumed platform limit")
    args=p.parse_args()
    src=args.screens_dir.resolve()
    out=args.report_dir.resolve()
    if not src.is_dir() or args.expected_count<1 or args.width<1 or args.height<0 or args.max_long_height<0:
        p.error("invalid input directory, count or dimensions")
    if src==out or src in out.parents or out in src.parents or out.exists():
        p.error("report-dir must be a new directory outside screens-dir")
    out.mkdir(parents=True, exist_ok=False)
    errors=[]; screens=[]; entries=[]; by_name={}; seen=set(); ignored=[]
    pngs=sorted(src.iterdir(), key=lambda x:x.name)
    for path in pngs:
        if path.suffix.lower()!=".png":
            continue
        match=NUMBERED.fullmatch(path.name)
        if not match:
            if args.allow_extra_pngs and path.is_file():
                ignored.append(path.name)
            else:
                errors.append(f"unnumbered or invalid screen: {path.name}")
            continue
        if not path.is_file():
            errors.append(f"invalid screen: {path.name}")
            continue
        entries.append((int(match[1]),path))
    entries.sort(key=lambda item:item[0])
    if [i for i,_ in entries]!=list(range(1,args.expected_count+1)):
        errors.append("screen numbering/count must be exactly 1 through expected-count")
    total=0
    for idx,path in entries:
        try:
            image=read_rgb(path); w,h=image.size
            if w!=args.width or (args.height and h!=args.height):
                errors.append(f"{path.name}: unexpected dimensions {w}x{h}")
            total+=w*h
            pixel_sha=hashlib.sha256(image.tobytes()).hexdigest()
            pix_sig=(w,h,pixel_sha)
            if pix_sig in seen:
                errors.append(f"{path.name}: exact duplicate screen pixels")
            seen.add(pix_sig)
            digest=sha(path); by_name[path.name]=(digest,w,h)
            thumb=image.resize((360,max(1,round(h*360/w))),Image.Resampling.LANCZOS)
            thumb_path=out/f"{idx:02d}-mobile.png"
            if thumb_path.exists():
                errors.append(f"{path.name}: duplicate number, mobile preview not overwritten")
            else:
                thumb.save(thumb_path)
            screens.append({"name":path.name,"sha256":digest,"width":w,"height":h,"mobile_preview":thumb_path.name})
        except (OSError, ValueError, Image.DecompressionBombError) as error:
            errors.append(f"{path.name}: {error}")
    long_result={"status":"NOT_APPLICABLE" if args.module_only else "NOT_RUN"}
    if not args.module_only and not errors:
        width=args.width; height=sum(s["height"] for s in screens)
        if total>MAX_TOTAL_PIXELS or (args.max_long_height and height>args.max_long_height):
            errors.append("long image exceeds configured limit; split at screen boundaries instead")
            long_result={"status":"FAIL","width":width,"height":height}
        else:
            try:
                if args.stitch:
                    canvas=Image.new("RGB",(width,height))
                    offset=0
                    for _,path in entries:
                        im=read_rgb(path); canvas.paste(im,(0,offset)); offset+=im.height
                    long_path=out/"final-long.png"; canvas.save(long_path); assert offset==height
                else:
                    long_path=args.long_image
                with Image.open(long_path) as combined:
                    if combined.format!="PNG" or combined.size!=(width,height):
                        raise ValueError("long PNG dimensions or format differ from screens")
                    if combined.mode in {"RGBA","LA"} or "transparency" in combined.info:
                        if combined.convert("RGBA").getchannel("A").getextrema() != (255,255):
                            raise ValueError("long PNG contains transparency")
                    combined=combined.convert("RGB"); offset=0
                    for _,path in entries:
                        im=read_rgb(path); crop=combined.crop((0,offset,width,offset+im.height))
                        if ImageChops.difference(im,crop).getbbox() is not None:
                            raise ValueError(f"long PNG pixels differ from {path.name}")
                        offset+=im.height
                long_result={"status":"PASS","width":width,"height":height,"sha256":sha(long_path)}
            except (OSError, ValueError, Image.DecompressionBombError) as error:
                errors.append(str(error)); long_result={"status":"FAIL"}
    if screens:
        cell_w, cell_h, cols = 200, 300, 3
        overview = Image.new("RGB", (cols*cell_w, ((len(screens)+cols-1)//cols)*cell_h), "white")
        draw = ImageDraw.Draw(overview)
        for n, record in enumerate(screens):
            with Image.open(out/record["mobile_preview"]) as preview:
                tile=preview.convert("RGB")
                tile.thumbnail((180,270), Image.Resampling.LANCZOS)
                x=(n%cols)*cell_w+(cell_w-tile.width)//2
                y=(n//cols)*cell_h+5
                overview.paste(tile,(x,y))
                draw.text(((n%cols)*cell_w+10,(n//cols)*cell_h+280),f"Screen {n+1:02d}",fill="black")
        overview.save(out/"overview.png")
    geometry=geometry_checks(args.geometry_json,by_name)
    if geometry["status"]=="FAIL":
        errors.extend(geometry["errors"])
    report={"technical_status":"FAIL" if errors else "PASS",
            "delivery_status":"PENDING_MANUAL_READBACK","screens":screens,
            "geometry":geometry,"long_image":long_result,"errors":errors,"ignored_nonnumeric_pngs":ignored,
            "manual_checks_required":MANUAL}
    (out/"layout-check.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    review={"long_image":long_result,"overview": "overview.png" if screens else None,
            "visual_readback":"NOT_RUN","browser_review":"NOT_RUN",
            "delivery_status":"PENDING_MANUAL_READBACK","manual_checks_required":MANUAL}
    (out/"review-check.json").write_text(json.dumps(review,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(report,ensure_ascii=False,indent=2))
    return 1 if errors else 0


if __name__=="__main__":
    raise SystemExit(main())
