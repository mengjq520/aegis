import { existsSync, readFileSync, readdirSync } from "node:fs";
import { resolve } from "node:path";

const repoRoot = resolve(import.meta.dir, "../../..");
const manifestPath = resolve(repoRoot, "skills/aegis-mode/references/aegis-alignment.json");
const manifest = JSON.parse(readFileSync(manifestPath, "utf8")) as {
  upstream: { principles: string[]; playbooks: string[] };
  aegis: { additionalPlaybooks: string[]; additionalPrinciples: string[] };
};

const failures: string[] = [];
const modePath = resolve(repoRoot, "skills/aegis-mode/SKILL.md");
const mode = readFileSync(modePath, "utf8");

function requireFile(path: string): void {
  try {
    readFileSync(resolve(repoRoot, path), "utf8");
  } catch {
    failures.push(`missing required file: ${path}`);
  }
}

for (const name of manifest.upstream.principles) {
  requireFile(`skills/principle-${name}/SKILL.md`);
}
for (const name of manifest.aegis.additionalPrinciples) {
  requireFile(`skills/principle-${name}/SKILL.md`);
}
for (const name of manifest.upstream.playbooks) {
  requireFile(`skills/aegis-mode/playbooks/${name}.md`);
}
for (const name of manifest.aegis.additionalPlaybooks) {
  requireFile(`skills/aegis-mode/playbooks/${name}.md`);
}

const referencedPrinciples = new Set(
  [...mode.matchAll(/principle-([a-z0-9-]+)/g)].map((match) => match[1])
);
for (const name of referencedPrinciples) {
  requireFile(`skills/principle-${name}/SKILL.md`);
}

const playbookDirectory = resolve(repoRoot, "skills/aegis-mode/playbooks");
const actualPlaybooks = readdirSync(playbookDirectory)
  .filter((name) => name.endsWith(".md"))
  .map((name) => name.slice(0, -3))
  .sort();
const declaredPlaybooks = [
  ...manifest.upstream.playbooks,
  ...manifest.aegis.additionalPlaybooks
].sort();

for (const name of actualPlaybooks) {
  if (!declaredPlaybooks.includes(name)) {
    failures.push(`unclassified playbook: ${name}.md`);
  }
}
for (const name of declaredPlaybooks) {
  if (!actualPlaybooks.includes(name)) {
    failures.push(`manifest playbook missing from directory: ${name}.md`);
  }
}

// Aegis is copied into <project>/.claude. Root settings.json becomes the
// project's .claude/settings.json and is the sole native Hooks registration.
const settingsPath = resolve(repoRoot, "settings.json");
const routingHookPath = resolve(repoRoot, "hooks/aegis-routing.py");
const commitHookPath = resolve(repoRoot, "hooks/block-direct-git-commit.py");

try {
  const settings = JSON.parse(readFileSync(settingsPath, "utf8")) as {
    hooks?: Record<string, Array<{
      matcher?: string;
      hooks?: Array<{ type?: string; command?: string; if?: string; onFailure?: string }>;
    }>>;
    permissions?: { deny?: string[] };
  };

  const hasPromptHook = (settings.hooks?.UserPromptSubmit ?? []).some((group) =>
    (group.hooks ?? []).some((handler) =>
      handler.type === "command" &&
      handler.command?.includes("${CLAUDE_PROJECT_DIR}/.claude/hooks/aegis-routing.py")
    )
  );
  if (!hasPromptHook) {
    failures.push("settings.json must register aegis-routing.py on UserPromptSubmit");
  }

  const preToolHandlers = settings.hooks?.PreToolUse ?? [];
  const hasBashCommitHook = preToolHandlers.some((group) =>
    group.matcher === "Bash|PowerShell" &&
    (group.hooks ?? []).some((handler) =>
      handler.type === "command" &&
      handler.if === "Bash(git *)" &&
      handler.onFailure === "block" &&
      handler.command?.includes("${CLAUDE_PROJECT_DIR}/.claude/hooks/block-direct-git-commit.py")
    )
  );
  const hasPowerShellCommitHook = preToolHandlers.some((group) =>
    group.matcher === "Bash|PowerShell" &&
    (group.hooks ?? []).some((handler) =>
      handler.type === "command" &&
      handler.if === "PowerShell(git *)" &&
      handler.onFailure === "block" &&
      handler.command?.includes("${CLAUDE_PROJECT_DIR}/.claude/hooks/block-direct-git-commit.py")
    )
  );
  if (!hasBashCommitHook || !hasPowerShellCommitHook) {
    failures.push("settings.json must register Bash and PowerShell native PreToolUse commit guards");
  }
  const denyRules = settings.permissions?.deny ?? [];
  if (!denyRules.includes("Bash(git commit*)")) {
    failures.push("settings.json must retain permissions.deny Bash(git commit*)");
  }
  if (!denyRules.includes("PowerShell(git commit*)")) {
    failures.push("settings.json must retain permissions.deny PowerShell(git commit*)");
  }
  for (const rule of [
    "PowerShell(git push*)",
    "PowerShell(git reset --hard*)",
    "PowerShell(git clean -fd*)"
  ]) {
    if (!denyRules.includes(rule)) failures.push(`settings.json must retain permissions.deny ${rule}`);
  }
} catch (error) {
  failures.push(`invalid or missing project settings.json: ${String(error)}`);
}

if (!existsSync(routingHookPath)) failures.push("missing hooks/aegis-routing.py");
if (!existsSync(commitHookPath)) failures.push("missing hooks/block-direct-git-commit.py");
if (existsSync(resolve(repoRoot, ".claude-plugin"))) {
  failures.push("project-mode framework must not contain .claude-plugin metadata");
}
if (existsSync(resolve(repoRoot, "hooks/hooks.json"))) {
  failures.push("project-mode framework must not contain plugin hooks/hooks.json");
}
if (existsSync(resolve(repoRoot, "hooks/register.js"))) {
  failures.push("project-mode framework must not contain legacy hooks/register.js");
}

if (failures.length > 0) {
  process.stderr.write(`Aegis framework integrity check failed (${failures.length}):\n`);
  for (const failure of failures) process.stderr.write(`- ${failure}\n`);
  process.exit(1);
}

process.stdout.write(
  `Aegis framework integrity check passed: ${manifest.upstream.principles.length} upstream principles, ${manifest.aegis.additionalPrinciples.length} Aegis principles, ${declaredPlaybooks.length} playbooks, project-native Hooks registration, and project-only metadata.\n`
);
