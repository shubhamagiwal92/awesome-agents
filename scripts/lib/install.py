import argparse
import json
import re
import sys
from pathlib import Path

from common import ROOT, valid_name

# skills folder, MCP config file, key that holds the servers
TARGETS = {
    "cursor": (".cursor/skills", ".cursor/mcp.json", "mcpServers"),
    "copilot": (".github/skills", ".vscode/mcp.json", "servers"),
}


def fail(message):
    sys.exit(f"ERROR: {message}")


def confirm(question):
    try:
        return input(f"{question} [y/N] ").strip().lower() in ("y", "yes")
    except EOFError:
        return False


def plan_skills(plugin, destination):
    """Map each destination file to its new content."""
    files = {}
    for source in sorted((plugin / "skills").rglob("*")):
        if source.is_symlink():
            fail(f"refusing to install a symbolic link: {source}")
        if source.is_file():
            files[destination / source.relative_to(plugin / "skills")] = source
    if not files:
        fail(f"{plugin.name} has no skills to install")
    return files


def convert_servers(servers):
    """Rewrite Claude Code's ${VAR} as ${env:VAR}, which the other editors use."""
    text = json.dumps(servers)
    unsupported = [ref for ref in re.findall(r"\$\{([^}]*)\}", text)
                   if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", ref) or ref.startswith("CLAUDE_")]
    if unsupported:
        fail(f"these MCP settings only work in Claude Code: {', '.join(unsupported)}. Nothing was written")
    return json.loads(re.sub(r"\$\{([^}]*)\}", r"${env:\1}", text))


def plan_connections(plugin, path, key):
    """Return the merged config and the names of servers to add."""
    source = plugin / ".mcp.json"
    if not source.exists():
        return None, {}
    servers = convert_servers(json.loads(source.read_text(encoding="utf-8"))["mcpServers"])
    config = {}
    if path.exists():
        try:
            config = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            fail(f"{path} is not plain JSON, so it can't be updated safely. Nothing was written")
    existing = config.setdefault(key, {})
    for name, server in servers.items():
        if name in existing and existing[name] != server:
            fail(f"{path} already has a different server named {name}. Nothing was written")
    new = {name: server for name, server in servers.items() if name not in existing}
    existing.update(new)
    return config, new


def main():
    parser = argparse.ArgumentParser(
        prog="install.sh", description="Install an agent into a Cursor or Copilot project.")
    parser.add_argument("name")
    parser.add_argument("--target", choices=TARGETS, required=True)
    parser.add_argument("--dir", type=Path, required=True, help="the project to install into")
    parser.add_argument("--force", action="store_true", help="replace files that differ")
    parser.add_argument("--yes", action="store_true", help="write skill files without asking")
    parser.add_argument("--with-mcp", action="store_true", help="add external connections without asking")
    args = parser.parse_args()

    plugin = ROOT / "plugins" / args.name
    if not valid_name(args.name) or not plugin.is_dir():
        fail(f"there is no agent named {args.name}")
    if not args.dir.is_dir():
        fail(f"{args.dir} is not a folder")
    project = args.dir.resolve()
    skills_dir, mcp_file, key = TARGETS[args.target]

    files = plan_skills(plugin, project / skills_dir)
    mcp_path = project / mcp_file
    for path in [*files, mcp_path]:
        if not path.resolve().is_relative_to(project):
            fail(f"{path} leads outside the project through a symbolic link")
    config, servers = plan_connections(plugin, mcp_path, key)

    pending, changed = {}, []
    for path, source in files.items():
        if path.is_file() and path.read_bytes() == source.read_bytes():
            continue
        if path.exists():
            changed.append(path)
        pending[path] = source
    if changed and not args.force:
        listing = "\n".join(f"  {path}" for path in changed)
        fail(f"these files already exist and differ. Use --force to replace them:\n{listing}")

    if pending:
        print("Files to write:")
        for path in pending:
            print(f"  {'replace' if path in changed else 'create '} {path}")
        if not args.yes and not confirm("Write these files?"):
            sys.exit("Cancelled. Nothing was written")
        for path, source in pending.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(source.read_bytes())
            path.chmod(source.stat().st_mode & 0o777)
    else:
        print("Skill files are already up to date")

    if servers:
        print(f"\nExternal connections to add to {mcp_path}:")
        print(json.dumps(servers, indent=2))
        print("These can run programs on your machine or send data to another service.")
        if args.with_mcp or confirm("Add them?"):
            mcp_path.parent.mkdir(parents=True, exist_ok=True)
            mcp_path.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
        else:
            print("Skipped. The agent may not work fully without them")

    print(f"\nDone. {args.target} does not enforce this agent's Claude Code tool list,")
    print("so use credentials with only the access it needs.")


if __name__ == "__main__":
    main()
