# Contributing

You need Python 3.10 or later and Node.js 20 or later. Apps also need [uv](https://docs.astral.sh/uv/) and Python 3.13. Install [gitleaks](https://github.com/gitleaks/gitleaks) to scan for secrets locally.

## Add an agent

1. Turn on the pre-commit checks, once per clone:

   ```bash
   git config core.hooksPath .githooks
   ```

2. Create the agent. Names use lowercase letters, numbers and hyphens. Add `--app` only if it must run without a person present.

   ```bash
   ./scripts/new-agent.sh <name> --category both --description "What it does and when to use it"
   ```

3. Replace every `TODO`:
   - `skills/<name>/SKILL.md` holds the instructions, and is the only place they live.
   - `agents/<name>.md` holds the Claude Code tool list. Keep it as short as possible.
   - `README.md` says what the agent reads, what it can change and where data goes.

4. Add the agent to the table in the main `README.md`.
5. Check your work, then open a pull request:

   ```bash
   ./scripts/validate.sh
   ```

To try an unpublished agent, run `claude --plugin-dir plugins/<name>`.

## Categories

`work`, `personal` or `both`. This is a label in the catalog, not a folder.

## External connections

Put MCP servers in `plugins/<name>/.mcp.json`, never in `plugin.json`:

- Pin package versions, such as `some-server@1.2.3`.
- Use `${VAR_NAME}` for credentials. The installer converts this for other editors.
- Add the server's read-only tools to the `tools` list in `agents/<name>.md`.

## Conventions

- Keep `package.json` free of dependencies and install scripts, so `npx` runs only code from this repo. Don't publish it to npm: that name belongs to someone else.
- Don't link to files outside the plugin folder. Plugins are installed on their own.
- Raise `version` in `plugin.json` whenever you change a plugin, so users get the update.
- Changing an app's dependencies? Run `uv lock` in its folder and commit `uv.lock`.
