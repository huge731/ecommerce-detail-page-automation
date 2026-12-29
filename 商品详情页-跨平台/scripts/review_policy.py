"""Validate the auditable fields of an independent visual review receipt."""
from __future__ import annotations

from html import unescape
from html.parser import HTMLParser
from pathlib import Path
from typing import Any


STATUSES = {"PASS", "LOW", "FAIL"}
MATRICES = ("commercial_matrix", "fact_matrix")
REVIEW_STAGES = {"FIRST_REVIEW", "CORRECTION_REVIEW", "FACT_REVIEW", "FINAL_REVIEW"}
RELIABILITIES = {"HIGH", "MEDIUM", "LOW"}


def _text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _blocking_key(item: dict[str, Any]) -> tuple[str, str, str] | None:
    screen, matrix, criterion = item.get("screen"), item.get("matrix"), item.get("criterion")
    if not all(_text(value) for value in (screen, matrix, criterion)) or matrix not in MATRICES:
        return None
    return screen, matrix, criterion


def validate_review(root: Path, result: dict, history: list[dict]) -> list[str]:
    """Return blocking validation errors for a review receipt and prior receipts.

    ``root`` is retained in the public contract for callers that validate other
    receipt evidence alongside this policy. Screen identity comes from the
    pipeline-owned ``screens_sha256`` field.
    """
    del root
    errors: list[str] = []
    if not isinstance(result, dict):
        return ["盲审回执必须为对象"]
    if not isinstance(history, list) or any(not isinstance(item, dict) for item in history):
        return ["盲审 history 必须是完整回执对象数组"]

    for field in ("review_id", "reviewer_context"):
        if not _text(result.get(field)):
            errors.append(f"盲审 {field} 不能为空")
    stage = result.get("review_stage")
    if not isinstance(stage, str) or stage not in REVIEW_STAGES:
        errors.append("盲审 review_stage 必须为 FIRST_REVIEW/CORRECTION_REVIEW/FACT_REVIEW/FINAL_REVIEW")
    reliability = result.get("reviewer_reliability")
    if not isinstance(reliability, str) or reliability not in RELIABILITIES:
        errors.append("盲审 reviewer_reliability 必须为 HIGH/MEDIUM/LOW")
    elif reliability == "LOW":
        errors.append("盲审 reviewer_reliability=LOW，不得签发回执")
    prior_failed = any(
        item.get("independent_blind_review") != "PASS"
        or item.get("manual_readback") != "PASS"
        or bool(item.get("blocking_items"))
        for item in history
    )
    if not history and stage not in {"FIRST_REVIEW", "FINAL_REVIEW"}:
        errors.append("首次盲审必须为 FIRST_REVIEW")
    if history:
        previous = history[-1].get("review_stage")
        allowed = {
            "FIRST_REVIEW": {"CORRECTION_REVIEW", "FACT_REVIEW", "FINAL_REVIEW"},
            "CORRECTION_REVIEW": {"FACT_REVIEW", "FINAL_REVIEW"},
            "FACT_REVIEW": {"CORRECTION_REVIEW", "FINAL_REVIEW"},
            "FINAL_REVIEW": {"CORRECTION_REVIEW", "FACT_REVIEW", "FINAL_REVIEW"},
        }
        same_failed_recheck = stage == previous == "FIRST_REVIEW" and prior_failed and result.get("independent_blind_review") != "PASS"
        if stage not in allowed.get(previous, set()) and not same_failed_recheck:
            errors.append(f"盲审阶段不能从 {previous} 转换为 {stage}")
        if stage == "CORRECTION_REVIEW" and not prior_failed:
            errors.append("CORRECTION_REVIEW 必须由历史失败触发")
        if stage == "FACT_REVIEW" and not prior_failed:
            errors.append("FACT_REVIEW 必须由历史失败触发")
    if stage == "FINAL_REVIEW" and reliability != "HIGH":
        errors.append("FINAL_REVIEW 必须由 HIGH 可靠性审阅者签发")
    review_id = result.get("review_id")
    if _text(review_id) and any(item.get("review_id") == review_id for item in history):
        errors.append(f"盲审 review_id 已存在于 history: {review_id}")

    screens = result.get("screens_sha256")
    if not isinstance(screens, dict) or not screens or any(not _text(k) for k in screens):
        errors.append("盲审 screens_sha256 必须是非空屏号映射")
        screen_names: set[str] = set()
    else:
        screen_names = set(screens)

    current: dict[tuple[str, str, str], str] = {}
    for matrix_name in MATRICES:
        matrix = result.get(matrix_name)
        if not isinstance(matrix, dict) or not matrix:
            errors.append(f"盲审 {matrix_name} 必须是非空逐屏映射")
            continue
        if screen_names and set(matrix) != screen_names:
            errors.append(f"盲审 {matrix_name} 屏号必须与 screens_sha256 完全一致")
        for screen, rows in matrix.items():
            if not _text(screen) or not isinstance(rows, list) or not rows:
                errors.append(f"盲审 {matrix_name}[{screen}] 必须是非空条目数组")
                continue
            seen: set[str] = set()
            for row in rows:
                if not isinstance(row, dict):
                    errors.append(f"盲审 {matrix_name}[{screen}] 条目必须为对象")
                    continue
                criterion, status, evidence = row.get("criterion"), row.get("status"), row.get("evidence")
                if not _text(criterion):
                    errors.append(f"盲审 {matrix_name}[{screen}] criterion 不能为空")
                    continue
                if criterion in seen:
                    errors.append(f"盲审 {matrix_name}[{screen}] criterion 重复: {criterion}")
                seen.add(criterion)
                if not isinstance(status, str) or status not in STATUSES:
                    errors.append(f"盲审 {matrix_name}[{screen}] {criterion} status 必须为 PASS/LOW/FAIL")
                    continue
                if not _text(evidence):
                    errors.append(f"盲审 {matrix_name}[{screen}] {criterion} evidence 不能为空")
                current[(screen, matrix_name, criterion)] = status

    items = result.get("blocking_items")
    blocking_keys: set[tuple[str, str, str]] = set()
    if not isinstance(items, list):
        errors.append("盲审 blocking_items 必须为数组")
    else:
        for item in items:
            key = _blocking_key(item) if isinstance(item, dict) else None
            if key is None:
                errors.append("盲审 blocking_items 每项必须含合法 screen/matrix/criterion")
                continue
            if key in blocking_keys:
                errors.append(f"盲审 blocking_items 重复: {key}")
            blocking_keys.add(key)
    failed_keys = {key for key, status in current.items() if status == "FAIL"}
    if blocking_keys != failed_keys:
        errors.append("盲审 blocking_items 必须与两项逐屏矩阵中的 FAIL 条目完全一致，LOW 不得列为阻断")

    context = result.get("reviewer_context")
    if _text(context):
        for prior in history:
            if prior.get("reviewer_context") != context:
                continue
            for matrix_name in MATRICES:
                matrix = prior.get(matrix_name)
                if not isinstance(matrix, dict):
                    continue
                for screen, rows in matrix.items():
                    if not isinstance(rows, list):
                        continue
                    for row in rows:
                        if not isinstance(row, dict) or row.get("status") != "FAIL" or not _text(row.get("criterion")):
                            continue
                        key = (screen, matrix_name, row["criterion"])
                        if current.get(key) != "FAIL":
                            errors.append(f"同 reviewer_context 历史 FAIL 必须继续报 FAIL，不得改判或省略: {screen}/{matrix_name}/{row['criterion']}")

    return errors


