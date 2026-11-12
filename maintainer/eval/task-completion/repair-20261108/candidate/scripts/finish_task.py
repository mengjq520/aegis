#!/usr/bin/env python3
"""Complete a design task, retaining a receipt before any ambiguous retry."""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from datetime import date
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import re
import sys
import unicodedata
import uuid
from typing import Any

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from submit_workload import (
    EXIT_MCP, EXIT_OK, EXIT_REJECTED, EXIT_USAGE,
    McpClient, WorkloadError, load_mcp_settings, validate_work_date,
)

GENERIC = ("架构设计", "概要设计", "详细设计")
DESIGN_TYPES = {102: "概要设计", 103: "详细设计", 106: "架构设计"}


def require_text(value: str, label: str) -> str:
    text = value.strip()
    if not text:
        raise WorkloadError(EXIT_USAGE, f"{label} is required")
    return text


def normalize(value: str) -> str:
    text = unicodedata.normalize("NFKC", value).casefold()
    return "".join(char for char in text if unicodedata.category(char)[0] in "LN")


def topic_core(name: str) -> str:
    text = unicodedata.normalize("NFKC", name)
    for word in GENERIC:
        text = text.replace(word, "")
    return normalize(text)


def design_matches(name: str, design: str) -> bool:
    core = topic_core(name)
    return bool(core) and core in normalize(design)


def first_task(payload: Any, task_no: str) -> dict[str, Any]:
    if not isinstance(payload, dict) or (
        payload.get("code") is not None and str(payload["code"]) != "200"
    ):
        raise WorkloadError(EXIT_MCP, "get_task_info failed")
    rows = payload.get("data")
    if isinstance(rows, dict):
        rows = rows.get("items", rows.get("list", [rows]))
    if not isinstance(rows, list):
        raise WorkloadError(EXIT_MCP, "get_task_info data is not a task list")
    matches = [row for row in rows if isinstance(row, dict)
               and str(row.get("task_number", "")).strip() == task_no]
    if len(matches) != 1:
        raise WorkloadError(EXIT_MCP, "task identity missing, ambiguous or not found")
    return matches[0]


