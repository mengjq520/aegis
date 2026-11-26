---
disable-model-invocation: true
name: artifact-archive-checker
description: FND-05 归档检查。核验 index.md 存在且列出的路径在本运行 outputs/ 中真实存在。
---

# artifact-archive-checker

本节点只产出 `archive-check.md`，不改 `index.md` 和 `manifest.json`。

## 输入

- 执行节点写出的 `index.md`
- 同一运行 `{workspacePath}/.dev-cli/client/flows/{runCode}/outputs/`

没有 `index.md` 时结论 FAILED，停止。不根据执行方的「已归档」通过。

## 步骤

1. 逐行取出 `index.md` 的路径，到本运行 `outputs/` 打开。打不开记 BLOCKED，并写下该路径。
2. `manifest.json` 若存在，路径集合必须和 `index.md` 一致。多出来或少掉的记 FAIL。
3. 大小或修改时间写着「未知」的行记 NEEDS_CONFIRMATION，不判 FAIL。
4. 磁盘上有、索引没写的，记 NEEDS_CONFIRMATION。不能把打不开的路径改成存在。

## 交付

`archive-check.md` 写 PASS、FAIL、BLOCKED 或 NEEDS_CONFIRMATION，并列出路径和打开结果。只有 `index.md` 本身不存在时才是 FAILED。
