#!/usr/bin/env python3
"""Read local dev-hub settings for dev-workitem inbox mode.

Exit codes:
  0  products found (stdout JSON)
  2  PRODUCT_UNCONFIGURED
  1  usage / IO error
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

PRODUCT_RE = re.compile(r"CP-[A-Za-z0-9]+-\d+(?:\.\d+)*")
DEVPRODUCTS_LINE_RE = re.compile(
    r"^\s*[-*]?\s*`?devProducts`?\s*[：:]\s*(.+)$",
    re.IGNORECASE | re.MULTILINE,
)
MODIFIER_LINE_RE = re.compile(
    r"^\s*[-*]?\s*`?(?:devModifier|modifier)`?\s*[：:]\s*([A-Za-z][A-Za-z0-9._-]*)\s*$",
    re.IGNORECASE | re.MULTILINE,
)


def project_dir() -> Path:
    # Prefer explicit project root; fall back to cwd. Never assume Unix-only env.
    for key in ("CLAUDE_PROJECT_DIR", "CURSOR_PROJECT_DIR", "AEGIS_PROJECT_DIR"):
        val = os.environ.get(key)
        if val and str(val).strip():
            return Path(val).expanduser().resolve()
    return Path.cwd().resolve()


def read_text(path: Path) -> str:
    # utf-8-sig tolerates Windows BOM without breaking Unix files.
    return path.read_text(encoding="utf-8-sig")


def candidate_paths(root: Path) -> list[Path]:
    return [
        root / "CLAUDE.local.md",
        # Legacy fallback only. AEGIS.md assigns business-local facts to the root file.
        root / ".claude" / "CLAUDE.local.md",
    ]


def extract_products(text: str) -> list[str]:
    products: list[str] = []
    seen: set[str] = set()
    for match in DEVPRODUCTS_LINE_RE.finditer(text):
        for prod in PRODUCT_RE.findall(match.group(1)):
            if prod not in seen:
                seen.add(prod)
                products.append(prod)
    if products:
        return products
    # Fallback: any CP- line near "devProducts" heading context already covered;
    # last resort scan whole file for product ids only if header present.
    if re.search(r"devProducts|dev-hub\s*产品线", text, re.IGNORECASE):
        for prod in PRODUCT_RE.findall(text):
            if prod not in seen:
                seen.add(prod)
                products.append(prod)
    return products


def resolve(root: Path) -> tuple[list[str], str | None]:
    for path in candidate_paths(root):
        if not path.is_file():
            continue
        try:
            text = read_text(path)
        except OSError:
            continue
        products = extract_products(text)
        if products:
            return products, str(path)
    return [], None


def resolve_modifier(root: Path) -> tuple[str | None, str | None]:
    for path in candidate_paths(root):
        if not path.is_file():
            continue
        try:
            text = read_text(path)
        except OSError:
            continue
        match = MODIFIER_LINE_RE.search(text)
        if match:
            return match.group(1), str(path)
    return None, None


def parse_products_arg(raw: str) -> list[str]:
    parts = re.split(r"[,，、\s]+", raw.strip())
    products = [p for p in parts if PRODUCT_RE.fullmatch(p)]
    if not products:
        raise SystemExit("no valid product ids (expected CP-xxx-n.n)")
    # preserve order, unique
    seen: set[str] = set()
    out: list[str] = []
    for p in products:
        if p not in seen:
            seen.add(p)
            out.append(p)
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description="Resolve devProducts without writing files")
    parser.add_argument(
        "--project-dir",
        help="override CLAUDE_PROJECT_DIR / cwd",
    )
    args = parser.parse_args()
    root = Path(args.project_dir).resolve() if args.project_dir else project_dir()

    products, source = resolve(root)
    if not products:
        print(
            json.dumps(
                {
                    "error": "PRODUCT_UNCONFIGURED",
                    "checked": [str(p) for p in candidate_paths(root)],
                },
                ensure_ascii=False,
            ),
            file=sys.stderr,
        )
        return 2

    print(json.dumps({"products": products, "source": source}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
