const ROUTING_CONTEXT = [
  "<EXTREMELY_IMPORTANT>",
  "你装有 aegis。满足下面任一条件时，先调用 aegis:aegis-mode 技能并按其指示执行：",
  "",
  "- 任务带有 Dev Hub 任务号或故事号，或要求需求理解、需求编号、方案设计、REL-03、关联任务",
  "- 涉及多个文件，或改动了被其他文件调用的签名",
  "- 涉及设计或架构选择",
  "- 原因未知的缺陷，或性能问题",
  "",
  "范围明确的小任务（单文件的局部改动、提问、一行修改）直接做，并在真实产物上验证。",
  "",
  "研发任务（含直接执行的小任务）在涉及项目代码、配置、设计或业务规则时，先读取当前项目 .claude/rules/INDEX.md；若不存在，读取当前实际安装的 Aegis rules/INDEX.md（Aegis 源码仓为仓根 rules/INDEX.md）。若项目索引存在但不覆盖相关通用规则，再读取 Aegis 索引。",
  "按 Rules 索引仅加载当前任务及目标文件相关的规则正文；普通非研发问答无需读取。索引不可定位时说明限制，不猜测安装路径，不因无关规则缺失阻塞任务。",
  "",
  "用户指令（CLAUDE.md、AGENTS.md、当前请求）优先。",
  "</EXTREMELY_IMPORTANT>"
].join("\n");

export function register(on) {
  on("prompt.context", async ($, e, next) => {
    if (await $.env.get("AEGIS_SESSION_HOOK") === "off") return next(e);
    const result = await next(e);
    const blocks = result.blocks ?? [];
    if (blocks.some(block => block.name === "aegisRouting")) return result;
    return {
      ...result,
      blocks: [...blocks, { name: "aegisRouting", text: ROUTING_CONTEXT }]
    };
  });
}