# Checked against producer-owned inputs, never against a reviewer-supplied key.
NUTRIENTS = r'膳食纤维|蛋白质|反式脂肪酸|饱和脂肪|脂肪|碳水化合物|糖|钠|铁|能量'


import re
FILE_REF = re.compile(r'[A-Za-z0-9_./-]+[.](?:png|jpg|jpeg|svg|pdf|md|txt)', re.I)
READING = re.compile(f'({NUTRIENTS})' + r'(?:含量|约|为|[:：])*([0-9]+(?:[.][0-9]+)?)(mg|g|毫克|克|千卡|kcal|千焦|kJ)', re.I)
_MIDDOT_TRANSLATION = str.maketrans({'\u30fb': '\u00b7', '\u2022': '\u00b7'})
_UNIT_ALIASES = {
    'kcal': 'kcal',
    '千卡': 'kcal',
    'g': 'g',
    '克': 'g',
    'mg': 'mg',
    '毫克': 'mg',
    'kj': 'kj',
    '千焦': 'kj',
}


def _norm_title(value: str) -> str:
    return ''.join(value.translate(_MIDDOT_TRANSLATION).split())


def _norm_unit(unit: str) -> str:
    key = unit.strip().lower()
    return _UNIT_ALIASES.get(key, key)


def inconsistent_reading(text, rows):
    allowed = {(r['label'], r['value'], _norm_unit(r['unit'])) for r in rows}
    return any(
        (label, value, _norm_unit(unit)) not in allowed
        for label, value, unit in READING.findall(''.join(text.split()))
    )


