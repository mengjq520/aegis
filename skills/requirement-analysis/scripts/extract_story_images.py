#!/usr/bin/env python3
"""Resolve rich-text images in Dev Hub story/task records; download is not semantic reading."""

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from html.parser import HTMLParser
from http.client import HTTPException
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlsplit
from urllib.request import build_opener

from download_attachment import NoRedirect, RICH_TEXT_IMAGE_PATH, evidence_directory, fetch_story


IMAGE_HOST = "dev-img.hundsun.com"
MAX_IMAGE_BYTES = 32 * 1024 * 1024
ACCESS_PARAMS = {"expires", "signature", "token", "ossaccesskeyid", "security-token"}
STORY_FIELDS = ("description", "design_note", "suggestion", "review_suggestion",
                "req_back_ground", "inspect_desc", "acceptance")
TASK_FIELDS = ("description", "design_description", "suggestion", "review_suggestion")


def record_identity(record):
    if not isinstance(record, dict):
        raise ValueError("请输入单笔原始需求或任务详情")
    if record.get("task_number") and not record.get("story_num"):
        number = str(record["task_number"])
        if not re.fullmatch(r"T[0-9]+", number):
            raise ValueError("无效任务编号")
        return "task", number
    if record.get("story_num") and not record.get("task_number"):
        number = str(record["story_num"])
        evidence_directory(number)
        return "story", number
    raise ValueError("原始详情须有唯一 story_num 或 task_number")


def fetch_task(number):
    if not re.fullmatch(r"T[0-9]+", number):
        raise ValueError("无效任务编号")
    try:
        result = subprocess.run(
            ["dev-cli", "mcp", "get_task_info", "--param",
             json.dumps({"task_number": number}), "--json"],
            capture_output=True, text=True, timeout=30, check=True,
        )
        response = json.loads(result.stdout)
        if response["code"] != 0:
            raise ValueError
        data = response["data"]
        payload = data.get("structuredContent") or json.loads(data["content"][0]["text"])
        if str(payload["code"]) != "200" or not isinstance(payload["data"], list):
            raise ValueError
        matches = [row for row in payload["data"]
                   if isinstance(row, dict) and str(row.get("task_number")) == number]
        if len(matches) != 1:
            raise ValueError
        return matches[0]
    except (OSError, subprocess.SubprocessError, AttributeError, IndexError,
            KeyError, TypeError, ValueError):
        raise ValueError("Dev Hub 未取得与任务编号相符的单笔详情，请检查登入与连线") from None


DIRECT_TASK_RELATIONS = {"story_nums": "story", "design_task_numbers": "task"}


def direct_task_relations(record):
    """Only the observed structured fields on an explicitly requested task."""
    relations = []
    for field, kind in DIRECT_TASK_RELATIONS.items():
        entry = {"field": field, "target_kind": kind, "targets": [], "status": "absent"}
        relations.append(entry)
        if field not in record:
            continue
        raw = record[field]
        if raw is None:
            entry["status"] = "null"
            continue
        if raw == "" or raw == []:
            entry["status"] = "empty"
            continue
        values = raw if isinstance(raw, list) else raw.split(",") if isinstance(raw, str) else [raw]
        invalid, seen = 0, set()
        for value in values:
            if isinstance(value, str):
                number = value.strip()
            elif type(value) is int and kind == "story":
                number = str(value)
            else:
                invalid += 1
                continue
            if not re.fullmatch(r"[0-9]+" if kind == "story" else r"T[0-9]+", number):
                invalid += 1
                continue
            if number not in seen:
                seen.add(number)
                entry["targets"].append(number)
        entry["status"] = "invalid" if invalid else "discovered"
        if invalid:
            entry["invalid_count"] = invalid
    return relations


def default_directory(kind, number):
    if kind == "story":
        return evidence_directory(number) / "rich-text"
    return Path.home() / ".aegis" / "dev-hub-evidence" / "tasks" / number / "rich-text"


class ImageParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.images = []
        self.spans = []

    def handle_starttag(self, tag, attrs):
        if tag != "img":
            return
        attributes = dict(attrs)
        line, column = self.getpos()
        self.spans.append((line, column, len(self.get_starttag_text())))
        self.images.append({
            name: value.strip()
            for name in ("src", "data-src", "srcset", "data-srcset")
            if (value := attributes.get(name)) and value.strip()
        })


