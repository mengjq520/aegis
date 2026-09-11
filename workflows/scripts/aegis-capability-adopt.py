#!/usr/bin/env python3
"""Recoverable Skill/Pattern adoption transaction.

Commands: prepare / check / adopt / reject / recover / status.

An evaluation report decision of Accepted never grants publication.
Adopt requires a human adoption record bound to the frozen candidate digest,
plus either a validation Accepted report or a documented not_applicable
exemption that is not a behavior-change bypass.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Sequence


SCHEMA_VERSION = 1
ALLOWED_EXEMPTION_CLASSES = {"metadata", "agent", "documentation"}
TX_NAME = "transaction.json"
JOURNAL_NAME = "journal.jsonl"
LOCK_NAME = "tx.lock"
MARKER_NAME = ".adopt-in-progress"


class AdoptError(ValueError):
    """User-correctable contract or policy failure."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path: Path) -> str:
    return _sha256_bytes(path.read_bytes())


def _tree_sha256(root: Path) -> str:
    digest = hashlib.sha256()
    if not root.is_dir():
        return digest.hexdigest()
    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        rel = path.relative_to(root).as_posix().encode("utf-8")
        digest.update(rel)
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()


def _read_json(path: Path, label: str) -> dict[str, Any]:
    if not path.is_file():
        raise AdoptError("%s is not a file: %s" % (label, path))
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise AdoptError("invalid %s JSON: %s" % (label, exc)) from exc
    if not isinstance(value, dict):
        raise AdoptError("%s must be a JSON object" % label)
    return value


def _write_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    tmp.replace(path)


def _rel(path: str) -> str:
    text = path.strip().replace("\\", "/")
    if not text or text.startswith("/") or ".." in Path(text).parts:
        raise AdoptError("allowed path must be a relative path without '..': %s" % path)
    return text


def _parse_map(items: Sequence[str] | None) -> dict[str, str]:
    mapping: dict[str, str] = {}
    for item in items or ():
        if "=" not in item:
            raise AdoptError("candidate-map must be source=dest: %s" % item)
        src, dest = item.split("=", 1)
        mapping[_rel(src)] = _rel(dest)
    return mapping


def _lock_path(tx_dir: Path) -> Path:
    return tx_dir / LOCK_NAME


def _acquire_lock(tx_dir: Path):
    tx_dir.mkdir(parents=True, exist_ok=True)
    handle = _lock_path(tx_dir).open("a+", encoding="utf-8")
    try:
        import fcntl

        fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError as exc:
        handle.close()
        raise AdoptError("transaction is locked by another process: %s" % tx_dir) from exc
    except ImportError:
        pass
    return handle


def _journal(tx_dir: Path, event: Mapping[str, Any]) -> None:
    payload = {"at": _now(), **dict(event)}
    journal = tx_dir / JOURNAL_NAME
    with journal.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(payload, ensure_ascii=False, sort_keys=True))
        handle.write("\n")


def _load_tx(tx_dir: Path) -> dict[str, Any]:
    return _read_json(tx_dir / TX_NAME, "transaction")


def _save_tx(tx_dir: Path, tx: Mapping[str, Any]) -> None:
    _write_json(tx_dir / TX_NAME, tx)


def _snapshot_file_dir(tx_dir: Path) -> Path:
    return tx_dir / "snapshot" / "files"


def _snap_path(tx_dir: Path, rel: str) -> Path:
    return _snapshot_file_dir(tx_dir) / rel


def _copy_tree(src: Path, dest: Path) -> None:
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(src, dest)


