#!/usr/bin/env python3
"""Read one get_story_info story record from stdin and find rich-text images."""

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
from urllib.parse import urlsplit
from urllib.request import build_opener

from download_attachment import NoRedirect, RICH_TEXT_IMAGE_PATH


IMAGE_HOST = "dev-img.hundsun.com"
MAX_IMAGE_BYTES = 32 * 1024 * 1024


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


def verify_image(path):
    if decoder := shutil.which("sips"):
        # Export forces a decode rather than just reading the image header.
        with tempfile.TemporaryDirectory() as directory:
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
            with tempfile.NamedTemporaryFile(dir=destination.parent) as temporary:
                temporary.write(data)
                temporary.flush()
                verify_image(Path(temporary.name))
                # Keep every successful version and publish only a verified file.
                try:
                    os.link(temporary.name, destination)
                except FileExistsError:
                    pass
            return
        except HTTPError as error:
            error.close()
            failure = f"HTTP {error.code}"
        except (OSError, HTTPException, ValueError, subprocess.SubprocessError) as error:
            failure = str(error) if type(error) is ValueError else type(error).__name__
    raise ValueError(failure)


def save_images(images, directory):
    directory.mkdir(parents=True, exist_ok=True)
    results = []
    for image in images:
        result = {"field": image["field"], "position": image["position"]}
        results.append(result)
        url = direct_url(image["sources"])
        if url is None:
            result.update(status="browser_required", reason="需要由原始需求页载入")
            continue
        key = hashlib.sha256(url.encode()).hexdigest()
        destination = directory / f"{key}.image"
        try:
            status = "reused" if destination.is_file() else "downloaded"
            if status == "downloaded":
                download_image(url, destination)
            else:
                verify_image(destination)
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
    parser.add_argument("--save-dir", type=Path, help="保存已验证图片的本机证据目录")
    args = parser.parse_args()
    try:
        story = json.load(sys.stdin)
        images = extract_images(story)
        if args.save_dir is not None:
            directory = args.save_dir.resolve()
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
