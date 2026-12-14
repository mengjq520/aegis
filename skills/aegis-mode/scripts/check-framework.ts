import { existsSync, readFileSync, readdirSync } from "node:fs";
import { resolve } from "node:path";

const repoRoot = resolve(import.meta.dir, "../../..");
type Layer = { principles: string[]; playbooks: string[] };
const read = (path: string) => readFileSync(resolve(repoRoot, path), "utf8");
const manifest: { upstream: Layer; devhub: Layer } = JSON.parse(read("aegis-alignment.json"));
const failures: string[] = [];

const base = "skills/aegis-mode";
const router = read(`${base}/SKILL.md`);
read(`${base}/worker.md`);
read("agents/aegis-agent.md");
read(`${base}/references/context.md`);
const modes = readdirSync(resolve(repoRoot, "skills"))
  .filter(name => name.endsWith("-mode") && existsSync(resolve(repoRoot, "skills", name, "SKILL.md")));
if (modes.length !== 1 || modes[0] !== "aegis-mode")
  failures.push("aegis-mode must be the sole mode entry");

const inventory = [...manifest.upstream.playbooks, ...manifest.devhub.playbooks];
const books = readdirSync(resolve(repoRoot, base, "playbooks")).filter(f => f.endsWith(".md")).sort();
if (books.join() !== inventory.map(name => name + ".md").sort().join())
  failures.push("playbooks must match the combined inventory in a single directory");

function checkLayer(name: string, layer: Layer, expectedSkills: number, expectedBooks: number) {
  if (new Set(layer.principles).size !== expectedSkills || layer.principles.length !== expectedSkills)
    failures.push(`${name}: invalid principle inventory`);
  if (layer.playbooks.length !== expectedBooks)
    failures.push(`${name}: unexpected playbook count`);
  for (const leaf of layer.principles) read(`skills/principle-${leaf}/SKILL.md`);
  for (const title of layer.playbooks) {
    const file = `${title}.md`;
    const book = read(`${base}/playbooks/${file}`);
    if (name === "upstream" && /dev[ -]?hub|recovery_manifest|REL-03/i.test(book)) failures.push(file);
    if (name === "devhub") {
      const lines = book.split("\n");
      ["何时使用", "输入", "输出", "授权范围", "完成条件"].forEach((field, i) => {
        if (!lines[i]?.startsWith(`**${field}** `) || !lines[i].slice(field.length + 5).trim())
          failures.push(`${file} missing ${field}`);
      });
      if (!/^1\. /m.test(book)) failures.push(`${file} missing steps`);
    }
  }
}

checkLayer("upstream", manifest.upstream, 24, 22);
checkLayer("devhub", manifest.devhub, 6, 5);
if (/Dev Hub|playbooks\/(?:requirement|design|writeback|handoff|dev-task|release|delivery-full)\.md|references\/context\.md/i.test(router))
  failures.push("domain dispatch or mandatory context must not be embedded in the base router");
if (read("rules/common/api.md").includes(".claude/skills/aegis-mode/**"))
  failures.push("domain rules must not load through the base router");
for (const script of ["check_handoff", "check_gate", "manifest", "fields", "evidence", "workload"])
  read(`skills/dev-hub-task-handoff/scripts/${script}.py`);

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

console.log("Aegis integrity OK: 24 + 6 principles, 22 upstream + 5 domain playbooks, project SessionStart.");
