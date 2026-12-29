#!/usr/bin/env python3
"""Small fail-closed S0-S16 pipeline coordinator."""
from __future__ import annotations

import argparse
from html import unescape
import hashlib
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path


SKILL = Path(__file__).resolve().parents[1]
PROBE = SKILL / "scripts" / "runtime_probe.py"
RENDER = SKILL / "scripts" / "render_detail_page.py"
REVIEW_PACK = SKILL / "scripts" / "build_review_pack.py"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_state(root: Path) -> dict:
    path = root / "run-state.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {"version": 1, "status": "PENDING", "steps": {}, "revisions": 0}


def save_state(root: Path, state: dict) -> None:
    state["updated_at"] = datetime.now(timezone.utc).isoformat()
    (root / "run-state.json").write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def validate_independent_review(root: Path, result: dict) -> list[str]:
    errors: list[str] = []
    required = {"independent_blind_review", "manual_readback", "screens_sha256", "report", "independence"}
    missing = sorted(required - set(result))
    if missing:
        return [f"盲审回执缺少字段: {', '.join(missing)}"]
    if not isinstance(result.get("report"), str) or not result["report"].strip():
        errors.append("盲审回执 report 不能为空")
    independence = result.get("independence")
    if not isinstance(independence, dict):
        return ["盲审回执 independence 必须为对象"]
    required_independence = {"reviewer_id", "producer_id", "blind", "review_scope", "source_files", "review_pack_sha256"}
    missing = sorted(required_independence - set(independence))
    if missing:
        errors.append(f"盲审独立性信息缺少字段: {', '.join(missing)}")
        return errors
    reviewer_id = independence.get("reviewer_id")
    producer_id = independence.get("producer_id")
    if not isinstance(reviewer_id, str) or not reviewer_id.strip():
        errors.append("盲审 reviewer_id 不能为空")
    if not isinstance(producer_id, str) or not producer_id.strip():
        errors.append("盲审 producer_id 不能为空")
    if str(reviewer_id).strip().casefold() == str(producer_id).strip().casefold():
        errors.append("盲审 reviewer_id 不能与 producer_id 相同")
    if independence.get("blind") is not True:
        errors.append("盲审回执必须声明 blind=true")
    if not isinstance(independence.get("review_scope"), list) or not independence["review_scope"]:
        errors.append("盲审 review_scope 必须是非空数组")
    source_files = independence.get("source_files")
    if not isinstance(source_files, list) or not source_files:
        errors.append("盲审 source_files 必须是非空数组")
    else:
        for item in source_files:
            if not isinstance(item, str) or not item or Path(item).is_absolute() or ".." in Path(item).parts:
                errors.append(f"盲审 source_files 路径无效: {item}")
                continue
            if not (root / item).resolve().is_relative_to(root) or not (root / item).is_file():
                errors.append(f"盲审 source_files 不存在: {item}")
    pack = root / "qa" / "review-pack.json"
    expected_pack_hash = digest(pack) if pack.is_file() else None
    supplied_pack_hash = independence.get("review_pack_sha256")
    if not isinstance(supplied_pack_hash, str) or len(supplied_pack_hash) != 64:
        errors.append("盲审 review_pack_sha256 必须是 SHA256")
    elif expected_pack_hash and supplied_pack_hash != expected_pack_hash:
        errors.append("盲审回执与当前 review-pack.json 不匹配")
    elif not expected_pack_hash:
        errors.append("缺少当前 review-pack.json，无法证明盲审输入版本")
    return errors


