#!/usr/bin/env node
const fs = require("fs");
const path = require("path");

const root = process.cwd();
const docs = ["README.md", "CLAUDE.md", "PRINCIPLES.md"];

function preview(rel) {
  const file = path.join(root, rel);
  if (!fs.existsSync(file)) return `(missing ${rel})`;
  return fs.readFileSync(file, "utf8").split(/\r?\n/).slice(0, 40).join("\n");
}

function main() {
  const scope = process.argv.slice(2).join(" ") || "current project";
  console.log("# Aegis Architecture Review Context");
  console.log("");
  console.log(`Scope: ${scope}`);
  for (const doc of docs) {
    console.log("");
    console.log(`## ${doc}`);
    console.log(preview(doc));
  }
  console.log("");
  console.log(
    "请按 architecture-reviewer 标准审查模块边界、依赖方向、演进成本和风险等级。",
  );
}

main();
