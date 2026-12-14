# Dev Hub 节点入口

任一 Dev Hub playbook 开始时执行。

1. 解析当前项目安装的 `aegis-mode/SKILL.md` 绝对路径，及它相对引用的 intake、design、`document-delivery`、`dev-hub-task-handoff` 文件，记录实际路径与 SHA-256。
2. 用户显式指定技能时按绝对路径加载。缺失报告 `SKILL_NOT_INSTALLED`，不跨项目猜测其他副本。
3. 任务范围与最新用户授权按当前指令执行，历史运行行为与记忆不改变交接顺序。
4. 阶段产物与平台交接结果分别报告，放行依据 `task-handoff.json` 的校验结果。

MCP 调用契约与传输选择见 `rules/common/api.md`。
