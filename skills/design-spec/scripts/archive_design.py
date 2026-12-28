#!/usr/bin/env python3
"""将通过定稿校验的设计说明书归档到 docs/design/<模块目录>/V<版本号>/<产品简称>-<文档类型>-<需求编号>-<功能简述>.md。"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CHECK_DESIGN = HERE / "check_design.py"
CHECK_TRACE = HERE / "check_design_trace.py"
sys.path.insert(0, str(HERE.parents[1] / "aegis-mode" / "scripts"))
from doc_naming import (  # noqa: E402
    DESIGN_DOC_TYPES,
    NamingError,
    build_company_filename,
    build_docs_archive_path,
    extract_req_title,
    parse_doc_meta,
    parse_headers,
    parse_version_string,
    resolve_doc_type,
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
    design_text: str,
    *,
    req_text: str = "",
    product: str | None = None,
    doc_type: str | None = None,
    req_num: str | None = None,
    summary: str | None = None,
    module: str | None = None,
    version: str | None = None,
) -> Path:
    try:
        d_headers = parse_headers(design_text)
        r_headers = parse_headers(req_text)
        parsed_product, parsed_type = parse_doc_meta(design_text)
        mapped_type = resolve_doc_type(doc_type or parsed_type, allowed=DESIGN_DOC_TYPES)
        raw_product = product or parsed_product
        if not raw_product:
            raise ArchiveError("无法从设计文档头部提取「项目简称」，请传入 --product")

        parsed_mod, v_dir, last_err = None, None, None
        for cand in (version, d_headers.get("目标版本"), r_headers.get("目标版本"), d_headers.get("文档版本")):
            if not cand or cand in {"通用", "未提供", "无"}:
                continue
            try:
                parsed_mod, v_dir = parse_version_string(cand)
                break
            except NamingError as exc:
                last_err = exc
        if not v_dir:
            raise ArchiveError(str(last_err or "缺少可解析的版本号，请传入 --version"))

        raw_req = req_num or r_headers.get("需求编号")
        if not raw_req:
            raise ArchiveError("缺少需求编号，请传入 --req-num 或提供含「- 需求编号：」的 --requirements")
        raw_summary = summary or extract_req_title(req_text)
        if not raw_summary:
            raise ArchiveError("缺少功能简述，请传入 --summary")

        filename = build_company_filename(raw_product, mapped_type, raw_req, raw_summary, strip_inner_hyphens=True)
        return build_docs_archive_path("design", module=module or parsed_mod or raw_product.replace("-", ""), version_dir=v_dir, filename=filename)
    except NamingError as exc:
        raise ArchiveError(str(exc)) from exc


def archive_design(
    source: Path,
    project_dir: Path,
    *,
    requirements: Path | None = None,
    skip_trace: bool = False,
    product: str | None = None,
    doc_type: str | None = None,
    req_num: str | None = None,
    summary: str | None = None,
    module: str | None = None,
    version: str | None = None,
) -> dict:
    if not source.is_file():
        raise ArchiveError(f"设计源文件不存在：{source}")
    if requirements is None and not skip_trace:
        raise ArchiveError("归档定稿设计前须提供 --requirements 以核验双向需求追溯（确无需求文档时显式传 --skip-trace）")
    if requirements is not None and not requirements.is_file():
        raise ArchiveError(f"需求文档不存在：{requirements}")

    rc_d, out_d = run_validator(CHECK_DESIGN, [str(source)])
    if rc_d == 3:
        raise ArchiveError(f"设计文档仍含「待确认（阻塞）」（退出码 3），仅允许保存在 .aegis/work/ 过程目录，禁止归档到 docs/：\n{out_d}")
    if rc_d != 0:
        raise ArchiveError(f"设计文档未通过 check_design.py（退出码 {rc_d}），禁止归档到 docs/：\n{out_d}")

    req_text = ""
    if requirements is not None:
        req_text = requirements.read_text(encoding="utf-8")
        if not skip_trace:
            rc_t, out_t = run_validator(CHECK_TRACE, [str(source), str(requirements)])
            if rc_t != 0:
                raise ArchiveError(f"设计文档未通过 check_design_trace.py（退出码 {rc_t}），禁止归档到 docs/：\n{out_t}")

    raw_bytes = source.read_bytes()
    rel_path = build_archive_relative_path(
        raw_bytes.decode("utf-8"),
        req_text=req_text,
        product=product,
        doc_type=doc_type,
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
    ap.add_argument("--source", type=Path, required=True, help=".aegis/work/ 下的定稿 technical-design.md 路径")
    ap.add_argument("--requirements", type=Path, help=".aegis/work/ 下配对的 requirements.md 路径")
    ap.add_argument("--skip-trace", action="store_true", help="跳过 check_design_trace.py")
    ap.add_argument("--project-dir", type=Path, default=Path.cwd(), help="项目根目录")
    ap.add_argument("--module", help="模块目录名")
    ap.add_argument("--version", help="目标/修改版本字符串")
    ap.add_argument("--product", help="产品简称")
    ap.add_argument("--doc-type", help="文档类型或编码 102/103/106")
    ap.add_argument("--req-num", help="需求编号")
    ap.add_argument("--summary", help="功能简述")
    args = ap.parse_args(argv)
    try:
        res = archive_design(
            args.source.resolve(),
            args.project_dir,
            requirements=args.requirements.resolve() if args.requirements else None,
            skip_trace=args.skip_trace,
            product=args.product,
            doc_type=args.doc_type,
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
