---
disable-model-invocation: true
name: dev-design-checker
description: 独立检查 dev-design 写出的一份设计文档。按平台设计类型只核架构、概要或详细中的一项，核对路径、模板章节和无来源陈述。不改文档、不生成 Word、不回填平台。
---

# 设计方案检查

只读检查 `dev-design` 的设计正文。不重写方案，不生成 Word，不回填，不代跑 `design-delivery` 或 `task-completion`。不得因执行方自称完成而通过。

不打开 `overview-design`、`detailed-design`、`architecture-*`。不要求 ARC-01～ARC-10 的分册文件。

## 1. 定位文件

用平台或 preflight 的 `task_no`、`type_name`、`task_title` 运行路径脚本，不加 `--apply`：

```bash
python3 "<dev-design>/scripts/design_output_path.py" \
  --project-dir "<项目根>" \
  --task-no "<task_no>" \
  --design-type "<type_name>" \
  --requirement-title "<task_title>" \
  --check-refs
```

`ok` 不为 `true`，或 `main_doc` 读不到：结论 `BLOCKED`（路径冲突、类型不明）或 `FAIL`（路径已定但主文档不存在）。报告仍写到能确定的设计目录；目录都无法确定时不在当前工作目录另写一份。

## 2. 只打开对应步骤

| `design_type` | 只打开 |
| --- | --- |
| `ARCHITECTURE` 或架构设计 | `dev-design/references/architecture.md` |
| `OVERVIEW` 或概要设计 | `dev-design/references/overview.md` |
| `DETAILED` 或详细设计 | `dev-design/references/detailed.md` |

另读 `dev-design/template/design.md`。其他两个步骤文件不读。

## 3. 检查项

每项只记一行：过或不过，加一条证据（路径或原文位置）。

1. 主文档路径等于脚本返回的 `main_doc`，且该任务只有这一个设计目录。
2. 标题中的设计类型与 `type_name` 一致。
3. 模板四节都在且不是空标题：目标与范围、方案与依据、验证方式、风险与待确认事项。
4. 当前类型的步骤文件所要求的实质内容能在正文里指到。缺一项即不过。架构看边界、外部依赖或参与方、数据归属或流向、至少一条带理由的关键选择。概要看模块职责、至少一个有触发和结束的场景、需求或验收对应关系。详细看工程对象或路径、处理逻辑（含失败分支），以及验证表里的输入与预期。
5. 正文中的路径、接口、表名、类名、数字，同段有来源，或已写入「风险与待确认事项」。没有来源又未列入待确认：不过。执行方的自检结论不是来源。来源写成仓库路径时，按项目根解析，文件必须真实存在；不存在且该条已写入「风险与待确认事项」才算过，否则不过。平台字段、需求编号、任务编号不按文件存在性判断。
6. `--check-refs` 里缺失、越出 `diagrams/` 或放错位置的图：不过。正文未引用图则本项通过。

Word 是否存在不在本检查范围。

## 4. 报告

写入脚本返回目录下的 `design-check-report.md`。先计算 `main_doc` 的 sha256。报告里已有相同 `main_doc_sha256` 时不重写全文，只追加一行「无漂移」。哈希不同则按本次正文重新给出结论，不得在旧 PASS 后追加「无漂移」。

```bash
python3 -c 'import hashlib,pathlib,sys; print(hashlib.sha256(pathlib.Path(sys.argv[1]).read_bytes()).hexdigest())' "<main_doc>"
```

- 任务编号
- 设计类型
- 主文档路径
- `main_doc_sha256`
- 结论：PASS / BLOCKED / FAIL
- 上述 6 项
- 阻断原因：没有则省略

## 平台检查返回协议（强制）

最终回复必须是以下 JSON，不得只给自然语言：

```json
{"result": "SUCCESS|FAILED", "status": "PASS|BLOCKED|FAIL", "path": "<design-check-report.md 的真实路径>", "blockers": ["<阻断原因>"], "reason": "<一句话结论>"}
```

- `result` 只允许 `SUCCESS` / `FAILED`。
- `FAILED` 仅用于：检查报告没有生成或无法读取。
- 结论为 `PASS`、`BLOCKED`、`FAIL`、`NEEDS_CONFIRMATION`、`待确认` 时，一律返回 `result` 为 `SUCCESS`，真实结论写入 `status`，阻断原因逐条写入 `blockers`。
- 不得因为检查不通过而返回 `FAILED`。
