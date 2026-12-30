---
name: requirement-exit-gate
description: >
  对已完成澄清的需求文档做只读综合准出检查。运行既有理解稿、需求文档、追溯和归档核对，
  给出 READY、CONFIRM 或 BLOCKED。用于需求接入的 AI 检查。不改写需求正文，不关闭任务，不建单。
disable-model-invocation: true
---

# requirement-exit-gate — 需求准出综合检查

**你负责只读核验需求接入产物。** 先跑本 Skill 的机检脚本，再对照权威需求原件做脚本证明不了的语义复核。不替执行阶段改文档，不关闭任务，不建单。

本仓库没有单独的 G0 条目清单文件。机检只使用已经存在的校验器：

- `requirements-spec/scripts/check_understanding.py`
- `requirements-spec/scripts/check_requirements.py --exit-gate`
- `requirements-spec/scripts/check_trace.py`

`--exit-gate` 当前覆盖：模板结构、无「待确认（阻塞）」、每条 FR 被 AC 覆盖、无脚本所列模糊词、金额类口径、性能量化、第 13 章选定 `102/103/106`。脚本输出里的 `G0-B3`／`G0-B4`／`G0-B5` 只是该脚本自己的标签。

## 步骤

1. **定位产物。** 需要需求编号。工作稿默认在 `.aegis/work/<需求编号>/requirements.md` 与 `understanding.md`。归档默认在 `docs/requirements/` 下文件名含 `-需求规格说明书-<需求编号>-` 的唯一文件。调用方给出绝对路径时用给出的路径。
2. **跑综合机检。**

   ```bash
   python3 "<requirement-exit-gate 绝对路径>/scripts/check_exit_gate.py" \
     --project-dir "<项目根目录>" \
     --req-num "<需求编号>" \
     --baseline-version "<version-baseline 解析出的唯一基线 Version>" \
     --output ".aegis/work/<需求编号>/exit-gate-result.json"
   ```

   退出码非 0 即 `BLOCKED`。把脚本 JSON 里的 `errors` 与各校验器输出原样列出。
3. **语义复核。** 仅在机检 `outcome` 为 `READY` 或 `CONFIRM` 后做。用 `get_story_info` 读取权威需求，字段以实际回执为准，不猜字段名。核对：
   - 文档「需求编号」与需求单一致。
   - 文档「目标版本」与 **version-baseline** 解析出的唯一基线 Version 一致。
   - 第 3 章「范围与非目标」写了不做项。
   - 需求原件中的核心功能在文档中有对应 FR 或明确非目标。
   - 设计 playbook 要求的金额精度和性能量化，以 `--exit-gate` 结果为准；脚本通过后仍发现原文冲突则 `BLOCKED`。
   - 需求单评审或基线状态：设计准入要求已评审或基线受控。回执能判断未评审时 `BLOCKED`。回执无法判断时记下缺口，不编造状态。
   - 接入 execute 已上传时，用 `get_story_info` 的 `files[]` 找到同名归档附件，下载后 SHA-256 须等于机检 `sha256`。对不上则 `BLOCKED`。
4. **裁决。** 只选一种：
   - `BLOCKED`：机检失败、产物缺失、编号或基线不一致、原件冲突、归档或上传摘要不一致、需求单未评审且回执可判断。
   - `CONFIRM`：机检为 `CONFIRM`，也就是 `--exit-gate` 打出了 `DEFAULT_ADOPTED`。列出这些默认采用项，等待人工确认。
   - `READY`：机检为 `READY`，语义复核无缺口。

## 回报

回报需求编号、机检 `outcome`、`requirements.md` 与归档路径、SHA-256、失败项或默认采用项，以及语义复核用到的需求回执字段。不改写文档，不输出本仓库未定义的平台业务码。
