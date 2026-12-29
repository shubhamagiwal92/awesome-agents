# awesome-agents

🤖 Simple, practical AI agents that take the busywork out of your day. Use them, improve them, or add your own.

Each agent's instructions are written once, as a `SKILL.md` file, and work in Claude Code, Cursor and GitHub Copilot. Some agents also have a standalone app.

## Agents

| Agent | What it does | For |
|---|---|---|
| [book-to-action-guide](plugins/book-to-action-guide/) | Turns a book into a chapter-by-chapter guide for your goals, with one action per chapter | Personal |

## Use an agent

Read the agent's README first. It says what the agent reads, what it can change and where data goes.

### Claude Code

Run these inside Claude Code:

```text
/plugin marketplace add shubhamagiwal92/awesome-agents
/plugin install <name>@awesome-agents
```

Claude Code can update it later with `/plugin marketplace update awesome-agents`.

### Install with npx

This works for Claude Code, Cursor and GitHub Copilot. You need [Node.js](https://nodejs.org) 20 or later and Git.

See what's available:

```bash
npx --allow-git=root github:shubhamagiwal92/awesome-agents list
```

Install for every project on your computer:

```bash
npx --allow-git=root github:shubhamagiwal92/awesome-agents install <name> --target claude --global
```

`--allow-git=root` lets npm run this one package from GitHub. npm 12 and later block that by default, and the flag doesn't change your settings.

Use `--target cursor` or `--target copilot` for those tools. Without `--global`, it installs into the current folder.

The installer lists every file and asks before writing. It never replaces a file you've changed unless you add `--force`.

- **Update:** run the same command again with `--force`.
- **Remove:** delete the skill's folder. The installer prints its location.
- **Pin a version:** add a full commit ID, as in `github:shubhamagiwal92/awesome-agents#<commit>`, to run exactly the code you reviewed.

> **Keep the `github:shubhamagiwal92/` part.** Plain `npx awesome-agents` runs an unrelated package by someone else.

### Install from a clone

To read the code first, clone the repo and run this from its folder:

```bash
./scripts/install.sh <name> --target claude --global
```

### Standalone app

If `apps/<name>` exists, follow its README.

## Add an agent

```bash
./scripts/new-agent.sh <name> --description "What it does and when to use it"
```

Then see [CONTRIBUTING.md](CONTRIBUTING.md).

## Layout

| Path | What it holds |
|---|---|
| `plugins/` | One folder per agent |
| `apps/` | Standalone versions, only where needed |
| `templates/` | Starting points used by `new-agent.sh` |
| `bin/` | The npx installer |
| `scripts/` | Create, install and validate |

**This repo is for shareable agents only.** Keep employer-specific material in a private repo. See [SECURITY.md](SECURITY.md).
