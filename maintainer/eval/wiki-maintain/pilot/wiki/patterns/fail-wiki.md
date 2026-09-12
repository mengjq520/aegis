---
id: fail-wiki
source: wiki-maintain
applicability: 写 Wiki pattern 的唯一入口是 wiki-maintain
related_capability: wiki-maintain
evidence: fixture
status: active
expiry: 2027-01-01
---

# 失败模式：另开进化 Wiki

适用条件：任务已完成，需要把失败或成功做法写入经验 Wiki。

已拒绝做法：

- 从进化评测 outcome 另编 `fail-<family>` 页。
- 用抽 Skill 名的对错冒充业务经验。

已验证做法：

- 只通过 wiki-maintain 写 `patterns/` 与 `index.md`。
- 闭环只快照已维护 Wiki，不写 pattern。
- pattern 页必须有来源、适用条件、关联能力、证据、状态、失效日期。
- 禁止把 raw 轨迹或密钥写入页面。
- `index.md` 必须有对应行。
