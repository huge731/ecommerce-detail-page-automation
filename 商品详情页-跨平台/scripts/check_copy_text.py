#!/usr/bin/env python3
"""Check final detail-page copy for placeholders, internal-term leakage,
locked-claim fidelity, banned terms, and layout character/word counts.

Based on OpenClaw Community (MIT License, Copyright (c) 2026 OpenClaw Community).
Derived and extended from `scan-final-copy.py` and `count-copy.py` under the MIT License.

This is a deterministic lexical check only; it does not replace fact verification,
legal/compliance review, or manual visual readback. Zero third-party dependencies.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

HARD: dict[str, str] = {
    "待补/待确认/待核": r"待(?:补证?|确认|定|核实?|核验|提供|填写|填入)",
    "未提供类括注": r"[（(][^）)\n]*(?:未提供|未给出|缺失|待提供)[^）)\n]*[）)]",
    "缺失字段": r"(?:^|[：:])\s*(?:未提供|未给出|缺失|待填)(?=\s|$|[，。；])",
    "填空提示": r"[【\[（(]\s*(?:请)?(?:填入|填写|输入|补充)[^】\]）)\n]*[】\]）)]",
    "TODO/TBD": r"(?i)(?<![A-Za-z])(?:TODO|TBD|FIXME)(?![A-Za-z])",
    "空占位": r"【\s*】|\[\s*\]|(?<![A-Za-z])X{3,}(?![A-Za-z])|_{2,}|\?{3,}|？{3,}",
}

INTERNAL_TERMS: dict[str, str] = {
    "内部术语泄漏": (
        r"原话主张|坦诚反转|卖点|卖点钩子|核心钩子|轻钩子|重钩子|钩子机制|赋能|"
        r"欲望算子|硬锚点|反向锚点|候选卖点|锁定卖点|LOCKED|EVIDENCE|CANDIDATE|"
        r"DES-0\d|GER-0\d|C-0[1-5]"
    ),
}

SOFT: dict[str, str] = {
    "检查套话": r"轻松拿捏|高级感拉满|重新定义|解锁更多可能|细节彰显品质|让生活更美好|兼具颜值与实力|每一处都恰到好处",
    "内部建议口吻": r"(?:^|[，。；\s])(?:建议|备注|注意)[:：]",
    "此处填写": r"此处(?:填|放|写|补)",
    "暂定/拟定": r"暂(?:定|无|不|未)|拟(?:定|用|补)",
    "含括注，请人工确认不是内部说明": r"[（(][^）)\n]{1,40}[）)]",
}


def count_copy(text: str, language: str) -> int:
    """Count words for English or non-whitespace characters for Chinese."""
    if language == "en":
        return len(text.split())
    return sum(not ch.isspace() for ch in text)


def split_items(raw: str) -> list[str]:
    """Split comma-separated terms while preserving commas inside `{m,n}` and `[...]`."""
    items: list[str] = []
    buf: list[str] = []
    brace_depth = 0
    in_class = False
    escaped = False
    for ch in raw:
        if escaped:
            buf.append(ch)
            escaped = False
            continue
        if ch == "\\":
            buf.append(ch)
            escaped = True
            continue
        if ch == "[" and not in_class:
            in_class = True
        elif ch == "]" and in_class:
            in_class = False
        elif not in_class:
            if ch == "{":
                brace_depth += 1
            elif ch == "}" and brace_depth > 0:
                brace_depth -= 1
        if ch in {",", "，"} and brace_depth == 0 and not in_class:
            token = "".join(buf).strip()
            if token:
                items.append(token)
            buf = []
        else:
            buf.append(ch)
    tail = "".join(buf).strip()
    if tail:
        items.append(tail)
    return items


def _looks_like_path(spec: str) -> bool:
    stripped = spec.strip()
    return stripped.lower().endswith(".json") or "/" in stripped or "\\" in stripped


def load_term_list(spec: str | None, json_keys: tuple[str, ...]) -> list[str]:
    """Load terms from a JSON file path or a comma-separated CLI string.

    Fail closed when `spec` looks like a file path (`.json` or path separator)
    but does not exist on disk, preventing silent fallback to a literal regex.
    """
    if not spec:
        return []
    path = Path(spec)
    if path.is_file():
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, list):
            raw_list = data
        elif isinstance(data, dict):
            raw_list = None
            for key in json_keys:
                if key in data and isinstance(data[key], list):
                    raw_list = data[key]
                    break
            if raw_list is None:
                raise ValueError(
                    f"JSON file {path} must be a list of strings or an object with one of keys {json_keys}"
                )
        else:
            raise ValueError(f"Unsupported JSON format in {path}")
        return [str(item).strip() for item in raw_list if str(item).strip()]
    if _looks_like_path(spec):
        raise FileNotFoundError(f"Term list file not found: {spec}")
    return split_items(spec)


def scan_text(text: str, check_internal: bool = True) -> dict[str, list[str]]:
    hard_hits = [name for name, pattern in HARD.items() if re.search(pattern, text, flags=re.MULTILINE)]
    internal_hits: list[str] = []
    if check_internal:
        for _, pattern in INTERNAL_TERMS.items():
            for match in re.finditer(pattern, text):
                word = match.group(0)
                if word not in internal_hits:
                    internal_hits.append(word)
    soft_hits = [name for name, pattern in SOFT.items() if re.search(pattern, text)]
    return {
        "hard": hard_hits,
        "internal_terms": internal_hits,
        "soft": soft_hits,
    }


def _normalize_ws(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def check_locked_claims(combined_text: str, claims: list[str]) -> list[str]:
    norm_body = _normalize_ws(combined_text)
    compact_body = re.sub(r"\s+", "", combined_text)
    missing: list[str] = []
    for claim in claims:
        if _normalize_ws(claim) in norm_body:
            continue
        if re.search(r"[\u4e00-\u9fff]", claim) and re.sub(r"\s+", "", claim) in compact_body:
            continue
        missing.append(claim)
    return missing


def check_banned_terms(combined_text: str, patterns: list[str]) -> list[dict[str, str]]:
    hits: list[dict[str, str]] = []
    for pat in patterns:
        try:
            match = re.search(pat, combined_text)
        except re.error as exc:
            raise ValueError(f"Invalid regex in --banned-terms ({pat!r}): {exc}") from exc
        if match:
            hits.append({"pattern": pat, "matched": match.group(0)})
    return hits


def configure_stdio() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")


def main() -> int:
    configure_stdio()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("texts", nargs="*", help="Copy strings to inspect.")
    parser.add_argument("--file", dest="files", action="append", default=[], help="UTF-8 copy file to inspect (repeatable).")
    parser.add_argument("--no-internal-check", action="store_true", help="Disable internal terminology leakage hard block.")
    parser.add_argument(
        "--locked-claims",
        help="Comma-separated required LOCKED core terms or path to a JSON file listing them.",
    )
    parser.add_argument(
        "--banned-terms",
        help="Comma-separated banned terms/regex patterns or path to a JSON file listing them.",
    )
    parser.add_argument("--count", action="store_true", help="Include exact character/word counts in output.")
    parser.add_argument("--language", choices=("zh", "en"), default="zh", help="Counting unit language for --count.")
    args = parser.parse_args()

    inputs: list[tuple[str, str]] = []
    for idx, text in enumerate(args.texts):
        inputs.append((f"arg:{idx}", text))
    for file_arg in args.files:
        path = Path(file_arg)
        if not path.is_file():
            print(json.dumps({"passed": False, "error": f"file not found: {file_arg}"}, ensure_ascii=False, indent=2))
            return 1
        inputs.append((str(path), path.read_text(encoding="utf-8")))

    if not inputs:
        parser.error("Provide at least one text argument or --file <path>.")

    try:
        locked_claims = load_term_list(args.locked_claims, ("locked_claims", "claims", "locked"))
        banned_terms = load_term_list(args.banned_terms, ("banned_terms", "banned", "terms"))
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
        print(json.dumps({"passed": False, "error": str(exc)}, ensure_ascii=False, indent=2))
        return 1

    check_internal = not args.no_internal_check
    results: list[dict[str, Any]] = []
    for source, text in inputs:
        entry: dict[str, Any] = {"source": source, **scan_text(text, check_internal=check_internal)}
        if len(text) <= 240:
            entry["text"] = text
        if args.count:
            entry["count"] = count_copy(text, args.language)
            entry["unit"] = "words" if args.language == "en" else "characters"
        results.append(entry)

    combined = "\n".join(text for _, text in inputs)
    missing_locked = check_locked_claims(combined, locked_claims)
    try:
        matched_banned = check_banned_terms(combined, banned_terms)
    except ValueError as exc:
        print(json.dumps({"passed": False, "error": str(exc)}, ensure_ascii=False, indent=2))
        return 1

    hard_failed = any(item["hard"] or item["internal_terms"] for item in results)
    passed = not hard_failed and not missing_locked and not matched_banned

    output: dict[str, Any] = {
        "passed": passed,
        "internal_check_enabled": check_internal,
        "locked_claims_count": len(locked_claims),
        "banned_terms_count": len(banned_terms),
        "results": results,
        "missing_locked_claims": missing_locked,
        "matched_banned_terms": matched_banned,
    }
    print(json.dumps(output, ensure_ascii=False, indent=2))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
