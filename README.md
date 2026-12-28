# awesome-agents

🤖 Simple, practical AI agents that take the busywork out of your day. Use them, improve them, or add your own.

Each agent's instructions are written once, as a `SKILL.md` file, and work in Claude Code, Cursor and GitHub Copilot. Some agents also have a standalone app.

## Agents

None yet. The catalog is [.claude-plugin/marketplace.json](.claude-plugin/marketplace.json).

## Use an agent

Read the agent's README first. It says what the agent reads, what it can change and where data goes.

### Claude Code

Run these inside Claude Code:

```text
/plugin marketplace add shubhamagiwal92/awesome-agents
/plugin install <name>@awesome-agents
```

### Cursor or GitHub Copilot

Clone this repo, then run this from its folder (use `--target copilot` for Copilot):

```bash
./scripts/install.sh <name> --target cursor --dir /path/to/your/project
```

It lists every file and asks before writing.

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
| `scripts/` | Create, install and validate |

**This repo is for shareable agents only.** Keep employer-specific material in a private repo. See [SECURITY.md](SECURITY.md).