def validate_business_release(root: Path, result: dict) -> list[str]:
    errors: list[str] = []
    required = {"plan_gate", "product_form_gate", "independent_review", "manual_readback", "commercial_decision", "approver_id", "evidence_files"}
    missing = sorted(required - set(result))
    if missing:
        return [f"商业放行凭证缺少字段: {', '.join(missing)}"]
    for field in ("plan_gate", "product_form_gate", "independent_review", "manual_readback"):
        if result.get(field) != "PASS":
            errors.append(f"商业放行前置门未通过: {field}={result.get(field)}")
    if result.get("commercial_decision") != "APPROVED":
        errors.append(f"商业决定不是 APPROVED: {result.get('commercial_decision')}")
    if not isinstance(result.get("approver_id"), str) or not result["approver_id"].strip():
        errors.append("商业放行 approver_id 不能为空")
    evidence_files = result.get("evidence_files")
    if not isinstance(evidence_files, list) or not evidence_files:
        errors.append("商业放行 evidence_files 必须是非空数组")
    else:
        for item in evidence_files:
            if not isinstance(item, str) or not item or Path(item).is_absolute() or ".." in Path(item).parts:
                errors.append(f"商业放行 evidence_files 路径无效: {item}")
            elif not (root / item).resolve().is_relative_to(root) or not (root / item).is_file():
                errors.append(f"商业放行证据不存在: {item}")
    return errors


def command(args: list[str], cwd: Path) -> tuple[int, str]:
    result = subprocess.run(args, cwd=cwd, text=True, encoding="utf-8", env={**os.environ, "PYTHONIOENCODING":"utf-8"}, capture_output=True, check=False)
    return result.returncode, result.stdout + result.stderr


STAGES = ['preflight', 'plan_gate', 'product_form', 'render', 'validate', 'review', 'business_gate', 'finalize']


def read_object(path):
    if not path:
        raise ValueError('missing input JSON')
    value = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(value, dict):
        raise ValueError(f'{path.name}: expected JSON object')
    return value


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def hashes(root, names):
    result = {}
    for name in names:
        path = (root / name).resolve()
        if not path.is_relative_to(root) or not path.is_file():
            raise ValueError(f'invalid project evidence: {name}')
        result[name] = digest(path)
    return result


def inputs(root, spec_path):
    from check_plan_gate import check_plan
    spec = read_object(spec_path)
    if spec_path.parent != root or (root / spec.get('output_dir', '.')).resolve() != root:
        raise ValueError('spec and output must belong to this project')
    contract = root / 'business-plan.json'
    report = check_plan(root / 'plan.md', strict_route=True, strict_business=True,
                        business_plan_path=contract, render_spec_path=spec_path)
    if not report['passed']:
        raise ValueError('; '.join(report['errors']))
    data = read_object(contract)
    names = ['plan.md', 'business-plan.json', spec_path.name, 'runtime-probe.json', *spec['assets'].values()]
    names.extend(data['product_identity']['evidence_sources'])
    for item in data['evidence_map']:
        if not isinstance(item.get('sources'), list) or not item['sources']:
            raise ValueError('missing claim sources')
        names.extend(item['sources'])
    for screen in spec['screens']:
        if screen.get('background'):
            names.append(screen['background'])
        if screen.get('html_file'):
            html_rel = screen['html_file']
            names.append(html_rel)
            html_path = (root / html_rel).resolve()
            if not html_path.is_relative_to(root) or not html_path.is_file():
                raise ValueError(f'invalid project evidence: {html_rel}')
            html_text = html_path.read_text(encoding='utf-8')
            html_no_comments = re.sub(r"<!--.*?-->", " ", html_text, flags=re.DOTALL)
            for match in re.finditer(r"\{\{\s*file:([^{}]+?)\s*\}\}", html_no_comments):
                names.append(match.group(1).strip())
        names.extend(i['path'] for i in screen.get('images', []))
    if not spec['screens']:
        raise ValueError('empty screens')
    from review_policy import review_contract
    source = hashes(root, names)
    review_contract(data, spec, source, root=root)
    return source, len(spec['screens'])


def rendered(root, count):
    names = sorted(p.name for p in (root / 'screens').glob('*.png'))
    if set(names) != {f'{n:02d}.png' for n in range(1, count+1)}:
        raise ValueError('rendered screens differ from plan')
    return hashes(root, ['geometry.json', 'screen-map.json', *['screens/' + name for name in names]])


