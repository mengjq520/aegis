#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Desktop installer for Aegis Claude Code assets."""

from __future__ import annotations

import json
import shutil
import subprocess
import threading
import tkinter as tk
from collections.abc import Callable
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import deploy


class InstallerApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Aegis Claude Installer")
        self.geometry("820x600")
        self.minsize(760, 520)

        self.project_path = tk.StringVar()
        self.force = tk.BooleanVar(value=False)
        self.claude_status = tk.StringVar(value="检测中...")
        self.install_status = tk.StringVar(value="请选择项目目录")

        self._build_ui()
        self.after(100, self.refresh_claude_status)

    def _build_ui(self) -> None:
        padding = {"padx": 12, "pady": 8}

        header = ttk.Label(
            self,
            text="Aegis Claude Code 项目安装器",
            font=("TkDefaultFont", 16, "bold"),
        )
        header.pack(anchor="w", **padding)

        status_frame = ttk.LabelFrame(self, text="前提检测")
        status_frame.pack(fill="x", **padding)
        ttk.Label(status_frame, text="Claude Code:").grid(row=0, column=0, sticky="w", padx=8, pady=6)
        ttk.Label(status_frame, textvariable=self.claude_status).grid(row=0, column=1, sticky="w", padx=8, pady=6)
        ttk.Button(status_frame, text="重新检测", command=self.refresh_claude_status).grid(row=0, column=2, padx=8, pady=6)
        status_frame.columnconfigure(1, weight=1)

        project_frame = ttk.LabelFrame(self, text="项目路径")
        project_frame.pack(fill="x", **padding)
        ttk.Entry(project_frame, textvariable=self.project_path).grid(row=0, column=0, sticky="ew", padx=8, pady=6)
        ttk.Button(project_frame, text="选择项目目录", command=self.choose_project).grid(row=0, column=1, padx=8, pady=6)
        ttk.Label(project_frame, textvariable=self.install_status).grid(row=1, column=0, columnspan=2, sticky="w", padx=8, pady=6)
        project_frame.columnconfigure(0, weight=1)

        action_frame = ttk.Frame(self)
        action_frame.pack(fill="x", **padding)
        ttk.Checkbutton(action_frame, text="覆盖已有文件", variable=self.force).pack(side="left")
        self.install_button = ttk.Button(action_frame, text="安装", command=self.install)
        self.install_button.pack(side="right", padx=4)
        self.init_button = ttk.Button(action_frame, text="项目初始化", command=self.initialize_project)
        self.init_button.pack(side="right", padx=4)

        log_frame = ttk.LabelFrame(self, text="日志")
        log_frame.pack(fill="both", expand=True, **padding)
        self.log_text = tk.Text(log_frame, height=18, wrap="word")
        scrollbar = ttk.Scrollbar(log_frame, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=scrollbar.set)
        self.log_text.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

    def append_log(self, message: str) -> None:
        self.log_text.insert("end", message + "\n")
        self.log_text.see("end")

    def thread_log(self, message: str) -> None:
        self.after(0, self.append_log, message)

    def refresh_claude_status(self) -> None:
        claude = shutil.which("claude")
        if not claude:
            self.claude_status.set("未检测到 claude 命令，请先安装 Claude Code")
            self.install_button.state(["disabled"])
            return

        try:
            result = subprocess.run(
                [claude, "--version"],
                check=False,
                capture_output=True,
                text=True,
                timeout=5,
            )
            version = (result.stdout or result.stderr).strip() or claude
            self.claude_status.set(f"已安装：{version}")
            self.install_button.state(["!disabled"])
        except Exception as exc:  # noqa: BLE001 - GUI must surface unexpected local failures.
            self.claude_status.set(f"检测失败：{exc}")
            self.install_button.state(["disabled"])

    def choose_project(self) -> None:
        selected = filedialog.askdirectory(title="选择要安装 Aegis 的项目目录")
        if not selected:
            return
        self.project_path.set(selected)
        self.refresh_project_status()

    def refresh_project_status(self) -> None:
        target = self.get_project_path()
        if target is None:
            self.install_status.set("请选择有效项目目录")
            return

        if (target / ".claude").exists():
            self.install_status.set("检测到 .claude/，该项目可能已安装过 Aegis")
        else:
            self.install_status.set("未检测到 .claude/，可以安装")

    def get_project_path(self) -> Path | None:
        raw = self.project_path.get().strip()
        if not raw:
            return None
        target = Path(raw).expanduser().resolve()
        if not target.exists() or not target.is_dir():
            return None
        return target

    def install(self) -> None:
        target = self.get_project_path()
        if target is None:
            messagebox.showerror("路径错误", "请选择有效的项目目录。")
            return
        self.run_task(
            "安装",
            lambda: deploy.deploy_to_project(
                target,
                dry_run=False,
                force=self.force.get(),
                log=self.thread_log,
            ),
        )

    def initialize_project(self) -> None:
        target = self.get_project_path()
        if target is None:
            messagebox.showerror("路径错误", "请选择有效的项目目录。")
            return
        self.run_task("项目初始化", lambda: initialize_project_rules(target, self.force.get(), self.thread_log))

    def run_task(self, title: str, task: Callable[[], object]) -> None:
        self.install_button.state(["disabled"])
        self.init_button.state(["disabled"])
        self.append_log(f"\n== {title}开始 ==")

        def worker() -> None:
            try:
                task()
                self.after(0, self.append_log, f"== {title}完成 ==")
                self.after(0, self.refresh_project_status)
            except Exception as exc:  # noqa: BLE001 - show local installer failures to user.
                self.after(0, self.append_log, f"ERROR: {exc}")
                self.after(0, messagebox.showerror, title, str(exc))
            finally:
                self.after(0, self.install_button.state, ["!disabled"])
                self.after(0, self.init_button.state, ["!disabled"])

        threading.Thread(target=worker, daemon=True).start()