def prepare(args: argparse.Namespace) -> dict[str, Any]:
    repo = Path(args.repo_root).resolve()
    tx_dir = Path(args.tx_dir).resolve()
    candidate_dir = Path(args.candidate_dir).resolve()
    if not candidate_dir.is_dir():
        raise AdoptError("candidate-dir is not a directory: %s" % candidate_dir)
    if tx_dir.exists() and (tx_dir / TX_NAME).is_file() and not args.force:
        raise AdoptError("transaction already exists; pass --force to rebuild: %s" % tx_dir)

    allowed = [_rel(p) for p in args.allowed_path]
    mapping = _parse_map(args.candidate_map)
    if not mapping:
        raise AdoptError("at least one --candidate-map source=dest is required")

    lock = _acquire_lock(tx_dir)
    try:
        frozen = tx_dir / "candidate"
        _copy_tree(candidate_dir, frozen)
        snap_root = _snapshot_file_dir(tx_dir)
        if snap_root.exists():
            shutil.rmtree(snap_root)
        snap_root.mkdir(parents=True)
        entries: list[dict[str, Any]] = []
        for rel in allowed:
            live = repo / rel
            existed = live.is_file()
            digest = _sha256_file(live) if existed else None
            if existed:
                dest = _snap_path(tx_dir, rel)
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(live, dest)
            entries.append(
                {
                    "path": rel,
                    "existed": existed,
                    "sha256": digest,
                    "preexisting_dirty": existed,
                }
            )
        meta = {
            "schema_version": SCHEMA_VERSION,
            "files": entries,
            "files_sha256": _tree_sha256(snap_root),
        }
        _write_json(tx_dir / "snapshot" / "meta.json", meta)
        tx = {
            "schema_version": SCHEMA_VERSION,
            "proposal_id": args.proposal_id,
            "state": "prepared",
            "repo_root": str(repo),
            "target": _rel(args.target),
            "allowed_paths": allowed,
            "candidate_map": mapping,
            "wiki_impact": _rel(args.wiki_impact),
            "candidate_sha256": _tree_sha256(frozen),
            "source_candidate_dir": str(candidate_dir),
            "snapshot_sha256": meta["files_sha256"],
            "ledger_fingerprint": None,
            "created_at": _now(),
        }
        _save_tx(tx_dir, tx)
        _journal(tx_dir, {"op": "prepare", "status": "done", "candidate_sha256": tx["candidate_sha256"]})
        return tx
    finally:
        lock.close()


def _assert_snapshot_intact(tx_dir: Path, tx: Mapping[str, Any]) -> None:
    meta = _read_json(tx_dir / "snapshot" / "meta.json", "snapshot meta")
    actual = _tree_sha256(_snapshot_file_dir(tx_dir))
    if actual != tx.get("snapshot_sha256") or actual != meta.get("files_sha256"):
        raise AdoptError("snapshot has been tampered")
    for entry in meta.get("files", []):
        if not entry.get("existed"):
            continue
        snap = _snap_path(tx_dir, entry["path"])
        if not snap.is_file() or _sha256_file(snap) != entry.get("sha256"):
            raise AdoptError("snapshot file mismatch: %s" % entry["path"])


def _assert_candidate_intact(tx_dir: Path, tx: Mapping[str, Any]) -> str:
    digest = _tree_sha256(tx_dir / "candidate")
    if digest != tx.get("candidate_sha256"):
        raise AdoptError("frozen candidate has been tampered")
    return digest


def _load_report(path: Path) -> dict[str, Any]:
    report = _read_json(path, "report")
    raw = path.read_bytes()
    try:
        parsed = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise AdoptError("report JSON is invalid: %s" % exc) from exc
    if json.dumps(parsed, ensure_ascii=False, sort_keys=True) != json.dumps(
        report, ensure_ascii=False, sort_keys=True
    ):
        raise AdoptError("report JSON is inconsistent")
    if report.get("publication_authorized") is True:
        raise AdoptError("report.publication_authorized cannot grant publication")
    if report.get("decision") != "Accepted":
        raise AdoptError("report decision is not Accepted")
    if report.get("verdict") == "evaluation_only" or report.get("split") == "holdout":
        raise AdoptError("holdout/evaluation_only report cannot authorize adopt")
    if report.get("critical_errors", {}).get("candidate", 0) not in (0, None):
        raise AdoptError("candidate critical errors are not zero")
    return report


def _load_adoption(path: Path, proposal_id: str, candidate_sha256: str) -> dict[str, Any]:
    record = _read_json(path, "adoption")
    if record.get("proposal_id") != proposal_id:
        raise AdoptError("adoption proposal_id does not match transaction")
    if record.get("decision") != "adopt":
        raise AdoptError("adoption decision is not adopt")
    if record.get("candidate_sha256") != candidate_sha256:
        raise AdoptError("stale human approval: candidate_sha256 does not match")
    if not record.get("adopted_by"):
        raise AdoptError("adoption record missing adopted_by")
    return record