_VOID_TAGS = frozenset({
    "area", "base", "br", "col", "embed", "hr", "img", "input",
    "link", "meta", "param", "source", "track", "wbr",
})


class _HtmlNrvTextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._stack: list[tuple[str, bool]] = []
        self._chunks: list[str] = []

    @staticmethod
    def _has_nrv_scale_attr(attrs: list[tuple[str, str | None]]) -> bool:
        for name, value in attrs:
            if name.lower() == "data-nrv-scale":
                if value is None:
                    return True
                return value.strip().lower() not in {"false", "0", "no"}
        return False

    def _in_skipped_subtree(self) -> bool:
        return any(skip for _, skip in self._stack)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag_l = tag.lower()
        if tag_l in _VOID_TAGS:
            return
        skip = tag_l in {"style", "script"} or self._has_nrv_scale_attr(attrs)
        self._stack.append((tag_l, skip))

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        return

    def handle_endtag(self, tag: str) -> None:
        tag_l = tag.lower()
        for idx in range(len(self._stack) - 1, -1, -1):
            if self._stack[idx][0] == tag_l:
                del self._stack[idx:]
                break

    def handle_data(self, data: str) -> None:
        if not self._in_skipped_subtree():
            self._chunks.append(data)

    def handle_comment(self, data: str) -> None:
        return

    def get_text(self) -> str:
        return " ".join(self._chunks)


def _extract_html_nrv_text(raw_html: str) -> str:
    parser = _HtmlNrvTextExtractor()
    parser.feed(raw_html)
    parser.close()
    return parser.get_text()


def _strip_html_text(raw_html: str) -> str:
    cleaned = re.sub(r"<(style|script)\b[^>]*>.*?</\1>", " ", raw_html, flags=re.IGNORECASE | re.DOTALL)
    cleaned = re.sub(r"<!--.*?-->", " ", cleaned, flags=re.DOTALL)
    cleaned = re.sub(r"<[^>]+>", " ", cleaned)
    return unescape(cleaned)


