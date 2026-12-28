"""Run the real scripts against a temporary copy of the repo."""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class ScriptsTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name).resolve() / "repo"
        self.project = Path(temp.name).resolve() / "project"
        self.project.mkdir()
        for name in ("scripts", "templates"):
            shutil.copytree(ROOT / name, self.repo / name, ignore=shutil.ignore_patterns("__pycache__"))
        for name in ("plugins", "apps", ".claude-plugin"):
            (self.repo / name).mkdir()
        self.catalog = self.repo / ".claude-plugin" / "marketplace.json"
        self.catalog.write_text('{"name": "test", "plugins": []}')
        subprocess.run(["git", "init", "-q"], cwd=self.repo, check=True)
        self.plugin = self.repo / "plugins" / "demo"

    def run_script(self, script, *args, answers=""):
        return subprocess.run(
            [sys.executable, str(self.repo / "scripts" / "lib" / script), *map(str, args)],
            input=answers, capture_output=True, text=True)

    def create(self):
        """Create an agent and fill in its TODOs."""
        made = self.run_script("new_agent.py", "demo", "--description", 'Say "hi": a test')
        self.assertEqual(made.returncode, 0, made.stderr)
        for path in self.plugin.rglob("*.md"):
            path.write_text(path.read_text().replace("TODO", "Done"))

    def connect(self, **server):
        (self.plugin / ".mcp.json").write_text(json.dumps({"mcpServers": {"demo": server}}))

    def install(self, *args, answers=""):
        return self.run_script("install.py", "demo", "--dir", self.project, *args, answers=answers)

    def assert_invalid(self, message):
        result = self.run_script("validate.py")
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn(message, result.stderr)

    def test_empty_repo_is_valid(self):
        self.assertEqual(self.run_script("validate.py").returncode, 0)

    def test_new_agent_is_valid_once_filled_in(self):
        self.create()
        result = self.run_script("validate.py")
        self.assertEqual(result.returncode, 0, result.stderr)
        entry = json.loads(self.catalog.read_text())["plugins"][0]
        self.assertEqual(entry["description"], 'Say "hi": a test')

    def test_unfinished_agent_is_invalid(self):
        self.run_script("new_agent.py", "demo")
        self.assert_invalid("still has a TODO")

    def test_bad_or_duplicate_names_are_rejected(self):
        for name in ("../evil", "Upper", "a--b", "-a"):
            self.assertNotEqual(self.run_script("new_agent.py", "--", name).returncode, 0, name)
        self.create()
        self.assertNotEqual(self.run_script("new_agent.py", "demo").returncode, 0)

    def test_agent_must_list_tools(self):
        self.create()
        agent = self.plugin / "agents" / "demo.md"
        original = agent.read_text()
        agent.write_text(original.replace("tools: Read, Grep, Glob, Skill\n", ""))
        self.assert_invalid("must list its tools")
        agent.write_text(original.replace("Read, Grep, Glob, Skill", '"*"'))
        self.assert_invalid("instead of using *")

    def test_unsafe_connections_are_rejected(self):
        self.create()
        self.connect(command="npx", args=["-y", "@scope/server"])
        self.assert_invalid("exact version")
        self.connect(command="npx", args=["-y", "@scope/server@latest"])
        self.assert_invalid("@latest")
        self.connect(type="http", url="http://example.com")
        self.assert_invalid("https")
        self.connect(command="npx", args=["-y", "@scope/server@1.2.3"], env={"API_KEY": "abc"})
        self.assert_invalid("not a real value")
        self.connect(command="npx", args=["-y", "@scope/server@1.2.3"], env={"API_KEY": "${API_KEY}"})
        self.assertEqual(self.run_script("validate.py").returncode, 0)

    def test_unlisted_plugin_and_symlink_are_rejected(self):
        self.create()
        (self.plugin / "link").symlink_to("/etc/hosts")
        self.assert_invalid("symbolic links")
        self.catalog.write_text('{"name": "test", "plugins": []}')
        self.assert_invalid("not in the catalog")

    def test_install_asks_first(self):
        self.create()
        self.assertNotEqual(self.install("--target", "cursor", answers="n\n").returncode, 0)
        self.assertEqual(list(self.project.iterdir()), [])
        self.assertEqual(self.install("--target", "cursor", answers="y\n").returncode, 0)
        self.assertTrue((self.project / ".cursor/skills/demo/SKILL.md").is_file())

    def test_install_does_not_overwrite_without_force(self):
        self.create()
        self.install("--target", "copilot", "--yes")
        skill = self.project / ".github/skills/demo/SKILL.md"
        skill.write_text("mine")
        self.assertNotEqual(self.install("--target", "copilot", "--yes").returncode, 0)
        self.assertEqual(skill.read_text(), "mine")
        self.assertEqual(self.install("--target", "copilot", "--yes", "--force").returncode, 0)
        self.assertNotEqual(skill.read_text(), "mine")

    def test_connections_need_their_own_approval(self):
        self.create()
        self.connect(type="http", url="https://example.com", headers={"Authorization": "Bearer ${MY_TOKEN}"})
        config = self.project / ".vscode/mcp.json"
        config.parent.mkdir()
        config.write_text('{"servers": {"other": {}}}')
        self.install("--target", "copilot", "--yes")
        self.assertNotIn("demo", config.read_text())
        self.install("--target", "copilot", "--yes", "--with-mcp")
        servers = json.loads(config.read_text())["servers"]
        self.assertEqual(servers["demo"]["headers"]["Authorization"], "Bearer ${env:MY_TOKEN}")
        self.assertIn("other", servers)

    def test_install_refuses_to_follow_links_out_of_the_project(self):
        self.create()
        outside = self.project.parent / "outside"
        outside.mkdir()
        (self.project / ".cursor").symlink_to(outside)
        self.assertNotEqual(self.install("--target", "cursor", "--yes").returncode, 0)
        self.assertEqual(list(outside.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
