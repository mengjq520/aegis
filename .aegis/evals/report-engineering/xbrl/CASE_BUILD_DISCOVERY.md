# CASE-XBRL-001 构建发现报告

> 生成时间：2026-09-18  
> 构建角色：CASE BUILDER  
> 工作区：`/Users/mengjq/2.MyProject/gitlab/mx362/aegis-platform`

## 1. 当前项目根目录

```
/Users/mengjq/2.MyProject/gitlab/mx362/aegis-platform
```

本仓库为 **Aegis Platform 框架仓**，不是 XBRL 业务代码仓。  
XBRL 业务代码位于独立仓库：

```
/Users/mengjq/2.MyProject/gitlab/hundsun/xbrl6.0/XBRL-BUSAREA/xbrl-report
```

（Git 子模块/monorepo 结构，`xbrl-report` 为可独立查历史的 Git 仓库）

## 2. 当前 `.claude` 结构（框架仓）

框架仓无 `.claude/` 目录（Aegis 资产在仓根：`skills/`、`workflows/`、`rules/`、`hooks/` 等）。

XBRL 业务仓 `.claude/` 存在（skills、hooks、wiki 等），但本 Case 不修改业务仓。

## 3. 当前 `.aegis` 结构（框架仓）

```
.aegis/
├── .active-task
├── templates/run-record.md
└── wiki/
    ├── index.md
    ├── logs.md
    ├── skill-impact.md
    └── patterns/
```

**Eval 目录（本轮新建）：**

```
.aegis/evals/report-engineering/xbrl/
```

## 4. 当前已有 XBRL 相关资产

| 类型 | 位置 | 说明 |
|------|------|------|
| Domain Rules | `rules/domain/xbrl-*.md`（5 个） | reportsubmission、sign、smooth-tool、webservice、dependency-starter |
| 外部 Skill | `~/.claude/skills/xbrl-task-end2end/` | 任务闭环编排，非报表工程 |
| 外部 Skill | `aegis-skills/xbrl-architecture-skills/` | 架构说明，非 Eval |
| 业务代码 | `hundsun/xbrl6.0/` | 真实 XBRL 6.0 多模块仓库 |

**不存在**：XBRL Report Engineering Skill、report-engineering Workflow、XBRL Golden Case。

## 5. 当前已有 Workflow

框架仓 `workflows/` 含 do-task、create-feature、dev-hub 等通用 Workflow，**无** report-engineering 专用 Workflow。

## 6. 当前已有 Eval 相关目录

| 路径 | 用途 |
|------|------|
| `maintainer/eval/` | Skill 行为评测（dev-workitem、git-commit、wiki-maintain） |
| `knowledge/evaluations/.gitkeep` | 占位，无 XBRL Case |

**不存在**：`.aegis/evals/report-engineering/`（本轮新建）

## 7. Git 状态（框架仓）

- 分支：`20260610`
- 状态：clean（仅 untracked `.aegis/.active-task`）
- 最近提交：Aegis 框架能力（Raw 轨迹、Skill Eval、XBRL domain rules 等）

## 8. 业务仓 Git 历史（xbrl-report）

- 分支：`develop`（工作副本）
- 可查真实报表类 commit，含完整 `[需求单号]` / `[TS修改单编号]` 元数据
- 示例子 commit：`5dbab97f70`（T202608240450-1）

## 9. 发现的相关材料

| 材料 | 来源 | 可用性 |
|------|------|--------|
| 需求 202607131539 原文 | dev-hub `get_story_info` | ✅ |
| 需求 202607211389 原文（保险产品子场景） | dev-hub | ✅ |
| 任务 T202608240450-1 详情 + 设计说明 | dev-hub `get_task_info` | ✅ |
| Git baseline/after commit | xbrl-report | ✅ |
| Git diff（9 文件，518 行 patch） | xbrl-report | ✅ |
| 报表模板（份额变动章节 HTML 片段） | xbrl-report template 目录 | ✅ |
| 校验规则（1702=1702+1703-1704+1705） | systemmanagement SQL | ✅ |
| 需求附件（11111111111111.rar） | dev-hub 记录存在 | ❌ MISSING（本地无副本） |
| 最终 XBRL/XML 实例输出 | 未找到 | ❌ MISSING |
| 集成测试校验结果 JSON | 未找到 | ❌ MISSING |

## 10. 潜在历史 Case

见同目录 `CASE_CANDIDATES.md`。

## 11. 缺失材料

1. 需求附件 RAR（取数 SQL 及明细数据）
2. 最终正确 XBRL/XML/报表导出文件
3. 历史校验通过记录（test report / validation JSON）
4. dev-hub 中部分 story 的 `name` 字段（API 返回为空，用 task 补全）

## 12. 风险

| 风险 | 级别 | 说明 |
|------|------|------|
| 框架仓 vs 业务仓分离 | 中 | Golden Case 存框架仓，baseline 指向业务仓 Git |
| 需求第 2 点未在本任务实现 | 低 | 多币种 A 类汇总合并至 202607130417，Case 已标注 out-of-scope |
| 无最终报表产物 | 中 | `expected/report/` 标记 MISSING，影响 report 级断言 |
| 设计说明含实现细节 | 低 | 仅放入 `expected/`，不进入 `input/` |

## 13. 结论

**可构建 CASE-XBRL-001**，选定任务 **T202608240450-1**（汇丰晋信开放式基金份额变动 [1703]/[1704] 取数逻辑调整）。  
材料足以支撑 analysis-only Eval；报表/XML 级验证需后续人工补料。
