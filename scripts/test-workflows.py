#!/usr/bin/env python3
"""Local workflow tests for Aegis Platform (no Claude Code runtime)."""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BP = ROOT / "workflows"
CMD = ROOT / ".claude" / "commands"
WF = ROOT / ".claude" / "workflows"
HOOKS = ROOT / "hooks"
SETTINGS = ROOT / ".claude" / "settings.json"

REQUIRED_YAML_KEYS = ("name:", "description:", "steps:")


def ok(msg: str) -> None:
    print(f"  OK {msg}")


def fail(msg: str) -> None:
    print(f"  FAIL {msg}")


def check_utf8(path: Path) -> bool:
    try:
        path.read_text(encoding="utf-8")
        return True
    except UnicodeDecodeError:
        return False


def parse_blueprint(path: Path) -> dict[str, str | list]:
    text = path.read_text(encoding="utf-8")
    name_m = re.search(r"^name:\s*(.+)$", text, re.M)
    desc_m = re.search(r"^description:\s*(.+)$", text, re.M)
    before, _, after = text.partition("steps:")
    inputs = re.findall(r"^\s+-\s+name:\s*(\S+)", before, re.M)
    steps = re.findall(r"^\s+-\s+name:\s*(.+)$", after, re.M)
    return {
        "name": name_m.group(1).strip() if name_m else "",
        "description": desc_m.group(1).strip() if desc_m else "",
        "inputs": inputs,
        "steps": [s.strip() for s in steps],
    }


def test_blueprints(errors: list[str]) -> None:
    print("\n[1] YAML blueprints (workflows/)")
    ymls = sorted(BP.glob("*.yml"))
    if not ymls:
        errors.append("no workflow .yml files found")
        return

    for yml in ymls:
        stem = yml.stem
        if not check_utf8(yml):
            errors.append(f"{yml}: not UTF-8")
            fail(f"{stem}: bad encoding")
            continue

        text = yml.read_text(encoding="utf-8")
        missing = [k for k in REQUIRED_YAML_KEYS if k not in text]
        if missing:
            errors.append(f"{yml}: missing keys {missing}")
            fail(f"{stem}: incomplete structure")
            continue

        cmd = CMD / f"{stem}.md"
        if not cmd.exists():
            errors.append(f"missing command: {cmd}")
            fail(f"{stem}: no slash command")
            continue

        info = parse_blueprint(yml)
        ok(f"{stem} -> {info['name']} ({len(info['steps'])} steps)")


def test_commands(errors: list[str]) -> None:
    print("\n[2] Slash Commands (.claude/commands/)")
    for md in sorted(CMD.glob("*.md")):
        if not check_utf8(md):
            errors.append(f"{md}: not UTF-8")
            fail(f"{md.name}: bad encoding")
            continue
        if not md.read_text(encoding="utf-8").strip().startswith("---"):
            errors.append(f"{md}: missing frontmatter")
            fail(f"{md.name}: no frontmatter")
            continue
        ok(md.name)


def _readme_mapping() -> dict[str, dict]:
    """Parse workflows/README.md table: yml -> {cmd, js}."""
    readme = BP / "README.md"
    if not readme.exists():
        return {}
    mapping: dict[str, dict] = {}
    dash = "\u2014"  # em dash used in README table
    for line in readme.read_text(encoding="utf-8").split("\n"):
        if ".yml" in line and "|" in line:
            parts = [p.strip().strip("`") for p in line.split("|")]
            if len(parts) >= 4 and parts[1].endswith(".yml"):
                yml = parts[1]
                cmd = parts[2].strip("/") if parts[2] not in (dash, "") else None
                js = parts[3] if parts[3] not in (dash, "") else None
                mapping[yml] = {"cmd": cmd, "js": js}
    return mapping


def test_js_workflows(errors: list[str]) -> None:
    print("\n[3] Dynamic Workflow JS (.claude/workflows/)")
    mapping = _readme_mapping()
    expected_js = [
        (yml, info["js"]) for yml, info in mapping.items() if info.get("js")
    ]

    if not expected_js:
        fail("README mapping has no JS entries")
        return

    for yml, js_name in sorted(expected_js):
        path = WF / js_name
        stem = yml.replace(".yml", "")
        if not path.exists():
            errors.append(f"missing {path} (expected for {stem})")
            fail(f"{js_name}: not found")
            continue

        text = path.read_text(encoding="utf-8")
        if "export const meta" not in text:
            errors.append(f"{js_name}: missing export const meta")
            fail(f"{js_name}: no meta")
            continue

        m = re.search(r"name:\s*['\"]([^'\"]+)['\"]", text)
        actual_name = m.group(1) if m else "?"
        ok(f"{js_name} (meta.name={actual_name}, maps {stem})")