def validate_screen_map(root: Path, spec: dict, count: int) -> None:
    path = root / 'screen-map.json'
    mapping = read_object(path)
    expected = [screen['id'] for screen in spec.get('screens', [])]
    if list(mapping) != expected or len(mapping) != count:
        raise ValueError('screen-map does not preserve render-spec screen identity and order')
    for index, screen_id in enumerate(expected):
        item = mapping.get(screen_id)
        expected_name = f'screens/{index + 1:02d}.png'
        if not isinstance(item, dict) or item.get('png') != expected_name:
            raise ValueError(f'screen-map identity mismatch: {screen_id}')
        png = root / expected_name
        if item.get('sha256') != digest(png):
            raise ValueError(f'screen-map hash mismatch: {screen_id}')


def normalized_render_copy(spec: dict) -> str:
    parts: list[str] = []
    for screen in spec.get('screens', []):
        for key in ('title', 'subtitle'):
            if screen.get(key):
                parts.append(str(screen[key]))
        for module in screen.get('modules', []):
            if module.get('label'):
                parts.append(str(module['label']))
            if module.get('text'):
                parts.append(str(module['text']))
        if screen.get('caption'):
            parts.append(str(screen['caption']))
    return ''.join(''.join(parts).split())


def _extract_html_visible_text(raw_html: str) -> str:
    cleaned = re.sub(r"<(style|script)\b[^>]*>.*?</\1>", " ", raw_html, flags=re.IGNORECASE | re.DOTALL)
    cleaned = re.sub(r"<!--.*?-->", " ", cleaned, flags=re.DOTALL)
    cleaned = re.sub(r"<[^>]+>", " ", cleaned)
    return ''.join(unescape(cleaned).split())


def validate_copy_alignment(root: Path, spec: dict) -> None:
    copy_path = root / 'copy.txt'
    if not copy_path.is_file():
        return
    actual = ''.join(copy_path.read_text(encoding='utf-8').split())
    screens = spec.get('screens', [])
    if not any(screen.get('html_file') for screen in screens):
        expected = normalized_render_copy(spec)
        if expected != actual:
            raise ValueError('copy.txt 与 render-spec 最终成图文案不一致')
        return
    if not actual:
        raise ValueError('copy.txt 与 render-spec 最终成图文案不一致')
    for screen in screens:
        if screen.get('html_file'):
            title = ''.join(str(screen.get('title') or '').split())
            if not title:
                raise ValueError('copy.txt 与 render-spec 最终成图文案不一致')
            html_path = (root / screen['html_file']).resolve()
            if not html_path.is_relative_to(root) or not html_path.is_file():
                raise ValueError(f"invalid project evidence: {screen['html_file']}")
            html_visible = _extract_html_visible_text(html_path.read_text(encoding='utf-8'))
            if title not in html_visible or title not in actual:
                raise ValueError('copy.txt 与 render-spec 最终成图文案不一致')
        else:
            screen_expected = normalized_render_copy({'screens': [screen]})
            if screen_expected and screen_expected not in actual:
                raise ValueError('copy.txt 与 render-spec 最终成图文案不一致')


