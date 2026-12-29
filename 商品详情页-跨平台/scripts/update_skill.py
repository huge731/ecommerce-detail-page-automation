#!/usr/bin/env python3
"""Check and install a newer GitHub version of this skill (release asset or repository zipball).

The script keeps the current installation when access, download, checksum, or
staging validation fails. It supports GitHub API access (public repos need no
token) and local fixture files for deterministic update-flow tests.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Any


class UpdateError(RuntimeError):
    pass


def version_tuple(value: str) -> tuple[int, int, int]:
    match = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)", str(value).strip())
    if not match:
        raise UpdateError(f"invalid semantic version: {value}")
    return tuple(int(item) for item in match.groups())


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def write_status(status: str, **fields: Any) -> int:
    result = {"status": status, **fields}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if status in {"UPDATED", "CURRENT", "UPDATE_AVAILABLE", "CHECK_UNAVAILABLE"} else 1


def request_bytes(url: str, token: str | None = None, accept: str = "application/json") -> bytes:
    headers = {"Accept": accept, "User-Agent": "detail-page-skill-updater/1.13.1"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.read()
    except urllib.error.HTTPError as error:
        raise UpdateError(f"GitHub HTTP {error.code} for {url}") from error
    except urllib.error.URLError as error:
        raise UpdateError(f"GitHub connection failed for {url}: {error.reason}") from error


def fetch_remote_manifest(args: argparse.Namespace, local_manifest: dict[str, Any]) -> dict[str, Any]:
    if args.remote_manifest:
        source = Path(args.remote_manifest)
        if source.exists():
            return read_json(source)
        raw = request_bytes(args.remote_manifest)
        return json.loads(raw.decode("utf-8"))

    source = local_manifest.get("update_source", {})
    repository = os.environ.get("DETAIL_SKILL_GITHUB_REPO")
    if not repository:
        repository = source.get("repository")
    if not repository and source.get("repository_env"):
        repository = os.environ.get(str(source["repository_env"]))
    if not repository:
        raise UpdateError("DETAIL_SKILL_GITHUB_REPO is not configured")

    path = os.environ.get("DETAIL_SKILL_GITHUB_MANIFEST_PATH") or source.get("manifest_path", "latest.json")
    ref = os.environ.get("DETAIL_SKILL_GITHUB_REF") or source.get("ref", "main")
    encoded_path = urllib.parse.quote(str(path), safe="/")
    token = os.environ.get("DETAIL_SKILL_GITHUB_TOKEN") or os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        raw_url = f"https://raw.githubusercontent.com/{repository}/{urllib.parse.quote(str(ref), safe='')}/{encoded_path}"
        try:
            return json.loads(request_bytes(raw_url).decode("utf-8"))
        except UpdateError:
            pass
    url = f"https://api.github.com/repos/{repository}/contents/{encoded_path}?ref={urllib.parse.quote(str(ref))}"
    payload = json.loads(request_bytes(url, token).decode("utf-8"))
    if payload.get("encoding") == "base64":
        content = base64.b64decode(payload["content"]).decode("utf-8")
    elif "content" in payload:
        content = payload["content"]
    else:
        raise UpdateError("remote manifest response has no content")
    return json.loads(content)


def download_asset(args: argparse.Namespace, remote: dict[str, Any], local_manifest: dict[str, Any], output: Path) -> None:
    if args.asset:
        source = Path(args.asset)
        if source.exists():
            shutil.copyfile(source, output)
            return
        raw = request_bytes(args.asset, os.environ.get("DETAIL_SKILL_GITHUB_TOKEN"))
        output.write_bytes(raw)
        return

    source = local_manifest.get("update_source", {})
    repository = os.environ.get("DETAIL_SKILL_GITHUB_REPO") or source.get("repository")
    if not repository and source.get("repository_env"):
        repository = os.environ.get(str(source["repository_env"]))
    if not repository:
        raise UpdateError("GitHub repository is not configured")
    token = os.environ.get("DETAIL_SKILL_GITHUB_TOKEN") or os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")

    if remote.get("source_mode") == "zipball":
        ref = str(remote.get("source_ref") or remote.get("release_tag") or os.environ.get("DETAIL_SKILL_GITHUB_REF") or source.get("ref", "main"))
        encoded_ref = urllib.parse.quote(ref, safe="")
        if not token:
            kind = "tags" if remote.get("release_tag") and ref == str(remote.get("release_tag")) else "heads"
            archive_url = f"https://github.com/{repository}/archive/refs/{kind}/{encoded_ref}.zip"
            try:
                output.write_bytes(request_bytes(archive_url, None, "application/zip"))
                return
            except UpdateError:
                pass
        zipball_url = f"https://api.github.com/repos/{repository}/zipball/{encoded_ref}"
        output.write_bytes(request_bytes(zipball_url, token, "application/vnd.github+json"))
        return

    tag = remote.get("release_tag") or f"v{remote['version']}"
    release_url = f"https://api.github.com/repos/{repository}/releases/tags/{urllib.parse.quote(str(tag))}"
    release = json.loads(request_bytes(release_url, token).decode("utf-8"))
    asset_name = remote.get("asset_name")
    assets = release.get("assets", [])
    asset = next((item for item in assets if item.get("name") == asset_name), None)
    if not asset:
        raise UpdateError(f"release asset not found: {asset_name}")
    output.write_bytes(request_bytes(asset["url"], token, "application/octet-stream"))


def _safe_extract_zip(package: zipfile.ZipFile, dest: Path) -> None:
    dest_resolved = dest.resolve()
    dest_resolved.mkdir(parents=True, exist_ok=True)
    for info in package.infolist():
        name = info.filename
        if "\x00" in name:
            raise UpdateError(f"unsafe zip entry path: {name!r}")
        parts = name.replace("\\", "/").split("/")
        if (
            name.startswith(("/", "\\"))
            or PureWindowsPath(name).drive
            or PureWindowsPath(name).is_absolute()
            or PurePosixPath(name).is_absolute()
            or ".." in parts
        ):
            raise UpdateError(f"unsafe zip entry path: {name!r}")
        target = (dest_resolved / name).resolve()
        if target != dest_resolved and not target.is_relative_to(dest_resolved):
            raise UpdateError(f"zip entry escapes destination: {name!r}")
        package.extract(info, dest_resolved)


def find_skill_root(staging: Path, skill_id: str) -> Path:
    candidates = []
    for manifest_path in staging.rglob("skill-manifest.json"):
        root = manifest_path.parent
        if (root / "SKILL.md").exists():
            candidates.append(root)
    if not candidates:
        for skill_path in staging.rglob("SKILL.md"):
            candidates.append(skill_path.parent)
    for candidate in candidates:
        try:
            manifest = read_json(candidate / "skill-manifest.json")
        except (OSError, json.JSONDecodeError):
            continue
        if manifest.get("skill_id") == skill_id:
            return candidate
    if len(candidates) == 1:
        return candidates[0]
    raise UpdateError("could not identify one installed skill directory in package")


def validate_staging(root: Path, remote: dict[str, Any], local_manifest: dict[str, Any]) -> None:
    expected_version = str(remote["version"])
    expected_files = remote.get("required_files") or local_manifest.get("required_files", [])
    missing = [item for item in expected_files if not (root / item).exists()]
    if missing:
        raise UpdateError(f"staged package is missing files: {missing}")
    manifest = read_json(root / "skill-manifest.json")
    if manifest.get("skill_id") != local_manifest.get("skill_id"):
        raise UpdateError("staged package skill_id does not match current skill")
    if version_tuple(str(manifest.get("version"))) != version_tuple(expected_version):
        raise UpdateError("staged package version does not match remote manifest")
    frontmatter = (root / "SKILL.md").read_text(encoding="utf-8")
    if f'version: "{expected_version}"' not in frontmatter:
        raise UpdateError("SKILL.md version does not match remote manifest")
    charts = list(root.glob("流程图-v*.md"))
    expected_chart = root / f"流程图-v{expected_version}.md"
    if not expected_chart.exists() or len(charts) != 1:
        raise UpdateError("staged package must contain exactly one current flowchart")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skill-root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--remote-manifest", help="local path or URL for deterministic testing")
    parser.add_argument("--asset", help="local path or URL for deterministic testing")
    parser.add_argument("--check-only", action="store_true", help="compare versions without installing")
    args = parser.parse_args()

    root = args.skill_root.resolve()
    local_path = root / "skill-manifest.json"
    if not local_path.exists():
        return write_status("UPDATE_FAILED", reason="local skill-manifest.json is missing")

    try:
        local = read_json(local_path)
        remote = fetch_remote_manifest(args, local)
        if remote.get("skill_id") != local.get("skill_id"):
            raise UpdateError("remote skill_id does not match local skill")
        local_version = str(local["version"])
        remote_version = str(remote["version"])
        if version_tuple(remote_version) <= version_tuple(local_version):
            return write_status("CURRENT", local_version=local_version, remote_version=remote_version)
        if args.check_only:
            return write_status("UPDATE_AVAILABLE", local_version=local_version, remote_version=remote_version)

        zipball_mode = remote.get("source_mode") == "zipball"
        expected_hash = remote.get("asset_sha256")
        if expected_hash is not None:
            if not isinstance(expected_hash, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", expected_hash):
                raise UpdateError("remote manifest must contain a valid asset SHA256")
        elif not zipball_mode:
            raise UpdateError("remote manifest must contain a valid asset SHA256")
        with tempfile.TemporaryDirectory(prefix="detail_skill_update_") as temp_name:
            temp = Path(temp_name)
            archive = temp / "skill.zip"
            download_asset(args, remote, local, archive)
            if expected_hash is not None:
                actual_hash = hashlib.sha256(archive.read_bytes()).hexdigest()
                if actual_hash.lower() != expected_hash.lower():
                    raise UpdateError("release asset SHA256 mismatch")
            extract = temp / "extract"
            with zipfile.ZipFile(archive) as package:
                _safe_extract_zip(package, extract)
            staged_root = find_skill_root(extract, str(local["skill_id"]))
            validate_staging(staged_root, remote, local)
            # Windows cannot move a directory while this process is using it as
            # the current working directory. Agents commonly run this script
            # from the Skill root, so leave that directory before replacement.
            current_directory = Path.cwd().resolve()
            if current_directory == root or root in current_directory.parents:
                os.chdir(root.parent)
            backup = root.parent / f"{root.name}.backup-{local_version}"
            if backup.exists():
                shutil.rmtree(backup)
            shutil.move(str(root), str(backup))
            try:
                shutil.move(str(staged_root), str(root))
                for preserved_name in ("custom", "feedback"):
                    source = backup / preserved_name
                    target = root / preserved_name
                    if source.is_dir():
                        shutil.copytree(source, target, dirs_exist_ok=True)
            except Exception:
                if root.exists():
                    shutil.rmtree(root)
                shutil.move(str(backup), str(root))
                raise
            return write_status("UPDATED", old_version=local_version, new_version=remote_version, backup=str(backup))
    except (UpdateError, OSError, zipfile.BadZipFile, json.JSONDecodeError) as error:
        return write_status("CHECK_UNAVAILABLE" if "configured" in str(error) or "connection" in str(error) or "HTTP" in str(error) else "UPDATE_FAILED", reason=str(error))


if __name__ == "__main__":
    raise SystemExit(main())
