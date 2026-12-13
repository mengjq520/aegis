#!/usr/bin/env python3
"""Upload one Markdown design file to a Dev Hub task via the upload_file multipart endpoint."""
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


def upload(path: Path, task_number: str, project_dir: Path, receipt: Path) -> dict:
    if not task_number.strip() or any(c in task_number for c in "\r\n"):
        raise UploadError("必须提供有效 Dev Hub 任务编号")
    if path.suffix.lower() != ".md" or not path.is_file():
        raise UploadError("附件必须是存在的 .md 文件")
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "dev-hub-task-handoff/scripts"))
    from check_gate import validate
    try:
        record = json.loads(receipt.read_text(encoding="utf-8"))
        validate(record, "upload")
        design = record["recovery_manifest"]["technical-design.md"]
        if record["task"] != task_number or Path(design["path"]).resolve() != path:
            raise UploadError("附件目标与清单不一致")
        content = path.read_bytes()
        if hashlib.sha256(content).hexdigest() != design["sha256"]:
            raise UploadError("附件内容发生变化")
    except (OSError, ValueError, TypeError, AttributeError, KeyError, RuntimeError, OverflowError) as exc:
        raise UploadError("附件门禁未通过") from exc
    try:
        content.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise UploadError("Markdown 附件必须是 UTF-8") from exc

    boundary = "----DevHubMarkdown" + uuid.uuid4().hex
    filename = path.name.replace("\\", "\\\\").replace('"', '\\"')
    fields = [("number", task_number.strip()), ("object_type", "5"), ("file_type", "2")]
    parts = []
    for key, value in fields:
        parts.append((f'--{boundary}\r\nContent-Disposition: form-data; name="{key}"\r\n\r\n{value}\r\n').encode("utf-8"))
    parts.append((f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{filename}"\r\n'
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
        raise UploadError("上传结果未知；先回查任务附件，不自动重试") from exc
    for value in headers.values():
        if value:
            for key in ("file_path", "file_name"):
                result[key] = str(result[key]).replace(value, "[redacted]")
    return {"status": "UPLOADED", "task_number": task_number, **result,
            "size": len(content), "sha256": hashlib.sha256(content).hexdigest(), "readback_required": True}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-dir", type=Path, default=Path.cwd())
    parser.add_argument("--task-number", required=True)
    parser.add_argument("--file", type=Path, required=True)
    parser.add_argument("--receipt", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = upload(args.file.resolve(), args.task_number, args.project_dir, args.receipt)
        print(json.dumps(result, ensure_ascii=False))
        return 0
    except UploadError as exc:
        print(json.dumps({"status": "BLOCKED", "message": str(exc)}, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    sys.exit(main())