def detect_project_stack(target: Path) -> list[str]:
    stack: list[str] = []
    markers = [
        ("pom.xml", "Java / Maven"),
        ("build.gradle", "Java / Gradle"),
        ("settings.gradle", "Java / Gradle"),
        ("package.json", "Node.js"),
        ("pyproject.toml", "Python"),
        ("requirements.txt", "Python"),
        ("Dockerfile", "Docker"),
        ("docker-compose.yml", "Docker Compose"),
    ]
    for marker, label in markers:
        if (target / marker).exists() and label not in stack:
            stack.append(label)

    package_json = target / "package.json"
    if package_json.exists():
        try:
            data = json.loads(package_json.read_text(encoding="utf-8"))
            framework_deps = set(data.get("dependencies", {})) | set(data.get("devDependencies", {}))
            for dep, label in [
                ("react", "React"),
                ("vue", "Vue"),
                ("@angular/core", "Angular"),
                ("vite", "Vite"),
                ("next", "Next.js"),
            ]:
                if dep in framework_deps and label not in stack:
                    stack.append(label)
        except json.JSONDecodeError:
            pass

    if (target / "src" / "main" / "java").exists() and "Java" not in stack:
        stack.append("Java")
    if (target / "src" / "main" / "resources").exists() and "Spring Boot" not in stack:
        stack.append("Spring Boot")
    if (target / "k8s").exists() or (target / "deploy").exists():
        stack.append("Deployment manifests")
    return stack


def build_project_rule(target: Path) -> str:
    stack = detect_project_stack(target)
    stack_text = "\n".join(f"- {item}" for item in stack) if stack else "- TODO: 补充项目技术栈"

    return f"""# 项目规则

## 项目识别

- 项目名称：`{target.name}`
- 项目路径：`{target}`

## 技术栈线索

{stack_text}

## 开发约束

- 修改前先确认任务目标、影响范围和验收标准。
- 保持外科手术式修改，只改与当前任务直接相关的文件。
- 涉及接口、数据结构、批处理、权限、资金或交易相关逻辑时，必须补充验证说明。
- 涉及数据库、配置、部署脚本或外部系统调用时，必须说明兼容性和回滚方式。
- 提交前必须先完成必要验证，并记录测试命令或无法验证的原因。

## Aegis 入口

- 使用 `/do-today` 拉取待办。
- 使用 `/do-task <RW-xxxxx>` 执行单任务闭环。
- 使用 `/submit-task <RW-xxxxx>` 回填任务单。
- 用户明确要求后再执行 `/git-commit`。
"""


def write_text_if_allowed(path: Path, content: str, force: bool, log: deploy.LogFn) -> bool:
    if path.exists() and not force:
        log(f"  SKIP {path} (already exists, enable overwrite to replace)")
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")
    log(f"  WRITE {path}")
    return True


def initialize_project_rules(target: Path, force: bool, log: deploy.LogFn) -> None:
    if not (target / ".claude").exists():
        raise RuntimeError("未检测到 .claude/，请先点击安装。")

    log(f"\nInitializing project rules -> {target}")
    rule_content = build_project_rule(target)
    source_rule = target / "rules" / "project.md"
    runtime_rule = target / ".claude" / "rules" / "project.md"

    write_text_if_allowed(source_rule, rule_content, force, log)
    write_text_if_allowed(runtime_rule, rule_content, force, log)

    claude_md = target / "CLAUDE.md"
    if not claude_md.exists() or force:
        deploy.write_claude_md(target, dry_run=False, force=force, log=log)
    else:
        log("  SKIP CLAUDE.md (already exists)")

    log("Project rules are bound to rules/project.md and .claude/rules/project.md")


def main() -> None:
    app = InstallerApp()
    app.mainloop()


if __name__ == "__main__":
    main()
