import { existsSync, readFileSync, readdirSync } from "node:fs";
import { resolve } from "node:path";

const repoRoot = resolve(import.meta.dir, "../../..");
type Layer = { principles: string[]; playbooks: string[] };
const read = (path: string) => readFileSync(resolve(repoRoot, path), "utf8");
const manifest: { upstream: Layer; devhub: Layer } = JSON.parse(read("aegis-alignment.json"));
const failures: string[] = [];

function checkMode(name: string, layer: Layer, expectedSkills: number, expectedBooks: number) {
  const base = `skills/${name}-mode`;
  const router = read(`${base}/SKILL.md`);
  read(`${base}/worker.md`);
  const agent = read(`agents/${name}-agent.md`);
  if (name === "devhub" && !/^tools: Read, Grep, Glob$/m.test(agent))
    failures.push("domain agent must have only read tools");
  if (new Set(layer.principles).size !== expectedSkills || layer.principles.length !== expectedSkills)
    failures.push(`${name}: invalid principle inventory`);
  for (const leaf of layer.principles) read(`skills/principle-${leaf}/SKILL.md`);
  const books = readdirSync(resolve(repoRoot, base, "playbooks")).filter(f => f.endsWith(".md")).sort();
  if (books.length !== expectedBooks ||
      books.join() !== layer.playbooks.map(n => n + ".md").sort().join())
    failures.push(`${name}: unexpected playbook inventory`);
  for (const file of books) {
    const book = read(`${base}/playbooks/${file}`);
    if (name === "devhub") {
      const lines = book.split("\n");
      ["输入", "输出", "授权范围", "完成条件"].forEach((field, i) => {
        if (!lines[i]?.startsWith(`**${field}** `) || !lines[i].slice(field.length + 5).trim())
          failures.push(`${file} missing ${field}`);
      });
      if (!/^1\. /m.test(book)) failures.push(`${file} missing steps`);
    } else if (/dev[ -]?hub|recovery_manifest|REL-03/i.test(book)) failures.push(file);
  }
  if (name === "aegis") {
    const extensions = router.split("\n").filter(line => /dev[ -]?hub|recovery_manifest|REL-03/i.test(line));
    if (extensions.length !== 1 || !extensions[0].includes("../devhub-mode/SKILL.md"))
      failures.push("expected one domain dispatch");
  }
}

checkMode("aegis", manifest.upstream, 24, 22);
checkMode("devhub", manifest.devhub, 4, 7);
if (read("rules/common/api.md").includes(".claude/skills/aegis-mode/"))
  failures.push("domain rules must not load through the base router");
for (const script of ["check", "manifest", "fields", "evidence", "workload"])
  read(`scripts/gate/${script}.py`);

// Aegis is copied into <project>/.claude. Root settings.json becomes the
// project's .claude/settings.json and is the sole native Hooks registration.
const settingsPath = resolve(repoRoot, "settings.json");
const routingHookPath = resolve(repoRoot, "hooks/route.py");

try {
  const settings = JSON.parse(readFileSync(settingsPath, "utf8")) as {
    hooks?: Record<string, Array<{
      matcher?: string;
      hooks?: Array<{ type?: string; command?: string; if?: string; onFailure?: string }>;
    }>>;
    permissions?: { defaultMode?: string; deny?: string[] };
  };

  const hasSessionHook = (settings.hooks?.SessionStart ?? []).some((group) =>
    (group.hooks ?? []).some((handler) =>
      handler.type === "command" &&
      handler.command?.includes("${CLAUDE_PROJECT_DIR}/.claude/hooks/route.py")
    )
  );
  if (settings.permissions?.defaultMode !== "default" || settings.hooks?.UserPromptSubmit)
    failures.push("require default permissions and session routing only");
  if (!hasSessionHook) {
    failures.push("settings.json must register route.py on SessionStart");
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

if (!existsSync(routingHookPath)) failures.push("missing hooks/route.py");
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

console.log("Aegis integrity OK: 24 + 4 principles, 22 + 7 playbooks, project SessionStart.");
