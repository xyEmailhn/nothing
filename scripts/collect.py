#!/usr/bin/env python3

import argparse
import csv
import hashlib
import json
import shutil
import subprocess
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ALLOWED_LICENSES = {
    "MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "ISC", "PSF-2.0", "MPL-2.0",
}

SKIP_DIRECTORIES = {
    ".git", "node_modules", "vendor", "vendors", "dist", "build", "target", "coverage",
}

SKIP_NAMES = {
    ".DS_Store", "package-lock.json", "pnpm-lock.yaml", "yarn.lock", "Pipfile.lock", "poetry.lock",
}

SECRET_MARKERS = (
    "private_key", "BEGIN RSA PRIVATE KEY", "BEGIN OPENSSH PRIVATE KEY",
    "api_key", "secret_key", "access_token", "ghp_",
)


def github_json(url: str, token: str | None) -> dict:
    headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def repo_metadata(owner: str, repo: str, token: str | None) -> dict:
    url = f"https://api.github.com/repos/{owner}/{repo}"
    return github_json(url, token)


def is_text(path: Path) -> bool:
    try:
        data = path.read_bytes()
    except OSError:
        return False
    if b"\0" in data:
        return False
    try:
        data.decode("utf-8")
        return True
    except UnicodeDecodeError:
        return False


def should_skip(path: Path, max_bytes: int) -> bool:
    if path.name in SKIP_NAMES or path.suffix.lower() in {".png", ".jpg", ".jpeg", ".gif", ".pdf", ".zip", ".gz", ".exe", ".dll", ".so", ".dylib", ".pyc", ".class"}:
        return True
    if any(part in SKIP_DIRECTORIES for part in path.parts):
        return True
    try:
        return path.stat().st_size > max_bytes
    except OSError:
        return True


def run_git(repo_dir: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo_dir), *args],
        check=True,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    ).stdout.strip()


def main() -> int:
    parser = argparse.ArgumentParser(description="Collect permissively licensed source code")
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--max-file-kb", type=int, default=1024)
    parser.add_argument("--keep-clones", action="store_true")
    args = parser.parse_args()

    token = None
    import os
    token = os.environ.get("GITHUB_TOKEN")

    args.output.mkdir(parents=True, exist_ok=True)
    raw_dir = args.output / "raw"
    corpus_dir = args.output / "corpus"
    raw_dir.mkdir(parents=True, exist_ok=True)
    corpus_dir.mkdir(parents=True, exist_ok=True)

    seen: set[str] = set()
    manifest_path = args.output / "manifest.jsonl"
    collected = 0
    skipped_license = 0

    with args.config.open(newline="", encoding="utf-8") as config_file, manifest_path.open("w", encoding="utf-8") as manifest:
        for row in csv.DictReader(config_file):
            owner = row["owner"].strip()
            repo = row["repo"].strip()
            print(f"Processing {owner}/{repo}", file=sys.stderr)

            try:
                metadata = repo_metadata(owner, repo, token)
            except Exception as exc:
                print(f"  skipped: metadata unavailable ({exc})", file=sys.stderr)
                continue

            license_data = metadata.get("license") or {}
            spdx = license_data.get("spdx_id")
            if spdx not in ALLOWED_LICENSES:
                print(f"  skipped: license {spdx!r} is not allowlisted", file=sys.stderr)
                skipped_license += 1
                continue

            row_allowed = {item.strip() for item in row.get("allowed_licenses", "").split(",") if item.strip()}
            if row_allowed and spdx not in row_allowed:
                print(f"  skipped: license {spdx!r} is not allowed by config", file=sys.stderr)
                skipped_license += 1
                continue

            clone_dir = raw_dir / owner / repo
            clone_dir.parent.mkdir(parents=True, exist_ok=True)
            if clone_dir.exists():
                shutil.rmtree(clone_dir)

            clone_url = metadata["clone_url"]
            subprocess.run(["git", "clone", "--depth", "1", "--quiet", clone_url, str(clone_dir)], check=True)
            sha = run_git(clone_dir, "rev-parse", "HEAD")

            for path in clone_dir.rglob("*"):
                if not path.is_file() or should_skip(path.relative_to(clone_dir), args.max_file_kb * 1024):
                    continue
                if not is_text(path):
                    continue

                content = path.read_bytes()
                lower = content[:65536].lower()
                if any(marker.lower().encode() in lower for marker in SECRET_MARKERS):
                    continue

                digest = hashlib.sha256(content).hexdigest()
                if digest in seen:
                    continue
                seen.add(digest)

                relative = path.relative_to(clone_dir)
                destination = corpus_dir / digest[:2] / f"{digest}{path.suffix.lower()}"
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(path, destination)

                record = {
                    "repository": f"{owner}/{repo}",
                    "commit": sha,
                    "path": relative.as_posix(),
                    "url": f"https://github.com/{owner}/{repo}/blob/{sha}/{relative.as_posix()}",
                    "license": spdx,
                    "sha256": digest,
                    "output": destination.as_posix(),
                    "category": row["category"].strip(),
                    "language": row["language"].strip(),
                    "collected_at": datetime.now(timezone.utc).isoformat(),
                }
                manifest.write(json.dumps(record, ensure_ascii=False) + "\n")
                collected += 1

            if not args.keep_clones:
                shutil.rmtree(clone_dir)

    print(f"Collected {collected} unique text files; skipped {skipped_license} license violations")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