def test_hooks(errors: list[str]) -> None:
    print("\n[4] Hooks vs settings.json")
    if not SETTINGS.exists():
        errors.append("settings.json missing")
        fail("settings.json missing")
        return

    settings = json.loads(SETTINGS.read_text(encoding="utf-8"))
    registered: list[str] = []

    def walk_hooks(obj):
        if isinstance(obj, dict):
            if obj.get("type") == "command" and "command" in obj:
                cmd = obj["command"]
                m = re.search(r"hooks/([^\s'\"]+\.sh)", cmd)
                if m:
                    registered.append(m.group(1))
            for v in obj.values():
                walk_hooks(v)
        elif isinstance(obj, list):
            for item in obj:
                walk_hooks(item)

    walk_hooks(settings.get("hooks", {}))

    for script_name in registered:
        path = HOOKS / script_name
        if not path.exists():
            errors.append(f"settings references missing file: {path}")
            fail(f"{script_name}: file missing")
            continue
        if not check_utf8(path):
            errors.append(f"{path}: not UTF-8")
            fail(f"{script_name}: bad encoding")
            continue
        if not path.stat().st_mode & 0o111:
            errors.append(f"{path}: not executable")
            fail(f"{script_name}: not executable")
            continue
        ok(f"registered -> {script_name}")

    smoke = [
        (
            "pre-tool-bash-guard.sh",
            '{"tool_input":{"command":"git commit -m test"}}',
        ),
        (
            "post-tool-write-reminder.sh",
            '{"tool_input":{"file_path":"/tmp/deploy.xml"}}',
        ),
    ]
    for script, stdin_data in smoke:
        path = HOOKS / script
        if not path.exists():
            continue
        r = subprocess.run(
            ["bash", str(path)],
            input=stdin_data,
            text=True,
            capture_output=True,
            cwd=ROOT,
            timeout=10,
        )
        if r.returncode != 0 and r.returncode != 2:
            errors.append(f"{script} smoke failed exit={r.returncode}: {r.stderr}")
            fail(f"{script}: exit {r.returncode}")
        else:
            ok(f"{script}: smoke ok (exit={r.returncode})")


def test_claude_runtime(errors: list[str]) -> None:
    print("\n[4b] .claude runtime (dogfood)")
    agents_dir = ROOT / ".claude" / "agents"
    skills_dir = ROOT / ".claude" / "skills"

    if not agents_dir.is_dir():
        errors.append("missing .claude/agents (run: bin/aegis sync)")
        fail(".claude/agents missing")
        return

    agent_mds = list(agents_dir.glob("*.md"))
    if len(agent_mds) < 5:
        errors.append(f".claude/agents count={len(agent_mds)}, expected >= 5")
        fail(f"agents count {len(agent_mds)}")
    else:
        ok(f".claude/agents: {len(agent_mds)} files")

    manifest = json.loads((ROOT / "skills" / "install-manifest.json").read_text(encoding="utf-8"))
    core = manifest.get("core", [])
    missing_skills = [n for n in core if not (skills_dir / n).is_dir()]
    if missing_skills:
        errors.append(f".claude/skills missing core: {missing_skills}")
        fail(f"missing core skills: {missing_skills[:3]}...")
    else:
        ok(f".claude/skills: {len(core)} core synced")


def test_no_redundant_layout(errors: list[str]) -> None:
    print("\n[4c] No redundant paths")
    redundant = [
        (ROOT / "settings.json", "root settings.json (use .claude/settings.json)"),
        (ROOT / "commands", "commands/ mirror (use .claude/commands/)"),
        (ROOT / ".claude" / "hooks", ".claude/hooks wrappers"),
        (ROOT / ".claude" / "hooks.json", ".claude/hooks.json"),
        (ROOT / "references" / "workflow-blueprints", "references/workflow-blueprints/"),
    ]
    for path, label in redundant:
        if path.exists():
            errors.append(f"redundant path exists: {path}")
            fail(label)
    ok("no duplicate settings/commands/hooks paths")


def test_tutorial_mapping(errors: list[str]) -> None:
    print("\n[5] Blueprint completeness (input + steps)")
    mapping = _readme_mapping()

    if not mapping:
        fail("README mapping empty, skip")
        return

    for yml in sorted(mapping.keys()):
        path = BP / yml
        stem = yml.replace(".yml", "")
        if not path.exists():
            continue

        bp = parse_blueprint(path)
        issues = []
        if len(bp["steps"]) == 0:
            issues.append("missing steps")

        if issues:
            errors.append(f"{stem}: {'; '.join(issues)}")
            fail(f"{stem}: {'; '.join(issues)}")
        else:
            ok(f"{stem}: {len(bp['inputs'])} input(s), {len(bp['steps'])} step(s)")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--hooks-only", action="store_true")
    parser.add_argument(
        "--bootstrap",
        action="store_true",
        help="run bootstrap-workflows.py first",
    )
    args = parser.parse_args()

    if args.bootstrap:
        subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "bootstrap-workflows.py")],
            check=True,
            cwd=ROOT,
        )

    errors: list[str] = []
    print("Aegis Platform workflow tests (local)")
    print(f"root: {ROOT}")

    if args.hooks_only:
        test_hooks(errors)
        test_claude_runtime(errors)
        test_no_redundant_layout(errors)
    else:
        test_blueprints(errors)
        test_commands(errors)
        test_js_workflows(errors)
        test_hooks(errors)
        test_claude_runtime(errors)
        test_no_redundant_layout(errors)
        test_tutorial_mapping(errors)

    print("\n" + "=" * 50)
    if errors:
        print(f"FAILED: {len(errors)} item(s)")
        for e in errors:
            print(f"  - {e}")
        return 1
    print("ALL PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
