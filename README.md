# AI Code Training Data

A reproducible corpus-building workspace for collecting **high-quality, source-attributed, permissively licensed** open-source code.

## Repository layout

- `config/repos.csv` — curated repository allowlist
- `scripts/collect.py` — license check, shallow clone, file filtering, deduplication, and manifest generation
- `data/raw/` — downloaded repository snapshots (generated locally, normally not committed)
- `data/corpus/` — generated corpus artifacts (normally not committed)
- `data/manifest.jsonl` — provenance for every retained file
- `docs/collection-policy.md` — inclusion, exclusion, and compliance rules

## Requirements

- Python 3.10+
- Git
- GitHub access token (optional for private API rate limits)

```bash
python3 scripts/collect.py --config config/repos.csv --output data
```

Set `GITHUB_TOKEN` to raise API rate limits:

```bash
export GITHUB_TOKEN=ghp_example
python3 scripts/collect.py --config config/repos.csv --output data
```

## Licensing

A repository is retained only when its SPDX license is explicitly allowlisted in `config/repos.csv` or defaults to an allowed permissive license in the collector. The collector does not treat the absence of license metadata as permission to copy code.

This repository's tooling is MIT licensed. Each collected source file must retain its repository provenance and its own upstream license remains applicable.

## Data policy

The collector excludes generated, vendored, binary, secret-like, and very large files. It also emits a manifest and deduplicates exact file content while preserving provenance for all included source files.

Do not commit API tokens or personal data. Review the manifest and generated corpus before publishing derivatives.