def review_contract(plan, spec, inputs, root: Path | None = None):
    import re
    expected = {}
    root_path = Path(root).resolve() if root is not None else None
    for index, screen in enumerate(spec['screens']):
        job = plan['screen_jobs'][index]
        sid = screen['id']
        if sid != job['screen_id']:
            raise ValueError('review screen order mismatch')
        sources = {s: inputs[s] for s in job['fact_evidence'] if s in inputs}
        if not sources:
            raise ValueError(f'{sid}: no bound fact evidence')
        rows = job.get('review_rows', [])
        if not isinstance(rows, list):
            raise ValueError(f'{sid}: invalid review_rows')
        fields = {'source','locator','label','basis','value','unit','nrv'}
        keys = set()
        for row in rows:
            if (not isinstance(row, dict) or set(row) != fields or not all(map(_text, row.values()))
                    or row['source'] not in sources or not re.fullmatch(r'[0-9]+(?:[.][0-9]+)?', row['value'])):
                raise ValueError(f'{sid}: invalid evidence row')
            key = row['label'], row['basis']
            if key in keys:
                raise ValueError(f'{sid}: duplicate evidence row')
            keys.add(key)
        parts = [screen.get(k,'') for k in ('title','subtitle','caption')]
        parts.extend(m.get('label','') + m.get('text','') for m in screen.get('modules', []))
        html_visible = ''
        html_nrv_text = ''
        if root_path is not None and screen.get('html_file'):
            html_path = (root_path / screen['html_file']).resolve()
            if not html_path.is_relative_to(root_path) or not html_path.is_file():
                raise ValueError(f'{sid}: invalid html_file')
            raw_html = html_path.read_text(encoding='utf-8')
            html_visible = _strip_html_text(raw_html)
            html_nrv_text = _extract_html_nrv_text(raw_html)
            parts.append(html_visible)
        copy = ''.join(''.join(parts).split())
        if inconsistent_reading(copy, rows):
            raise ValueError(f'{sid}: missing or inconsistent review row')
        for module in screen.get('modules', []):
            label = module.get('label', '')
            percent = re.search(r'([0-9]+%) *NRV', module.get('text', ''))
            if percent and not any(r['label'] == label and r['nrv'] == percent[1] for r in rows):
                raise ValueError(f'{sid}: NRV mismatch for {label}')
        if html_nrv_text:
            for match in re.finditer(r'([0-9]+(?:\.[0-9]+)?%)\s*NRV', html_nrv_text, flags=re.IGNORECASE):
                pct = match.group(1)
                if not any(r['nrv'] == pct for r in rows):
                    raise ValueError(f'{sid}: NRV mismatch in html_file ({pct})')
        expected[f'{index+1:02d}.png'] = (sid, screen.get('title',''), sources, rows)
    return expected


def validate_bindings(result, contract, mobile):
    import re
    errors = []
    files = result['independence']['source_files']
    all_rows = [row for _, _, _, rows in contract.values() for row in rows]
    for path in FILE_REF.findall(result['report']):
        if path not in files and path not in contract and not (
            path in mobile
            and path.endswith('-mobile.png')
            and '/' not in path
            and '\\' not in path
            and (path[:-11] + '.png') in contract
            and 'qa/' + path in files
        ):
            errors.append(f'uncited report file {path}')
    if inconsistent_reading(result['report'], all_rows):
        errors.append('contradictory report reading')
    for name, (sid, title, sources, rows) in contract.items():
        preview = name[:-4] + '-mobile.png'
        if 'qa/' + preview not in files or preview not in mobile:
            errors.append(f'{name}: missing mobile evidence')
        for matrix in MATRICES:
            for item in result[matrix][name]:
                if (item.get('screen_id') != sid or item.get('png') != name
                        or not isinstance(item.get('observed_title'), str) or _norm_title(item['observed_title']) != _norm_title(title)
                        or item.get('png_sha256') != result['screens_sha256'][name]
                        or item.get('mobile_sha256') != mobile.get(preview)):
                    errors.append(f'{name}: screen identity/title mismatch')
                if any(token != sid for token in re.findall(r'P[0-9]+', item['evidence'])):
                    errors.append(f'{name}: inconsistent screen reference')
                refs = item.get('references')
                if (not isinstance(refs,dict) or not refs or any(
                        path not in files or path not in sources or sources[path] != sha
                        for path, sha in refs.items())):
                    errors.append(f'{name}: invalid evidence reference')
                    continue
                for path in FILE_REF.findall(item['evidence']):
                    if path not in refs and path not in (name, preview):
                        errors.append(f'{name}: uncited file {path}')
                if matrix == 'fact_matrix':
                    if item.get('readings', []) != rows or any(r['source'] not in refs for r in rows):
                        errors.append(f'{name}: evidence row mismatch')
                    if item['status'] == 'LOW':
                        errors.append(f'{name}: unresolved fact')
                if inconsistent_reading(item['evidence'], rows):
                    errors.append(f'{name}: contradictory evidence text')
    return errors
