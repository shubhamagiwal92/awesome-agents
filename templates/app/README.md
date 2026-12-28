# __NAME__ (standalone)

Runs the [__NAME__](../../plugins/__NAME__/) agent without an AI editor. The instructions come from that plugin's `SKILL.md`.

## Run locally

From this folder, copy `.env.example` to `.env`, fill it in, then:

```bash
uv run --env-file .env python src/main.py "your task"
```

## Test

```bash
uv run pytest
```

## Run in a container

From the repo root:

```bash
docker build -f apps/__NAME__/Dockerfile -t __NAME__ .
```

```bash
docker run --rm --env-file apps/__NAME__/.env __NAME__ "your task"
```

## Limits

- Tools, turns and spending are capped at the top of `src/main.py`. It starts with no tools.
- Only `SKILL.md` is loaded. Other files in the skill folder are not available to the app.
- Logs go to stderr without the task or the result. The result goes to stdout, so your container platform may store it.
- Give this app its own credentials with the smallest scope that works.
