#!/usr/bin/env python3
"""检查能力采纳崩溃恢复是否把本事务拥有的文件还原成采纳前快照。

直接调用 workflows/scripts/aegis-capability-adopt.py。退出码 0 表示性质成立，
1 表示性质被打破，2 表示检查自己没有跑完。
"""

from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
from argparse import Namespace
from pathlib import Path
from typing import Any, Callable

REPO = Path(__file__).resolve().parents[2]
ADOPT_PATH = REPO / "workflows" / "scripts" / "aegis-capability-adopt.py"
DEST = "skills/demo/SKILL.md"
SNAPSHOT = "SNAPSHOT\n"
CANDIDATE = "CANDIDATE\n"
OTHER = "OTHER\n"
ABSENT = object()
HOOKS = ("_save_tx", "_journal", "_atomic_write", "_append_ledger")


class Crash(Exception):
    pass


class HarnessError(Exception):
    pass


def load_adopt() -> Any:
    spec = importlib.util.spec_from_file_location("aegis_capability_adopt", ADOPT_PATH)
    if spec is None or spec.loader is None:
        raise HarnessError("无法加载 %s" % ADOPT_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def read_live(path: Path) -> bytes | object:
    if not path.exists():
        return ABSENT
    if not path.is_file():
        raise HarnessError("目标不是普通文件: %s" % path)
    return path.read_bytes()


def write_open(tx_dir: Path, dest: str) -> bool:
    journal = tx_dir / "journal.jsonl"
    if not journal.is_file():
        return False
    open_write = False
    for line in journal.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if event.get("op") != "write" or event.get("path") != dest:
            continue
        if event.get("status") == "started":
            open_write = True
        elif event.get("status") == "done":
            open_write = False
    return open_write


def violation(
    *,
    pre_state: str,
    pre_live: bytes | object,
    owned: bool,
    existed: bool,
    post_state: str,
    post_live: bytes | object,
) -> str | None:
    """性质被打破时返回原因，否则返回 None。"""
    snap = SNAPSHOT.encode()
    candidate = CANDIDATE.encode()
    if pre_state == "adopted":
        if post_state != "adopted" or post_live != pre_live:
            return "adopted-recover-changed-file"
        return None
    stranger = pre_live not in (ABSENT, snap, candidate)
    if stranger and not owned:
        if post_state != "needs_human" or post_live != pre_live:
            return "stranger-not-preserved"
        return None
    if post_state != "recovered":
        return "owned-recover-not-recovered"
    if existed:
        if post_live != snap:
            return "owned-existing-file-not-snapshot"
        return None
    if post_live is not ABSENT:
        return "owned-new-file-left-behind"
    return None


def show(value: bytes | object) -> str:
    if value is ABSENT:
        return "文件不存在"
    text = bytes(value).decode("utf-8", errors="replace").rstrip("\n")
    return "文件内容是 %s" % text


def stage(mod: Any, work: Path, *, existed: bool) -> tuple[Path, Path, Namespace]:
    repo = work / "repo"
    dest = repo / DEST
    if existed:
        dest.parent.mkdir(parents=True)
        dest.write_text(SNAPSHOT, encoding="utf-8")
    candidate_dir = work / "candidate"
    candidate_dir.mkdir()
    (candidate_dir / "SKILL.md").write_text(CANDIDATE, encoding="utf-8")
    wiki = repo / "wiki" / "skill-impact.md"
    wiki.parent.mkdir(parents=True)
    wiki.write_text(
        "| date | proposal | target | outcome | reason | diff_summary |\n",
        encoding="utf-8",
    )
    tx_dir = work / "tx"
    mod.prepare(
        Namespace(
            repo_root=str(repo),
            tx_dir=str(tx_dir),
            proposal_id="proposal-verify",
            target=DEST,
            candidate_dir=str(candidate_dir),
            allowed_path=[DEST],
            wiki_impact="wiki/skill-impact.md",
            candidate_map=["SKILL.md=%s" % DEST],
            force=False,
        )
    )
    digest = mod._tree_sha256(tx_dir / "candidate")
    report = work / "report.json"
    adoption = work / "adoption.json"
    report.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "decision": "Accepted",
                "verdict": "validation",
                "publication_authorized": False,
                "critical_errors": {"candidate": 0},
            }
        ),
        encoding="utf-8",
    )
    adoption.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "proposal_id": "proposal-verify",
                "decision": "adopt",
                "candidate_sha256": digest,
                "adopted_by": "verify",
            }
        ),
        encoding="utf-8",
    )
    adopt_args = Namespace(
        tx_dir=str(tx_dir),
        report=str(report),
        adoption=str(adoption),
        exemption=None,
    )
    return repo, tx_dir, adopt_args


