#!/usr/bin/env python3
"""Lightweight preflight gate for detail-page plan.md (v1.12.0+, zero dependencies).

Verifies execution-loop essentials BEFORE rendering images:
1. Packaging color sampling (explicit hex color values like #C9687B).
2. Real benchmark case-card citation (cases/0XX or 0XX-... existing on disk).
3. Human-in-scene planning (at least 1-2 explicit person/back/side/hand scenes).
4. Evidence-to-footnote & anti-cold-PPT proportion declaration.
5. (With --strict-route or --category) Category-contract enforcement via
   references/category-contracts.json:
   - Blocks forbidden cross-category playbook citations.
   - Verifies required category evidence slots exist in plan.md.
   - Rejects thin stub case cards (missing structure/screen-order/waveform).
   - Outputs category-specific blind_review_questions for the independent reviewer.

Purely backward-compatible with v1.11.x / v1.12.0 CLI flags.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

HEX_COLOR_RE = re.compile(r"#[0-9A-Fa-f]{6}\b")
NON_CASE_NUM_RE = re.compile(
    r"(?i)\b(?:rgb|rgba|hsl|hsla)\s*\([^)]*\)"
    r"|#[0-9A-Fa-f]{3,8}\b"
    r"|\b0x[0-9A-Fa-f]+\b"
    r"|\d+\.\d+"
)
CASE_REF_RE = re.compile(
    r"(?:cases/|案例库[^\n]{0,12}|案例\s*|(?<![#0-9A-Fa-f]))"
    r"(0\d{2})(?![0-9A-Za-z])"
)
HUMAN_SCENE_RE = re.compile(r"(?:真人|人物|女生|女性|男性|背影|侧影|半身|闭眼|轻抚|手部|端起|拉开|划火柴|抱毛巾|情绪镜头|人出镜)")
FOOTNOTE_RE = re.compile(r"(?:脚注|资料边界|收口区|核对屏|≤\s*1|70%|≥\s*70%|报告原图|证据)")
WAVEFORM_RE = re.compile(r"(?:视觉能量波形|波形|明暗交替|暗调高光|视觉峰值|高饱和冲击)")
ARCHETYPE_RE = re.compile(r"(?:视觉锤|出镜率|本尊|标尺|倾倒|篮中|口诀)")
SIGNAL_RE = re.compile(r"(?:包装\s*3\s*信号|三信号|容器材质|图形字体|底色彩度)")
MOTIF_RE = re.compile(r"(?:命中母题|视觉母题|Archetype|子赛道)")
ANTI_MOTIF_RE = re.compile(r"(?:排除母题|冲突母题|明确排除|Anti-Archetype|反向风格)")
SCREEN_LINE_RE = re.compile(r"^\s*\|\s*(?:P|S)\d+[^\n|]*\|.*$", re.MULTILINE)
PLAYBOOK_REF_RE = re.compile(r"(?:references/)?([a-z0-9-]+-playbook\.md)")


def find_default_cases_dir(plan_path: Path) -> Path | None:
    skill_root = Path(__file__).resolve().parents[1]
    candidates: list[Path] = []
    for parent in [plan_path.resolve().parent, *plan_path.resolve().parents, skill_root.parent]:
        candidates.extend(
            (
                parent / "爆款详情页案例库" / "cases",
                parent / "shared" / "爆款详情页案例库" / "cases",
            )
        )
    seen: set[Path] = set()
    for candidate in candidates:
        candidate = candidate.resolve()
        if candidate in seen:
            continue
        seen.add(candidate)
        if candidate.is_dir():
            return candidate
    return None


def load_category_contracts(contracts_path: Path | None = None) -> dict[str, Any]:
    path = contracts_path or (Path(__file__).resolve().parent.parent / "references" / "category-contracts.json")
    if not path.is_file():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def detect_category(text: str, contracts: dict[str, Any], explicit: str | None) -> tuple[str | None, dict[str, Any] | None]:
    cats = contracts.get("categories") or {}
    if explicit:
        if explicit in cats:
            return explicit, cats[explicit]
        return explicit, None
    # Prefer the 品类价值轴 line when present, fall back to top 1800 chars if 0 hits
    axis_match = re.search(r"品类价值轴[^\n]*", text)
    candidates = [axis_match.group(0), text[:1800]] if axis_match else [text[:1800]]
    for target_text in candidates:
        best_id: str | None = None
        best_score = 0
        for cid, spec in cats.items():
            score = sum(1 for kw in spec.get("keywords", []) if kw in target_text)
            if score > best_score:
                best_score = score
                best_id = cid
        if best_id and best_score > 0:
            return best_id, cats[best_id]
    return None, None


def resolve_case_files(case_ids: list[str], cases_dir: Path | None) -> tuple[list[str], list[str], list[str]]:
    if not cases_dir or not cases_dir.is_dir():
        return [], list(case_ids), []
    found: list[str] = []
    missing: list[str] = []
    thin_stubs: list[str] = []
    all_files = list(cases_dir.glob("*.md"))
    for cid in case_ids:
        matches = [p for p in all_files if p.name.startswith(f"{cid}-")]
        if not matches:
            missing.append(cid)
            continue
        found.append(cid)
        content = matches[0].read_text(encoding="utf-8", errors="ignore")
        has_struct = bool(re.search(r"(?:屏序|学习指标|说服链)", content))
        has_wave = bool(re.search(r"(?:视觉能量波形|可复用句式|严禁迁移)", content))
        if len(content) < 450 or not (has_struct and has_wave):
            thin_stubs.append(cid)
    return found, missing, thin_stubs


def check_plan(
    plan_path: Path,
    cases_dir: Path | None = None,
    require_cases: bool = True,
    strict_route: bool = False,
    category: str | None = None,
    contracts_path: Path | None = None,
) -> dict[str, Any]:
    text = plan_path.read_text(encoding="utf-8")
    errors: list[str] = []
    warnings: list[str] = []

    hex_colors = sorted(set(m.upper() for m in HEX_COLOR_RE.findall(text)))
    if not hex_colors:
        errors.append("缺少实拍包装采样色板（未检出 #RRGGBB 六位色值）")
    elif len(hex_colors) < 2:
        warnings.append(f"仅检出 {len(hex_colors)} 个色值，建议写明「底调 + 主识别色」")

    case_scan_text = NON_CASE_NUM_RE.sub(" ", text)
    raw_case_ids = sorted(set(CASE_REF_RE.findall(case_scan_text)))
    resolved_dir = cases_dir or find_default_cases_dir(plan_path)
    if resolved_dir is not None and not resolved_dir.is_dir():
        resolved_dir = None
    found_cases, missing_cases, thin_stubs = resolve_case_files(raw_case_ids, resolved_dir)
    if require_cases and not raw_case_ids:
        errors.append("plan.md 未显式引用任何案例卡编号（如 016 / 017 / 018）")
    elif raw_case_ids and not resolved_dir:
        errors.append("未找到爆款详情页案例库，无法验证案例卡引用（请提供 --cases-dir 或按安装说明放置同级案例库）")
    if missing_cases and resolved_dir:
        errors.append(f"引用的案例卡在案例库中不存在: {', '.join(missing_cases)}")

    screen_rows = SCREEN_LINE_RE.findall(text)
    human_screen_rows = [r for r in screen_rows if HUMAN_SCENE_RE.search(r)]
    human_hits_all = sorted(set(HUMAN_SCENE_RE.findall(text)))
    if not human_hits_all:
        errors.append("未规划任何真人在场或手部交互场景（需至少 1–2 屏自然人物状态 + 1 屏手部动作）")
    elif screen_rows and len(human_screen_rows) < 1:
        warnings.append("文案提及人物/手部，但分屏表未明确标注落在哪一屏")

    footnote_hits = sorted(set(FOOTNOTE_RE.findall(text)))
    if not footnote_hits:
        errors.append("未声明证据/脚注归位或反冷 PPT 配比（如 ≥70% 摄影 / 核对屏 / 脚注）")

    if not re.search(r"1\s*统一|单一.*世界观|主识别色", text):
        warnings.append("建议显式写明「单一摄影世界观 / 1 主识别色」防止多色糖果字与跨品串色")

    waveform_hits = sorted(set(WAVEFORM_RE.findall(text)))
    archetype_hits = sorted(set(ARCHETYPE_RE.findall(text)))
    if not waveform_hits:
        warnings.append("建议补充「视觉能量波形」（明暗/高饱和冲击/暗调高光），防止全套平光审美疲劳")
    if not archetype_hits:
        warnings.append("建议补充「产品本尊出镜率 & 核心视觉锤原型」（如标尺/倾倒/篮中瓶/口诀链）")

    signal_hits = sorted(set(SIGNAL_RE.findall(text)))
    motif_hits = sorted(set(MOTIF_RE.findall(text)))
    anti_motif_hits = sorted(set(ANTI_MOTIF_RE.findall(text)))
    route_missing: list[str] = []
    if not signal_hits:
        route_missing.append("包装 3 信号（容器/图形字体/底色彩度）")
    if not motif_hits:
        route_missing.append("命中视觉母题")
    if not anti_motif_hits:
        route_missing.append("明确排除的冲突母题")
    if route_missing:
        msg = "三轴风格路由未补齐（无法识别品类/母题时请先问用户）：" + "、".join(route_missing)
        if strict_route:
            errors.append(msg)
        else:
            warnings.append(msg)

    # Category-contract checks (activated by --strict-route or explicit --category)
    contracts = load_category_contracts(contracts_path)
    detected_cat, cat_spec = detect_category(text, contracts, category)
    playbooks_cited = sorted(set(PLAYBOOK_REF_RE.findall(text)))
    missing_slots: list[str] = []
    forbidden_hits: list[str] = []
    blind_questions: list[str] = []
    max_proof_screens: int | None = None

    enforce_contract = bool(strict_route or category)
    if category and cat_spec is None:
        errors.append(f"未知品类契约 ID: {category}（请先在 references/category-contracts.json 登记）")
    elif cat_spec is not None:
        max_proof_screens = cat_spec.get("max_proof_screens")
        blind_questions = list(cat_spec.get("blind_review_questions", []))
        forbidden_names = {Path(p).name for p in cat_spec.get("forbidden_playbooks", [])}
        forbidden_hits = sorted(p for p in playbooks_cited if p in forbidden_names)
        if forbidden_hits:
            msg = f"跨品类错引知识卡（{detected_cat} 禁止引用 {', '.join(forbidden_hits)}；应使用 {cat_spec.get('playbook')}）"
            (errors if enforce_contract else warnings).append(msg)

        for slot in cat_spec.get("evidence_slots", []):
            if not re.search(slot["pattern"], text):
                missing_slots.append(slot["name"])
        if missing_slots:
            msg = f"品类契约 [{detected_cat}] 缺少必交成交证据槽位: " + "、".join(missing_slots)
            (errors if enforce_contract else warnings).append(msg)

        if thin_stubs:
            msg = f"引用的案例卡为缩水壳卡（缺屏序表/能量波形/严禁迁移）: {', '.join(thin_stubs)}"
            (errors if enforce_contract else warnings).append(msg)
    elif enforce_contract:
        msg = "未命中任何已登记品类契约（新行业请先完成标杆学习并登记 category-contracts.json，无法识别则询问用户）"
        (errors if strict_route else warnings).append(msg)

    return {
        "passed": not errors,
        "plan_file": str(plan_path),
        "cases_dir": str(resolved_dir) if resolved_dir else None,
        "detected_category": detected_cat,
        "max_proof_screens": max_proof_screens,
        "playbooks_cited": playbooks_cited,
        "forbidden_playbooks_hit": forbidden_hits,
        "missing_evidence_slots": missing_slots,
        "thin_stub_cases": thin_stubs,
        "blind_review_questions": blind_questions,
        "hex_colors_found": hex_colors,
        "case_ids_cited": raw_case_ids,
        "case_ids_verified": found_cases,
        "case_ids_missing": missing_cases,
        "human_scene_keywords": human_hits_all,
        "human_screen_rows_count": len(human_screen_rows),
        "footnote_and_ratio_hits": footnote_hits,
        "waveform_keywords": waveform_hits,
        "visual_hammer_keywords": archetype_hits,
        "route_signals": signal_hits,
        "route_motifs": motif_hits,
        "route_anti_motifs": anti_motif_hits,
        "errors": errors,
        "warnings": warnings,
    }


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, required=True, help="Path to project plan.md")
    parser.add_argument("--cases-dir", type=Path, default=None, help="Path to 爆款详情页案例库/cases directory")
    parser.add_argument("--allow-no-case", action="store_true", help="Allow plan.md with zero case citations (e.g. cold-start niche)")
    parser.add_argument("--strict-route", action="store_true", help="Fail if 3-axis routing or category-contract checks fail")
    parser.add_argument("--category", type=str, default=None, help="Explicit category contract ID (e.g. skincare-beauty, homecare-scent)")
    parser.add_argument("--contracts", type=Path, default=None, help="Override path to category-contracts.json")
    args = parser.parse_args()

    if not args.plan.is_file():
        print(json.dumps({"passed": False, "errors": [f"plan file not found: {args.plan}"]}, ensure_ascii=False, indent=2))
        return 1

    result = check_plan(
        args.plan,
        cases_dir=args.cases_dir,
        require_cases=not args.allow_no_case,
        strict_route=args.strict_route,
        category=args.category,
        contracts_path=args.contracts,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