def technical(root):
    report = read_object(root / 'qa/layout-check.json')
    if report['technical_status'] != 'PASS' or report['long_image']['status'] != 'PASS':
        raise ValueError('technical check failed')
    names = ['qa/review-pack.json', 'qa/layout-check.json', 'qa/final-long.png', 'qa/overview.png']
    names.extend('qa/' + s['mobile_preview'] for s in report['screens'])
    return hashes(root, names)


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument('command', choices=['init','preflight','plan-gate','product-form','render','validate','review-record','business-gate','revoke','finalize'])
    parser.add_argument('--project-dir', type=Path, required=True)
    parser.add_argument('--spec', type=Path)
    parser.add_argument('--review-result', type=Path)
    parser.add_argument('--business-result', type=Path)
    parser.add_argument('--only-screens', nargs='*')
    parser.add_argument('--technical-only', action='store_true', help='isolated rendering, ineligible for approval')
    args = parser.parse_args()
    root = args.project_dir.resolve()
    root.mkdir(parents=True, exist_ok=True)
    state = load_state(root)
    steps = state['steps']
    cmd = args.command
    stage = {'init':'preflight', 'plan-gate':'plan_gate', 'product-form':'product_form', 'review-record':'review', 'business-gate':'business_gate', 'revoke':'business_gate'}.get(cmd, cmd)
    for key in STAGES[STAGES.index(stage):]:
        steps[key] = 'PENDING'
    state['status'] = 'PENDING'
    save_state(root, state)
    check = root / 'self-check.md'
    if check.exists():
        check.write_text('# Self check\n\nPENDING\n', encoding='utf-8')

    def finish(status, code=0, errors=None):
        state['status'] = status
        state['errors'] = errors or []
        if code:
            invalid = {'PLAN_FAIL':'plan_gate', 'BLOCKED_TECHNICAL':'validate',
                       'BLOCKED_REVIEW_INCOMPLETE':'review', 'BLOCKED_BUSINESS_RELEASE':'business_gate'}.get(status, stage)
            for key in STAGES[STAGES.index(invalid):]:
                steps[key] = 'BLOCKED'
            steps[stage] = 'BLOCKED'
            steps['finalize'] = 'BLOCKED'
        save_state(root, state)
        if check.exists() or status == 'FINAL_APPROVED':
            check.write_text(f'# Self check\n\n{status}\n', encoding='utf-8')
        print(json.dumps({'status': status, 'errors': errors or []}, ensure_ascii=False))
        return code

    if cmd == 'init':
        return finish('INITIALIZED')
    if cmd == 'preflight':
        code, output = command([sys.executable, str(PROBE), '--strict'], SKILL)
        (root / 'runtime-probe.json').write_text(output, encoding='utf-8')
        if code:
            return finish('BLOCKED_RUNTIME', code, [output])
        steps['preflight'] = 'PASS'
        return finish('PREFLIGHT_PASS')

    if cmd in ('plan-gate', 'product-form'):
        if steps.get('preflight') != 'PASS':
            return finish('BLOCKED_RUNTIME', 2, ['preflight required'])
        spec = args.spec.resolve() if args.spec else root / state.get('spec', 'render-spec.json')
        try:
            source, count = inputs(root, spec)
            state['inputs'] = source
            state['spec'] = spec.name
            state['screen_count'] = count
            steps[stage] = 'PASS'
            return finish('PLAN_GATE_PASS' if cmd == 'plan-gate' else 'PRODUCT_FORM_PASS')
        except (OSError, ValueError, KeyError, TypeError, AttributeError, IndexError) as exc:
            return finish('PLAN_FAIL', 2, [str(exc)])

    if cmd == 'revoke':
        if not args.business_result:
            return finish('REVOKED', 2, ['--business-result is required for revoke'])
        try:
            revocation = read_object(args.business_result)
            required = ('revoker_id', 'revoked_at', 'reason', 'approval_sha256')
            missing = [key for key in required if not isinstance(revocation.get(key), str) or not revocation[key].strip()]
            if missing:
                return finish('REVOKE_INVALID', 2, [f'revocation missing fields: {", ".join(missing)}'])
            release = root / 'business-release.json'
            if not release.is_file() or digest(release) != revocation['approval_sha256']:
                return finish('REVOKE_INVALID', 2, ['approval_sha256 does not match current business release'])
            revocation['status'] = 'REVOKED'
            write_json(root / 'revocation.json', revocation)
            state['revoked'] = True
            steps['business_gate'] = 'REVOKED'
            return finish('REVOKED', 0)
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
            return finish('REVOKE_INVALID', 2, [str(exc)])

    blocked = 'BLOCKED_BUSINESS_RELEASE'
    try:
        if cmd == 'review-record':
            blocked = 'BLOCKED_REVIEW_INCOMPLETE'
            review = read_object(args.review_result)
            errors = validate_independent_review(root, review)
            if errors:
                return finish(blocked, 2, errors)
        if cmd == 'business-gate':
            approval = read_object(args.business_result)
            errors = validate_business_release(root, approval)
            if errors:
                return finish(blocked, 2, errors)
        if cmd == 'finalize' and state.get('revoked'):
            return finish('REVOKED', 2, ['business approval has been revoked and requires a new run'])
        if cmd == 'finalize' and steps.get('business_gate') != 'PASS':
            return finish(blocked, 2, ['business release gate is not PASS'])
        if cmd == 'render' and args.technical_only:
            if not args.spec:
                return finish('RENDER_FAILED', 2, ['--spec is required for render --technical-only'])
            code, output = command([sys.executable, str(RENDER), '--spec', str(args.spec.resolve())], SKILL)
            return finish('TECHNICAL_ONLY' if not code else 'RENDER_FAILED', code, [output] if code else [])
        if steps.get('preflight') != 'PASS':
            raise ValueError('preflight required')
        blocked = 'PLAN_FAIL'
        spec = args.spec.resolve() if args.spec else root / state.get('spec', 'render-spec.json')
        source, count = inputs(root, spec)
        if cmd == 'render':
            if steps.get('plan_gate') != 'PASS' or steps.get('product_form') != 'PASS':
                raise ValueError('plan-gate and product-form stages are required before render')
            if source != state.get('inputs'):
                raise ValueError('plan or product-form inputs changed after gate')
            stage = 'render'
            run = [sys.executable, str(RENDER), '--spec', str(spec)]
            if args.only_screens:
                if state.get('inputs') != source or state.get('rendered') != rendered(root, count):
                    raise ValueError('changed inputs require full render')
                run += ['--only-screens', *args.only_screens]
            code, output = command(run, SKILL)
            (root / 'render-result.txt').write_text(output, encoding='utf-8')
            if code:
                return finish('RENDER_FAILED', code, [output])
            state.update(inputs=source, spec=spec.name, rendered=rendered(root, count))
            validate_screen_map(root, read_object(spec), count)
            validate_copy_alignment(root, read_object(spec))
            steps['render'] = 'PASS'
            return finish('RENDER_PASS')
        if any(steps.get(k) != 'PASS' for k in ('plan_gate','product_form','render')) or source != state.get('inputs'):
            raise ValueError('missing or changed plan, form or render inputs')
        blocked = 'BLOCKED_TECHNICAL'
        validate_screen_map(root, read_object(spec), count)
        validate_copy_alignment(root, read_object(spec))
        if state['rendered'] != rendered(root, count):
            raise ValueError('screens or geometry changed')
        if cmd == 'validate':
            report = root / 'qa'
            if report.exists():
                report.rename(root / ('qa-previous-' + datetime.now().strftime('%Y%m%d%H%M%S%f')))
            code, output = command([sys.executable, str(REVIEW_PACK), '--screens-dir', str(root / 'screens'),
                                    '--report-dir', str(report), '--expected-count', str(count)], SKILL)
            (root / 'validate-result.txt').write_text(output, encoding='utf-8')
            if code:
                return finish('VALIDATE_FAILED', code, [output])
            state['technical'] = technical(root)
            steps['validate'] = 'PASS'
            return finish('BUSINESS_REVIEW_PENDING')
        if steps.get('validate') != 'PASS' or state.get('technical') != technical(root):
            raise ValueError('technical evidence changed or missing')
        from review_policy import validate_review, review_contract, validate_bindings
        blocked = 'BLOCKED_REVIEW_INCOMPLETE'
        history = state.setdefault('review_history', [])
        review_path = root / 'review-result.json'
        if cmd != 'review-record':
            if steps.get('review') != 'PASS' or not history or digest(review_path) != state['review_sha256']:
                raise ValueError('review missing or changed')
            review = read_object(review_path)
            if review != history[-1]:
                raise ValueError('review does not match history')
        actual = {Path(k).name:v for k,v in state['rendered'].items() if k.startswith('screens/')}
        if review['screens_sha256'] != actual:
            raise ValueError('review receipt does not match current screens')
        errors = validate_independent_review(root, review)
        errors += validate_review(root, review, history if cmd == 'review-record' else history[:-1])
        if not errors:
            contract = review_contract(read_object(root / 'business-plan.json'), read_object(spec), source, root=root)
            previews = read_object(root / 'qa/review-pack.json')['sha256']
            if any(state['technical'][f'qa/{name[:-4]}-mobile.png'] != previews.get(name[:-4] + '-mobile.png') for name in contract):
                raise ValueError('mobile hash differs from review pack')
            errors += validate_bindings(review, contract, previews)
        files = review['independence']['source_files']
        if set(review['independence']['review_scope']) != set(actual):
            errors.append('review scope must match screen filenames')
        for prior in (history if cmd == 'review-record' else history[:-1]):
            failed = prior['blocking_items'] or prior['independent_blind_review'] != 'PASS' or prior['manual_readback'] != 'PASS'
            if failed and review['independent_blind_review'] == 'PASS' and (
                prior['reviewer_context'].strip().casefold() == review['reviewer_context'].strip().casefold()
                or prior['independence']['reviewer_id'].strip().casefold() == review['independence']['reviewer_id'].strip().casefold()
            ):
                errors.append('independent reassessment required after failure')
        if not {'screens/' + name for name in actual}.issubset(files):
            errors.append('every screen must be reviewed')
        if errors:
            return finish(blocked, 2, errors)
        if cmd == 'review-record':
            history.append(review)
            write_json(review_path, review)
            state['review_sha256'] = digest(review_path)
            state['review_files'] = hashes(root, files)
        if hashes(root, files) != state['review_files']:
            raise ValueError('review sources changed')
        if review['blocking_items'] or any(review[k] != 'PASS' for k in ('manual_readback','independent_blind_review')):
            return finish('BUSINESS_REVIEW_FAILED', 2, ['unresolved review findings'])
        if review['review_stage'] != 'FINAL_REVIEW' or review.get('reviewer_reliability') == 'LOW':
            return finish('BUSINESS_REVIEW_PENDING', 2, ['independent final review required'])
        if cmd == 'review-record':
            steps['review'] = 'PASS'
            return finish('BUSINESS_PASS')
        blocked = 'BLOCKED_BUSINESS_RELEASE'
        release = root / 'business-release.json'
        if cmd == 'finalize':
            approval = read_object(release)
        errors = validate_business_release(root, approval)
        if approval.get('review_sha256') != state['review_sha256']:
            errors.append('approval does not identify the current review')
        if errors:
            return finish(blocked, 2, errors)
        evidence = hashes(root, approval['evidence_files'])
        if cmd == 'business-gate':
            write_json(release, approval)
            state['approval_source'] = str(args.business_result.resolve())
            state['approval_digest'] = digest(args.business_result)
            state.update(release_sha256=digest(release), evidence=evidence)
            steps['business_gate'] = 'PASS'
            return finish('BUSINESS_RELEASE_PASS')
        if digest(Path(state['approval_source'])) != state['approval_digest']:
            raise ValueError('original approval changed')
        if digest(release) != state['release_sha256'] or evidence != state['evidence']:
            raise ValueError('approval or evidence changed')
        steps['finalize'] = 'PASS'
        return finish('FINAL_APPROVED')
    except (OSError, ValueError, KeyError, TypeError, AttributeError, IndexError) as exc:
        return finish(blocked, 2, [str(exc)])


if __name__ == '__main__':
    raise SystemExit(main())
