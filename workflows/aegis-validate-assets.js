#!/usr/bin/env node
const fs = require("fs");
const path = require("path");
const { spawnSync } = require("child_process");

const root = process.cwd();
const required = [
  ".claude/commands",
  ".claude/agents",
  ".claude/skills",
  ".claude/workflows",
  ".claude/hooks",
  ".claude/rules",
  ".claude/settings.json",
  ".mcp.json",
  "CLAUDE.md",
];

function main() {
  const doctor = path.join(root, ".aegis", "doctor.py");
  if (fs.existsSync(doctor)) {
    const result = spawnSync("python3", [doctor], {
      cwd: root,
      stdio: "inherit",
    });
    process.exit(result.status || 0);
  }

  const missing = required.filter(
    (rel) => !fs.existsSync(path.join(root, rel)),
  );
  if (missing.length > 0) {
    console.error("Aegis asset validation failed. Missing:");
    for (const rel of missing) console.error(`- ${rel}`);
    process.exit(1);
  }

  console.log("Aegis asset validation passed.");
}

main();
