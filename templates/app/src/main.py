"""Run the agent once: the task comes from the arguments, or from stdin."""

import asyncio
import logging
import os
import sys
import tempfile
from pathlib import Path

from claude_agent_sdk import ClaudeAgentOptions, ResultMessage, query

AGENT_NAME = "__NAME__"

# Only the tools listed here exist for the agent, and they run without asking.
# Do not add a tool that sends, publishes, changes or deletes something unless
# you also add an approval step in code.
TOOLS: list[str] = []

MAX_TURNS = 20
MAX_BUDGET_USD = 1.00

log = logging.getLogger(AGENT_NAME)


def skill_path() -> Path:
    if override := os.environ.get("SKILL_PATH"):
        return Path(override)
    repo_root = Path(__file__).resolve().parents[3]
    return repo_root / "plugins" / AGENT_NAME / "skills" / AGENT_NAME / "SKILL.md"


def load_instructions(path: Path) -> str:
    """Return SKILL.md without its frontmatter."""
    parts = path.read_text(encoding="utf-8").split("---\n", 2)
    if len(parts) != 3 or parts[0] or not parts[2].strip():
        raise ValueError(f"{path} needs frontmatter followed by instructions")
    return parts[2].strip()


def build_options(instructions: str, workdir: str) -> ClaudeAgentOptions:
    return ClaudeAgentOptions(
        system_prompt=instructions,
        tools=TOOLS,
        allowed_tools=TOOLS,
        permission_mode="dontAsk",  # Deny anything not allowed above.
        setting_sources=[],  # Ignore settings on the host machine.
        strict_mcp_config=True,  # Ignore MCP servers on the host machine.
        max_turns=MAX_TURNS,
        max_budget_usd=MAX_BUDGET_USD,
        cwd=workdir,
    )


async def run(task: str) -> int:
    instructions = load_instructions(skill_path())
    result: ResultMessage | None = None
    with tempfile.TemporaryDirectory() as workdir:
        async for message in query(
            prompt=task, options=build_options(instructions, workdir)
        ):
            if isinstance(message, ResultMessage):
                result = message

    if result is None:
        log.error("finished without a result")
        return 1
    # Log run details only. Never log the task or the result text.
    log.info(
        "status=%s turns=%s cost_usd=%s",
        result.subtype,
        result.num_turns,
        result.total_cost_usd,
    )
    if result.is_error or result.subtype != "success":
        return 1
    print(result.result or "")
    return 0


def main() -> int:
    logging.basicConfig(level=logging.INFO, stream=sys.stderr)
    task = " ".join(sys.argv[1:]).strip()
    if not task and not sys.stdin.isatty():
        task = sys.stdin.read().strip()
    if not task:
        print("Usage: main.py <task>", file=sys.stderr)
        return 2
    try:
        return asyncio.run(run(task))
    except Exception as error:
        # The message may contain user data, so log only the error type.
        log.error("failed: %s", type(error).__name__)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
