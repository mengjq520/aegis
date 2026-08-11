#!/usr/bin/env node
const fs = require("fs");
const path = require("path");

const root = process.cwd();
const deployedPolicy = path.join(root, ".claude", "AEGIS.md");
const aegisDir = fs.existsSync(deployedPolicy)
  ? path.join(root, ".claude")
  : root;
const deployed = aegisDir !== root;
const docs = [
  { label: "Business README.md", file: path.join(root, "README.md") },
  {
    label: "Aegis canonical policy",
    file: path.join(aegisDir, "AEGIS.md"),
  },
];

if (deployed) {
  docs.splice(
    1,
    0,
    { label: "Business AGENTS.md", file: path.join(root, "AGENTS.md") },
    { label: "Business CLAUDE.md", file: path.join(root, "CLAUDE.md") },
  );
}

function preview(file) {
  if (!fs.existsSync(file)) return `(missing ${file})`;
  return fs.readFileSync(file, "utf8").split(/\r?\n/).slice(0, 40).join("\n");
}

function main() {
  const scope = process.argv.slice(2).join(" ") || "current project";
  console.log("# Aegis Architecture Review Context Helper");
  console.log("");
  console.log(`Scope: ${scope}`);
  for (const doc of docs) {
    console.log("");
    console.log(`## ${doc.label}`);
    console.log(preview(doc.file));
  }
  console.log("");
  console.log(
    "本脚本只提供架构审查上下文，不自动调度 agent。请按 architecture-reviewer 标准审查模块边界、依赖方向、演进成本和风险等级。",
  );
}

main();
