#!/usr/bin/env node
// Installs an agent's skill files. No dependencies, no network access.

import { randomUUID } from "node:crypto";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { createInterface } from "node:readline/promises";
import { fileURLToPath } from "node:url";
import { parseArgs } from "node:util";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const NAME = /^[a-z0-9]+(-[a-z0-9]+)*$/;
const SERVER_NAME = /^[A-Za-z0-9][A-Za-z0-9_.-]*$/;

// Paths are relative to the project, or to the home folder with --global.
// `mcp` is the project's connection file, and `key` is where it lists servers.
const TARGETS = {
  claude: { project: ".claude/skills", global: ".claude/skills", mcp: ".mcp.json", key: "mcpServers" },
  cursor: { project: ".cursor/skills", global: ".cursor/skills", mcp: ".cursor/mcp.json", key: "mcpServers" },
  copilot: { project: ".github/skills", global: ".copilot/skills", mcp: ".vscode/mcp.json", key: "servers" },
};

const USAGE = `Usage:
  awesome-agents list
  awesome-agents install <name> --target <claude|cursor|copilot> [options]

Options:
  --global     install for all your projects, in your home folder
  --dir PATH   install into this project (default: the current folder)
  --force      replace files that differ
  --yes        write skill files without asking
  --with-mcp   add external connections without asking
  --help       show this help`;

class UserError extends Error {}

function readJson(file) {
  try {
    return JSON.parse(fs.readFileSync(file, "utf8"));
  } catch {
    throw new UserError(`${file} is not plain JSON, so it can't be used safely. Nothing was written`);
  }
}

function catalog() {
  return readJson(path.join(ROOT, ".claude-plugin", "marketplace.json")).plugins;
}

async function confirm(question) {
  if (!process.stdin.isTTY) {
    console.error("Can't ask for approval here because there is no terminal.");
    return false;
  }
  const prompt = createInterface({ input: process.stdin, output: process.stdout });
  try {
    return /^y(es)?$/i.test((await prompt.question(`${question} [y/N] `)).trim());
  } finally {
    prompt.close();
  }
}

function listFiles(folder) {
  return fs.readdirSync(folder, { withFileTypes: true }).flatMap((entry) => {
    const full = path.join(folder, entry.name);
    if (entry.isDirectory()) return listFiles(full);
    if (!entry.isFile()) throw new UserError(`refusing to install ${full}: it is not a regular file`);
    return [full];
  });
}

/** Refuse paths that a symbolic link would send outside the base folder. */
function assertInside(base, file) {
  if (fs.lstatSync(file, { throwIfNoEntry: false })?.isSymbolicLink()) {
    throw new UserError(`${file} is a symbolic link. Nothing was written`);
  }
  let parent = path.dirname(file);
  while (!fs.lstatSync(parent, { throwIfNoEntry: false })) parent = path.dirname(parent);
  let real;
  try {
    real = fs.realpathSync(parent);
  } catch {
    throw new UserError(`${parent} is a broken symbolic link. Nothing was written`);
  }
  const relative = path.relative(base, real);
  if (relative === ".." || relative.startsWith(`..${path.sep}`) || path.isAbsolute(relative)) {
    throw new UserError(`${file} leads outside ${base} through a symbolic link. Nothing was written`);
  }
}

/** Write to a new file, then rename it, so a link is never written through. */
function writeFile(base, file, content) {
  assertInside(base, file);
  fs.mkdirSync(path.dirname(file), { recursive: true });
  const temp = `${file}.${randomUUID()}.tmp`;
  const mode = fs.statSync(file, { throwIfNoEntry: false })?.mode ?? 0o644;
  try {
    fs.writeFileSync(temp, content, { flag: "wx", mode: mode & 0o777 });
    fs.renameSync(temp, file);
  } finally {
    fs.rmSync(temp, { force: true });
  }
}

/** Cursor and Copilot write ${VAR} as ${env:VAR}. */
function convertServers(servers, target) {
  if (target === "claude") return servers;
  const text = JSON.stringify(servers);
  const unsupported = [...text.matchAll(/\$\{([^}]*)\}/g)]
    .map((match) => match[1])
    .filter((ref) => !/^[A-Za-z_][A-Za-z0-9_]*$/.test(ref) || ref.startsWith("CLAUDE_"));
  if (unsupported.length) {
    throw new UserError(`these settings only work in Claude Code: ${unsupported.join(", ")}. Nothing was written`);
  }
  return JSON.parse(text.replace(/\$\{([^}]*)\}/g, "${env:$1}"));
}

