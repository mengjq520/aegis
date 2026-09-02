#!/usr/bin/env node
const fs = require("fs");
const path = require("path");

const root = process.cwd();
const frameworkRoot = fs.existsSync(path.join(root, ".claude", "AEGIS.md"))
  ? path.join(root, ".claude")
  : root;

function readIfExists(base, rel) {
  const file = path.join(base, rel);
  return fs.existsSync(file) ? fs.readFileSync(file, "utf8") : "";
}

function listRunRecords() {
  const dir = path.join(frameworkRoot, ".aegis", "runs");
  if (!fs.existsSync(dir)) return [];
  return fs
    .readdirSync(dir)
    .filter((name) => name.endsWith(".md"))
    .sort();
}

function main() {
  const opArg = process.argv.find((arg) => arg.startsWith("--op="));
  const op = opArg ? opArg.split("=")[1] : "search";
  const query = process.argv
    .slice(2)
    .filter((arg) => !arg.startsWith("--"))
    .join(" ");

  console.log("# Aegis Memory");
  console.log("");
  console.log(`Operation: ${op}`);
  if (query) console.log(`Query: ${query}`);
  console.log("");
  console.log("## Recent Run Records");
  for (const record of listRunRecords().slice(-20)) {
    console.log(
      `- ${path.relative(root, path.join(frameworkRoot, ".aegis/runs", record))}`,
    );
  }
  console.log("");
  console.log("## Experience Wiki Index");
  console.log(
    readIfExists(frameworkRoot, ".aegis/wiki/index.md") || "(no wiki yet)",
  );
  console.log("");
  console.log("## Wiki Evolution Log");
  console.log(
    readIfExists(frameworkRoot, ".aegis/wiki/logs.md") || "(no wiki log yet)",
  );
  console.log("");
  console.log("## Skill Impact Ledger");
  console.log(
    readIfExists(frameworkRoot, ".aegis/wiki/skill-impact.md") ||
      "(no skill-impact yet)",
  );
  console.log("");
  console.log("## Lessons");
  console.log(
    readIfExists(frameworkRoot, ".aegis/memory/lessons.md") ||
      "(no lessons yet)",
  );
  console.log("");
  console.log("## Pattern Index");
  console.log(
    readIfExists(frameworkRoot, ".aegis/memory/patterns-index.md") ||
      "(no pattern index yet)",
  );
}

main();
