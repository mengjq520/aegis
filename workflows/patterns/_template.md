# Pattern 格式说明

## Pattern 文件格式（.yml）

Pattern 文件是**可执行的分步流程**，不是参考文档。
每一步有明确的路径约束，hooks 在运行时做硬阻断。

```yaml
name: 模式名称（一句话）
triggers:
  - 触发关键词1 # 任务描述中出现这些词时 Claude 自动匹配
  - 触发关键词2

steps:
  - name: 步骤名称
    type: confirm # confirm = 人工确认步骤，不写代码
    run: |
      列出需要确认的信息，等待用户回答后继续。

  - name: 步骤名称
    type: code
    risk:
      medium # low / medium / high
      # high 时需在运行记录中标注「高风险已确认 | done」
    paths:
      allow_keywords: [entity, domain, model] # 文件路径必须含其中之一
      deny_keywords: [mapper, service, controller, dao] # 文件路径不得含这些
    run: |
      具体操作说明。Claude 只能修改 allow_keywords 范围内的文件。
```

## 路径约束执行机制

1. Claude 进入 code 步骤时，在运行记录「当前模式步骤」中写入：
   ```
   - 模式：workflows/patterns/xxx.yml（步骤 N/M：步骤名）
   - 允许路径关键词：keyword1,keyword2
   - 禁止路径关键词：keyword3,keyword4
   - 状态：in-progress
   ```
2. `hooks/pre-tool.sh` 的 pre-plan-write-guard 读取此字段
3. 写文件时校验路径 → 不匹配则 deny

## 创建新 Pattern 步骤

1. 复制现有 pattern 文件（如 `add-db-field.yml`）
2. 修改 name 和 triggers
3. 定义步骤顺序：confirm（前置确认）→ code（按层次修改）→ confirm（验证）
4. deny_keywords 比 allow_keywords 更重要，必须覆盖当前步骤不该碰的层
5. 在 `workflows/patterns/README.md` 表格中登记

## 命名规范

- 文件名：kebab-case，动词开头，如 `add-db-field.yml`、`add-api-endpoint.yml`
- 触发词：涵盖中英文常见说法，至少 3 个
