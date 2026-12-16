#!/usr/bin/env python3
"""Validate JARVIS AI documentation integrity.

Checks:
  1. Every relative Markdown link (in *.md and .cursor/rules/*.mdc) resolves to a file.
  2. Every requirement ID referenced anywhere is defined in the requirement catalogs.
  3. Every defined requirement ID appears in REQUIREMENTS-TRACEABILITY.md.
  4. Every doc under docs/ has a top-level heading and a Version header line.
  5. Fenced code blocks are balanced (catches unclosed mermaid/yaml blocks).
  6. OPENAPI.yaml parses (when PyYAML is installed).

Exit code 0 when all checks pass, 1 otherwise.
Usage: python3 scripts/validate-docs.py [--quiet]
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
CATALOGS = [
    DOCS / "01-product" / "FUNCTIONAL-REQUIREMENTS.md",
    DOCS / "01-product" / "NON-FUNCTIONAL-REQUIREMENTS.md",
]
TRACEABILITY = DOCS / "16-validation" / "REQUIREMENTS-TRACEABILITY.md"
OPENAPI = DOCS / "07-api" / "OPENAPI.yaml"

REQ_PREFIXES = (
    "AI|VOICE|VISION|DESKTOP|MEMORY|DEV|SYSTEM|AUTO|NEWS|PROD|PLUG|SEC|API|UI|PERF|TEST"
)
REQ_RE = re.compile(rf"(?<![A-Za-z0-9-])(?:{REQ_PREFIXES})-\d{{3}}(?![0-9])")
REQ_DEF_RE = re.compile(rf"^\|\s*`?((?:{REQ_PREFIXES})-\d{{3}})`?\s*\|", re.MULTILINE)
LINK_RE = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
VERSION_RE = re.compile(r"^\*\*(?:Document )?Version:\*\*", re.MULTILINE)


def doc_files() -> list[Path]:
    files = sorted(ROOT.glob("*.md")) + sorted(DOCS.rglob("*.md"))
    files += sorted((ROOT / ".cursor").rglob("*.mdc"))
    return files


def strip_code(text: str) -> str:
    """Remove fenced and inline code so IDs/links in examples are ignored for links."""
    text = re.sub(r"```.*?```", "", text, flags=re.DOTALL)
    return text


def check_links(files: list[Path]) -> list[str]:
    errors = []
    for f in files:
        text = strip_code(f.read_text(encoding="utf-8"))
        for target in LINK_RE.findall(text):
            if re.match(r"^[a-z][a-z0-9+.-]*:", target) or target.startswith("#"):
                continue
            path = target.split("#", 1)[0]
            if not path:
                continue
            if not (f.parent / path).resolve().exists():
                errors.append(f"{f.relative_to(ROOT)}: broken link -> {target}")
    return errors


def defined_requirements() -> set[str]:
    ids: set[str] = set()
    for cat in CATALOGS:
        if not cat.exists():
            continue
        ids.update(REQ_DEF_RE.findall(cat.read_text(encoding="utf-8")))
    return ids


def check_requirements(files: list[Path], defined: set[str]) -> list[str]:
    errors = []
    missing_catalogs = [c for c in CATALOGS if not c.exists()]
    for c in missing_catalogs:
        errors.append(f"missing requirement catalog: {c.relative_to(ROOT)}")
    if not defined:
        return errors + ["no requirement IDs found in catalogs"]
    for f in files:
        for rid in sorted(set(REQ_RE.findall(f.read_text(encoding="utf-8")))):
            if rid not in defined:
                errors.append(f"{f.relative_to(ROOT)}: undefined requirement ID {rid}")
    if TRACEABILITY.exists():
        traced = set(REQ_RE.findall(TRACEABILITY.read_text(encoding="utf-8")))
        for rid in sorted(defined - traced):
            errors.append(f"{TRACEABILITY.relative_to(ROOT)}: requirement {rid} not traced")
    else:
        errors.append(f"missing {TRACEABILITY.relative_to(ROOT)}")
    return errors


def check_structure(files: list[Path]) -> list[str]:
    errors = []
    for f in files:
        text = f.read_text(encoding="utf-8")
        rel = f.relative_to(ROOT)
        if text.count("```") % 2:
            errors.append(f"{rel}: unbalanced ``` code fence")
        if DOCS in f.parents:
            if not re.search(r"^# \S", text, re.MULTILINE):
                errors.append(f"{rel}: missing top-level '# ' heading")
            if not VERSION_RE.search(text):
                errors.append(f"{rel}: missing **Version:** header line")
    return errors


def check_openapi() -> tuple[list[str], list[str]]:
    if not OPENAPI.exists():
        return [f"missing {OPENAPI.relative_to(ROOT)}"], []
    try:
        import yaml  # type: ignore[import-untyped]
    except ImportError:
        return [], ["PyYAML not installed; skipped OPENAPI.yaml parse check"]
    try:
        spec = yaml.safe_load(OPENAPI.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        return [f"{OPENAPI.relative_to(ROOT)}: YAML parse error: {exc}"], []
    if not isinstance(spec, dict) or "openapi" not in spec or "paths" not in spec:
        return [f"{OPENAPI.relative_to(ROOT)}: missing 'openapi' or 'paths' key"], []
    return [], []


def main() -> int:
    quiet = "--quiet" in sys.argv
    files = doc_files()
    defined = defined_requirements()
    errors: list[str] = []
    errors += check_links(files)
    errors += check_requirements(files, defined)
    errors += check_structure(files)
    api_errors, warnings = check_openapi()
    errors += api_errors

    for w in warnings:
        print(f"WARN  {w}")
    for e in errors:
        print(f"ERROR {e}")
    if not quiet or errors:
        print(
            f"\nChecked {len(files)} files, {len(defined)} requirement IDs: "
            f"{len(errors)} error(s), {len(warnings)} warning(s)."
        )
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