def snapshot_hash(row: dict[str, Any]) -> str:
    return hashlib.sha256(json.dumps(row, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def load_verification(path: str, row: dict[str, Any]) -> dict[str, Any]:
    if not path:
        return {}
    proof = json.loads(Path(path).read_text(encoding="utf-8"))
    if (not isinstance(proof, dict) or proof.get("task_number") != row.get("task_number")
            or proof.get("snapshot_sha256") != snapshot_hash(row)
            or not str(proof.get("evidence") or "").strip()):
        raise WorkloadError(EXIT_USAGE, "核验证据须包含当前任务编号、快照哈希和证据来源")
    return proof


def validate_ready(row: dict[str, Any], task_no: str, proof: dict[str, Any] | None = None) -> str:
    if str(row.get("task_number", "")).strip() != task_no:
        raise WorkloadError(EXIT_USAGE, "回读任务编号与 --task-no 不一致或缺失")
    raw_type = row.get("task_type")
    type_name = str(row.get("task_type_name") or "").strip()
    if raw_type is None:
        if type_name not in DESIGN_TYPES.values():
            raise WorkloadError(EXIT_USAGE, "未知设计任务类型")
    else:
        code = str(raw_type).strip()
        if code not in {str(code) for code in DESIGN_TYPES}:
            raise WorkloadError(EXIT_USAGE, "只完成详细设计、概要设计、架构设计")
        if type_name and type_name != DESIGN_TYPES[int(code)]:
            raise WorkloadError(EXIT_USAGE, "任务类型码与类型名称冲突")
    name = str(row.get("name") or "").strip()
    design = str(row.get("design_description") or "").strip()
    if not name or not topic_core(name):
        raise WorkloadError(EXIT_USAGE, "任务标题缺少可核验主题")
    if not design:
        raise WorkloadError(EXIT_USAGE, "设计方案未回填，不能完成任务")
    if not design_matches(name, design) and not (proof or {}).get("topic_verified") is True:
        raise WorkloadError(EXIT_USAGE, "标题主题文字未匹配：需核验主题，不能据此断言方案错误")
    return design


def build_arguments(args: argparse.Namespace, row: dict[str, Any]) -> dict[str, Any]:
    try:
        hours = float(str(args.hours).strip())
    except ValueError as exc:
        raise WorkloadError(EXIT_USAGE, "hours must be a number") from exc
    if not math.isfinite(hours) or not 0 < hours <= 24:
        raise WorkloadError(EXIT_USAGE, "hours must be finite, greater than 0 and at most 24")
    work_date = validate_work_date(args.work_date)
    if work_date != date.today().isoformat():
        raise WorkloadError(EXIT_USAGE, "finish_task 不支持指定工时日期；非当日工时需平台支持的独立完成路径")
    task_product = str(row.get("product_no") or "").strip()
    product = (args.product_no or task_product).strip()
    if task_product and product != task_product:
        raise WorkloadError(EXIT_USAGE, "product-no 与回读任务不一致")
    payload = {"tproduct_id": require_text(product, "product-no"),
               "task_nums": require_text(args.task_no, "task-no"), "real_workload": hours}
    payload["description"] = require_text(args.description, "description")
    return payload


@contextmanager
def receipt_lock(root: Path, url: str, task_no: str):
    """One lock per endpoint/task; atomic exclusive creation serializes processes."""
    folder = root / ".aegis" / "runs" / "task-completion"
    folder.mkdir(parents=True, exist_ok=True)
    key = hashlib.sha256(f"{url}\n{task_no}".encode()).hexdigest()
    with (folder / f"{key}.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield folder / f"{key}.json"


def save_receipt(path: Path, content: dict[str, Any]) -> None:
    tmp = path.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8") as stream:
        json.dump(content, stream, ensure_ascii=False, allow_nan=False, indent=2)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(tmp, path)


def attempt_hash(receipt: dict[str, Any]) -> str:
    identity = {"attempt_id": receipt.get("attempt_id"), "submitted": receipt.get("submitted")}
    return hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task-no", required=True)
    parser.add_argument("--hours", default="")
    parser.add_argument("--description", default="")
    parser.add_argument("--work-date", default="", help="yyyy-MM-dd；完成接口仅支持当日工时")
    parser.add_argument("--product-no", default="")
    parser.add_argument("--project-dir", default="")
    parser.add_argument("--timeout", type=float, default=30.0)
    parser.add_argument("--verification-file", default="", help="绑定当前回读快照的主题、状态或请求结果核验证据 JSON")
    parser.add_argument("--resolve-receipt", choices=("completed", "not_applied"), help="只解析本地回执，不提交完成请求；须先取得平台核验证据")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--inspect", action="store_true", help="只读取任务与快照哈希，不检查提交条件")
    mode.add_argument("--dry-run", action="store_true")
    mode.add_argument("--yes", action="store_true")
    return parser.parse_args(argv)


def emit(content: dict[str, Any]) -> None:
    print(json.dumps(content, ensure_ascii=False, allow_nan=False, indent=2))


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    args.task_no = args.task_no.strip()
    root = Path(args.project_dir).expanduser().resolve() if args.project_dir else Path.cwd().resolve()
    try:
        url, headers = load_mcp_settings(root)
        client = McpClient(url, headers, timeout=args.timeout)
        row = first_task(client.call_tool("get_task_info", {"task_number": args.task_no}), args.task_no)
        if args.inspect:
            emit({"read_only": True, "task": row, "snapshot_sha256": snapshot_hash(row)})
            return EXIT_OK
        proof = load_verification(args.verification_file, row)
        # Existing successful receipts are checked before readiness/hours: a completed
        # task may no longer expose its old design fields, and no new work is submitted.
        if args.dry_run:
            validate_ready(row, args.task_no, proof)
            arguments = build_arguments(args, row)
            emit({"dry_run": True, "tool": "finish_task", "arguments": arguments,
                  "topic_text_match": design_matches(str(row.get("name") or ""), str(row.get("design_description") or "")),
                  "snapshot_sha256": snapshot_hash(row), "task": row, "work_date": args.work_date})
            return EXIT_OK
        with receipt_lock(root, url, args.task_no) as receipt:
            previous = json.loads(receipt.read_text()) if receipt.exists() else None
            if previous is not None:
                if not isinstance(previous, dict) or previous.get("state") not in {"succeeded", "rejected", "pending", "retryable"}:
                    raise WorkloadError(EXIT_MCP, "完成回执损坏；停止写入并核验平台")
                if args.resolve_receipt:
                    attempt = attempt_hash(previous)
                    if (proof.get("previous_outcome") != args.resolve_receipt
                            or proof.get("attempt_sha256") != attempt):
                        raise WorkloadError(EXIT_USAGE, "恢复须提供与当前请求参数绑定的平台结果证据")
                    expected_state = "completed" if args.resolve_receipt == "completed" else "in_progress"
                    if proof.get("task_state") != expected_state:
                        raise WorkloadError(EXIT_USAGE, "恢复结论与当前平台状态核验证据冲突")
                    if previous["state"] == "succeeded" and args.resolve_receipt != "completed":
                        raise WorkloadError(EXIT_USAGE, "不得将成功回执改成可重试")
                    resolved = {**previous, "state": "succeeded" if args.resolve_receipt == "completed" else "retryable",
                                "resolution": proof, "previous_receipt": previous}
                    save_receipt(receipt, resolved)
                    emit({"ok": True, "local_only": True, "receipt": resolved})
                    return EXIT_OK
                if previous["state"] == "succeeded":
                    emit({"ok": True, "reused": True, "verified": False,
                          "receipt": previous, "task": row,
                          "note": "复用成功回执，不重复提交；仍需按平台契约核验最终状态与工时"})
                    return EXIT_OK
                if previous["state"] != "retryable":
                    emit({"ok": False, "receipt": previous, "reason": "previous_attempt_requires_verification",
                          "attempt_sha256": attempt_hash(previous),
                          "snapshot_sha256": snapshot_hash(row),
                          "next_action": "核验平台状态与工时后，用 --resolve-receipt 解析本地回执"})
                    return EXIT_REJECTED
            elif args.resolve_receipt:
                raise WorkloadError(EXIT_USAGE, "没有可恢复的本地回执")
            if proof.get("task_state") == "completed":
                emit({"ok": True, "reused": True, "task": row, "evidence": proof,
                      "note": "平台已完成，不再调用完成接口；另行核验工时和开发任务"})
                return EXIT_OK
            if proof.get("task_state") != "in_progress":
                raise WorkloadError(EXIT_USAGE, "平台状态契约尚未联调；须提供绑定快照的进行中/已完成状态核验证据")
            validate_ready(row, args.task_no, proof)
            arguments = build_arguments(args, row)
            pending = {"state": "pending", "attempt_id": uuid.uuid4().hex, "submitted": arguments, "work_date": args.work_date,
                       "verification": proof, "previous_receipt": previous}
            save_receipt(receipt, pending)
            business = client.call_tool("finish_task", arguments)
            if not isinstance(business, dict) or business.get("code") is None:
                raise WorkloadError(EXIT_MCP, "完成回应格式未知；保留 pending 回执，禁止重试")
            code, message = business["code"], business.get("message")
            ok = str(code) == "200"
            strict_match = not ok and isinstance(message, str) and bool(
                re.search(r"设计\s*[-—－]?\s*开发严格匹配", message))
            result = {**pending, "state": "succeeded" if ok else "pending",
                      "ok": ok, "code": code, "message": message,
                      "reason": "strict_match" if strict_match else None, "platform": business,
                      "verified": False,
                      "next_action": "回读平台状态与工时" if ok else
                          "核对平台正式完成路径；保留原回应，不自动改开关、建任务或重复登记工时"}
            save_receipt(receipt, result)
            emit(result)
            return EXIT_OK if ok else EXIT_REJECTED
    except WorkloadError as exc:
        print(str(exc), file=sys.stderr)
        return exc.code
    except (OSError, ValueError) as exc:
        print(f"本地回执或参数错误：{exc}", file=sys.stderr)
        return EXIT_MCP


if __name__ == "__main__":
    raise SystemExit(main())
