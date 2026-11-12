---
name: dev-design
description: 编写架构设计、概要设计或详细设计，并保存设计文档。用于用户要求写设计方案、设计说明书、模块与业务流程、接口与数据设计，或给出效能任务编号 T… 时。
argument-hint: "[任务编号] [需求说明或设计文档路径]"
---

# 软件设计

按下面指令集顺序做。任务编号、是否启动、任务类型和文档路径以本目录脚本的 stdout 为准。

## 指令集

### 1. 解析任务编号

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/resolve_task_no.py" \
  --project-dir "${CLAUDE_PROJECT_DIR}" \
  --arguments "$ARGUMENTS"
```

`ok` 为 `true` 时，用 JSON 的 `task_no` 做第 2 步。`ok` 为 `false` 时，输出该 JSON 并停止。

### 2. 未启动则启动

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/preflight_task.py" \
  --project-dir "${CLAUDE_PROJECT_DIR}" \
  --task-no "<上一步 task_no>"
```

参数、退出码和 JSON 示例见 [preflight.md](references/preflight.md)。`after_raw_status` 为 `1` 或 `4` 后做第 3 步。否则输出脚本结果并停止。

### 3. 读取需求

读取 `$ARGUMENTS`、对话中的需求和工程资料。没有来源的事实写入正文「待确认」。

### 4. 按任务类型打开一个步骤文件

只打开第 2 步 JSON 的 `reference`。`design_type` 来自脚本读取的平台 `typeName`。

| `design_type` | 打开 |
| --- | --- |
| `ARCHITECTURE` | [architecture.md](references/architecture.md) |
| `OVERVIEW` | [overview.md](references/overview.md) |
| `DETAILED` | [detailed.md](references/detailed.md) |

`reference` 为空时停止。

### 5. 写正文

按刚打开的步骤文件和 [design.md](template/design.md) 写方案。用户给出模板时用用户模板。

### 6. 保存

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/design_output_path.py" \
  --project-dir "${CLAUDE_PROJECT_DIR}" \
  --task-no "<JSON task_no>" \
  --design-type "<JSON type_name>" \
  --requirement-title "<JSON task_title>" \
  --apply
```

目录规则见 [output-path.md](references/output-path.md)。退出码 `0` 且 `ok` 为 `true` 时，把正文写入 `main_doc`。

### 7. 生成 Word 并读回

`$ARGUMENTS` 含「只要 MD」「不要 Word」或「不生成 Word」时，跳过 Word。否则按 [word.md](references/word.md) 写入 `word_doc`。读回 `main_doc`。

## 返回

`task_no`、文档路径、`type_name`、`start_action`、启动前后状态、方案摘要、自检结果、待确认项。

## 附加文件

- [preflight.md](references/preflight.md)：启动脚本的参数、退出码、JSON 字段和示例
- [output-path.md](references/output-path.md)：设计目录命名
- [architecture.md](references/architecture.md)、[overview.md](references/overview.md)、[detailed.md](references/detailed.md)：第 4 步按 `reference` 只打开其中一个
- [word.md](references/word.md)：生成 DOCX
- [design.md](template/design.md)：正文模板
- `scripts/`：运行，不把脚本源码读进上下文
