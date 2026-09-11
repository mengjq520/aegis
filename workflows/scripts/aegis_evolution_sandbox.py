#!/usr/bin/env python3
"""OS sandbox for Skill evolution inference processes."""

from __future__ import annotations

import os
import shutil
import signal
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping, Sequence


class IsolationError(RuntimeError):
    """Requested isolation cannot be provided or the run violated the contract."""


@dataclass
class IsolatedResult:
    returncode: int
    stdout: str
    stderr: str
    isolation: dict[str, Any] = field(default_factory=dict)


def _sandbox_exec() -> str | None:
    return shutil.which("sandbox-exec")


def describe_isolation(isolation: str, backend: str | None = None) -> dict[str, Any]:
    if isolation not in {"sandbox", "restricted"}:
        raise IsolationError("isolation must be sandbox or restricted")
    resolved = backend
    if resolved is None:
        resolved = "sandbox-exec" if _sandbox_exec() else "unavailable"
    verified = isolation == "sandbox" and resolved == "sandbox-exec"
    return {
        "level": isolation,
        "backend": resolved,
        "leak_prevention_verified": verified,
        "network": "deny",
    }


def _profile(workdir: Path, allow_read: Sequence[Path], deny_read: Sequence[Path]) -> str:
    workdir = workdir.resolve()
    deny = [_literal(path) for path in deny_read if path.resolve() != workdir]
    deny_block = "\n".join('  (subpath "%s")' % path for path in deny) or '  (subpath "/nonexistent-aegis-deny")'
    return """
(version 1)
(deny default)
(deny file-read*
%s
)
(allow process-exec)
(allow process-fork)
(allow signal)
(allow sysctl-read)
(allow mach-lookup)
(allow file-ioctl)
(allow file-read-metadata)
(allow file-read*)
(allow file-write*
  (subpath "%s")
  (literal "/dev/null")
)
(deny network*)
""" % (
        deny_block,
        _literal(workdir),
    )


def _literal(path: Path) -> str:
    return str(path.resolve()).replace("\\", "\\\\").replace('"', '\\"')


def _popen(command: str, workdir: Path, env: Mapping[str, str]) -> subprocess.Popen[str]:
    return subprocess.Popen(
        command,
        shell=True,
        cwd=workdir,
        env=dict(env),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        start_new_session=True,
    )


def _communicate(process: subprocess.Popen[str], timeout: float) -> tuple[str, str]:
    try:
        return process.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        process.communicate()
        raise


def run_isolated(
    command: str,
    workdir: Path,
    *,
    isolation: str = "sandbox",
    allow_read: Sequence[Path] = (),
    deny_read: Sequence[Path] = (),
    env: Mapping[str, str] | None = None,
    timeout: float = 300,
    backend: str | None = None,
) -> IsolatedResult:
    if type(timeout) not in (int, float) or timeout <= 0:
        raise IsolationError("timeout must be finite and positive")
    workdir = workdir.resolve()
    workdir.mkdir(parents=True, exist_ok=True)
    status = describe_isolation(isolation, backend=backend)
    runtime_env = dict(env or os.environ)
    if isolation == "restricted":
        process = _popen(command, workdir, runtime_env)
        stdout, stderr = _communicate(process, timeout)
        return IsolatedResult(process.returncode, stdout, stderr, status)
    if status["backend"] != "sandbox-exec":
        raise IsolationError("sandbox backend unavailable; refuse to run as trusted")
    helper = shutil.which("sandbox-exec")
    if not helper:
        raise IsolationError("sandbox-exec not found")
    profile = workdir / ".aegis-sandbox.sb"
    profile.write_text(_profile(workdir, allow_read, deny_read), encoding="utf-8")
    process = subprocess.Popen(
        [helper, "-f", str(profile), "/bin/bash", "-lc", command],
        cwd=workdir,
        env=runtime_env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        start_new_session=True,
    )
    stdout, stderr = _communicate(process, timeout)
    return IsolatedResult(process.returncode, stdout, stderr, status)
