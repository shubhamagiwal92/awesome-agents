import argparse
import json
import shutil
import subprocess
import sys

from common import CATEGORIES, ROOT, valid_name


def copy_template(kind, target, values):
    shutil.copytree(ROOT / "templates" / kind, target)
    # Rename the deepest paths first so parent renames don't break them.
    for path in sorted(target.rglob("*__NAME__*"), key=lambda p: -len(p.parts)):
        path.rename(path.with_name(path.name.replace("__NAME__", values["__NAME__"])))
    for path in target.rglob("*"):
        if path.is_file():
            text = path.read_text(encoding="utf-8")
            for key, value in values.items():
                text = text.replace(key, value)
            path.write_text(text, encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(prog="new-agent.sh", description="Create an agent from the templates.")
    parser.add_argument("name", help="lowercase letters, numbers and hyphens")
    parser.add_argument("--description", default="TODO: say what it does and when to use it")
    parser.add_argument("--category", choices=CATEGORIES, default="both")
    parser.add_argument("--app", action="store_true",
                        help="also create a standalone app; works for an existing agent too")
    args = parser.parse_args()

    if not valid_name(args.name):
        parser.error("name must be up to 64 lowercase letters, numbers and single hyphens")
    description = args.description.strip()
    if not description or len(description) > 1024 or not description.isprintable():
        parser.error("description must be one line of 1 to 1024 characters")

    plugin = ROOT / "plugins" / args.name
    app = ROOT / "apps" / args.name
    if plugin.exists() and not args.app:
        parser.error(f"plugins/{args.name} already exists")
    if args.app and app.exists():
        parser.error(f"apps/{args.name} already exists")

    if not plugin.exists():
        # A JSON string is also a valid YAML string, so it is safe in both formats.
        quoted = json.dumps(description, ensure_ascii=False)
        copy_template("plugin", plugin, {
            "description: __DESCRIPTION__": f"description: {quoted}",
            '"__DESCRIPTION__"': quoted,
            "__NAME__": args.name,
            "__DESCRIPTION__": description,
        })
        catalog_path = ROOT / ".claude-plugin" / "marketplace.json"
        catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
        catalog["plugins"].append({
            "name": args.name,
            "source": f"./plugins/{args.name}",
            "description": description,
            "category": args.category,
        })
        catalog["plugins"].sort(key=lambda entry: entry["name"])
        catalog_path.write_text(json.dumps(catalog, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Created plugins/{args.name} and added it to the catalog")

    if args.app:
        copy_template("app", app, {"__NAME__": args.name})
        print(f"Created apps/{args.name}")
        locked = shutil.which("uv") and subprocess.run(["uv", "lock", "--quiet"], cwd=app).returncode == 0
        if not locked:
            print(f"WARNING: run `uv lock` in apps/{args.name} before you commit", file=sys.stderr)

    print("Next: replace every TODO, then run ./scripts/validate.sh")


if __name__ == "__main__":
    main()
