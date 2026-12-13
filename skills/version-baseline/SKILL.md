---
name: version-baseline
description: 核实目标版本证据或在授权下对齐工作区。
disable-model-invocation: true
---

# version-baseline

优先只读核验精确 ref 和提交 SHA。确需切换且已授权时执行 `python3 scripts/switch_version.py --root <工作区> --version <版本> --mode <模式> --dirty abort --repos <仓库列表> --dry-run`，核对预演和各仓库状态后才去掉 --dry-run。回报各库分支和 HEAD，区分 READ_ONLY_READY、READY 与 BLOCKED。

调用前按需读取 [参数与结果契约](references/contract.md)。脚本路径相对本技能目录。