function planConnections(plugin, name, base, target, isGlobal) {
  const source = path.join(plugin, ".mcp.json");
  if (!fs.existsSync(source)) return null;
  if (isGlobal || (target === "claude" && fs.readFileSync(source, "utf8").includes("${CLAUDE_"))) {
    throw new UserError(
      `${name} has external connections that can't be installed this way. ` +
        "Install it as a Claude Code plugin, or into one project without --global",
    );
  }
  const { mcp, key } = TARGETS[target];
  const file = path.join(base, mcp);
  assertInside(base, file);
  const config = fs.existsSync(file) ? readJson(file) : {};
  if (config === null || typeof config !== "object" || Array.isArray(config)) {
    throw new UserError(`${file} must hold a JSON object. Nothing was written`);
  }
  if (!Object.hasOwn(config, key)) config[key] = {};
  const existing = config[key];
  if (existing === null || typeof existing !== "object" || Array.isArray(existing)) {
    throw new UserError(`${key} in ${file} must be a JSON object. Nothing was written`);
  }
  const added = {};
  for (const [server, value] of Object.entries(convertServers(readJson(source).mcpServers, target))) {
    if (!SERVER_NAME.test(server)) throw new UserError(`${JSON.stringify(server)} is not a valid server name`);
    if (!Object.hasOwn(existing, server)) {
      added[server] = value;
      existing[server] = value;
    } else if (JSON.stringify(existing[server]) !== JSON.stringify(value)) {
      throw new UserError(`${file} already has a different server named ${server}. Nothing was written`);
    }
  }
  return Object.keys(added).length ? { file, config, added } : null;
}

async function install(name, options) {
  if (!name || !NAME.test(name) || !catalog().some((entry) => entry.name === name)) {
    throw new UserError(`there is no agent named ${JSON.stringify(name ?? "")}. Run "list" to see them all`);
  }
  if (!Object.hasOwn(TARGETS, options.target ?? "")) {
    throw new UserError(`--target must be one of: ${Object.keys(TARGETS).join(", ")}`);
  }
  if (options.global && options.dir !== undefined) throw new UserError("use either --global or --dir, not both");

  const requested = options.global ? os.homedir() : (options.dir ?? ".");
  if (!fs.statSync(requested, { throwIfNoEntry: false })?.isDirectory()) {
    throw new UserError(`${requested} is not a folder`);
  }
  const base = fs.realpathSync(requested);
  const target = TARGETS[options.target];
  const plugin = path.join(ROOT, "plugins", name);
  const skills = path.join(plugin, "skills");
  const destination = path.join(base, options.global ? target.global : target.project);

  const pending = [];
  for (const source of listFiles(skills)) {
    const file = path.join(destination, path.relative(skills, source));
    assertInside(base, file);
    const content = fs.readFileSync(source);
    const exists = fs.existsSync(file);
    if (exists && !fs.statSync(file).isFile()) throw new UserError(`${file} is not a file. Nothing was written`);
    if (!exists || !fs.readFileSync(file).equals(content)) pending.push({ file, content, exists });
  }
  const connections = planConnections(plugin, name, base, options.target, options.global);

  const changed = pending.filter((item) => item.exists);
  if (changed.length && !options.force) {
    const listing = changed.map((item) => `  ${item.file}`).join("\n");
    throw new UserError(`these files already exist and differ. Use --force to replace them:\n${listing}`);
  }

  if (pending.length) {
    console.log("Files to write:");
    for (const item of pending) console.log(`  ${item.exists ? "replace" : "create "} ${item.file}`);
    if (!options.yes && !(await confirm("Write these files?"))) {
      throw new UserError("cancelled. Nothing was written. Use --yes to skip the question");
    }
    for (const item of pending) writeFile(base, item.file, item.content);
  } else {
    console.log("Skill files are already up to date");
  }

  if (connections) {
    console.log(`\nExternal connections to add to ${connections.file}:`);
    console.log(JSON.stringify(connections.added, null, 2));
    console.log("These can run programs on your machine or send data to another service.");
    if (options["with-mcp"] || (await confirm("Add them?"))) {
      writeFile(base, connections.file, `${JSON.stringify(connections.config, null, 2)}\n`);
    } else {
      console.log("Skipped. The agent may not work fully without them");
    }
  }

  console.log(`\nDone. Start a new ${options.target} session, then type /${name}`);
  console.log("This installs the skill only, so your tool's own permissions apply to it.");
}

async function main() {
  let parsed;
  try {
    parsed = parseArgs({
      allowPositionals: true,
      options: {
        target: { type: "string" },
        dir: { type: "string" },
        global: { type: "boolean" },
        force: { type: "boolean" },
        yes: { type: "boolean" },
        "with-mcp": { type: "boolean" },
        help: { type: "boolean" },
      },
    });
  } catch (error) {
    throw new UserError(`${error.message}\n\n${USAGE}`);
  }
  const [command, name, ...extra] = parsed.positionals;
  if (parsed.values.help || !command) return console.log(USAGE);
  if (command === "list" && !name) {
    for (const entry of catalog()) console.log(`${entry.name} (${entry.category})\n  ${entry.description}`);
    return;
  }
  if (command === "install" && !extra.length) return install(name, parsed.values);
  throw new UserError(`unknown command\n\n${USAGE}`);
}

main().catch((error) => {
  console.error(`ERROR: ${error instanceof UserError || error.code ? error.message : error.stack}`);
  process.exitCode = 1;
});
