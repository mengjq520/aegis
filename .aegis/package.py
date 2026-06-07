#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Package Aegis source assets into a distributable zip."""

from __future__ import annotations

import argparse
import io
import json
import zipfile
from datetime import datetime
from pathlib import Path

AEGIS_ROOT = Path(__file__).resolve().parents[1]
DIST_DIR = AEGIS_ROOT / "dist"
MANIFEST = AEGIS_ROOT / "skills" / "install-manifest.json"

PACK_DIRS = [
    "agents",
    "hooks",
    "rules",
    "output-styles",
    "workflows",
    ".aegis/templates",
]

PACK_FILES = [
    ".aegis/deploy.py",
    ".aegis/doctor.py",
    ".aegis/installer_gui.py",
    ".aegis/package.py",
    ".aegis/sync.py",
    "settings.json",
    "settings.local.json",
    "CLAUDE.local.md",
    ".mcp.json",
    "install.sh",
    "install.ps1",
    "INSTALLING.md",
]

EXCLUDE_SUFFIXES = {".pyc", ".bak", ".DS_Store"}
EXCLUDE_NAMES = {"__pycache__", ".gitkeep"}

README_CONTENT = """# Aegis Framework 安装说明

## 桌面安装器（推荐）

```bash
python3 .aegis/installer_gui.py
```

选择目标项目目录后点击“安装”，Aegis 会把当前框架源资产生成到目标项目的 `.claude/` 目录。

## 命令行安装

```bash
python3 .aegis/deploy.py /path/to/your-project
```

预览：

```bash
python3 .aegis/deploy.py /path/to/your-project --dry-run
```

覆盖升级：

```bash
python3 .aegis/deploy.py /path/to/your-project --force
```

## 说明

分发包本身是框架源资产，不需要 `.claude/`。`.claude/` 只会生成到用户选择的目标项目中。
"""


def should_exclude(path: Path) -> bool:
    return path.suffix in EXCLUDE_SUFFIXES or path.name in EXCLUDE_NAMES


def core_skill_dirs() -> list[str]:
    if not MANIFEST.exists():
        return []
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    return [f"skills/{name}" for name in manifest.get("core", [])]


def write_path(zf: zipfile.ZipFile, prefix: str, file: Path) -> None:
    arcname = prefix + str(file.relative_to(AEGIS_ROOT)).replace("\\", "/")
    info = zipfile.ZipInfo(arcname)
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = (0o755 if file.suffix in {".sh", ".py", ".js"} else 0o644) << 16
    zf.writestr(info, file.read_bytes())


def build_zip(version: str) -> bytes:
    prefix = f"aegis-framework-{version}/"
    buf = io.BytesIO()

    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for rel in PACK_DIRS + core_skill_dirs():
            src = AEGIS_ROOT / rel
            if not src.exists():
                print(f"  WARN missing source directory: {rel}")
                continue
            for file in sorted(src.rglob("*")):
                if file.is_file() and not should_exclude(file):
                    write_path(zf, prefix, file)

        for rel in PACK_FILES:
            src = AEGIS_ROOT / rel
            if not src.exists():
                print(f"  WARN missing source file: {rel}")
                continue
            write_path(zf, prefix, src)

        zf.writestr(prefix + "README.md", README_CONTENT.encode("utf-8"))

    return buf.getvalue()


def main() -> None:
    parser = argparse.ArgumentParser(description="Package Aegis source assets")
    parser.add_argument("--version", default=None, help="Version, default YYYY.MM.DD")
    args = parser.parse_args()

    version = args.version or datetime.now().strftime("%Y.%m.%d")
    DIST_DIR.mkdir(exist_ok=True)
    for old in DIST_DIR.glob("aegis-framework-*.zip"):
        old.unlink()

    out_path = DIST_DIR / f"aegis-framework-{version}.zip"
    out_path.write_bytes(build_zip(version))

    with zipfile.ZipFile(out_path) as zf:
        file_count = len([name for name in zf.namelist() if not name.endswith("/")])

    print(f"Packaged {file_count} files -> {out_path}")


if __name__ == "__main__":
    main()
