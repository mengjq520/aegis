---
disable-model-invocation: true
name: artifact-archive-trace
description: FND-05 产物归档。只索引本运行 outputs/ 下真实存在的文件，写 index.md 与 manifest.json，不伪造、不补写缺失章节。
---

# artifact-archive-trace

FND-05 只产出 `index.md`。目录用本运行已经给出的 `workspacePath`、`runCode`、`nodeId`，不猜路径。

## 输入

- `{workspacePath}/.dev-cli/client/flows/{runCode}/outputs/` 下已经存在的文件
- 当前节点的 `nodeId`

缺 `workspacePath` 或 `runCode` 就停，写明缺哪一项。不扫描其他运行。

## 步骤

1. 只读列出该 `outputs/` 下每个文件的相对路径、字节大小、修改时间。目录本身不记成一条文件。
2. 写 `index.md`：任务号、`runCode`、出现过的 `nodeId`、上面三列。某一列读不到就写「未知」，不补一个数。
3. 同一份列表写成 `manifest.json`，字段只有 path、size、mtime。没有文件时两份都写「本运行 outputs 为空」，不造路径。
4. 文件放在当前节点 `outputs/{nodeId}/`。上报沿用 flow-executor 的 `--files`，不手写复制。

## 交付

`index.md` 每一行都能在本运行 `outputs/` 里打开。打不开的行不要写入。