def inspect_record(record):
    """Inspect intact top-level rich text before presenting the record to the model."""
    kind, number = record_identity(record)
    known = STORY_FIELDS if kind == "story" else TASK_FIELDS
    if not set(known) & record.keys():
        raise ValueError("原始详情缺少可识别的富文本字段")
    # Include new/unknown rich-text fields containing img tags, without a model whitelist.
    fields = tuple(dict.fromkeys((*known, *(key for key, value in record.items()
                 if isinstance(value, str) and re.search(r"<img\b", value, re.I)))))
    detail = dict(record)
    images, scan = [], {}
    for field in fields:
        if field not in record:
            scan[field] = {"status": "absent"}
            continue
        html = record[field]
        if html is None or html == "":
            scan[field] = {"status": "empty", "image_count": 0}
            continue
        if not isinstance(html, str):
            raise ValueError(f"{field} 必须为富文本字符串或 null")
        parser = ImageParser()
        parser.feed(html)
        parser.close()
        scan[field] = {"status": "scanned", "image_count": len(parser.images)}
        for position, sources in enumerate(parser.images, start=1):
            images.append({"source_kind": kind, "source_id": number,
                           "field": field, "position": position, "sources": sources})
        if parser.spans:
            # Keep the original surrounding text/HTML and table structure; replace only img tags.
            offsets = [0]
            for match in re.finditer("\n", html):
                offsets.append(match.end())
            for position, (line, column, length) in reversed(list(enumerate(parser.spans, 1))):
                offset = offsets[line - 1] + column
                marker = f"[图片:{kind}/{number}/{field}/{position}]"
                html = html[:offset] + marker + html[offset + length:]
            detail[field] = html
    return images, detail, scan


def extract_images(record):
    return inspect_record(record)[0]


def verify_image(path):
    if decoder := shutil.which("sips"):
        # Export forces a decode rather than just reading the image header.
        with tempfile.TemporaryDirectory(dir=path.parent) as directory:
            result = subprocess.run(
                [decoder, "-s", "format", "png", str(path), "--out", f"{directory}/decoded.png"],
                capture_output=True, timeout=20,
            )
            if result.returncode == 0 and (Path(directory) / "decoded.png").is_file():
                return
        raise ValueError("响应无法解码为图片")

    try:
        from PIL import Image
    except ImportError:
        raise ValueError("缺少图片解码工具（sips 或 Pillow）") from None
    with Image.open(path) as image:
        image.load()


def direct_url(sources):
    for name in ("data-src", "src"):
        url = sources.get(name, "")
        try:
            parts = urlsplit(url)
            if (parts.scheme == "https" and parts.netloc == IMAGE_HOST
                    and parts.path == RICH_TEXT_IMAGE_PATH and parts.query):
                return url
        except ValueError:
            continue
    return None


def image_key(url):
    parts = urlsplit(url)
    query = parse_qs(parts.query, keep_blank_values=True)
    paths = query.get("path", [])
    other_params = {name.lower() for name in query if name != "path"}
    # The image service uses path to select the stored object. Unknown parameters
    # could change the response, so only known access parameters can be ignored.
    if len(paths) == 1 and paths[0] and other_params <= ACCESS_PARAMS:
        url = f"{parts.netloc}{parts.path}\n{paths[0]}"
    return hashlib.sha256(url.encode()).hexdigest()


def image_destination(image, directory, url):
    if url is not None:
        key = image_key(url)
    elif image["sources"]:
        reference = json.dumps(image, sort_keys=True)
        key = hashlib.sha256(f"browser\n{reference}".encode()).hexdigest()
    else:
        return None
    return directory / f"{key}.image"


def register_browser_image(images, directory, field, position, filename):
    match = next((image for image in images
                  if image["field"] == field and str(image["position"]) == position), None)
    if match is None:
        raise ValueError("原始详情中没有该字段与顺序的图片")
    destination = image_destination(match, directory, direct_url(match["sources"]))
    if destination is None:
        raise ValueError("图片没有可核对的资源属性，请保留浏览器原图及来源")
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=directory) as staging:
        temporary = Path(staging) / "image"
        shutil.copyfile(filename, temporary)
        temporary.chmod(0o600)
        verify_image(temporary)
        os.replace(temporary, destination)


def download_image(url, destination):
    opener = build_opener(NoRedirect)
    for _ in range(2):
        try:
            with opener.open(url, timeout=12) as response:
                data = response.read(MAX_IMAGE_BYTES + 1)
                expected = response.headers.get("Content-Length")
                if (response.status != 200 or not data or len(data) > MAX_IMAGE_BYTES
                        or (expected is not None and len(data) != int(expected))):
                    raise ValueError("图片响应为空、不完整或超过大小限制")
            with tempfile.TemporaryDirectory(dir=destination.parent) as directory:
                temporary = Path(directory) / "image"
                temporary.write_bytes(data)
                temporary.chmod(0o600)
                verify_image(temporary)
                os.replace(temporary, destination)
            return
        except HTTPError as error:
            error.close()
            failure = f"HTTP {error.code}"
        except (OSError, HTTPException, ValueError, subprocess.SubprocessError) as error:
            failure = str(error) if type(error) is ValueError else type(error).__name__
    raise ValueError(failure)


