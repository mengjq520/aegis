const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { execFileSync } = require("node:child_process");
const test = require("node:test");

const helper = path.resolve(__dirname, "../aegis-do-task.js");

function withTempProject(run) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "aegis-do-task-"));
  try {
    return run(root);
  } finally {
    fs.rmSync(root, { recursive: true, force: true });
  }
}

function write(file, content) {
  fs.mkdirSync(path.dirname(file), { recursive: true });
  fs.writeFileSync(file, content, "utf8");
}

function seedFramework(root, prefix, skillName) {
  const framework = path.join(root, prefix);
  write(path.join(framework, "AEGIS.md"), "policy\n");
  write(
    path.join(framework, "skills", "install-manifest.json"),
    JSON.stringify({ core: [skillName], optional: [], extension: [] }),
  );
  write(
    path.join(framework, "workflows", "patterns", "fix-bug.yml"),
    "name: fix\n",
  );
  write(path.join(framework, "agents", "code-reviewer.md"), "review\n");
}

function runHelper(root) {
  return execFileSync(
    process.execPath,
    [helper, "--phase=classify", "RW-SMOKE"],
    {
      cwd: root,
      encoding: "utf8",
    },
  );
}

test("source layout lists manifest skills, patterns and review agents", () => {
  withTempProject((root) => {
    seedFramework(root, "", "source-skill");
    fs.mkdirSync(path.join(root, ".claude"));

    const output = runHelper(root);

    assert.match(output, /source-skill \(core\)/);
    assert.match(output, /fix-bug\.yml/);
    assert.match(output, /code-reviewer\.md/);
  });
});

test("deployed layout reads capabilities from nested Aegis directory", () => {
  withTempProject((root) => {
    seedFramework(root, ".claude", "deployed-skill");

    const output = runHelper(root);

    assert.match(output, /deployed-skill \(core\)/);
    assert.match(output, /Task: RW-SMOKE/);
  });
});
