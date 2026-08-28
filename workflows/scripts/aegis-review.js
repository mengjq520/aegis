#!/usr/bin/env node
const fs = require("node:fs");
const path = require("node:path");
const { spawnSync } = require("node:child_process");

function option(name, fallback) {
  const prefix = `--${name}=`;
  const value = process.argv.slice(2).find((arg) => arg.startsWith(prefix));
  return value ? value.slice(prefix.length) : fallback;
}

function run(command, args) {
  const result = spawnSync(command, args, { encoding: "utf8" });
  return result.status === 0 ? result.stdout.trim() : "";
}

function preview(file) {
  if (!fs.existsSync(file)) return `(missing ${file})`;
  return fs.readFileSync(file, "utf8").split(/\r?\n/).slice(0, 40).join("\n");
}

function codeReview(target) {
  console.log("# Aegis Code Review Context Helper\n");
  console.log(`Target: ${target}\n`);
  console.log("## Git Status");
  console.log(run("git", ["status", "--short"]) || "(clean or unavailable)");
  console.log("\n## Diff Stat");
  console.log(run("git", ["diff", "--stat"]) || "(no unstaged diff or unavailable)");
  console.log("\n## Recommended Review Agents");
  console.log("- code-reviewer\n- security-reviewer\n- performance-reviewer\n");
  console.log("本脚本只提供审查上下文。请按共享 code-readonly profile 审查，默认只报告不改代码。");
}

function architectureReview(target) {
  const root = process.cwd();
  const deployedPolicy = path.join(root, ".claude", "AEGIS.md");
  const aegisDir = fs.existsSync(deployedPolicy) ? path.join(root, ".claude") : root;
  const docs = [
    { label: "Business README.md", file: path.join(root, "README.md") },
    { label: "Aegis canonical policy", file: path.join(aegisDir, "AEGIS.md") },
  ];
  if (aegisDir !== root) {
    docs.splice(
      1,
      0,
      { label: "Business AGENTS.md", file: path.join(root, "AGENTS.md") },
      { label: "Business CLAUDE.md", file: path.join(root, "CLAUDE.md") },
    );
  }
  console.log("# Aegis Architecture Review Context Helper\n");
  console.log(`Scope: ${target}`);
  for (const doc of docs) {
    console.log(`\n## ${doc.label}`);
    console.log(preview(doc.file));
  }
  console.log("\n本脚本只提供架构审查上下文。请按共享 architecture-readonly profile 审查边界、依赖方向和演进风险。");
}

const profile = option("profile", "code-readonly");
const target = option(
  "target",
  profile === "architecture-readonly" ? "current project" : "current git diff",
);

if (profile === "code-readonly") codeReview(target);
else if (profile === "architecture-readonly") architectureReview(target);
else {
  console.error(`unsupported profile: ${profile}`);
  process.exitCode = 2;
}
