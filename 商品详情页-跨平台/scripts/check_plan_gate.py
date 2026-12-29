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
from html import unescape
import json
import re
import struct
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

BUSINESS_REQUIRED = {
    "product_identity": ["name", "sku", "unprepared_form", "prepared_form", "evidence_sources", "required_assets"],
    "commercial_proposition": ["audience", "use_moment", "choice_reason", "visible_difference"],
}


def read_image_dimensions(path: Path) -> tuple[int, int] | None:
    """Read common raster dimensions without adding an imaging dependency."""
    try:
        data = path.read_bytes()
    except OSError:
        return None
    if data.startswith(b"\x89PNG\r\n\x1a\n") and len(data) >= 24:
        return struct.unpack(">II", data[16:24])
    if data.startswith(b"\xff\xd8"):
        index = 2
        while index + 9 < len(data):
            if data[index] != 0xFF:
                index += 1
                continue
            marker = data[index + 1]
            index += 2
            if marker in (0xD8, 0xD9):
                continue
            if index + 2 > len(data):
                break
            length = struct.unpack(">H", data[index:index + 2])[0]
            if marker in set(range(0xC0, 0xC4)) | set(range(0xC5, 0xC8)) | set(range(0xC9, 0xCC)) | set(range(0xCD, 0xD0)):
                if index + 7 <= len(data):
                    height, width = struct.unpack(">HH", data[index + 3:index + 7])
                    return width, height
            index += max(length, 2)
    if path.suffix.lower() == ".svg":
        text = data.decode("utf-8", errors="ignore")
        embedded = re.search(r"<image\b[^>]*\bwidth=\"(\d+)\"[^>]*\bheight=\"(\d+)\"", text, re.I)
        if embedded:
            return int(embedded.group(1)), int(embedded.group(2))
        viewport = re.search(r"<svg\b[^>]*\bwidth=\"([\d.]+)\"[^>]*\bheight=\"([\d.]+)\"", text, re.I)
        if viewport:
            return int(float(viewport.group(1))), int(float(viewport.group(2)))
    return None


def check_evidence_resolution(contract_path: Path, asset_by_role: dict[str, dict[str, Any]]) -> tuple[list[str], list[str], list[dict[str, Any]]]:
    """Evidence resolution is a warning signal. Readability decides blocking."""
    errors: list[str] = []
    warnings: list[str] = []
    findings: list[dict[str, Any]] = []
    quality = {}
    try:
        data = json.loads(contract_path.read_text(encoding="utf-8"))
        quality = data.get("evidence_quality") or {}
    except (OSError, json.JSONDecodeError):
        return errors, warnings, findings
    default_min = int(quality.get("min_short_side", 1200))
    roles = quality.get("required_roles", ["back_label", "nutrition_evidence", "label"])
    if not isinstance(roles, list):
        roles = ["back_label", "nutrition_evidence", "label"]
    for role, asset in asset_by_role.items():
        if role not in roles and asset.get("kind") not in roles:
            continue
        raw_path = asset.get("path")
        path = (contract_path.parent / raw_path).resolve() if isinstance(raw_path, str) else None
        dimensions = read_image_dimensions(path) if path and path.is_file() else None
        item = {"role": role, "path": raw_path, "dimensions": dimensions, "min_short_side": default_min}
        findings.append(item)
        if dimensions is None:
            errors.append(f"证据清晰度无法读取: {role} -> {raw_path}")
            continue
        if min(dimensions) < default_min:
            warnings.append(f"EVIDENCE_RESOLUTION_WARNING: {role} -> {raw_path} 尺寸={dimensions[0]}x{dimensions[1]}，建议短边 >= {default_min}，需以实际可读性复核")
    return errors, warnings, findings


def _strip_html_comments(raw_html: str) -> str:
    return re.sub(r"<!--.*?-->", " ", raw_html, flags=re.DOTALL)


