---
name: graph-navigate
type: skill
description: >
  用 code-review-graph MCP 回答代码结构、调用链与变更影响。触发：探索代码、谁调用了、爆炸半径、定位问题。
  不要用 graphify CLI 代替本 Skill。安全差异审查走 differential-review。
version: 1.0.0
status: stable
responsibility: 基于代码知识图谱完成代码结构理解与变更影响分析
targets: [claude]
tier: extension
risk: medium
triggers:
  - 探索代码
  - 看懂架构
  - 代码导航
  - 谁调用了
  - 影响范围
  - 爆炸半径
  - 变更影响
  - 定位问题
  - 排查 bug
  - 重构影响
  - 死代码
  - explore codebase
  - impact radius
dependencies:
  mcp:
    - code-review-graph
inputs:
  - name: task
    required: true
    description: 要回答的代码问题或目标，如"这个接口谁在调""这次改动影响哪些流程"
  - name: mode
    required: false
    description: explore（架构探索）/ debug（缺陷定位）/ review（变更影响）/ refactor（重构规划）；缺省按 task 语义判定
  - name: scope
    required: false
    description: 限定的文件、模块或变更范围；缺省由图谱自行判定
outputs:
  - name: graph_findings
    format: markdown
    description: 图谱证据（节点、调用链、影响面、测试覆盖）与结论摘要
boundaries:
  - 优先用图谱工具回答，图谱覆盖不到时才回退 Grep/Glob/Read
  - 只产出图谱证据与影响面结论，不改业务代码
  - 不要改走 graphify CLI 来回答「谁调用了 / 影响范围」
  - 不出具安全审查报告，该问题类交给 differential-review
  - refactor 模式下 apply_refactor_tool 属于写操作，必须先展示预览并获得用户确认
  - 不出具安全审查报告，该问题类交给 differential-review
  - 图谱结果与实际代码冲突时以代码为准，并说明图谱可能过期
failure_codes:
  - code: MISSING_INPUT
    meaning: 未说明要回答的代码问题
  - code: GRAPH_UNAVAILABLE
    meaning: code-review-graph MCP 不可用或图谱尚未构建
  - code: TARGET_NOT_FOUND
    meaning: 语义检索在图谱中无命中，需用户补充关键词或路径
  - code: USER_REJECTED
    meaning: 用户未确认重构预览，取消 apply_refactor_tool
gates:
  - user-confirm
tags: [code-review-graph, navigation, impact-analysis]
updated: 2026-08-12
---

# 图谱驱动的代码导航与影响分析

本 Skill 解决"想弄清代码里某件事，但不想靠全文扫描猜"这一类问题。凡是探索架构、定位缺陷、评估变更影响、规划重构，都先走图谱，再回退文件搜索。

## 通用规则

- 任何图谱工具之前，先 `get_minimal_context(task="<本次目标>")` 拿最小上下文。
- 所有调用带 `detail_level="minimal"`，不够用再升到 `standard`。
- 目标：单次任务 ≤5 次工具调用、≤800 输出 token。
- 图谱查不到再用 Grep/Glob/Read，并在结论里说明是回退来源。

## 四种用法

| mode     | 什么时候用                         | 主线工具                                                                                                     |
| -------- | ---------------------------------- | ------------------------------------------------------------------------------------------------------------ |
| explore  | 初次接触仓库、要看懂分层与模块边界 | `list_graph_stats` → `get_architecture_overview_tool` → `list_communities_tool` / `get_community`            |
| debug    | 有报错或异常行为，要定位根因       | `semantic_search_nodes_tool` → `query_graph_tool` → `get_flow` → `detect_changes_tool`                       |
| review   | 有一组改动，要评估风险与覆盖       | `detect_changes_tool` → `get_affected_flows_tool` → `query_graph_tool(tests_for)` → `get_impact_radius_tool` |
| refactor | 要重命名、拆大函数或清死代码       | `refactor_tool` → `get_impact_radius_tool` → `apply_refactor_tool`                                           |

mode 未指定时按 task 语义判定；判不出来就问用户，不要默认全跑一遍。

### explore：架构探索

1. `list_graph_stats` 看整体规模。
2. `get_architecture_overview_tool` 看社区结构。
3. `list_communities_tool` 找主要模块，`get_community` 看细节。
4. `semantic_search_nodes_tool` 定位具体函数或类。
5. `query_graph_tool` 用 `callers_of` / `callees_of` / `imports_of` 追关系；`children_of` 看某文件下的全部函数与类。

从宽到窄：先 stats 和架构，再收敛到具体区域。`find_large_functions` 可用于找复杂度高的地方。

### debug：缺陷定位

1. `semantic_search_nodes_tool` 找到与问题相关的代码。
2. `query_graph_tool` 用 `callers_of` 与 `callees_of` 追调用链，两个方向都要看才有完整上下文。
3. `get_flow` 看可疑区域的完整执行路径，找到触发缺陷的入口。
4. `detect_changes_tool` 检查是否近期改动引入——新问题最常见的来源就是最近的变更。
5. `get_impact_radius_tool` 看可疑文件还牵连了什么。

### review：变更影响

1. `detect_changes_tool` 拿带风险评分的变更分析。
2. `get_affected_flows_tool` 找受影响的执行路径。
3. 对每个高风险函数，`query_graph_tool` 用 `pattern="tests_for"` 查测试覆盖。
4. `get_impact_radius_tool` 算爆炸半径。
5. 未覆盖的改动，给出具体测试用例建议。

结论按风险等级（高/中/低）分组，每项写清：改了什么、为什么要紧、测试覆盖状态、改进建议，最后给合并建议。需要安全向的差异审查报告时，转 `differential-review`。

### refactor：重构规划

1. `refactor_tool` 用 `mode="suggest"` 拿社区驱动的重构建议。
2. `refactor_tool` 用 `mode="dead_code"` 找无引用代码。
3. 重命名先用 `refactor_tool` 的 `mode="rename"` 预览全部受影响位置。
4. 预览结果交用户确认后，才用 `apply_refactor_tool` 带 refactor_id 落地；未确认返回 `USER_REJECTED`。
5. 改完 `detect_changes_tool` 复核影响。

大改之前先看 `get_impact_radius_tool`，并用 `get_affected_flows_tool` 确认没有打断关键路径。

## 边界

- 允许：图谱查询、调用链追踪、影响面与测试覆盖分析、重构预览、用户确认后应用重命名
- 禁止：跳过预览直接 apply、未经确认修改代码、把图谱结论当成安全审查结论、图谱未命中就编造调用关系
