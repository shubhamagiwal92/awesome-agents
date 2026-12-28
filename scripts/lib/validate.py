"""Check the rules that Claude Code's own validator does not know about."""

import json
import re
import subprocess
import sys
from urllib.parse import urlsplit

from common import CATEGORIES, ROOT, valid_name

README_HEADINGS = ("## What it reads", "## What it can change", "## Where data goes")
VERSION = re.compile(r"\d+\.\d+\.\d+([-+][0-9A-Za-z.+-]+)?")
REFERENCE = re.compile(r"\$\{[A-Za-z_][A-Za-z0-9_]*\}")
SECRET_NAME = re.compile(r"key|token|secret|passw|auth|credential|cookie", re.I)
SKIP_DIRS = {".venv", "__pycache__", ".pytest_cache"}

errors = []


def error(path, message):
    shown = path.relative_to(ROOT) if path.is_absolute() else path
    errors.append(f"{shown}: {message}")


def read_json(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as problem:
        error(path, f"can't be read as JSON ({type(problem).__name__})")
        return {}
    if not isinstance(data, dict):
        error(path, "must be a JSON object")
        return {}
    return data


def frontmatter(path):
    """Read top-level keys. Block lists become comma-separated strings."""
    if not path.is_file():
        error(path, "is missing")
        return {}
    match = re.match(r"---\n(.*?)\n---\n", path.read_text(encoding="utf-8"), re.S)
    if not match:
        error(path, "must start with frontmatter between --- lines")
        return {}
    fields, key = {}, None
    for line in match.group(1).splitlines():
        if top := re.match(r"([A-Za-z][\w-]*):(.*)", line):
            key = top.group(1)
            if key in fields:
                error(path, f"has {key} more than once")
            fields[key] = top.group(2).strip()
        elif key and (item := re.match(r"\s*-\s+(.+)", line)):
            fields[key] = ", ".join(filter(None, [fields[key], item.group(1).strip()]))
        elif key and line.strip():
            fields[key] = f"{fields[key]} {line.strip()}".strip()
    return {name: value.strip("\"'") for name, value in fields.items()}


def check_catalog():
    path = ROOT / ".claude-plugin" / "marketplace.json"
    names = []
    for entry in read_json(path).get("plugins", []):
        name = entry.get("name", "")
        names.append(name)
        if not valid_name(name):
            error(path, f"{name!r} is not a valid name")
        if entry.get("source") != f"./plugins/{name}":
            error(path, f"{name}: source must be ./plugins/{name}")
        if entry.get("category") not in CATEGORIES:
            error(path, f"{name}: category must be one of {', '.join(CATEGORIES)}")
        if not entry.get("description"):
            error(path, f"{name}: description is missing")
    folders = {p.name for p in (ROOT / "plugins").iterdir() if p.is_dir()}
    for name in sorted({n for n in names if names.count(n) > 1}):
        error(path, f"{name} is listed more than once")
    for name in sorted(folders - set(names)):
        error(path, f"plugins/{name} is not in the catalog")
    for name in sorted(set(names) - folders):
        error(path, f"{name} has no folder in plugins/")


def check_connections(path):
    servers = read_json(path).get("mcpServers")
    if not isinstance(servers, dict):
        error(path, "must have an mcpServers object")
        return
    for name, server in servers.items():
        if not isinstance(server, dict):
            error(path, f"{name}: must be an object")
            continue
        if url := server.get("url"):
            parts = urlsplit(url)
            local = parts.hostname in ("localhost", "127.0.0.1", "::1")
            if parts.scheme != "https" and not (parts.scheme == "http" and local):
                error(path, f"{name}: url must use https")
            if parts.username or parts.password:
                error(path, f"{name}: url must not contain credentials")
        for field in ("env", "headers"):
            for key, value in server.get(field, {}).items():
                if SECRET_NAME.search(key) and not REFERENCE.search(str(value)):
                    error(path, f"{name}: {field}.{key} must use ${{VAR_NAME}}, not a real value")
        args = [str(arg) for arg in server.get("args", [])]
        if any("@latest" in arg for arg in args):
            error(path, f"{name}: must not use @latest")
        if str(server.get("command", "")).rsplit("/", 1)[-1] in ("npx", "uvx"):
            packages = [arg for arg in args if not arg.startswith("-")]
            pinned = packages and re.search(r"(?:@|==)(.+)$", packages[0][1:])
            if not pinned or not VERSION.fullmatch(pinned.group(1)):
                error(path, f"{name}: pin the package to an exact version, such as package@1.2.3")


def check_plugin(folder):
    name = folder.name
    manifest_path = folder / ".claude-plugin" / "plugin.json"
    manifest = read_json(manifest_path)
    if manifest.get("name") != name:
        error(manifest_path, f"name must be {name}")
    if not VERSION.fullmatch(str(manifest.get("version", ""))):
        error(manifest_path, "version must look like 1.2.3")
    for field, place in (("mcpServers", ".mcp.json"), ("hooks", "hooks/hooks.json")):
        if field in manifest:
            error(manifest_path, f"put {field} in {place} so reviewers can find it")

    skills = {p.name for p in (folder / "skills").glob("*") if p.is_dir()}
    for skill in sorted(skills | {name}):
        path = folder / "skills" / skill / "SKILL.md"
        fields = frontmatter(path)
        if fields and (fields.get("name") != skill or not valid_name(skill)):
            error(path, "name must be valid and match its folder")
        if fields and not 1 <= len(fields.get("description", "")) <= 1024:
            error(path, "description must be 1 to 1024 characters")

    agents = sorted((folder / "agents").rglob("*.md"))
    if folder / "agents" / f"{name}.md" not in agents:
        error(folder / "agents" / f"{name}.md", "is missing")
    for path in agents:
        tools = frontmatter(path).get("tools", "").strip("[] ")
        if not tools:
            error(path, "must list its tools, or it gets access to all of them")
        elif "*" in tools:
            error(path, "must name each tool instead of using *")

    if (folder / ".mcp.json").exists():
        check_connections(folder / ".mcp.json")

    readme = folder / "README.md"
    lines = readme.read_text(encoding="utf-8").splitlines() if readme.is_file() else []
    for heading in README_HEADINGS:
        if heading not in lines:
            error(readme, f"needs a '{heading}' section")


def check_app(folder):
    if not (ROOT / "plugins" / folder.name).is_dir():
        error(folder, "needs a plugin with the same name")
    for name in ("pyproject.toml", "uv.lock", "README.md", ".env.example"):
        if not (folder / name).is_file():
            error(folder / name, "is missing")
    example = folder / ".env.example"
    for line in example.read_text(encoding="utf-8").splitlines() if example.is_file() else []:
        if not line.startswith("#") and SECRET_NAME.search(line.partition("=")[0]) and line.partition("=")[2].strip():
            error(example, f"{line.partition('=')[0]} must be left empty")


def check_files(folder):
    for path in folder.rglob("*"):
        if SKIP_DIRS & set(path.relative_to(folder).parts):
            continue
        if path.is_symlink():
            error(path, "symbolic links are not allowed")
        elif path.is_file():
            try:
                text = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            if re.search(r"\bTODO\b|__NAME__|__DESCRIPTION__", text):
                error(path, "still has a TODO or template placeholder")


def check_env_files():
    tracked = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, text=True, check=True)
    for name in filter(None, tracked.stdout.split("\0")):
        file = name.rsplit("/", 1)[-1]
        if file.startswith(".env") and file != ".env.example":
            errors.append(f"{name}: must not be committed")


def main():
    check_catalog()
    for kind, check in (("plugins", check_plugin), ("apps", check_app)):
        for folder in sorted(p for p in (ROOT / kind).iterdir() if p.is_dir()):
            check(folder)
            check_files(folder)
    check_env_files()
    for message in errors:
        print(f"ERROR: {message}", file=sys.stderr)
    print(f"Repo rules: {len(errors)} problem(s) found")
    return bool(errors)


if __name__ == "__main__":
    sys.exit(main())
