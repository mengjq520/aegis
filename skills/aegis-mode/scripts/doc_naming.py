#!/usr/bin/env python3
"""单一事实源：Dev Hub 需求与设计文档的公司命名规范与版本目录解析（对齐 DES-A-02）。

统一提供给：
- skills/design-spec/scripts/archive_design.py
- skills/requirements-spec/scripts/archive_requirements.py
- skills/design-plan-writeback/scripts/upload_markdown_attachment.py
"""
from __future__ import annotations

import re
from pathlib import Path

DOC_TYPE_BY_CODE = {
    "102": "概要设计说明书",
    "103": "详细设计说明书",
    "104": "需求规格说明书",
    "106": "架构设计说明书",
}
DESIGN_DOC_TYPES = {DOC_TYPE_BY_CODE["102"], DOC_TYPE_BY_CODE["103"], DOC_TYPE_BY_CODE["106"]}
ALL_DOC_TYPES = set(DOC_TYPE_BY_CODE.values())

HEADER_H1 = re.compile(r"^#\s+(.+?)\s*$", re.M)
HEADER_FIELD = re.compile(r"^-\s*([^：:\n]+)[：:]\s*(.+?)\s*$", re.M)
REQ_TITLE_H1 = re.compile(r"^#\s*需求(?:澄清|规格说明书)(?:[：:]\s*(.+?))?\s*$", re.M)
UNSAFE_CHARS = re.compile(r'[\\/:*?"<>|\r\n\t]+')
UPPER_V_SPLIT = re.compile(r"^(?:(?P<mod>.+?)[-_/\s]*)?V(?P<ver>\d[0-9A-Za-z._-]*)$")
LOWER_V_SPLIT = re.compile(r"^(?:(?P<mod>.+)[-_/\s]+)?v(?P<ver>\d[0-9A-Za-z._-]*)$")
BARE_VER = re.compile(r"^\d[0-9A-Za-z._-]*$")
ALPHA_PREFIX = re.compile(r"^([A-Za-z][A-Za-z0-9]*)")


class NamingError(ValueError):
    pass


def clean_token(value: str, label: str, *, strip_hyphen: bool = False) -> str:
    raw = (value or "").strip()
    if strip_hyphen:
        raw = raw.replace("-", "")
    cleaned = UNSAFE_CHARS.sub("", raw)
    cleaned = re.sub(r"\s+", "", cleaned)
    if not cleaned or cleaned in {".", ".."} or ".." in cleaned:
        raise NamingError(f"{label}不能为空或仅包含非法文件名字符：{value!r}")
    return cleaned


def parse_version_string(raw: str, *, default_if_generic: str | None = None) -> tuple[str | None, str]:
    """从修改版本/目标版本字符串（如 XBRL6.5V202503.03.009、xbrl-report-V2026.04）解析 (模块代码|None, 'V<版本号>')。"""
    s = (raw or "").strip()
    if not s or s in {"通用", "未提供", "无"} or s.startswith("【"):
        if default_if_generic:
            return None, default_if_generic
        raise NamingError(f"无法从版本字符串解析版本号：{raw!r}")
    m = UPPER_V_SPLIT.match(s) or LOWER_V_SPLIT.match(s)
    if m:
        mod_raw = (m.group("mod") or "").strip().rstrip("-_ ")
        mod = clean_token(mod_raw, "模块目录") if mod_raw else None
        ver = clean_token(m.group("ver"), "版本号")
        return mod, f"V{ver}"
    if BARE_VER.match(s):
        return None, f"V{clean_token(s, '版本号')}"
    raise NamingError(f"版本字符串格式无法解析出 V<版本号>：{raw!r}（示例：XBRL6.5V202503.03.009 或 V2026.04）")


def parse_headers(text: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for k, v in HEADER_FIELD.findall(text or ""):
        k, v = k.strip(), v.strip()
        if k not in out and v and not v.startswith("【"):
            out[k] = v
    return out


def parse_doc_meta(text: str) -> tuple[str | None, str | None]:
    """从 Markdown 正文提取 (项目简称|None, 文档类型|None)。"""
    headers = parse_headers(text)
    product = headers.get("项目简称")
    doc_type = None
    m_h1 = HEADER_H1.search(text or "")
    if m_h1:
        title = m_h1.group(1).strip()
        if title in ALL_DOC_TYPES:
            doc_type = title
        elif title.startswith("需求澄清") or title.startswith("需求规格说明书"):
            doc_type = DOC_TYPE_BY_CODE["104"]
    return product, doc_type


def extract_req_title(req_text: str) -> str | None:
    m = REQ_TITLE_H1.search(req_text or "")
    return m.group(1).strip() if (m and m.group(1)) else None


def resolve_doc_type(raw_type: str | None, *, allowed: set[str] = ALL_DOC_TYPES) -> str:
    mapped = DOC_TYPE_BY_CODE.get((raw_type or "").strip(), (raw_type or "").strip())
    if not mapped or (allowed and mapped not in allowed):
        raise NamingError(f"文档类型无效：{raw_type!r}（允许：{'/'.join(sorted(allowed))}）")
    return mapped


def build_company_filename(
    product: str,
    doc_type: str,
    req_num: str,
    summary: str,
    *,
    strip_inner_hyphens: bool = False,
) -> str:
    """生成 <产品简称>-<文档类型>-<需求编号>-<功能简述>.md。"""
    mapped_type = DOC_TYPE_BY_CODE.get(doc_type.strip(), doc_type.strip())
    parts = [
        clean_token(product, "产品简称", strip_hyphen=strip_inner_hyphens),
        clean_token(mapped_type, "文档类型", strip_hyphen=strip_inner_hyphens),
        clean_token(req_num, "需求编号"),
        clean_token(summary, "功能简述", strip_hyphen=strip_inner_hyphens),
    ]
    return "-".join(parts) + ".md"


def infer_product_from_module(parsed_mod: str | None) -> str | None:
    if not parsed_mod:
        return None
    m = ALPHA_PREFIX.match(parsed_mod)
    return m.group(1) if m else parsed_mod


def build_docs_archive_path(
    category: str,
    *,
    module: str,
    version_dir: str,
    filename: str,
) -> Path:
    if category not in {"design", "requirements"}:
        raise NamingError(f"未知归档分类：{category!r}")
    return Path("docs") / category / clean_token(module, "模块目录") / version_dir / filename
