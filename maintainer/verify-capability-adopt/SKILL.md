---
name: verify-capability-adopt
description: 验证能力采纳的崩溃恢复是否把本事务拥有的文件还原成采纳前快照。改 workflows/scripts/aegis-capability-adopt.py 的 adopt、recover、_apply_candidate、_restore_snapshot 时使用。
disable-model-invocation: true
---

# 验证能力采纳的崩溃恢复

本检查放在 `maintainer/verify-capability-adopt/`，不进入 `skills/`，也不会被同步到业务仓。

## 性质

`recover` 返回时，只要事务还不是 `adopted`，本事务拥有的目标文件必须回到采纳前：原来存在的文件回到快照字节，原来不存在的文件必须消失。本事务不拥有、且内容既不是快照也不是候选的文件保持原样，事务状态是 `needs_human`。已经 `adopted` 的事务，`recover` 不得改文件。

## 伤害

恢复被报成成功之后，采纳前不存在的技能文件仍留在 `skills/` 下。里面可以是别人刚写入的内容，或任何不等于候选全文的字节。后续 agent 会把它当成已经落地的技能。

## 这条检查覆盖的代码

- `workflows/scripts/aegis-capability-adopt.py`
- `prepare`
- `adopt`
- `_apply_candidate`
- `_atomic_write`
- `_incomplete_writes`
- `_restore_snapshot`
- `recover`

一次只检查一个目标文件。崩溃点是 `adopt` 调用 `_save_tx`、`_journal`、`_atomic_write`、`_append_ledger` 的每次边界。内容只区分四种：文件不存在、快照、候选、其他。

「本事务拥有」等于代码里的 `ours`：日志里有未配对的 `write started`，或者事务状态是 `adopting`。`_restore_snapshot` 在 `recover` 里以 `preserve_concurrent=True` 调用。

不覆盖：多文件写到一半、账本指纹、`.adopt-in-progress` 标记、`.adopt-new` 临时文件、锁竞争、`reject`。快照或冻结候选被篡改时，代码会直接拒绝，本检查不把这种情况当成恢复成功。

## 先看改动碰没碰到

只在暂存区或当前 diff 碰到上面这个文件，或调用了上面这些函数时运行。没碰到就停，并写明没跑的原因。

同步提交是 `5b3139ab9c369c3b5e6d4e50626d4e33003ea0d4`。用 `git diff 5b3139ab9c369c3b5e6d4e50626d4e33003ea0d4 -- workflows/scripts/aegis-capability-adopt.py` 看覆盖的代码是否在那次提交之后变过。变过，就先读 diff，确认本文件里的步骤仍然是代码里的一步，再决定检查结果还算不算数。只有确认验证仍然描述新提交里的这段代码，才能把上面的同步提交改成新的 commit。

## 怎么跑

在仓库根目录：

```bash
python3 maintainer/verify-capability-adopt/check_adopt_recover.py
```

脚本 import 的是 `workflows/scripts/aegis-capability-adopt.py`。不要改成一份脱离这段代码的手写模型。Python 没有随仓库安装的、能直接证明这段代码的验证器；顺序问题用对真实函数的崩溃点枚举来查。

## 结果怎么读

- 退出码 0：这一范围内性质成立。
- 退出码 1：性质被打破。每一段是一个反例，步骤用的是运行记录和文件内容，不是脚本内部名。
- 退出码 2：检查自己没跑完（加载失败、`adopt` 在崩溃点之前被拒绝、`recover` 意外抛错）。这是检查和代码脱节，不是性质被打破。先修好检查，再解释产品行为。

当前代码有一个已知反例。标签是 `stranger-adopting-new`，原因是 `owned-new-file-left-behind`，步骤只有下面这五步：

1. prepare：原文件不存在
2. 事务已进入 adopting
3. 写入 OTHER，它不是候选全文
4. recover 之前：状态 adopting，文件内容是 OTHER，本事务拥有这条路径
5. recover 之后：状态 recovered，文件内容是 OTHER

`adopt` 在调用 `_apply_candidate` 之前就把状态保存成 `adopting`。`_restore_snapshot` 对原来不存在的文件，只有内容恰好等于候选才会删除。这条路径已经被算作本事务拥有，其他内容不会留成人工作业。性质要求把它删除。产品代码按这个性质改掉之前，这个反例会一直出现。标签或原因不同，就是新的打破，不要把它解释成这个已知反例。

不要为了让退出码变成 0 去放宽性质或改检查。用户没有要求时，不要改 `aegis-capability-adopt.py`。
