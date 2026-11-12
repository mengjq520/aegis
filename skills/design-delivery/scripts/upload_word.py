#!/usr/bin/env python3
"""POST Word bytes to upload_file's HTTP endpoint as multipart/form-data.

The endpoint and form fields come from the user-provided upload_file contract.
No MCP JSON-RPC, dev-cli, task-field update or report files are used.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import ssl
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid
import zipfile
from pathlib import Path
from typing import Any

UPLOAD_URL = 'https://dev.hundsun.com/openapi/apis/v1/mcp?method=tools/call&name=upload_file'
WORD_MIME = 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
FILE_TYPES = {0, 1, 2, 3, 4, 5, 6, 10, 11, 12, 13}
ENV_REF = re.compile(r'\$\{([A-Za-z_][A-Za-z0-9_]*)\}')


class UploadError(RuntimeError):
    pass


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None  # Do not forward credentials or repeat POSTs through redirects.


def validate_inputs(path: Path, number: str, object_type: int, file_type: int | None) -> bytes:
    if not number.strip() or any(c in number for c in '\r\n'):
        raise UploadError('number 必须是实际需求或任务编号')
    if object_type not in {4, 5}:
        raise UploadError('object_type 只支持 4（需求）或 5（任务）')
    if object_type == 4 and file_type is None:
        raise UploadError('需求附件必须指定 file_type；方案附件为 2')
    if file_type is not None and file_type not in FILE_TYPES:
        raise UploadError('file_type 不在接口文档规定范围内')
    if path.suffix.lower() != '.docx' or not path.is_file():
        raise UploadError('需要存在的 .docx 文件')
    if any(c in path.name for c in '\r\n'):
        raise UploadError('文件名不能包含换行')
    try:
        content = path.read_bytes()
        with zipfile.ZipFile(path) as archive:
            for name in ('[Content_Types].xml', 'word/document.xml'):
                if name not in archive.namelist():
                    raise UploadError('文件不是有效的 DOCX')
            archive.read('word/document.xml')
        return content
    except (OSError, zipfile.BadZipFile, RuntimeError) as exc:
        raise UploadError('无法读取 Word 文件结构') from exc


def multipart(path: Path, content: bytes, number: str, object_type: int,
              file_type: int | None) -> tuple[bytes, str]:
    boundary = '----DesignDelivery' + uuid.uuid4().hex
    fields = {'number': number.strip(), 'object_type': str(object_type)}
    if file_type is not None:
        fields['file_type'] = str(file_type)
    parts = []
    for name, value in fields.items():
        parts.append((f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"'
                      f'\r\n\r\n{value}\r\n').encode('utf-8'))
    filename = path.name.replace('\\', '\\\\').replace('"', '\\"')
    parts.append((f'--{boundary}\r\nContent-Disposition: form-data; name="file"; '
                  f'filename="{filename}"\r\nContent-Type: {WORD_MIME}\r\n\r\n').encode('utf-8'))
    parts.extend([content, f'\r\n--{boundary}--\r\n'.encode('ascii')])
    return b''.join(parts), f'multipart/form-data; boundary={boundary}'


def load_headers(project_dir: Path) -> dict[str, str]:
    """Reuse existing auth in memory; never print or save credential values."""
    explicit = os.environ.get('HUNDSUN_UPLOAD_HEADERS_JSON')
    if explicit:
        try:
            headers = json.loads(explicit)
        except ValueError as exc:
            raise UploadError('HUNDSUN_UPLOAD_HEADERS_JSON 不是有效 JSON') from exc
        if not isinstance(headers, dict) or not all(isinstance(k, str) and isinstance(v, str) for k, v in headers.items()):
            raise UploadError('上传认证请求头必须是字符串映射')
    else:
        headers = {}
        for config in (project_dir / '.claude/.mcp.json', project_dir / '.mcp.json'):
            if not config.is_file():
                continue
            try:
                servers = json.loads(config.read_text()).get('mcpServers', {})
                server = servers.get('dev-hub') or servers.get('dev-hundsun') or {}
                for key, value in (server.get('headers') or {}).items():
                    missing = any(not os.environ.get(name) for name in ENV_REF.findall(str(value)))
                    if not missing:
                        headers[key] = ENV_REF.sub(lambda m: os.environ[m[1]], str(value))
            except (OSError, ValueError, TypeError) as exc:
                raise UploadError('无法读取既有 MCP 认证配置') from exc
            break
        credential = os.environ.get('HUNDSUN_DEVOPS_ACCESS_KEY', '').strip()
        if not credential and not any(k.lower() == 'devops_access_key' for k in headers):
            store = Path.home() / '.devops/config.json'
            if store.is_file():
                try:
                    credential = json.loads(store.read_text()).get('session', {}).get('access_key', '')
                except (OSError, ValueError, TypeError):
                    pass
        if credential:
            headers = {k: v for k, v in headers.items() if k.lower() != 'devops_access_key'}
            headers['devops_access_key'] = credential
    if not headers:
        raise UploadError('缺少上传认证；请使用现有平台登录态或在进程环境配置认证请求头')
    for key, value in headers.items():
        if any(c in key + value for c in '\r\n'):
            raise UploadError('认证请求头包含非法换行')
        if key.lower() in {'content-type', 'content-length', 'host'}:
            raise UploadError('认证配置不能覆盖上传协议请求头')
    return headers


def parse_upload(raw: bytes, expected_name: str) -> dict:
    try:
        text = raw.decode('utf-8-sig')
        events = [json.loads(line[5:].strip()) for line in text.splitlines()
                  if line.startswith('data:') and line[5:].strip()]
        payload = events[-1] if events else json.loads(text)
        if isinstance(payload, dict) and 'jsonrpc' in payload:
            if payload.get('error'):
                raise UploadError('MCP 上传入口返回错误，上传状态待核查')
            payload = payload.get('result')
        if isinstance(payload, dict) and payload.get('isError'):
            raise UploadError('MCP 上传工具返回错误，上传状态待核查')
        if isinstance(payload, dict) and 'content' in payload:
            values = []
            for item in payload.get('content', []):
                if isinstance(item, dict) and isinstance(item.get('text'), str):
                    try:
                        values.append(json.loads(item['text']))
                    except ValueError:
                        pass
            business = [value for value in values if isinstance(value, dict) and 'code' in value]
            payload = business[0] if len(business) == 1 else payload.get('structuredContent', payload)
        elif isinstance(payload, dict) and 'structuredContent' in payload:
            payload = payload['structuredContent']
    except (ValueError, UnicodeDecodeError) as exc:
        raise UploadError('接口未返回 JSON，可能是登录页或网关错误；不能视为上传成功') from exc
    if not isinstance(payload, dict):
        raise UploadError('上传响应不是对象')
    if 'code' not in payload:
        raise UploadError('上传响应缺少明确业务状态，先核查附件，不重复上传')
    if str(payload.get('code')) != '200':
        # Business rejection is different from network/unknown outcome.
        return {'status': 'REJECTED', 'code': payload.get('code'),
                'message': str(payload.get('message') or payload.get('msg') or '平台拒绝上传')[:500]}
    data = payload.get('data')
    if not isinstance(data, dict):
        raise UploadError('成功响应缺少文件对象，上传结果待核查')
    # The catalog uses camelCase; platform tools also expose snake_case records.
    file_id = data.get('id', data.get('file_id'))
    alias = data.get('fileAlias', data.get('file_alias'))
    file_path = data.get('filePath', data.get('file_path', data.get('file_url')))
    if isinstance(file_id, str) and file_id.isascii() and file_id.isdigit():
        file_id = int(file_id)
    if (not isinstance(file_id, int) or isinstance(file_id, bool) or file_id <= 0
            or alias != expected_name or not isinstance(file_path, str) or not file_path.strip()):
        raise UploadError('文件 ID、原始名称或存储路径未通过核对；先查附件，不重复上传')
    return {'status': 'UPLOADED', 'file_id': file_id, 'file_name': alias,
            'file_path': file_path, 'attachment_readback': 'required'}


def upload_word(path: Path, number: str, object_type: int, file_type: int | None = None,
                *, execute: bool = False, headers: dict[str, str] | None = None,
                url: str = UPLOAD_URL, timeout: float = 30) -> dict:
    content = validate_inputs(path, number, object_type, file_type)
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme not in {'http', 'https'} or not parsed.netloc or parsed.username or parsed.password:
        raise UploadError('上传地址必须是有效 HTTP(S) URL，且不能内嵌凭证')
    if parsed.scheme != 'https' and parsed.hostname not in {'127.0.0.1', 'localhost', '::1'}:
        raise UploadError('真实平台上传必须使用 HTTPS')
    base = {'number': number.strip(), 'object_type': object_type, 'file_type': file_type,
            'file_name': path.name, 'size': len(content), 'sha256': hashlib.sha256(content).hexdigest()}
    if not execute:
        return {**base, 'status': 'READY', 'url': url, 'method': 'POST',
                'encoding': 'multipart/form-data', 'fields': ['file', 'number', 'object_type'] +
                (['file_type'] if file_type is not None else []),
                'word_support': '已实测 DOCX；每次仍须检查响应并回读附件'}
    if not headers:
        raise UploadError('缺少认证请求头')
    body, content_type = multipart(path, content, number, object_type, file_type)
    request = urllib.request.Request(url, data=body, method='POST',
                                     headers={**headers, 'Content-Type': content_type, 'Accept': 'application/json'})
    ca = os.environ.get('SSL_CERT_FILE')
    if not ca and sys.platform == 'darwin' and Path('/etc/ssl/cert.pem').is_file():
        ca = '/etc/ssl/cert.pem'
    context = ssl.create_default_context(cafile=ca or None)
    opener = urllib.request.build_opener(NoRedirect(), urllib.request.HTTPSHandler(context=context))
    try:
        with opener.open(request, timeout=timeout) as response:
            result = parse_upload(response.read(), path.name)
    except urllib.error.HTTPError as exc:
        if exc.code in {301, 302, 303, 307, 308, 401, 403}:
            result = {'status': 'AUTH_REQUIRED', 'http_status': exc.code,
                      'message': '认证失败或跳转登录页；未跟随跳转，也未自动重试'}
        else:
            result = {'status': 'UNKNOWN', 'http_status': exc.code,
                      'message': '上传未取得成功回执；先查目标附件，不能直接重试'}
        exc.close()
    except (urllib.error.URLError, TimeoutError, OSError):
        result = {'status': 'UNKNOWN', 'message': '上传连接失败或超时；结果未知，先查目标附件，不自动重试'}
    except UploadError as exc:
        result = {'status': 'UNKNOWN', 'message': str(exc)}
    # Prevent a server echo from disclosing credential values in stdout.
    if 'message' in result:
        for value in headers.values():
            if value:
                result['message'] = result['message'].replace(value, '[redacted]')
    return {**base, **result, 'retry_upload': False}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project-dir', type=Path, default=Path.cwd())
    parser.add_argument('--number', '--task-no', dest='number', required=True)
    parser.add_argument('--object-type', type=int, choices=(4, 5), required=True)
    parser.add_argument('--file-type', type=int, choices=sorted(FILE_TYPES))
    parser.add_argument('--file', type=Path, required=True)
    parser.add_argument('--url', default=UPLOAD_URL)
    parser.add_argument('--execute', action='store_true')
    args = parser.parse_args()
    try:
        # Validate locally before reading credentials or attempting any network operation.
        validate_inputs(args.file, args.number, args.object_type, args.file_type)
        headers = load_headers(args.project_dir.resolve()) if args.execute else None
        result = upload_word(args.file.resolve(), args.number, args.object_type, args.file_type,
                             execute=args.execute, headers=headers, url=args.url)
    except UploadError as exc:
        result = {'status': 'BLOCKED', 'message': str(exc)}
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result['status'] in {'READY', 'UPLOADED'} else 2


if __name__ == '__main__':
    sys.exit(main())