def _strip_html_visible_text(raw_html: str) -> str:
    cleaned = re.sub(r"<(style|script)\b[^>]*>.*?</\1>", " ", raw_html, flags=re.IGNORECASE | re.DOTALL)
    cleaned = _strip_html_comments(cleaned)
    cleaned = re.sub(r"<[^>]+>", " ", cleaned)
    return unescape(cleaned)


def check_business_plan(contract_path: Path, render_spec_path: Path | None = None) -> tuple[list[str], dict[str, Any]]:
    errors: list[str] = []
    details: dict[str, Any] = {"contract_file": str(contract_path), "screen_count": 0, "duplicate_reasons": []}
    try:
        data = json.loads(contract_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"商业策划契约无法读取或不是有效 JSON: {exc}"], details
    if not isinstance(data, dict):
        return ["商业策划契约顶层必须为对象"], details
    if data.get("schema_version") != "1.0":
        errors.append("商业策划契约 schema_version 必须为 1.0")
    for key in ("locked_claims", "evidence_map", "screen_jobs", "closing_choice"):
        value = data.get(key)
        if not value:
            errors.append(f"商业策划契约缺少非空字段: {key}")
    for parent, fields in BUSINESS_REQUIRED.items():
        value = data.get(parent)
        if not isinstance(value, dict):
            errors.append(f"商业策划契约字段必须为对象: {parent}")
            continue
        for field in fields:
            if not value.get(field):
                errors.append(f"商业策划契约缺少非空字段: {parent}.{field}")
    identity = data.get("product_identity") or {}
    if not isinstance(identity, dict):
        identity = {}
    required_assets = identity.get("required_assets") or []
    if not isinstance(required_assets, list):
        errors.append("product_identity.required_assets 必须为数组")
        required_assets = []
    asset_by_role: dict[str, dict[str, Any]] = {}
    for index, asset in enumerate(required_assets):
        if not isinstance(asset, dict):
            errors.append(f"product_identity.required_assets[{index}] 必须为对象")
            continue
        role, path, kind = asset.get("role"), asset.get("path"), asset.get("kind")
        if not isinstance(role, str) or not role or not isinstance(path, str) or not path or not isinstance(kind, str) or not kind:
            errors.append(f"product_identity.required_assets[{index}] 缺少 role/path 或 kind 无效")
            continue
        if role in asset_by_role:
            errors.append(f"product_identity.required_assets 存在重复角色: {role}")
        asset_by_role[role] = asset
    details["required_asset_roles"] = sorted(asset_by_role)
    resolution_errors, resolution_warnings, resolution_findings = check_evidence_resolution(contract_path, asset_by_role)
    errors.extend(resolution_errors)
    details["evidence_resolution"] = resolution_findings
    details["evidence_warnings"] = resolution_warnings
    render_assets: dict[str, Any] | None = None
    if render_spec_path:
        try:
            render_spec = json.loads(render_spec_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            errors.append(f"render-spec 无法读取或不是有效 JSON: {exc}")
            render_spec = {}
        spec_assets = render_spec.get("assets") if isinstance(render_spec, dict) else None
        if not isinstance(spec_assets, dict):
            errors.append("render-spec 缺少 assets 对象")
            spec_assets = {}
        render_assets = spec_assets
        for role, asset in asset_by_role.items():
            expected = asset.get("path")
            actual = spec_assets.get(role)
            if actual != expected:
                errors.append(f"商品形态资产角色不一致: {role} 计划={expected} render-spec={actual}")
            if isinstance(actual, str) and actual:
                actual_path = render_spec_path.parent / actual
                if not actual_path.is_file():
                    errors.append(f"商品形态真实资产不存在: {role} -> {actual}")

    claims = set(data.get("locked_claims") or [])
    mapped = {item.get("claim") for item in data.get("evidence_map") or [] if isinstance(item, dict)}
    for claim in sorted(claims - mapped):
        errors.append(f"LOCKED 卖点没有 evidence_map: {claim}")
    form_contract = data.get("product_form_contract")
    if not isinstance(form_contract, dict):
        errors.append("商业策划契约缺少对象: product_form_contract")
        form_contract = {}
    contract_sets: dict[str, dict[str, dict[str, Any]]] = {}
    for collection in ("ingredients", "forms", "actions", "relations"):
        values = form_contract.get(collection) or []
        if not isinstance(values, list):
            errors.append(f"product_form_contract.{collection} 必须为数组")
            values = []
        indexed: dict[str, dict[str, Any]] = {}
        for index, item in enumerate(values):
            if not isinstance(item, dict) or not isinstance(item.get("id"), str) or not item["id"]:
                errors.append(f"product_form_contract.{collection}[{index}] 必须包含非空 id")
                continue
            if item["id"] in indexed:
                errors.append(f"product_form_contract.{collection} 存在重复 id: {item['id']}")
            indexed[item["id"]] = item
            if collection in {"ingredients", "forms", "actions"} and (not isinstance(item.get("required_terms"), list) or not item["required_terms"]):
                errors.append(f"product_form_contract.{collection}[{index}].required_terms 必须为非空数组")
            if collection == "relations":
                if not isinstance(item.get("ingredient_ids"), list) or not item["ingredient_ids"]:
                    errors.append(f"product_form_contract.relations[{index}].ingredient_ids 必须为非空数组")
                if not isinstance(item.get("form_ids"), list) or not item["form_ids"]:
                    errors.append(f"product_form_contract.relations[{index}].form_ids 必须为非空数组")
                if not isinstance(item.get("required_terms"), list) or not item["required_terms"]:
                    errors.append(f"product_form_contract.relations[{index}].required_terms 必须为非空数组")
        contract_sets[collection] = indexed
    for relation in contract_sets["relations"].values():
        for ingredient_id in relation.get("ingredient_ids", []):
            if ingredient_id not in contract_sets["ingredients"]:
                errors.append(f"product_form_contract.relations 引用未知成分: {ingredient_id}")
        for form_id in relation.get("form_ids", []):
            if form_id not in contract_sets["forms"]:
                errors.append(f"product_form_contract.relations 引用未知形态: {form_id}")
    forbidden_terms = form_contract.get("forbidden_substitutes") or []
    if not isinstance(forbidden_terms, list) or any(not isinstance(term, str) or not term for term in forbidden_terms):
        errors.append("product_form_contract.forbidden_substitutes 必须为字符串数组")
        forbidden_terms = []

    jobs = data.get("screen_jobs") or []
    if not isinstance(jobs, list):
        errors.append("screen_jobs 必须为数组")
        jobs = []
    details["screen_count"] = len(jobs)
    required_job_fields = ("screen_id", "buyer_question", "memory_point", "new_purchase_reason", "fact_evidence", "visual_anchor", "forbidden_substitutes", "ingredient_ids", "form_ids", "action_ids", "relation_ids", "asset_roles")
    seen: set[str] = set()
    previous_values: dict[str, Any] = {}
    repetition_policy = form_contract.get("repetition_policy") or {}
    if not isinstance(repetition_policy, dict):
        errors.append("product_form_contract.repetition_policy 必须为对象")
        repetition_policy = {}
    repeated_fields = repetition_policy.get("fields", ["new_purchase_reason"])
    if not isinstance(repeated_fields, list) or any(not isinstance(field, str) for field in repeated_fields):
        errors.append("product_form_contract.repetition_policy.fields 必须为字符串数组")
        repeated_fields = ["new_purchase_reason"]
    repeat_allowlist = repetition_policy.get("allow_repeated_values", [])
    if not isinstance(repeat_allowlist, list) or any(not isinstance(value, str) for value in repeat_allowlist):
        errors.append("product_form_contract.repetition_policy.allow_repeated_values 必须为字符串数组")
        repeat_allowlist = []
    allow_repeats = set(repeat_allowlist)
    compare_adjacent = repetition_policy.get("scope", "adjacent") == "adjacent"
    seen_repetition_values: dict[str, set[str]] = {field: set() for field in repeated_fields}
    for index, job in enumerate(jobs):
        if not isinstance(job, dict):
            errors.append(f"screen_jobs[{index}] 必须为对象")
            continue
        sid = job.get("screen_id")
        if sid in seen:
            errors.append(f"screen_jobs 存在重复屏号: {sid}")
        if sid:
            seen.add(sid)
        for field in required_job_fields:
            value = job.get(field)
            if field not in job or value is None or (isinstance(value, str) and not value.strip()) or (isinstance(value, list) and not value and field in ("visual_anchor", "fact_evidence")):
                errors.append(f"screen_jobs[{index}] 缺少非空字段: {field}")
        for field in repeated_fields:
            value = job.get(field)
            if not isinstance(value, str) or not value:
                continue
            repeated = value == previous_values.get(field) if compare_adjacent else value in seen_repetition_values[field]
            if repeated and value not in allow_repeats:
                details["duplicate_reasons"].append(sid)
                errors.append(f"屏任务字段重复 ({field}): {sid}")
            previous_values[field] = value
            seen_repetition_values[field].add(value)

        job_text_parts = [job.get("memory_point"), job.get("buyer_question"), job.get("new_purchase_reason")]
        for field in ("fact_evidence", "visual_anchor"):
            value = job.get(field)
            if isinstance(value, list):
                job_text_parts.extend(value)
        job_text = " ".join(str(value) for value in job_text_parts if value is not None)
        html_visible = ""
        html_roles: list[str] = []
        screen_for_job: dict[str, Any] | None = None
        if render_spec_path and isinstance(render_spec, dict):
            screens = render_spec.get("screens", [])
            if len(screens) == len(jobs) and index < len(screens) and screens[index].get("id") == sid:
                screen_for_job = screens[index]
                if screen_for_job.get("html_file"):
                    spec_root = render_spec_path.resolve().parent
                    html_path = (spec_root / screen_for_job["html_file"]).resolve()
                    if html_path.is_relative_to(spec_root) and html_path.is_file():
                        html_raw = html_path.read_text(encoding="utf-8", errors="ignore")
                        html_no_comments = _strip_html_comments(html_raw)
                        html_roles = re.findall(r"\{\{\s*asset:([^{}\s]+)\s*\}\}", html_no_comments)
                        html_visible = _strip_html_visible_text(html_raw)
        if html_visible:
            job_text += " " + html_visible
        for collection, job_field in (("ingredients", "ingredient_ids"), ("forms", "form_ids"), ("actions", "action_ids"), ("relations", "relation_ids")):
            referenced = job.get(job_field, [])
            if not isinstance(referenced, list):
                errors.append(f"screen_jobs[{index}].{job_field} 必须为数组")
                continue
            for item_id in referenced:
                item = contract_sets[collection].get(item_id)
                if item is None:
                    errors.append(f"screen_jobs[{index}] 引用未知 {job_field}: {item_id}")
                    continue
                required_terms = list(item.get("required_terms", []))
                if collection == "relations":
                    for related_collection, related_ids in (("ingredients", "ingredient_ids"), ("forms", "form_ids")):
                        for related_id in item.get(related_ids, []):
                            component = contract_sets[related_collection].get(related_id, {})
                            component_terms = component.get("required_terms", [])
                            required_terms.extend(component_terms)
                for term in required_terms:
                    haystack = " ".join(job.get("visual_anchor", [])) if collection == "actions" else job_text
                    if isinstance(term, str) and term and term not in haystack:
                        errors.append(f"screen_jobs[{index}] 未体现 {collection} {item_id} 所需内容: {term}")
        asset_roles = job.get("asset_roles", [])
        if not isinstance(asset_roles, list):
            errors.append(f"screen_jobs[{index}].asset_roles 必须为数组")
            asset_roles = []
        for role in asset_roles:
            if role not in asset_by_role:
                errors.append(f"screen_jobs[{index}] 引用未登记资产角色: {role}")
            elif render_spec_path and render_assets is not None and role not in render_assets:
                errors.append(f"render-spec 缺少屏幕所需资产角色: {role}")
        if job.get("action_ids") and not asset_roles:
            errors.append(f"screen_jobs[{index}] 含动作任务却没有绑定商品或场景资产角色")
        if render_spec_path and isinstance(render_spec, dict):
            if screen_for_job is None:
                errors.append(f"{sid}: screen order/count differs from screen_jobs")
            else:
                screen = screen_for_job
                images = screen.get("images", [])
                if screen.get("html_file"):
                    spec_root = render_spec_path.resolve().parent
                    html_path = (spec_root / screen["html_file"]).resolve()
                    if not (html_path.is_relative_to(spec_root) and html_path.is_file()):
                        errors.append(f"{sid}: invalid html_file: {screen['html_file']}")
                    declared_roles = {i.get("role", "") for i in images} | set(html_roles)
                    if set(asset_roles) != declared_roles or any(
                        i.get("path") != render_assets.get(i.get("role")) for i in images
                    ) or any(role not in render_assets for role in html_roles):
                        errors.append(f"{sid}: screen asset role/path mismatch")
                else:
                    if sorted(asset_roles) != sorted(i.get("role", "") for i in images) or any(
                        i.get("path") != render_assets.get(i.get("role")) for i in images
                    ):
                        errors.append(f"{sid}: screen asset role/path mismatch")
                job_text += " " + json.dumps(screen, ensure_ascii=False)
        for term in [*forbidden_terms, *job.get("forbidden_substitutes", [])]:
            if term in job_text:
                errors.append(f"screen_jobs[{index}] 命中 product_form_contract 禁止替代词: {term}")
    return errors, details


def find_default_cases_dir(plan_path: Path) -> Path | None:
    skill_root = Path(__file__).resolve().parents[1]
    candidates: list[Path] = []
    for parent in [plan_path.resolve().parent, *plan_path.resolve().parents, skill_root.parent, *skill_root.parents[1:3]]:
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
    business_plan_path: Path | None = None,
    strict_business: bool = False,
    render_spec_path: Path | None = None,
) -> dict[str, Any]:
    text = plan_path.read_text(encoding="utf-8")
    errors: list[str] = []
    warnings: list[str] = []
    business_errors: list[str] = []
    business_details: dict[str, Any] = {"enabled": False}
    if business_plan_path:
        business_errors, business_details = check_business_plan(business_plan_path, render_spec_path)
        business_details["enabled"] = True
        errors.extend(business_errors)
    elif strict_business:
        errors.append("严格商业策划门要求 --business-plan")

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
    cases_required = require_cases and (strict_route or category)
    if cases_required and not raw_case_ids:
        errors.append("plan.md 未显式引用任何案例卡编号（如 016 / 017 / 018）")
    elif raw_case_ids and not resolved_dir:
        msg = "未找到爆款详情页案例库，无法验证案例卡引用（请提供 --cases-dir 或按安装说明放置同级案例库）"
        (errors if strict_route or category else warnings).append(msg)
    if missing_cases and resolved_dir:
        msg = f"引用的案例卡在案例库中不存在: {', '.join(missing_cases)}"
        (errors if strict_route or category else warnings).append(msg)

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
        "business_plan": business_details,
        "business_errors": business_errors,
        "business_warnings": business_details.get("evidence_warnings", []),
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
    parser.add_argument("--business-plan", type=Path, default=None, help="Path to structured commercial plan JSON")
    parser.add_argument("--strict-business", action="store_true", help="Require and validate the structured commercial plan")
    parser.add_argument("--render-spec", type=Path, default=None, help="Render specification used for product-form asset consistency")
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
        business_plan_path=args.business_plan,
        strict_business=args.strict_business,
        render_spec_path=args.render_spec,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
