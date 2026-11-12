#!/usr/bin/env python3
"""Upload an existing DOCX through the dev-cli MCP bridge and bind it to a task.

No credential or report files are created. Tool schemas determine the attachment
field and payload. Unsupported schemas stop before uploading anything.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path
from typing import Any


class UploadError(RuntimeError):
    pass


def unwrap(value: Any) -> Any:
    """Decode the CLI envelope and MCP content without accepting error results."""
    for _ in range(8):
        if not isinstance(value, dict):
            return value
        if value.get('error') or value.get('isError') or value.get('success') is False:
            raise UploadError('MCP 返回失败；检查服务连接、权限与工具参数')
        if 'code' in value and str(value['code']) not in {'0', '200', '0000', '000000'}:
            raise UploadError('MCP 业务响应未成功')
        if 'structuredContent' in value:
            value = value['structuredContent']
        elif isinstance(value.get('content'), list):
            texts = [x['text'] for x in value['content'] if isinstance(x, dict) and x.get('type') == 'text']
            if len(texts) != 1:
                raise UploadError('MCP 返回多个或缺少结构化结果，不能判断上传状态')
            try:
                value = json.loads(texts[0])
            except (ValueError, TypeError) as exc:
                raise UploadError('MCP 返回的正文不是 JSON') from exc
        elif 'data' in value:
            value = value['data']
        else:
            return value
    raise UploadError('MCP 结果封装层数异常')


class McpBridge:
    def __init__(self, project_dir: Path, executable: str = 'dev-cli', timeout: int = 45):
        self.project_dir, self.executable, self.timeout = project_dir, executable, timeout

    def run(self, args: list[str]) -> Any:
        try:
            p = subprocess.run([self.executable, 'mcp', *args, '--json'], cwd=self.project_dir,
                               capture_output=True, text=True, timeout=self.timeout)
        except subprocess.TimeoutExpired as exc:
            raise UploadError('MCP 调用超时；结果未知，先查询任务附件，不自动重试上传') from exc
        except OSError as exc:
            raise UploadError('无法执行 dev-cli；请确认它已安装且现有 MCP 通道可用') from exc
        if p.returncode:
            raise UploadError('dev-cli MCP 调用失败；检查 desktop-client 与平台连接')
        try:
            return unwrap(json.loads(p.stdout))
        except ValueError as exc:
            raise UploadError('dev-cli 未返回有效 JSON，不能判断操作结果') from exc

    def schema(self, name: str) -> dict:
        data = self.run([name, '-h'])
        tool = data.get('tool', data) if isinstance(data, dict) else None
        schema = tool.get('inputSchema') if isinstance(tool, dict) else None
        if not isinstance(schema, dict) or not isinstance(schema.get('properties'), dict):
            raise UploadError(f'未取得 {name} 的真实 inputSchema')
        return schema

    def call(self, name: str, args: dict) -> Any:
        return self.run([name, '--param', json.dumps(args, ensure_ascii=False)])

    def upload(self, path: Path) -> dict:
        # This CLI subcommand reads local bytes and uploads multipart via its MCP bridge.
        return self.run(['upload_file', str(path)])


def validate_word(path: Path) -> tuple[str, int]:
    if path.suffix.lower() != '.docx' or not path.is_file():
        raise UploadError('需要存在且可读取的 .docx 文件')
    try:
        with zipfile.ZipFile(path) as archive:
            for name in ('[Content_Types].xml', 'word/document.xml'):
                if name not in archive.namelist():
                    raise UploadError('文件不是有效的 Word DOCX')
            archive.read('word/document.xml')
        return hashlib.sha256(path.read_bytes()).hexdigest(), path.stat().st_size
    except (OSError, zipfile.BadZipFile, RuntimeError) as exc:
        raise UploadError('无法读取 Word 文件结构') from exc


def task_argument(schema: dict, task_no: str) -> dict:
    # These spellings are only selected when present in the live schema.
    keys = [k for k in ('task_number', 'task_no') if k in schema['properties']]
    if len(keys) != 1:
        raise UploadError('任务编号参数不明确，请依据实际 MCP 定义处理')
    return {keys[0]: task_no}


def attachment_field(schema: dict, explicit: str | None) -> tuple[str, dict]:
    props = schema['properties']
    keys = [k for k, v in props.items()
            if 'attach' in k.lower() or '附件' in (str(v.get('description', '')) + str(v.get('title', '')))]
    if explicit:
        if explicit not in keys:
            raise UploadError('指定字段未被真实 MCP 定义确认为附件字段')
        keys = [explicit]
    if len(keys) != 1:
        raise UploadError('无法唯一确定附件字段；请先查看 update_task_info 定义，再传 --attachment-field')
    field = keys[0]
    spec = props[field]
    if spec.get('type') != 'array' or not isinstance(spec.get('items'), dict):
        raise UploadError('附件字段不是已支持的数组契约；停止操作，先核对真实接口定义')
    item = spec['items']
    if item.get('type') == 'string' and item.get('format') in {'uri', 'url'}:
        return field, item
    if item.get('type') != 'object':
        raise UploadError('附件元素格式不明确；停止操作，先核对真实接口定义')
    item_roles(item)  # Validate all required properties before any upload.
    return field, item


def item_roles(item: dict) -> dict[str, str]:
    aliases = {'file_url': 'url', 'url': 'url', 'file_alias': 'name', 'file_name': 'name',
               'name': 'name', 'size': 'size', 'file_size': 'size', 'sha256': 'sha256'}
    roles = {k: aliases[k] for k in item.get('properties', {}) if k in aliases}
    if list(roles.values()).count('url') != 1:
        raise UploadError('附件对象的文件地址属性不明确')
    if set(item.get('required', [])) - set(roles):
        raise UploadError('附件对象含未支持的必填属性；停止上传，先核对真实接口定义')
    return roles


def find_field(data: Any, field: str) -> list:
    matches = []
    def visit(value):
        if isinstance(value, dict):
            if field in value:
                matches.append(value[field])
            else:
                for child in value.values():
                    visit(child)
        elif isinstance(value, list):
            for child in value:
                visit(child)
    visit(data)
    if len(matches) != 1 or not isinstance(matches[0], list):
        raise UploadError('任务详情未明确返回附件数组；不能将未知值当作空数组覆盖')
    return matches[0]


def item_url(item: Any, spec: dict) -> str:
    if spec['type'] == 'string':
        return item if isinstance(item, str) else ''
    if not isinstance(item, dict):
        return ''
    roles = item_roles(spec)
    return next((item.get(k, '') for k, role in roles.items() if role == 'url'), '')


def valid_url(url: Any) -> bool:
    if not isinstance(url, str):
        return False
    p = urllib.parse.urlsplit(url)
    return p.scheme in {'http', 'https'} and bool(p.netloc) and not p.username and not p.password


def remote_hash(url: str, limit: int) -> str:
    if not valid_url(url):
        raise UploadError('附件下载地址不是有效 HTTP(S) URL')
    try:
        with urllib.request.urlopen(url, timeout=30) as response:
            data = response.read(limit + 1)
        return hashlib.sha256(data).hexdigest() if len(data) <= limit else ''
    except (OSError, ValueError) as exc:
        raise UploadError('附件无法下载核对；保留当前状态，不重复上传') from exc


def make_item(spec: dict, resource: dict, digest: str, size: int) -> Any:
    if spec['type'] == 'string':
        return resource['file_url']
    values = {'url': resource['file_url'], 'name': resource['file_alias'], 'size': size, 'sha256': digest}
    out = {}
    for key, role in item_roles(spec).items():
        value = values[role]
        prop = spec['properties'][key]
        if prop.get('type') == 'string' and role == 'size':
            value = str(value)
        out[key] = value
    return out


def execute(client: McpBridge, task_no: str, path: Path, field_name: str | None = None,
            apply: bool = False, uploaded_url: str | None = None) -> dict:
    digest, size = validate_word(path)
    get_schema = client.schema('get_task_info')
    update_schema = client.schema('update_task_info')
    get_args = task_argument(get_schema, task_no)
    update_args = task_argument(update_schema, task_no)
    field, item = attachment_field(update_schema, field_name)
    extra = set(update_schema.get('required', [])) - set(update_args) - {field}
    if extra:
        raise UploadError('更新接口含其他必填参数；停止上传，先核对真实接口定义')
    existing = find_field(client.call('get_task_info', get_args), field)
    result = {'task_no': task_no, 'file': str(path), 'sha256': digest, 'size': size, 'attachment_field': field}
    if not apply:
        return {**result, 'status': 'READY', 'existing_attachments': len(existing), 'uploaded': False}
    for old in existing:
        url = item_url(old, item)
        if not valid_url(url):
            raise UploadError('已有附件地址不明确；无法判断重复项，停止上传')
        if remote_hash(url, size) == digest:
            return {**result, 'status': 'VERIFIED', 'reused': True, 'file_url': url}
    resource = None
    stage = 'upload'
    try:
        if uploaded_url:
            if remote_hash(uploaded_url, size) != digest:
                raise UploadError('指定的已上传文件与本地 Word 摘要不一致')
            resource = {'file_url': uploaded_url, 'file_alias': path.name}
        else:
            raw = client.upload(path)
            if not isinstance(raw, dict) or not valid_url(raw.get('file_url')):
                raise UploadError('上传回应未明确返回 file_url；结果未知，先查询，不重试上传')
            resource = {'file_url': raw['file_url'], 'file_alias': raw.get('file_alias') or path.name}
        stage = 'verify_upload'
        if remote_hash(resource['file_url'], size) != digest:
            raise UploadError('已上传文件与本地 Word 摘要不一致；未关联任务附件')
        stage = 'attach'
        # Re-read immediately before replacing the array; preserve every existing attachment.
        if find_field(client.call('get_task_info', get_args), field) != existing:
            raise UploadError('任务附件已被其他人修改；未覆盖，请核对后接续关联')
        if validate_word(path) != (digest, size):
            raise UploadError('本地 Word 在上传期间发生变化；未关联，请核对版本')
        update_args[field] = [*existing, make_item(item, resource, digest, size)]
        client.call('update_task_info', update_args)
        stage = 'verify'
        after = find_field(client.call('get_task_info', get_args), field)
        if any(old not in after for old in existing):
            raise UploadError('回读发现原附件缺失，不能报告交付成功')
        matches = [x for x in after if item_url(x, item) == resource['file_url']]
        if len(matches) != 1 or remote_hash(resource['file_url'], size) != digest:
            raise UploadError('附件字段或下载内容未通过回读核对')
        return {**result, 'status': 'VERIFIED', 'reused': False, 'file_url': resource['file_url']}
    except UploadError as exc:
        # Keep the returned URL in stdout so the caller can resume binding without reuploading.
        return {**result, 'status': 'INCOMPLETE', 'stage': stage,
                'uploaded_file_url': resource['file_url'] if resource else None,
                'error': str(exc), 'retry_upload': False}


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--project-dir', type=Path, default=Path.cwd())
    p.add_argument('--task-no', required=True)
    p.add_argument('--file', type=Path, required=True)
    p.add_argument('--attachment-field', help='Only use a field confirmed by the live MCP schema')
    p.add_argument('--uploaded-url', help='Resume binding an already uploaded file; does not upload again')
    p.add_argument('--execute', action='store_true', help='Upload, associate with task attachments, and verify')
    p.add_argument('--dev-cli', default='dev-cli')
    args = p.parse_args()
    try:
        if not args.task_no.strip():
            raise UploadError('任务编号不能为空')
        result = execute(McpBridge(args.project_dir.resolve(), args.dev_cli), args.task_no.strip(),
                         args.file.resolve(), args.attachment_field, args.execute, args.uploaded_url)
    except UploadError as exc:
        result = {'status': 'BLOCKED', 'error': str(exc)}
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result['status'] in {'READY', 'VERIFIED'} else 2


if __name__ == '__main__':
    sys.exit(main())
