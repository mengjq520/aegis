#!/usr/bin/env python3
"""Find and save Dev Hub rich-text images using an original story response."""

import argparse
import hashlib
import json
import os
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

from download_attachment import NoRedirect, RICH_TEXT_IMAGE_PATH, evidence_directory, fetch_story, workspace_path


IMAGE_HOST = "dev-img.hundsun.com"
MAX_IMAGE_BYTES = 32 * 1024 * 1024
ACCESS_PARAMS = {"expires", "signature", "token", "ossaccesskeyid", "security-token"}


class ImageParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.images = []

    def handle_starttag(self, tag, attrs):
        if tag != "img":
            return
        attributes = dict(attrs)
        self.images.append({
            name: value.strip()
            for name in ("src", "data-src", "srcset", "data-srcset")
            if (value := attributes.get(name)) and value.strip()
        })


def extract_images(story):
    if not isinstance(story, dict) or not {"description", "design_note"} & story.keys():
        raise ValueError("请输入 get_story_info 回包中的单笔需求正文记录")

    images = []
    for field in ("description", "design_note"):
        html = story.get(field)
        if html is None:
            continue
        if not isinstance(html, str):
            raise ValueError(f"{field} 必须为富文本字符串或 null")
        parser = ImageParser()
        parser.feed(html)
        parser.close()
        for position, sources in enumerate(parser.images, start=1):
            images.append({"field": field, "position": position, "sources": sources})
    return images


IMAGE_MIME = {".png": "image/png", ".jpg": "image/jpeg", ".gif": "image/gif", ".webp": "image/webp"}


def verify_image(path, content_type=None):
    path = workspace_path(path)
    if not 0 < path.stat().st_size <= MAX_IMAGE_BYTES:
        raise ValueError("图片为空或超过大小限制")
    with path.open("rb") as stream:
        header = stream.read(12)
    if header.startswith(b"\x89PNG\r\n\x1a\n"):
        suffix = ".png"
    elif header.startswith(b"\xff\xd8\xff"):
        suffix = ".jpg"
    elif header.startswith((b"GIF87a", b"GIF89a")):
        suffix = ".gif"
    elif header.startswith(b"RIFF") and header[8:12] == b"WEBP":
        suffix = ".webp"
    else:
        raise ValueError("不支持或无法识别的图片格式")
    if content_type in {"text/html", "application/json", "application/xml", "text/xml"}:
        raise ValueError("图片服务回传了非图片响应")
    if content_type and content_type.startswith("image/"):
        declared = {"image/jpg": "image/jpeg", "image/pjpeg": "image/jpeg", "image/x-png": "image/png"}.get(content_type, content_type)
        if declared != IMAGE_MIME[suffix]:
            raise ValueError("图片 MIME Type 与实际文件内容不符")
    if decoder := shutil.which("sips"):
        # Export forces a decode rather than just reading the image header.
        with tempfile.TemporaryDirectory(dir=path.parent) as directory:
            result = subprocess.run(
                [decoder, "-s", "format", "png", str(path), "--out", f"{directory}/decoded.png"],
                capture_output=True, timeout=20,
            )
            if result.returncode == 0 and (Path(directory) / "decoded.png").is_file():
                return suffix
        raise ValueError("响应无法解码为图片")

    try:
        from PIL import Image
    except ImportError:
        raise ValueError("缺少图片解码工具（sips 或 Pillow）") from None
    with Image.open(path) as image:
        image.load()
    return suffix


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
    return workspace_path(directory / key)


def register_browser_image(images, directory, field, position, filename):
    match = next((image for image in images
                  if image["field"] == field and str(image["position"]) == position), None)
    if match is None:
        raise ValueError("需求详情中没有该字段与顺序的图片")
    destination = image_destination(match, directory, direct_url(match["sources"]))
    if destination is None:
        raise ValueError("图片没有可核对的资源属性，请保留浏览器原图及来源")
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=directory) as staging:
        temporary = Path(staging) / "image"
        shutil.copyfile(workspace_path(filename), temporary)
        temporary.chmod(0o600)
        suffix = verify_image(temporary)
        os.replace(temporary, workspace_path(destination.with_suffix(suffix)))


