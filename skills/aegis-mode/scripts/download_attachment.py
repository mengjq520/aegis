#!/usr/bin/env python3
"""Download a Dev Hub attachment using the authenticated dev-cli MCP client."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from http.client import HTTPException
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, build_opener
from zipfile import BadZipFile, ZipFile


RICH_TEXT_IMAGE_PATH = "/pm/hep-pm-server/v1/pm/image/show"


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def signed_url(file_path):
    if urlsplit(file_path.strip()).path == RICH_TEXT_IMAGE_PATH:
        raise RuntimeError(
            "这是 Dev Hub 富文本图片地址。请保留完整查询参数直接读取原图，"
            "或用 extract_story_images.py --save-dir 保存。附件取址请使用 files[].file_url。"
        )
    result = subprocess.run(
        ["dev-cli", "mcp", "get_file_download_url", "--param",
         json.dumps({"file_path": file_path}), "--json"],
        capture_output=True, text=True, timeout=30, check=True,
    )
    try:
        response = json.loads(result.stdout)
        if response["code"] != 0:
            raise ValueError
        data = response["data"]
        payload = data.get("structuredContent") or json.loads(data["content"][0]["text"])
        if str(payload["code"]) != "200":
            raise ValueError
        url = payload["data"]["url"]
        parts = urlsplit(url)
        if parts.scheme not in {"http", "https"} or not parts.hostname or parts.username:
            raise ValueError
    except (KeyError, IndexError, TypeError, ValueError, AttributeError):
        raise RuntimeError("Dev Hub MCP 未回传有效的签名地址") from None
    return parts._replace(scheme="https").geturl()


def download(file_path, output):
    opener = build_opener(NoRedirect)
    for attempt in range(2):
        try:
            response = opener.open(signed_url(file_path), timeout=30)
            break
        except HTTPError as error:
            status = error.code
            error.close()
            if status != 403 or attempt == 1:
                raise RuntimeError(f"附件下载失败（HTTP {status}）") from None
        except (URLError, TimeoutError):
            raise RuntimeError("无法通过 HTTPS 连接附件储存服务") from None

    with response, tempfile.NamedTemporaryFile(dir=output.parent) as temporary:
        content_type = response.headers.get_content_type()
        if response.status != 200 or content_type in {"text/html", "application/json", "application/xml", "text/xml"}:
            raise RuntimeError("附件服务回传了非档案响应")
        shutil.copyfileobj(response, temporary)
        temporary.flush()
        size = temporary.tell()
        expected = response.headers.get("Content-Length")
        if not size or (expected and size != int(expected)):
            raise RuntimeError("附件为空或下载不完整")
        if output.suffix.lower() == ".docx":
            with ZipFile(temporary.name) as archive:
                if "word/document.xml" not in archive.namelist() or archive.testzip():
                    raise RuntimeError("附件未通过 DOCX 完整性校验")
        temporary.seek(0)
        digest = hashlib.file_digest(temporary, "sha256").hexdigest()
        os.link(temporary.name, output)

    return {"path": str(output), "bytes": size, "sha256": digest}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--file-path", required=True, help="Dev Hub files[].file_url")
    parser.add_argument("--output", required=True, type=Path, help="写入尚未存在的目标档案")
    args = parser.parse_args()
    try:
        result = download(args.file_path, args.output.absolute())
    except FileExistsError:
        print("目标档案已存在，请核对后复用或指定新档名", file=sys.stderr)
        return 1
    except (subprocess.SubprocessError, FileNotFoundError):
        print("MCP 取址失败，请检查 dev-cli、登录态及输出目录", file=sys.stderr)
        return 1
    except RuntimeError as error:
        print(error, file=sys.stderr)
        return 1
    except (OSError, HTTPException, ValueError, BadZipFile):
        print("附件接收或档案校验失败", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
