const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { execFileSync } = require("node:child_process");
const test = require("node:test");

const helper = path.resolve(__dirname, "../aegis-architecture-review.js");

function withTempProject(run) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "aegis-arch-review-"));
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

function runHelper(root) {
  return execFileSync(process.execPath, [helper, "smoke"], {
    cwd: root,
    encoding: "utf8",
  });
}

test("source layout ignores an unrelated local .claude directory", () => {
  withTempProject((root) => {
    write(path.join(root, "AEGIS.md"), "SOURCE_POLICY\n");
    fs.mkdirSync(path.join(root, ".claude"));

    const output = runHelper(root);

    assert.match(output, /SOURCE_POLICY/);
    assert.doesNotMatch(output, /Business AGENTS\.md/);
  });
});

test("deployed layout reads business roots and the nested Aegis policy", () => {
  withTempProject((root) => {
    write(path.join(root, "AGENTS.md"), "BUSINESS_AGENTS\n");
    write(path.join(root, "CLAUDE.md"), "BUSINESS_CLAUDE\n");
    write(path.join(root, ".claude", "AEGIS.md"), "DEPLOYED_POLICY\n");

    const output = runHelper(root);

    assert.match(output, /BUSINESS_AGENTS/);
    assert.match(output, /BUSINESS_CLAUDE/);
    assert.match(output, /DEPLOYED_POLICY/);
  });
});
