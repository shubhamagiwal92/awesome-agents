# Security

## Report a problem

Don't open a public issue. Use **Security → Report a vulnerability** on GitHub. If you committed a secret, revoke it first: deleting it from git does not make it safe.

## What must not be in this repo

- Credentials of any kind
- Internal hostnames, project keys, customer names or internal processes
- Real emails, messages or documents used as examples

Keep employer-specific agents in a separate private repo with the same layout. This applies even while this repo is private, because git history outlasts a visibility change.

## Rules for agents

| Rule | Enforced by |
|---|---|
| Every Claude Code agent lists its tools | `validate.sh` |
| Credentials are `${VAR_NAME}` references | `validate.sh` for `.mcp.json`, gitleaks elsewhere |
| MCP packages have exact versions | `validate.sh` for `npx` and `uvx`, review for the rest |
| Agents that read untrusted content are read-only or draft-only | Review |
| Sending, publishing or deleting needs a person's approval | Review |
| Apps have tool, turn and spending limits | App template and its tests |

**A tool list is not a security boundary outside Claude Code.** Other editors ignore it. The limit that works everywhere is the credential, so give a read-only agent a read-only token.

## Before you install

Plugins can include hooks, scripts and MCP servers that run on your machine with your permissions. Read them first.

## Repository settings

`CODEOWNERS` only takes effect when `main` is protected on GitHub. Require a pull request, code owner review and the `validate` check.
