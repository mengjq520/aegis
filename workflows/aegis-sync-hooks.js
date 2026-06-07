#!/usr/bin/env node
const fs = require("fs");
const path = require("path");

const root = process.cwd();
const settingsPath = path.join(root, ".claude", "settings.json");

function collectHookCommands(value, commands = []) {
  if (Array.isArray(value)) {
    for (const item of value) collectHookCommands(item, commands);
  } else if (value && typeof value === "object") {
    if (typeof value.command === "string") commands.push(value.command);
    for (const item of Object.values(value))
      collectHookCommands(item, commands);
  }
  return commands;
}

function extractScriptPath(command) {
  const match = command.match(/(?:bash|sh)\s+([^\s'"]+)/);
  return match ? match[1] : null;
}

function main() {
  if (!fs.existsSync(settingsPath)) {
    console.error("Missing .claude/settings.json");
    process.exit(1);
  }

  const settings = JSON.parse(fs.readFileSync(settingsPath, "utf8"));
  const commands = collectHookCommands(settings.hooks || {});
  const missing = [];

  for (const command of commands) {
    const script = extractScriptPath(command);
    if (!script) continue;
    if (!fs.existsSync(path.join(root, script))) missing.push(script);
  }

  if (missing.length > 0) {
    console.error("Hook registration has missing scripts:");
    for (const script of missing) console.error(`- ${script}`);
    process.exit(1);
  }

  console.log(
    `Hook registration passed (${commands.length} hook commands checked).`,
  );
}

main();