def _load_exemption(path: Path) -> dict[str, Any]:
    exemption = _read_json(path, "exemption")
    if exemption.get("kind") != "not_applicable":
        raise AdoptError("exemption.kind must be not_applicable")
    reason = exemption.get("reason")
    if not isinstance(reason, str) or not reason.strip():
        raise AdoptError("not_applicable exemption must include a reason")
    change_class = exemption.get("change_class")
    if change_class not in ALLOWED_EXEMPTION_CLASSES:
        raise AdoptError("not_applicable cannot authorize behavior change")
    return exemption


def check(args: argparse.Namespace, tx: dict[str, Any] | None = None) -> dict[str, Any]:
    tx_dir = Path(args.tx_dir).resolve()
    tx = tx or _load_tx(tx_dir)
    _assert_snapshot_intact(tx_dir, tx)
    digest = _assert_candidate_intact(tx_dir, tx)
    if not args.adoption:
        raise AdoptError("human adoption record is required")
    _load_adoption(Path(args.adoption), tx["proposal_id"], digest)
    if args.exemption:
        _load_exemption(Path(args.exemption))
        if args.report:
            report = _read_json(Path(args.report), "report")
            if report.get("decision") == "Rejected":
                raise AdoptError("exemption cannot override a Rejected evaluation")
    elif args.report:
        _load_report(Path(args.report))
    else:
        raise AdoptError("adopt requires a validation report or a documented exemption")
    return {"ok": True, "candidate_sha256": digest, "state": tx["state"]}


def _current_digest(path: Path) -> str | None:
    if not path.exists():
        return None
    if not path.is_file():
        raise AdoptError("target is not a regular file: %s" % path)
    return _sha256_file(path)


def _snapshot_digest(tx_dir: Path, rel: str, existed: bool) -> str | None:
    if not existed:
        return None
    return _sha256_file(_snap_path(tx_dir, rel))


def _atomic_write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".adopt-new")
    tmp.write_bytes(data)
    tmp.replace(path)


def _append_ledger(wiki: Path, row: Mapping[str, str]) -> str:
    if not wiki.is_file():
        raise AdoptError("wiki impact ledger missing: %s" % wiki)
    text = wiki.read_text(encoding="utf-8")
    line = "| {date} | {proposal} | {target} | {outcome} | {reason} | {diff_summary} |\n".format(**row)
    fingerprint = _sha256_bytes(line.encode("utf-8"))
    if fingerprint in text or line.strip() in text:
        return fingerprint
    if not text.endswith("\n"):
        text += "\n"
    wiki.write_text(text + line, encoding="utf-8")
    return fingerprint


def _ledger_has_outcome(wiki: Path, proposal: str, outcome: str) -> bool:
    if not wiki.is_file():
        return False
    pattern = re.compile(r"\|\s*" + re.escape(proposal) + r"\s*\|[^|]*\|\s*" + re.escape(outcome) + r"\s*\|")
    return bool(pattern.search(wiki.read_text(encoding="utf-8")))


def _apply_candidate(repo: Path, tx_dir: Path, tx: Mapping[str, Any]) -> None:
    mapping: Mapping[str, str] = tx["candidate_map"]
    meta = _read_json(tx_dir / "snapshot" / "meta.json", "snapshot meta")
    by_path = {item["path"]: item for item in meta["files"]}
    for src, dest in mapping.items():
        live = repo / dest
        entry = by_path[dest]
        current = _current_digest(live)
        snap = _snapshot_digest(tx_dir, dest, bool(entry["existed"]))
        incoming = _sha256_file(tx_dir / "candidate" / src)
        if current not in (None, snap, incoming):
            raise AdoptError("concurrent modification on %s; refusing to overwrite" % dest)
        _journal(tx_dir, {"op": "write", "path": dest, "status": "started"})
        _atomic_write(live, (tx_dir / "candidate" / src).read_bytes())
        _journal(tx_dir, {"op": "write", "path": dest, "status": "done"})


