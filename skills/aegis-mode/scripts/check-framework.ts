import { readFileSync, readdirSync } from "node:fs";
import { resolve } from "node:path";

const repoRoot = resolve(import.meta.dir, "../../..");
const manifestPath = resolve(repoRoot, "skills/aegis-mode/references/pstack-alignment.json");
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

if (failures.length > 0) {
  process.stderr.write(`Aegis framework integrity check failed ( ${failures.length} ):\n`);
  for (const failure of failures) process.stderr.write(`- ${failure}\n`);
  process.exit(1);
}

process.stdout.write(
  `Aegis framework integrity check passed: ${manifest.upstream.principles.length} upstream principles, ${manifest.aegis.additionalPrinciples.length} Aegis principles, ${declaredPlaybooks.length} playbooks, and all mode references resolved.\n`
);
