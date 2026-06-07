#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Aegis source validation / target runtime generation.

The framework repository itself does not need a `.claude/` runtime directory.
Use this script without a target to validate source assets, or pass a target
project directory to generate that project's `.claude/` runtime assets.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import deploy
import doctor


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate Aegis source or install it into a target project")
    parser.add_argument("target", nargs="?", help="Optional target project directory")
    parser.add_argument("--dry-run", action="store_true", help="Preview target installation")
    parser.add_argument("--force", action="store_true", help="Overwrite target runtime assets")
    args = parser.parse_args()

    if args.target:
        deploy.deploy_to_project(Path(args.target), dry_run=args.dry_run, force=args.force)
        return 0

    print("Validating Aegis source assets. No local .claude/ runtime is generated.")
    return doctor.main()


if __name__ == "__main__":
    sys.exit(main())