def download_image(url, destination):
    opener = build_opener(NoRedirect)
    for _ in range(2):
        try:
            with opener.open(url, timeout=12) as response:
                data = response.read(MAX_IMAGE_BYTES + 1)
                expected = response.headers.get("Content-Length")
                content_type = response.headers.get_content_type()
                if (response.status != 200 or not data or len(data) > MAX_IMAGE_BYTES
                        or (expected is not None and len(data) != int(expected))):
                    raise ValueError("图片响应为空、不完整或超过大小限制")
            with tempfile.TemporaryDirectory(dir=destination.parent) as directory:
                temporary = Path(directory) / "image"
                temporary.write_bytes(data)
                temporary.chmod(0o600)
                suffix = verify_image(temporary, content_type)
                target = workspace_path(destination.with_suffix(suffix))
                os.replace(temporary, target)
            return target
        except HTTPError as error:
            error.close()
            failure = f"HTTP {error.code}"
        except (OSError, HTTPException, ValueError, subprocess.SubprocessError) as error:
            failure = str(error) if type(error) is ValueError else type(error).__name__
    raise ValueError(failure)


def save_images(images, directory):
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    results = []
    for image in images:
        result = {"field": image["field"], "position": image["position"]}
        results.append(result)
        url = direct_url(image["sources"])
        destination = image_destination(image, directory, url)
        if destination is None:
            result.update(status="browser_required", reason="需要由原始需求页载入")
            continue
        legacy = directory / f"{hashlib.sha256(url.encode()).hexdigest()}.image" if url else destination
        try:
            status = "downloaded"
            candidates = [destination.with_suffix(ext) for ext in IMAGE_MIME]
            candidates.extend((destination.with_suffix(".image"), legacy))
            for candidate in dict.fromkeys(candidates):
                candidate = workspace_path(candidate)
                if not candidate.is_file():
                    continue
                try:
                    suffix = verify_image(candidate)
                except (OSError, ValueError, subprocess.SubprocessError):
                    continue
                target = workspace_path(destination.with_suffix(suffix))
                if candidate != target:
                    # Keep the old evidence path valid for existing receipts.
                    with tempfile.TemporaryDirectory(dir=directory) as staging:
                        temporary = Path(staging) / "image"
                        shutil.copyfile(candidate, temporary)
                        temporary.chmod(0o600)
                        os.replace(temporary, target)
                destination = target
                status = "reused"
                break
            else:
                if url is None:
                    result.update(status="browser_required", reason="需要由原始需求页载入")
                    continue
                destination = download_image(url, destination)
            with destination.open("rb") as saved:
                digest = hashlib.file_digest(saved, "sha256").hexdigest()
            result.update(status=status, file=str(destination), bytes=destination.stat().st_size, sha256=digest)
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            reason = str(error) if type(error) is ValueError else type(error).__name__
            result.update(status="failed", reason=reason)
    return results


def save_receipt(directory, story_number, results):
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=directory, prefix="receipt-", suffix=".tmp",
        delete=False,
    ) as receipt:
        json.dump({"story_num": story_number, "images": results}, receipt, ensure_ascii=False, indent=2)
        receipt.write("\n")
    draft = Path(receipt.name)
    destination = draft.with_suffix(".json")
    draft.rename(destination)
    return destination


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--story-num", help="由 dev-cli 直接读取该需求；省略时从标准输入接收单笔原始记录")
    save = parser.add_mutually_exclusive_group()
    save.add_argument("--save", action="store_true", help="保存到当前工作区的需求专属证据目录")
    save.add_argument("--save-dir", type=Path, help="指定保存已验证图片的本机证据目录")
    parser.add_argument("--from-image", nargs=3, metavar=("FIELD", "POSITION", "FILE"),
                        help="登记在原始需求页核对后保存的图片")
    args = parser.parse_args()
    if args.from_image and not (args.save or args.save_dir):
        parser.error("--from-image 须搭配 --save 或 --save-dir")
    try:
        story = fetch_story(args.story_num) if args.story_num is not None else json.load(sys.stdin)
        images = extract_images(story)
        directory = args.save_dir
        if args.save:
            directory = evidence_directory(story.get("story_num")) / "rich-text"
        if directory is not None:
            directory = workspace_path(directory)
            if args.from_image:
                register_browser_image(images, directory, *args.from_image)
            images = save_images(images, directory)
            receipt = save_receipt(directory, story.get("story_num"), images)
            output = {"receipt": str(receipt), "images": images}
        else:
            output = images
    except (OSError, ValueError) as error:
        print(error, file=sys.stderr)
        return 1
    json.dump(output, sys.stdout, ensure_ascii=False)
    print()
    return 2 if any(image.get("status") in {"failed", "browser_required"} for image in images) else 0


if __name__ == "__main__":
    sys.exit(main())