def _incomplete_writes(tx_dir: Path) -> set[str]:
    journal = tx_dir / JOURNAL_NAME
    started: set[str] = set()
    if not journal.is_file():
        return started
    for line in journal.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if event.get("op") != "write" or not event.get("path"):
            continue
        path = str(event["path"])
        if event.get("status") == "started":
            started.add(path)
        elif event.get("status") == "done":
            started.discard(path)
    return started


def _restore_snapshot(repo: Path, tx_dir: Path, tx: Mapping[str, Any], *, preserve_concurrent: bool) -> str:
    meta = _read_json(tx_dir / "snapshot" / "meta.json", "snapshot meta")
    mapping: Mapping[str, str] = tx["candidate_map"]
    dest_to_src = {dest: src for src, dest in mapping.items()}
    ours = _incomplete_writes(tx_dir)
    if tx.get("state") in {"adopting"}:
        ours.update(mapping.values())
    needs_human = False
    for entry in meta["files"]:
        dest = entry["path"]
        live = repo / dest
        current = _current_digest(live)
        snap = _snapshot_digest(tx_dir, dest, bool(entry["existed"]))
        incoming = None
        if dest in dest_to_src:
            incoming = _sha256_file(tx_dir / "candidate" / dest_to_src[dest])
        if current not in (None, snap, incoming) and dest not in ours:
            if preserve_concurrent:
                needs_human = True
                continue
            raise AdoptError("concurrent modification on %s" % dest)
        _journal(tx_dir, {"op": "restore", "path": dest, "status": "started"})
        if entry["existed"]:
            shutil.copy2(_snap_path(tx_dir, dest), live)
        elif live.exists() and current == incoming:
            live.unlink()
        _journal(tx_dir, {"op": "restore", "path": dest, "status": "done"})
    return "needs_human" if needs_human else "rejected"


def adopt(args: argparse.Namespace) -> dict[str, Any]:
    tx_dir = Path(args.tx_dir).resolve()
    lock = _acquire_lock(tx_dir)
    try:
        tx = _load_tx(tx_dir)
        repo = Path(tx["repo_root"])
        if tx.get("state") == "adopted":
            digest = _assert_candidate_intact(tx_dir, tx)
            if args.adoption:
                _load_adoption(Path(args.adoption), tx["proposal_id"], digest)
            return {"state": "adopted", "idempotent": True, "candidate_sha256": digest}
        check(args, tx)
        marker = repo / ".aegis" / "runs" / "evaluations" / MARKER_NAME
        marker.parent.mkdir(parents=True, exist_ok=True)
        marker.write_text(tx["proposal_id"] + "\n", encoding="utf-8")
        tx["state"] = "adopting"
        _save_tx(tx_dir, tx)
        _journal(tx_dir, {"op": "adopt", "status": "started"})
        _apply_candidate(repo, tx_dir, tx)
        wiki = repo / tx["wiki_impact"]
        fingerprint = _append_ledger(
            wiki,
            {
                "date": _now()[:10],
                "proposal": tx["proposal_id"],
                "target": tx["target"],
                "outcome": "Accepted",
                "reason": "human adopt + validation/exemption; report does not grant publication",
                "diff_summary": "candidate %s" % tx["candidate_sha256"][:12],
            },
        )
        tx["ledger_fingerprint"] = fingerprint
        tx["state"] = "adopted"
        tx["adopted_at"] = _now()
        _save_tx(tx_dir, tx)
        _journal(tx_dir, {"op": "adopt", "status": "done"})
        if marker.is_file():
            marker.unlink()
        return {"state": "adopted", "idempotent": False, "candidate_sha256": tx["candidate_sha256"]}
    finally:
        lock.close()