def readable_image(path, digest):
    """Expose verified image bytes under a real, content-addressed suffix for Read."""
    with path.open("rb") as stream:
        head = stream.read(16)
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        suffix = ".png"
    elif head.startswith(b"\xff\xd8\xff"):
        suffix = ".jpg"
    elif head.startswith((b"GIF87a", b"GIF89a")):
        suffix = ".gif"
    elif head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        suffix = ".webp"
    else:
        raise ValueError("图像格式无法由 Read 直接识别，请使用原始页面或支持的图像工具")
    target = path.parent / f"{path.stem}-{digest}{suffix}"
    if target.is_file():
        with target.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() == digest:
                return target
    with tempfile.TemporaryDirectory(dir=path.parent) as staging:
        candidate = Path(staging) / ("readable" + suffix)
        try:
            os.link(path, candidate)
        except OSError:
            shutil.copyfile(path, candidate)
        candidate.chmod(0o600)
        os.replace(candidate, target)
    return target


def save_images(images, directory):
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    results = []
    for image in images:
        result = {key: image[key] for key in ("source_kind", "source_id", "field", "position")}
        result["content_status"] = "not_read"
        result["evidence_dir"] = str(directory)
        results.append(result)
        url = direct_url(image["sources"])
        destination = image_destination(image, directory, url)
        if destination is None:
            result.update(status="browser_required", reason="需要由原始详情页载入")
            continue
        resource_key = destination.stem
        legacy = directory / f"{hashlib.sha256(url.encode()).hexdigest()}.image" if url else destination
        try:
            status = "downloaded"
            for candidate in dict.fromkeys((destination, legacy)):
                if not candidate.is_file():
                    continue
                try:
                    verify_image(candidate)
                except (OSError, ValueError, subprocess.SubprocessError):
                    continue
                if candidate != destination:
                    try:
                        os.link(candidate, destination)
                    except FileExistsError:
                        destination = candidate
                status = "reused"
                break
            else:
                if url is None:
                    result.update(status="browser_required", reason="需要由原始详情页载入")
                    continue
                download_image(url, destination)
            with destination.open("rb") as saved:
                digest = hashlib.file_digest(saved, "sha256").hexdigest()
            view = readable_image(destination, digest)
            result.update(status=status, file=str(view), bytes=destination.stat().st_size,
                          sha256=digest, resource_key=resource_key,
                          content_status="pending_read")
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            reason = str(error) if type(error) is ValueError else type(error).__name__
            result.update(status="failed", reason=reason)
    return results


