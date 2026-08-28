#!/usr/bin/env node
const fs = require("fs");
const path = require("path");

const root = process.cwd();
const deployed = path.join(root, ".claude");
const frameworkRoot = fs.existsSync(path.join(deployed, "AEGIS.md"))
  ? deployed
  : root;

function listFiles(dir, suffix) {
  const abs = path.join(frameworkRoot, dir);
  if (!fs.existsSync(abs)) return [];
  return fs
    .readdirSync(abs)
    .filter((name) => name.endsWith(suffix))
    .sort();
}

function main() {
  const phaseArg = process.argv.find((arg) => arg.startsWith("--phase="));
  const phase = phaseArg ? phaseArg.split("=")[1] : "classify";
  const taskId = process.argv.find((arg) => /^RW-|^XQ-/.test(arg)) || "";

  console.log("# Aegis Do Task Context Helper");
  console.log("");
  console.log(`Phase: ${phase}`);
  if (taskId) console.log(`Task: ${taskId}`);
  console.log("");
  console.log("## Available Patterns");
  for (const file of listFiles("workflows/patterns", ".yml")) {
    console.log(`- .claude/workflows/patterns/${file}`);
  }
  console.log("");
  console.log("## Available Review Agents");
  for (const file of listFiles("agents", ".md")) {
    if (file !== "README.md") console.log(`- .claude/agents/${file}`);
  }
  console.log("");
  console.log(
    "本脚本只提供上下文清单，不自动分类、不并行调度 agent。请结合任务详情、历史运行记录和 pattern 给出下一步建议；不要跳过用户确认闸门。",
  );
}

main();
