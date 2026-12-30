#!/usr/bin/env python3
"""Upload one Markdown file to a Dev Hub task or story via the upload_file multipart endpoint."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import ssl
import sys
import urllib.error
import urllib.request
import uuid
from pathlib import Path

UPLOAD_URL = "https://dev.hundsun.com/openapi/apis/v1/mcp?method=tools/call&name=upload_file"
ENV_REF = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}")

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "aegis-mode" / "scripts"))
from doc_naming import NamingError, build_company_filename, parse_doc_meta  # noqa: E402


def resolve_upload_filename(
    path: Path,
    text: str,
    *,
    filename: str | None = None,
    product: str | None = None,
    doc_type: str | None = None,
    req_num: str | None = None,
    summary: str | None = None,
) -> str:
    """Resolve Dev Hub attachment filename (<产品简称>-<文档类型>-<需求编号>-<功能简述>.md)."""
    has_structured = any(v is not None for v in (product, doc_type, req_num, summary))
    if filename is not None and has_structured:
        raise UploadError("--filename 不能与 --product/--doc-type/--req-num/--summary 同时使用")
    if filename is not None:
        name = filename.strip()
        if not name or any(c in name for c in "/\\\r\n\0") or name in {".", ".."} or ".." in name:
            raise UploadError("附件文件名无效：必须是不含路径分隔符或控制字符的纯文件名")
        if not name.lower().endswith(".md") or len(name) <= 3:
            raise UploadError("附件文件名必须以 .md 结尾且文件名主体非空")
        return name
    if not has_structured:
        return path.name
    if not req_num or not summary:
        raise UploadError("按公司规范命名附件时必须同时提供 --req-num 和 --summary")
    parsed_product, parsed_doc_type = parse_doc_meta(text)
    raw_product = product if product is not None else parsed_product
    raw_doc_type = doc_type if doc_type is not None else parsed_doc_type
    if not raw_product:
        raise UploadError("无法从文档头部提取「项目简称」，请显式传入 --product")
    if not raw_doc_type:
        raise UploadError("无法从文档标题识别文档类型，请显式传入 --doc-type（如 102/103/106/104 或 详细设计说明书）")
    try:
        return build_company_filename(raw_product, raw_doc_type, req_num, summary)
    except NamingError as exc:
        raise UploadError(str(exc)) from exc


class UploadError(RuntimeError):
    pass


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def load_headers(project_dir: Path) -> dict[str, str]:
    raw = os.environ.get("HUNDSUN_UPLOAD_HEADERS_JSON", "")
    if raw:
        try:
            headers = json.loads(raw)
        except ValueError as exc:
            raise UploadError("HUNDSUN_UPLOAD_HEADERS_JSON 不是有效 JSON") from exc
        if not isinstance(headers, dict) or not all(isinstance(k, str) and isinstance(v, str) for k, v in headers.items()):
            raise UploadError("上传请求头必须是字符串映射")
    else:
        headers = {}
        for config in (project_dir / ".claude/.mcp.json", project_dir / ".mcp.json"):
            if not config.is_file():
                continue
            try:
                servers = json.loads(config.read_text(encoding="utf-8")).get("mcpServers", {})
                server = servers.get("dev-hub") or servers.get("dev-hundsun") or {}
                for key, value in (server.get("headers") or {}).items():
                    value = str(value)
                    missing = any(not os.environ.get(name) for name in ENV_REF.findall(value))
                    if not missing:
                        headers[key] = ENV_REF.sub(lambda match: os.environ[match[1]], value)
            except (OSError, ValueError, TypeError) as exc:
                raise UploadError("无法读取既有 Dev Hub MCP 请求头") from exc
            break
        access_key = os.environ.get("HUNDSUN_DEVOPS_ACCESS_KEY", "").strip()
        if access_key:
            headers = {key: value for key, value in headers.items() if key.lower() != "devops_access_key"}
            headers["devops_access_key"] = access_key
        if not any(key.lower() == "devops_access_key" for key in headers):
            store = Path.home() / ".devops/config.json"
            if store.is_file():
                try:
                    access_key = json.loads(store.read_text(encoding="utf-8")).get("session", {}).get("access_key", "")
                except (OSError, ValueError, TypeError):
                    access_key = ""
                if isinstance(access_key, str) and access_key.strip():
                    headers["devops_access_key"] = access_key.strip()
    if not headers:
        raise UploadError("缺少上传认证，请使用既有 Dev Hub MCP 登录态或环境请求头")
    for key, value in headers.items():
        if key.lower() in {"content-type", "content-length", "host"} or any(c in key + value for c in "\r\n"):
            raise UploadError("上传请求头无效")
    return headers


def response_payload(raw: bytes) -> dict:
    try:
        text = raw.decode("utf-8-sig")
        if text.lstrip().startswith("data:"):
            lines = [line[5:].strip() for line in text.splitlines() if line.startswith("data:") and line[5:].strip()]
            payload = json.loads(lines[-1]) if lines else None
        else:
            payload = json.loads(text)
        if isinstance(payload, dict) and "result" in payload:
            payload = payload["result"]
        if isinstance(payload, dict) and "structuredContent" in payload:
            payload = payload["structuredContent"]
        if isinstance(payload, dict) and isinstance(payload.get("content"), list):
            texts = [item.get("text") for item in payload["content"] if isinstance(item, dict) and isinstance(item.get("text"), str)]
            for item in texts:
                try:
                    candidate = json.loads(item)
                    if isinstance(candidate, dict) and "code" in candidate:
                        payload = candidate
                        break
                except ValueError:
                    continue
    except (UnicodeDecodeError, ValueError, IndexError) as exc:
        raise UploadError("上传响应无法解析，先回查附件，不能直接重传") from exc
    if not isinstance(payload, dict):
        raise UploadError("上传响应格式未知，先回查附件")
    if str(payload.get("code", "")) != "200":
        raise UploadError("Dev Hub 未确认 Markdown 附件上传成功")
    data = payload.get("data")
    if not isinstance(data, dict):
        raise UploadError("上传成功响应缺少附件元数据，先回查附件")
    file_id = data.get("id", data.get("file_id"))
    file_name = data.get("fileAlias", data.get("file_alias"))
    file_path = data.get("filePath", data.get("file_path", data.get("file_url")))
    if not file_id or not file_name or not file_path:
        raise UploadError("上传响应缺少文件 ID、名称或存储路径，先回查附件")
    return {"file_id": file_id, "file_name": file_name, "file_path": file_path}


def upload(
    path: Path,
    number: str,
    project_dir: Path,
    *,
    object_type: str = "5",
    file_type: str = "2",
    filename: str | None = None,
    product: str | None = None,
    doc_type: str | None = None,
    req_num: str | None = None,
    summary: str | None = None,
) -> dict:
    if not number.strip() or any(c in number for c in "\r\n"):
        raise UploadError("必须提供有效 Dev Hub 需求编号或任务编号")
    if object_type not in {"4", "5"}:
        raise UploadError("object_type 只支持 4（需求）或 5（任务）")
    if path.suffix.lower() != ".md" or not path.is_file():
        raise UploadError("附件必须是存在的 .md 文件")
    content = path.read_bytes()
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise UploadError("Markdown 附件必须是 UTF-8") from exc

    upload_name = resolve_upload_filename(
        path,
        text,
        filename=filename,
        product=product,
        doc_type=doc_type,
        req_num=req_num,
        summary=summary,
    )
    boundary = "----DevHubMarkdown" + uuid.uuid4().hex
    escaped_name = upload_name.replace("\\", "\\\\").replace('"', '\\"')
    fields = [("number", number.strip()), ("object_type", object_type), ("file_type", file_type)]
    parts = []
    for key, value in fields:
        parts.append((f'--{boundary}\r\nContent-Disposition: form-data; name="{key}"\r\n\r\n{value}\r\n').encode("utf-8"))
    parts.append((f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{escaped_name}"\r\n'
                  "Content-Type: text/markdown; charset=utf-8\r\n\r\n").encode("utf-8"))
    parts.extend((content, f"\r\n--{boundary}--\r\n".encode("ascii")))
    body = b"".join(parts)
    headers = load_headers(project_dir.resolve())
    request = urllib.request.Request(UPLOAD_URL, data=body, method="POST", headers={
        **headers, "Content-Type": f"multipart/form-data; boundary={boundary}", "Accept": "application/json"
    })
    ca_bundle = os.environ.get("SSL_CERT_FILE")
    if not ca_bundle and sys.platform == "darwin" and Path("/etc/ssl/cert.pem").is_file():
        ca_bundle = "/etc/ssl/cert.pem"
    context = ssl.create_default_context(cafile=ca_bundle or None)
    opener = urllib.request.build_opener(NoRedirect(), urllib.request.HTTPSHandler(context=context))
    try:
        with opener.open(request, timeout=30) as response:
            result = response_payload(response.read())
    except urllib.error.HTTPError as exc:
        exc.close()
        raise UploadError("HTTP 上传失败或认证被拒绝；先回查附件，不自动重试") from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise UploadError("上传结果未知；先回查附件，不自动重试") from exc
    for value in headers.values():
        if value:
            for key in ("file_path", "file_name"):
                result[key] = str(result[key]).replace(value, "[redacted]")
    payload = {
        "status": "UPLOADED",
        "number": number.strip(),
        "object_type": object_type,
        "upload_filename": upload_name,
        **result,
        "size": len(content),
        "sha256": hashlib.sha256(content).hexdigest(),
        "readback_required": True,
    }
    if object_type == "5":
        payload["task_number"] = number.strip()
    return payload


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-dir", type=Path, default=Path.cwd())
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--task-number", help="上传到任务附件，object_type=5，file_type=2")
    target.add_argument("--story-number", help="上传到需求附件，object_type=4，file_type=0")
    parser.add_argument("--file", type=Path, required=True)
    parser.add_argument("--filename", help="直接指定上传后的附件文件名（须以 .md 结尾，不能与结构化命名参数共用）")
    parser.add_argument("--product", help="产品简称（缺省时自动读取文档头「- 项目简称：」）")
    parser.add_argument("--doc-type", help="文档类型或编码 102/103/104/106（缺省时自动读取文档 H1 标题）")
    parser.add_argument("--req-num", help="需求编号，配合 --summary 生成 <产品简称>-<文档类型>-<需求编号>-<功能简述>.md")
    parser.add_argument("--summary", help="功能简述，配合 --req-num 生成公司规范附件名")
    args = parser.parse_args()
    try:
        if args.story_number:
            number, object_type, file_type = args.story_number, "4", "0"
        else:
            number, object_type, file_type = args.task_number, "5", "2"
        result = upload(
            args.file.resolve(),
            number,
            args.project_dir,
            object_type=object_type,
            file_type=file_type,
            filename=args.filename,
            product=args.product,
            doc_type=args.doc_type,
            req_num=args.req_num,
            summary=args.summary,
        )
        print(json.dumps(result, ensure_ascii=False))
        return 0
    except UploadError as exc:
        print(json.dumps({"status": "BLOCKED", "message": str(exc)}, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    sys.exit(main())
