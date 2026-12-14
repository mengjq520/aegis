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
from urllib.parse import quote, urlsplit
from urllib.request import HTTPRedirectHandler, build_opener
from zipfile import BadZipFile, ZipFile


RICH_TEXT_IMAGE_PATH = "/pm/hep-pm-server/v1/pm/image/show"
GATEWAY_ORIGIN = "https://dev.hundsun.com"


def workspace_path(path):
    root = Path.cwd().resolve()
    resolved = Path(path).resolve()
    if not resolved.is_relative_to(root):
        raise ValueError("证据路径超出当前工作区；请在授权项目根目录执行")
    return resolved


def evidence_directory(story_number):
    number = str(story_number)
    if not number.isascii() or not number.isdecimal():
        raise ValueError("须提供有效的需求编号 story_num")
    return workspace_path(Path.cwd() / ".aegis" / "dev-hub-evidence" / number)


def fetch_story(story_number):
    evidence_directory(story_number)
    try:
        result = subprocess.run(
            ["dev-cli", "mcp", "get_story_info", "--param",
             json.dumps({"story_num": story_number}), "--json"],
            capture_output=True, text=True, timeout=30, check=True,
        )
    except (OSError, subprocess.SubprocessError):
        raise ValueError("dev-cli 无法取得需求详情，请检查效能客户端登入与连线") from None
    try:
        response = json.loads(result.stdout)
        if response["code"] != 0:
            raise ValueError
        data = response["data"]
        payload = data.get("structuredContent") or json.loads(data["content"][0]["text"])
        if str(payload["code"]) != "200":
            raise ValueError
        rows = payload["data"]
        if (not isinstance(rows, list) or len(rows) != 1
                or str(rows[0]["story_num"]) != story_number):
            raise ValueError
        return rows[0]
    except (AttributeError, IndexError, KeyError, TypeError, ValueError):
        raise ValueError("Dev Hub 未回传与需求编号相符的单笔详情") from None


def verify_attachment(path, filename):
    size = path.stat().st_size
    if not size:
        raise ValueError("附件为空")
    if filename.lower().endswith(".docx"):
        with ZipFile(path) as archive:
            if "word/document.xml" not in archive.namelist() or archive.testzip():
                raise ValueError("附件未通过 DOCX 完整性校验")
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    return {"path": str(path), "bytes": size, "sha256": digest}


def attachment_evidence(story_number, attachment_id, filename, source=None):
    if (not attachment_id.isascii() or not attachment_id.isdecimal()
            or filename in {"", ".", ".."} or "/" in filename or "\\" in filename):
        raise ValueError("须提供 files[] 中的附件 ID 及原档名")

    directory = workspace_path(evidence_directory(story_number) / "attachments" / attachment_id)
    if source is not None:
        directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=directory) as staging:
            candidate = Path(staging) / "attachment"
            shutil.copyfile(workspace_path(source), candidate)
            candidate.chmod(0o600)
            evidence = verify_attachment(candidate, filename)
            target = workspace_path(directory / evidence["sha256"] / filename)
            target.parent.mkdir(mode=0o700, exist_ok=True)
            os.replace(candidate, target)
        return {**evidence, "path": str(target), "attachment_id": attachment_id, "status": "saved"}

    verified = []
    if directory.is_dir():
        for version in directory.iterdir():
            candidate = workspace_path(version / filename)
            if not candidate.is_file() or len(version.name) != 64:
                continue
            try:
                evidence = verify_attachment(candidate, filename)
            except (OSError, ValueError, BadZipFile):
                continue
            if evidence["sha256"] == version.name:
                verified.append(evidence)
    if len(verified) == 1:
        return {**verified[0], "attachment_id": attachment_id, "status": "reused"}
    return {"attachment_id": attachment_id, "status": "ambiguous" if verified else "missing"}


def check_story_attachments(story_number):
    files = fetch_story(story_number).get("files", ())
    if files is None:
        return []
    if not isinstance(files, list):
        raise ValueError("需求原始回包缺少有效的 files 附件清单")
    attachments = []
    for item in files:
        if not isinstance(item, dict) or not isinstance(item.get("file_alias"), str):
            raise ValueError("需求原始回包中的附件缺少 ID 或档名")
        filename = item["file_alias"]
        evidence = attachment_evidence(story_number, str(item.get("id")), filename)
        attachments.append({"filename": filename, **evidence})
    return attachments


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


def portal_url(file_path):
    return f"{GATEWAY_ORIGIN}{RICH_TEXT_IMAGE_PATH}?path={quote(file_path, safe='')}"


def open_signed(file_path):
    opener = build_opener(NoRedirect)
    for attempt in range(2):
        try:
            return opener.open(signed_url(file_path), timeout=30)
        except HTTPError as error:
            status = error.code
            error.close()
            if status != 403 or attempt == 1:
                raise RuntimeError(f"附件下载失败（HTTP {status}）") from None
        except (URLError, TimeoutError):
            return None


def download(file_path, output):
    response = open_signed(file_path)
    if response is None:
        # 签名地址直连不通时，改走网关：附件与富文本图片同属 hep-pm-server 的读接口
        response = build_opener(NoRedirect).open(portal_url(file_path), timeout=30)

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
        evidence = verify_attachment(Path(temporary.name), output.name)
        os.link(temporary.name, output)

    return {**evidence, "path": str(output)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--file-path", help="Dev Hub files[].file_url")
    source.add_argument("--story-num", help="从原始需求回包核对全部附件的本机档案")
    source.add_argument("--evidence", nargs=3, metavar=("STORY_NUM", "ATTACHMENT_ID", "FILENAME"),
                        help="按需求编号与附件 ID 检查本机证据")
    parser.add_argument("--output", type=Path, help="写入尚未存在的目标档案")
    parser.add_argument("--from-file", type=Path, help="登记已从对应原始需求单下载的档案")
    args = parser.parse_args()
    if args.story_num is not None:
        if args.output is not None or args.from_file is not None:
            parser.error("--story-num 只核对本机存档，不使用 --output 或 --from-file")
        try:
            attachments = check_story_attachments(args.story_num)
        except (OSError, ValueError) as error:
            print(f"附件清单校验失败：{error}", file=sys.stderr)
            return 1
        print(json.dumps({"story_num": args.story_num, "attachments": attachments}, ensure_ascii=False))
        return 2 if any(item["status"] != "reused" for item in attachments) else 0
    if args.evidence:
        if args.output is not None:
            parser.error("--evidence 不使用 --output")
        try:
            result = attachment_evidence(*args.evidence, source=args.from_file)
        except (OSError, ValueError, BadZipFile) as error:
            print(f"附件证据校验失败：{error}", file=sys.stderr)
            return 1
        print(json.dumps(result, ensure_ascii=False))
        return 0 if result["status"] in {"saved", "reused"} else 2
    if args.output is None or args.from_file is not None:
        parser.error("--file-path 须搭配 --output")
    try:
        result = download(args.file_path, workspace_path(args.output))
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
