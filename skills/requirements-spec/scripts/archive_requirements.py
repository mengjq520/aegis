#!/usr/bin/env python3
"""将通过定稿校验的需求规格说明书归档到 docs/requirements/<模块目录>/V<版本号>/<产品简称>-需求规格说明书-<需求编号>-<功能简述>.md。"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CHECK_UNDERSTANDING = HERE / "check_understanding.py"
CHECK_REQUIREMENTS = HERE / "check_requirements.py"
CHECK_TRACE = HERE / "check_trace.py"
sys.path.insert(0, str(HERE.parents[1] / "aegis-mode" / "scripts"))
from doc_naming import (  # noqa: E402
    NamingError,
    build_company_filename,
    build_docs_archive_path,
    extract_req_title,
    infer_product_from_module,
    parse_headers,
    parse_version_string,
)


class ArchiveError(RuntimeError):
    pass


def run_validator(script: Path, args: list[str]) -> tuple[int, str]:
    proc = subprocess.run(
        [sys.executable, str(script), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return proc.returncode, (proc.stdout + "\n" + proc.stderr).strip()


def build_archive_relative_path(
    req_text: str,
    *,
    product: str | None = None,
    req_num: str | None = None,
    summary: str | None = None,
    module: str | None = None,
    version: str | None = None,
    doc_type: str = "需求规格说明书",
) -> Path:
    try:
        headers = parse_headers(req_text)
        raw_ver = version if version is not None else headers.get("目标版本", "")
        parsed_mod, v_dir = parse_version_string(raw_ver, default_if_generic="V1.0")

        raw_product = product or infer_product_from_module(parsed_mod)
        if not raw_product:
            raise ArchiveError("缺少产品简称，请传入 --product（或提供含产品前缀的 --version 如 XBRL6.5V202503.03.009）")
        raw_req = req_num or headers.get("需求编号")
        if not raw_req:
            raise ArchiveError("缺少需求编号，请传入 --req-num 或在 requirements.md 头部填写「- 需求编号：」")
        raw_summary = summary or extract_req_title(req_text)
        if not raw_summary:
            raise ArchiveError("缺少功能简述，请传入 --summary")

        filename = build_company_filename(raw_product, doc_type, raw_req, raw_summary, strip_inner_hyphens=True)
        return build_docs_archive_path("requirements", module=module or parsed_mod or raw_product.replace("-", ""), version_dir=v_dir, filename=filename)
    except NamingError as exc:
        raise ArchiveError(str(exc)) from exc


def archive_requirements(
    source: Path,
    understanding: Path,
    project_dir: Path,
    *,
    product: str | None = None,
    req_num: str | None = None,
    summary: str | None = None,
    module: str | None = None,
    version: str | None = None,
) -> dict:
    if not source.is_file():
        raise ArchiveError(f"需求源文件不存在：{source}")
    if not understanding.is_file():
        raise ArchiveError(f"需求理解稿不存在：{understanding}")

    root_args = ["--root", str(project_dir.resolve())]
    rc_u, out_u = run_validator(CHECK_UNDERSTANDING, [str(understanding), *root_args])
    if rc_u != 0:
        raise ArchiveError(f"需求理解稿未通过 check_understanding.py（退出码 {rc_u}），禁止归档到 docs/：\n{out_u}")

    rc_r, out_r = run_validator(CHECK_REQUIREMENTS, [str(source)])
    if rc_r == 3:
        raise ArchiveError(f"requirements.md 仍含「待确认（阻塞）」（退出码 3），仅允许保存在 .aegis/work/ 过程目录，禁止归档到 docs/：\n{out_r}")
    if rc_r != 0:
        raise ArchiveError(f"requirements.md 未通过 check_requirements.py（退出码 {rc_r}），禁止归档到 docs/：\n{out_r}")

    rc_t, out_t = run_validator(CHECK_TRACE, [str(source), str(understanding)])
    if rc_t != 0:
        raise ArchiveError(f"requirements.md 未通过 check_trace.py（退出码 {rc_t}），禁止归档到 docs/：\n{out_t}")

    raw_bytes = source.read_bytes()
    rel_path = build_archive_relative_path(
        raw_bytes.decode("utf-8"),
        product=product,
        req_num=req_num,
        summary=summary,
        module=module,
        version=version,
    )
    dest = project_dir.resolve() / rel_path
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(f".{dest.name}.{os.getpid()}.tmp")
    tmp.write_bytes(raw_bytes)
    tmp.replace(dest)
    return {
        "status": "ARCHIVED",
        "archive_path": str(dest),
        "relative_path": rel_path.as_posix(),
        "filename": dest.name,
        "sha256": hashlib.sha256(raw_bytes).hexdigest(),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--source", type=Path, required=True, help=".aegis/work/ 下的定稿 requirements.md 路径")
    ap.add_argument("--understanding", type=Path, required=True, help=".aegis/work/ 下配对的 understanding.md 路径")
    ap.add_argument("--project-dir", type=Path, default=Path.cwd(), help="项目根目录")
    ap.add_argument("--product", help="产品简称")
    ap.add_argument("--module", help="模块目录名")
    ap.add_argument("--version", help="目标/修改版本字符串")
    ap.add_argument("--req-num", help="需求编号")
    ap.add_argument("--summary", help="功能简述")
    args = ap.parse_args(argv)
    try:
        res = archive_requirements(
            args.source.resolve(),
            args.understanding.resolve(),
            args.project_dir,
            product=args.product,
            req_num=args.req_num,
            summary=args.summary,
            module=args.module,
            version=args.version,
        )
        print(json.dumps(res, ensure_ascii=False))
        return 0
    except ArchiveError as exc:
        print(json.dumps({"status": "BLOCKED", "message": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