def adopt_until(mod: Any, adopt_args: Namespace, stop_after: int) -> str:
    originals: dict[str, Callable[..., Any]] = {}
    seen = {"n": 0}

    def wrap(name: str) -> None:
        fn = getattr(mod, name)
        originals[name] = fn

        def inner(*args: Any, **kwargs: Any) -> Any:
            seen["n"] += 1
            if seen["n"] > stop_after:
                raise Crash("%s#%s" % (name, seen["n"]))
            return fn(*args, **kwargs)

        setattr(mod, name, inner)

    for name in HOOKS:
        wrap(name)
    try:
        try:
            mod.adopt(adopt_args)
        except Crash as exc:
            return "crashed:%s" % exc
        except mod.AdoptError as exc:
            raise HarnessError("adopt 在崩溃点之前被拒绝: %s" % exc) from exc
        return "finished"
    finally:
        for name, fn in originals.items():
            setattr(mod, name, fn)


def load_tx(tx_dir: Path) -> dict[str, Any]:
    return json.loads((tx_dir / "transaction.json").read_text(encoding="utf-8"))


def save_tx(tx_dir: Path, tx: dict[str, Any]) -> None:
    (tx_dir / "transaction.json").write_text(
        json.dumps(tx, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def check_case(mod: Any, *, existed: bool, label: str, steps: list[str], plant: str | None, stop_after: int | None) -> tuple[dict[str, Any] | None, str]:
    with tempfile.TemporaryDirectory(prefix="verify-adopt-") as raw:
        work = Path(raw)
        repo, tx_dir, adopt_args = stage(mod, work, existed=existed)
        dest = repo / DEST
        outcome = "planted"
        if stop_after is not None:
            outcome = adopt_until(mod, adopt_args, stop_after)
            if outcome == "finished":
                steps = steps + ["adopt 走完"]
            else:
                steps = steps + [
                    "adopt 在第 %s 次保存事务、追加日志或替换目标文件之前停下，这次没有执行"
                    % (stop_after + 1)
                ]
        tx = load_tx(tx_dir)
        if plant == "adopting":
            tx["state"] = "adopting"
            save_tx(tx_dir, tx)
            tx = load_tx(tx_dir)
        if plant in {"other", "adopting"}:
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(OTHER, encoding="utf-8")
        pre = load_tx(tx_dir)
        pre_live = read_live(dest)
        owned = pre.get("state") == "adopting" or write_open(tx_dir, DEST)
        try:
            recovered = mod.recover(Namespace(tx_dir=str(tx_dir)))
        except mod.AdoptError as exc:
            raise HarnessError("%s：recover 抛出 %s" % (label, exc)) from exc
        post = load_tx(tx_dir)
        post_live = read_live(dest)
        reason = violation(
            pre_state=str(pre.get("state")),
            pre_live=pre_live,
            owned=owned,
            existed=existed,
            post_state=str(post.get("state")),
            post_live=post_live,
        )
        if reason is None:
            return None, outcome
        return {
            "label": label,
            "reason": reason,
            "steps": steps
            + [
                "recover 之前：状态 %s，%s，本事务%s这条路径" % (
                    pre.get("state"),
                    show(pre_live),
                    "拥有" if owned else "不拥有",
                ),
                "recover 之后：状态 %s，%s" % (recovered.get("state"), show(post_live)),
            ],
        }, outcome


def main() -> int:
    try:
        mod = load_adopt()
        failures: list[dict[str, Any]] = []
        total = 0
        for existed in (True, False):
            kind = "原文件存在" if existed else "原文件不存在"
            for stop_after in range(0, 20):
                total += 1
                item, outcome = check_case(
                    mod,
                    existed=existed,
                    label="crash-%s-%s" % ("existed" if existed else "new", stop_after),
                    steps=["prepare：%s" % kind],
                    plant=None,
                    stop_after=stop_after,
                )
                if item is not None:
                    failures.append(item)
                if outcome == "finished":
                    break
            else:
                raise HarnessError("20 个崩溃点后 adopt 仍未走完")
        for existed, plant, label, steps in (
            (True, "other", "stranger-prepared-existed", ["prepare：原文件存在", "在采纳开始前把目标改成 OTHER"]),
            (False, "other", "stranger-prepared-new", ["prepare：原文件不存在", "在采纳开始前写入 OTHER"]),
            (True, "adopting", "stranger-adopting-existed", ["prepare：原文件存在", "事务已进入 adopting", "把目标改成 OTHER"]),
            (False, "adopting", "stranger-adopting-new", ["prepare：原文件不存在", "事务已进入 adopting", "写入 OTHER，它不是候选全文"]),
        ):
            total += 1
            item, _outcome = check_case(
                mod, existed=existed, label=label, steps=steps, plant=plant, stop_after=None
            )
            if item is not None:
                failures.append(item)
    except HarnessError as exc:
        print("检查没有跑完：%s" % exc, file=sys.stderr)
        return 2

    print("检查了 %s 个情形。" % total)
    if not failures:
        print("性质成立：未采纳完成时，本事务拥有的目标文件都回到了采纳前快照。")
        return 0
    print("性质被打破 %s 次。" % len(failures))
    for item in failures:
        print("")
        print("%s（%s）" % (item["label"], item["reason"]))
        for index, step in enumerate(item["steps"], start=1):
            print("%s. %s" % (index, step))
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