def reject(args: argparse.Namespace) -> dict[str, Any]:
    tx_dir = Path(args.tx_dir).resolve()
    lock = _acquire_lock(tx_dir)
    try:
        tx = _load_tx(tx_dir)
        repo = Path(tx["repo_root"])
        if tx.get("state") == "adopted":
            raise AdoptError("already adopted; use recover after an explicit rollback plan")
        state = _restore_snapshot(repo, tx_dir, tx, preserve_concurrent=True)
        wiki = repo / tx["wiki_impact"]
        if wiki.is_file() and not _ledger_has_outcome(wiki, tx["proposal_id"], "Rejected"):
            _append_ledger(
                wiki,
                {
                    "date": _now()[:10],
                    "proposal": tx["proposal_id"],
                    "target": tx["target"],
                    "outcome": "Rejected",
                    "reason": args.reason,
                    "diff_summary": "candidate remains outside discovery path",
                },
            )
        tx["state"] = state
        tx["reject_reason"] = args.reason
        _save_tx(tx_dir, tx)
        _journal(tx_dir, {"op": "reject", "status": "done", "state": state})
        marker = repo / ".aegis" / "runs" / "evaluations" / MARKER_NAME
        if marker.is_file():
            marker.unlink()
        return {"state": state}
    finally:
        lock.close()


def recover(args: argparse.Namespace) -> dict[str, Any]:
    tx_dir = Path(args.tx_dir).resolve()
    lock = _acquire_lock(tx_dir)
    try:
        tx = _load_tx(tx_dir)
        repo = Path(tx["repo_root"])
        if tx.get("state") == "adopted":
            return {"state": "adopted", "recovered": False}
        _assert_snapshot_intact(tx_dir, tx)
        _assert_candidate_intact(tx_dir, tx)
        state = _restore_snapshot(repo, tx_dir, tx, preserve_concurrent=True)
        tx["state"] = "recovered" if state != "needs_human" else "needs_human"
        _save_tx(tx_dir, tx)
        _journal(tx_dir, {"op": "recover", "status": "done", "state": tx["state"]})
        marker = repo / ".aegis" / "runs" / "evaluations" / MARKER_NAME
        if marker.is_file() and tx["state"] != "needs_human":
            marker.unlink()
        return {"state": tx["state"]}
    finally:
        lock.close()


def status(args: argparse.Namespace) -> dict[str, Any]:
    tx_dir = Path(args.tx_dir).resolve()
    tx = _load_tx(tx_dir)
    tx["candidate_present"] = (tx_dir / "candidate").is_dir()
    return tx


def _print(payload: Mapping[str, Any]) -> None:
    print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Recoverable capability adoption transaction.")
    sub = parser.add_subparsers(dest="command", required=True)

    prepare_p = sub.add_parser("prepare")
    prepare_p.add_argument("--repo-root", required=True)
    prepare_p.add_argument("--tx-dir", required=True)
    prepare_p.add_argument("--proposal-id", required=True)
    prepare_p.add_argument("--target", required=True)
    prepare_p.add_argument("--candidate-dir", required=True)
    prepare_p.add_argument("--allowed-path", action="append", required=True)
    prepare_p.add_argument("--wiki-impact", required=True)
    prepare_p.add_argument("--candidate-map", action="append", required=True)
    prepare_p.add_argument("--force", action="store_true")

    check_p = sub.add_parser("check")
    adopt_p = sub.add_parser("adopt")
    for item in (check_p, adopt_p):
        item.add_argument("--tx-dir", required=True)
        item.add_argument("--report")
        item.add_argument("--adoption")
        item.add_argument("--exemption")

    reject_p = sub.add_parser("reject")
    reject_p.add_argument("--tx-dir", required=True)
    reject_p.add_argument("--reason", required=True)

    recover_p = sub.add_parser("recover")
    recover_p.add_argument("--tx-dir", required=True)

    status_p = sub.add_parser("status")
    status_p.add_argument("--tx-dir", required=True)

    args = parser.parse_args(argv)
    try:
        if args.command == "prepare":
            _print(prepare(args))
        elif args.command == "check":
            _print(check(args))
        elif args.command == "adopt":
            _print(adopt(args))
        elif args.command == "reject":
            _print(reject(args))
        elif args.command == "recover":
            _print(recover(args))
        elif args.command == "status":
            _print(status(args))
        else:
            raise AdoptError("unsupported command")
    except AdoptError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    except OSError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
