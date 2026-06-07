#!/usr/bin/env node
const fs = require("fs");
const path = require("path");

const root = process.cwd();

function slugify(value) {
  return value
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "")
    .slice(0, 80);
}

function main() {
  const nameArg = process.argv.find((arg) => arg.startsWith("--name="));
  const name = slugify(nameArg ? nameArg.split("=")[1] : "new-pattern");
  const target = path.join(
    root,
    "workflows",
    "patterns",
    `${name || "new-pattern"}.yml`,
  );

  if (fs.existsSync(target)) {
    console.error(`Pattern already exists: ${path.relative(root, target)}`);
    process.exit(1);
  }

  const content = `name: ${name || "new-pattern"}
description: TODO: 描述这个 pattern 适用的任务场景
triggers:
  - TODO
steps:
  - name: 确认范围
    type: confirm
    paths:
      allow_keywords: []
      deny_keywords: []
    run: TODO: 写清楚需要用户确认的信息
  - name: 执行修改
    type: code
    paths:
      allow_keywords: []
      deny_keywords: []
    run: TODO: 写清楚分步执行要求
`;

  fs.mkdirSync(path.dirname(target), { recursive: true });
  fs.writeFileSync(target, content, "utf8");
  console.log(`Created ${path.relative(root, target)}`);
  console.log(
    "请补全 description、triggers、paths 和 steps 后运行 python3 .aegis/doctor.py。",
  );
}

main();
