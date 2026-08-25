#!/usr/bin/env python3
"""Normalize and render dev-hub task/story responses.

Library module only — imported in-process by fetch_todo.py, no standalone CLI.
不要新增基于文件路径的 CLI（如 --tasks/--stories），那会诱导 Agent 自行调用 MCP
并把结果落盘成临时 JSON 再喂给本模块，绕开 fetch_todo.py 这个唯一入口。

Field contract: ../references/api-contract.md
Output contract: ../references/output-template.tmpl  （唯一输出模板；禁止在 Agent 侧改写）
"""

from __future__ import annotations

import html
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any

TASK_STATUS_CODES = {"0", "1", "4", "8"}
TASK_STATUS_NAMES = {"待启动", "进行中", "开发中", "待集成", "已暂停"}
STATUS_RANK = {
    "进行中": 0,
    "开发中": 1,
    "待集成": 2,
    "待启动": 3,
    "已暂停": 4,
}

TEMPLATE_PATH = Path(__file__).resolve().parents[1] / "references" / "output-template.tmpl"
PLACEHOLDERS = (
    "{{整理时间}}",
    "{{产品线}}",
    "{{警告区}}",
    "{{任务数}}",
    "{{任务行}}",
    "{{需求数}}",
    "{{需求行}}",
    "{{未建任务脚注}}",
    "{{Top5}}",
    "{{任务编号汇总}}",
    "{{需求编号汇总}}",
)


def validate_business_payload(payload: Any, source: str = "MCP response") -> None:
    if not isinstance(payload, dict) or "code" not in payload:
        return
    if str(payload.get("code")) == "200":
        return
    message = str(payload.get("message") or "unknown business error")
    raise ValueError(f"{source}: dev-hub code={payload.get('code')}: {message}")


def first(obj: dict[str, Any], *keys: str, default: str = "") -> str:
    for key in keys:
        if key not in obj or obj[key] is None:
            continue
        val = obj[key]
        if isinstance(val, (list, dict)):
            continue
        text = str(val).strip()
        if text and text.lower() != "null":
            return text
    return default


def short(text: str, n: int = 40) -> str:
    text = re.sub(r"\s+", " ", text).strip()
    return text if len(text) <= n else text[: n - 1] + "…"


def parse_date(raw: str) -> datetime | None:
    if not raw:
        return None
    raw = raw.strip()
    candidates = [raw]
    m = re.match(r"(\d{4}[-/]\d{2}[-/]\d{2})(?:[ T](\d{2}:\d{2}:\d{2}))?", raw)
    if m:
        day = m.group(1).replace("/", "-")
        candidates.append(f"{day} {m.group(2)}" if m.group(2) else day)
    for text in candidates:
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
            try:
                return datetime.strptime(text, fmt)
            except ValueError:
                continue
    return None


def task_status_ok(task: dict[str, Any]) -> bool:
    code = first(task, "modifyStatus", "status", "statusCode")
    if code in TASK_STATUS_CODES:
        return True
    name = first(task, "modifyStatusName", "statusName", "statusDesc")
    return name in TASK_STATUS_NAMES if name else False


def normalize_task(task: dict[str, Any], product: str = "") -> dict[str, Any]:
    deadline = first(
        task,
        "requireFinishTime",
        "expectEndTime",
        "planEndTime",
        "endTime",
        "deadline",
    )
    return {
        "id": first(
            task,
            "taskNums",
            "taskNum",
            "task_num",
            "modifyNum",
            "taskNumber",
            "id",
        ),
        "title": first(task, "name", "title", "taskName", "taskTitle", "description"),
        "status": first(task, "modifyStatusName", "statusName", "statusDesc")
        or first(task, "modifyStatus"),
        "deadline": deadline,
        "project": first(
            task,
            "projectName",
            "projectNo",
            "projectNameCn",
            "productName",
            "tproductName",
        )
        or product,
        "req_nums": first(task, "reqNums", "reqNum", "storyNums", "storyNum"),
        "_deadline_dt": parse_date(deadline),
        "_rank": STATUS_RANK.get(
            first(task, "modifyStatusName", "statusName", "statusDesc"), 99
        ),
        "_product": product,
    }


def strip_html(text: str) -> str:
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def normalize_story(story: dict[str, Any]) -> dict[str, Any]:
    deadline = first(
        story,
        "re_reply_date",
        "req_reply_date",
        "replyEndTime",
        "expectReplyTime",
        "replyDeadline",
        "expectEndTime",
        "deadline",
    )
    title = first(
        story,
        "req_name",
        "title",
        "storyName",
        "storyTitle",
        "name",
    )
    if not title:
        title = strip_html(
            first(story, "req_back_ground", "suggestion", "description")
        )
    return {
        "id": first(
            story,
            "story_num",
            "storyNum",
            "reqNum",
            "req_num",
            "storyNumber",
            "id",
        ),
        "title": title,
        "status": first(
            story,
            "status_name",
            "statusName",
            "storyStatusName",
            "statusDesc",
            "status",
        )
        or "-",
        "deadline": deadline,
        "customer": first(
            story,
            "client_name",
            "customer_name",
            "customerName",
            "custName",
            "clientName",
            "customer",
        ),
        "_deadline_dt": parse_date(deadline),
    }


