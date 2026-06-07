#!/usr/bin/env node
const { spawnSync } = require("child_process");

function run(command, args) {
  const result = spawnSync(command, args, { encoding: "utf8" });
  return result.status === 0 ? result.stdout.trim() : "";
}

function main() {
  const target = process.argv.slice(2).join(" ") || "current git diff";
  const status = run("git", ["status", "--short"]);
  const diffStat = run("git", ["diff", "--stat"]);

  console.log("# Aegis Code Review Context");
  console.log("");
  console.log(`Target: ${target}`);
  console.log("");
  console.log("## Git Status");
  console.log(status || "(clean or unavailable)");
  console.log("");
  console.log("## Diff Stat");
  console.log(diffStat || "(no unstaged diff or unavailable)");
  console.log("");
  console.log("## Recommended Review Agents");
  console.log("- code-reviewer");
  console.log("- security-reviewer");
  console.log("- performance-reviewer");
  console.log("");
  console.log(
    "请基于以上上下文并行审查，优先报告 P0/P1 风险，默认只报告不改代码。",
  );
}

main();