def save_receipt(directory, kind, number, results, detail=None):
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=directory, prefix="receipt-", suffix=".tmp",
        delete=False,
    ) as receipt:
        identity = {"story_num" if kind == "story" else "task_number": number}
        payload = {**identity, "source_kind": kind, "images": results}
        if detail is not None:
            payload["detail"] = detail
        json.dump(payload, receipt, ensure_ascii=False, indent=2)
        receipt.write("\n")
    draft = Path(receipt.name)
    destination = draft.with_suffix(".json")
    draft.rename(destination)
    return destination


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--story-num", action="append", default=[], help="需求编号，可重复")
    parser.add_argument("--task-number", action="append", default=[], help="任务编号，可重复")
    parser.add_argument("--details", action="store_true",
                        help="统一获取完整详情并扫描图片；从实际工作区根目录运行，须指定 --save-dir")
    parser.add_argument("--no-related", action="store_true",
                        help="仅用于单笔补录或失败重试，不展开直接关联")
    parser.add_argument("--save", action="store_true", help="兼容原默认缓存参数")
    parser.add_argument("--save-dir", type=Path, help="获准证据目录，优先于 --save")
    parser.add_argument("--from-image", nargs=3, metavar=("FIELD", "POSITION", "FILE"),
                        help="登记已在原始详情页核对并保存的单张原图")
    args = parser.parse_args()
    workspace = Path.cwd().resolve() if args.details else None
    if args.details and not args.save_dir:
        parser.error("--details 须指定工作区内的 --save-dir")
    if workspace is not None:
        if not args.save_dir.resolve().is_relative_to(workspace):
            parser.error("--save-dir 不得越出当前工作区")
        if args.from_image and not Path(args.from_image[2]).resolve().is_relative_to(workspace):
            parser.error("--from-image 原件不得越出当前工作区")
    requests = list(dict.fromkeys([("story", n) for n in args.story_num]
                                  + [("task", n) for n in args.task_number]))
    if args.from_image and (not (args.save or args.save_dir) or len(requests) > 1):
        parser.error("--from-image 须指定保存目录且仅处理单笔详情")
    if any(not re.fullmatch(r"[0-9]+" if kind == "story" else r"T[0-9]+", number)
           for kind, number in requests):
        parser.error("无效需求或任务编号")
    saving = bool(args.save or args.save_dir)
    images, receipts, errors, details = [], [], [], []
    if not requests:
        try:
            record = json.load(sys.stdin)
            kind, number = record_identity(record)
        except (OSError, ValueError) as error:
            print(error, file=sys.stderr)
            return 1
        requests = [(kind, number)]
    else:
        record = None
    roots = set(requests)
    expand = args.details and not args.no_related and not args.from_image
    scheduled = set(requests)
    split_directories = len(roots) > 1 or (expand and any(k == "task" for k, _ in roots))
    relations, acquired = [], set()
    for kind, number in requests:
        directory = None
        detail_entry = None
        try:
            if saving:
                directory = args.save_dir or default_directory(kind, number)
                if args.save_dir and split_directories:
                    directory = directory / kind / number
                directory = directory.resolve()
                if workspace is not None and not directory.is_relative_to(workspace):
                    raise ValueError("证据目录不得越出当前工作区")
            current = record if record is not None and (kind, number) in roots else (
                fetch_story(number) if kind == "story" else fetch_task(number))
            if record_identity(current) != (kind, number):
                raise ValueError("详情身份与请求不一致")
            if expand and kind == "task" and (kind, number) in roots:
                for relation in direct_task_relations(current):
                    relation.update(source_kind=kind, source_id=number)
                    relations.append(relation)
                    for target in relation["targets"]:
                        key = (relation["target_kind"], target)
                        if key not in scheduled:
                            scheduled.add(key)
                            requests.append(key)
            items, detail, scan = inspect_record(current)
            if args.details:
                detail_entry = {"source_kind": kind, "source_id": number, "detail": detail,
                                "field_scan": scan, "image_count": len(items)}
                details.append(detail_entry)
            if saving:
                if args.from_image:
                    register_browser_image(items, directory, *args.from_image)
                items = save_images(items, directory)
            images.extend(items)
            if saving:
                receipt = str(save_receipt(directory, kind, number, items, detail_entry))
                receipts.append(receipt)
                if detail_entry is not None:
                    detail_entry["detail_receipt"] = receipt
            acquired.add((kind, number))
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            errors.append({"source_kind": kind, "source_id": number,
                           "evidence_dir": str(directory) if directory else None,
                           "reason": str(error) if type(error) is ValueError else type(error).__name__})
    for relation in relations:
        relation["records"] = [
            {"source_kind": relation["target_kind"], "source_id": target,
             "status": "acquired" if (relation["target_kind"], target) in acquired else "failed"}
            for target in relation["targets"]]
    image_failures = sum(image.get("status") in {"failed", "browser_required"} for image in images)
    uncertain_relations = any(relation["status"] in {"absent", "null", "invalid"} for relation in relations)
    partial = bool(errors or image_failures or uncertain_relations)
    if not saving and not errors:
        # Preserve the existing list-only interface when no save option is present.
        output = images
    else:
        output = {"images": images, "receipts": receipts, "errors": errors,
                  "next_action": "逐张 Read file 并提炼原文事实；pending_read 不代表内容已解析"}
        if args.details:
            coverage = {"scope": "explicit_and_direct_task_relations" if expand else "explicit_only",
                        "records": [{"source_kind": kind, "source_id": number,
                                     "origin": "explicit" if (kind, number) in roots else "direct_relation",
                                     "status": "acquired" if (kind, number) in acquired else "failed"}
                                    for kind, number in requests],
                        "relations": relations, "image_failures": image_failures,
                        "acquisition_status": "partial" if partial else "complete_for_scope",
                        "semantic_status": "not_verified"}
            output = {"coverage": coverage, **output, "details": details}
        if len(receipts) == 1:
            output["receipt"] = receipts[0]
    json.dump(output, sys.stdout, ensure_ascii=False)
    print()
    return 2 if partial else 0


if __name__ == "__main__":
    sys.exit(main())