def sort_key(item: dict[str, Any]) -> tuple:
    dt = item.get("_deadline_dt")
    return (
        1 if dt is None else 0,
        dt or datetime.max,
        item.get("_rank", 99),
        item.get("id") or "",
    )


def extract_req_nums(tasks: list[dict[str, Any]]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for task in tasks:
        raw = first(task, "reqNums", "reqNum", "storyNums", "storyNum")
        if not raw:
            continue
        for part in re.split(r"[,，\s]+", raw):
            part = part.strip()
            if part and part not in seen:
                seen.add(part)
                out.append(part)
    return out


def md_escape(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def fmt_md(deadline: str) -> str:
    dt = parse_date(deadline)
    if dt:
        return dt.strftime("%m-%d")
    return deadline[:10] if deadline else "-"


def load_output_template() -> str:
    if not TEMPLATE_PATH.is_file():
        raise FileNotFoundError(f"missing output template: {TEMPLATE_PATH}")
    text = TEMPLATE_PATH.read_text(encoding="utf-8")
    missing = [p for p in PLACEHOLDERS if p not in text]
    if missing:
        raise ValueError(f"output template missing placeholders: {', '.join(missing)}")
    for raw in ("{{任务行}}", "{{需求行}}"):
        for line in text.splitlines():
            if raw in line and line.strip() != raw:
                raise ValueError(
                    f"output template placeholder {raw} must be alone on its line, got: {line!r}"
                )
    return text


def render(
    tasks: list[dict[str, Any]],
    stories: list[dict[str, Any]],
    products: list[str],
    warnings: list[str],
    include_orphan_note: bool,
) -> str:
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    task_rows = "\n".join(
        "| {id} | {title} | {status} | {deadline} | {project} | {reqs} |".format(
            id=md_escape(t["id"] or "-"),
            title=md_escape(short(t["title"] or "-")),
            status=md_escape(t["status"] or "-"),
            deadline=md_escape(t["deadline"][:10] if t["deadline"] else "-"),
            project=md_escape(short(t["project"] or "-", 20)),
            reqs=md_escape(t["req_nums"] or "-"),
        )
        for t in tasks
    ) or "| - | - | - | - | - | - |"

    story_rows = "\n".join(
        "| {id} | {title} | {status} | {deadline} | {customer} |".format(
            id=md_escape(s["id"] or "-"),
            title=md_escape(short(s["title"] or "-")),
            status=md_escape(s["status"] or "-"),
            deadline=md_escape(s["deadline"][:10] if s["deadline"] else "-"),
            customer=md_escape(short(s["customer"] or "-", 16)),
        )
        for s in stories
    ) or "| - | - | - | - | - |"

    ranked = sorted(tasks, key=sort_key)[:5]
    if not ranked:
        top5 = "（无）"
    else:
        top5 = "\n".join(
            f"{i}. `{item.get('id') or '-'}` — {short(item.get('title') or '-')}, "
            f"截止 {fmt_md(item.get('deadline') or '')}"
            for i, item in enumerate(ranked, 1)
        )

    warn_block = "".join(f"> ⚠ {w}\n" for w in warnings)
    orphan = (
        "\n> 未建任务的需求未包含；需要时可提供编号补查。\n"
        if include_orphan_note
        else ""
    )
    products_text = "、".join(products) if products else "-"
    task_ids = "、".join(t["id"] for t in tasks if t["id"]) or "无"
    story_ids = "、".join(s["id"] for s in stories if s["id"]) or "无"

    out = load_output_template()
    replacements = {
        "{{整理时间}}": now,
        "{{产品线}}": products_text,
        "{{警告区}}": warn_block,
        "{{任务数}}": str(len(tasks)),
        "{{任务行}}": task_rows,
        "{{需求数}}": str(len(stories)),
        "{{需求行}}": story_rows,
        "{{未建任务脚注}}": orphan,
        "{{Top5}}": top5,
        "{{任务编号汇总}}": task_ids,
        "{{需求编号汇总}}": story_ids,
    }
    for key, val in replacements.items():
        out = out.replace(key, val)
    return out.rstrip() + "\n"


def build_plan(
    raw_tasks: list[dict[str, Any]],
    raw_stories: list[dict[str, Any]],
    products: list[str],
    warnings: list[str] | None = None,
    include_orphan_note: bool = True,
) -> str:
    tasks = [
        normalize_task(task, first(task, "_source_product"))
        for task in raw_tasks
        if task_status_ok(task)
    ]
    seen_tasks: set[str] = set()
    unique_tasks: list[dict[str, Any]] = []
    for task in sorted(tasks, key=sort_key):
        identity = task["id"] or json.dumps(task, ensure_ascii=False, sort_keys=True)
        if identity in seen_tasks:
            continue
        seen_tasks.add(identity)
        unique_tasks.append(task)

    stories = [normalize_story(story) for story in raw_stories]
    seen_stories: set[str] = set()
    unique_stories: list[dict[str, Any]] = []
    for story in sorted(stories, key=lambda item: sort_key({**item, "_rank": 50})):
        identity = story["id"] or json.dumps(
            story, ensure_ascii=False, sort_keys=True
        )
        if identity in seen_stories:
            continue
        seen_stories.add(identity)
        unique_stories.append(story)

    return render(
        unique_tasks,
        unique_stories,
        products,
        warnings or [],
        include_orphan_note=include_orphan_note,
    )
