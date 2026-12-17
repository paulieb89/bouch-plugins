"""Packaging checks for the property plugin across hosts.

Run from the repository root:
    python3 -m unittest discover -s plugins/property/tests
"""
import json
import pathlib
import re
import unittest

PLUGIN = pathlib.Path(__file__).resolve().parents[1]
REPO = PLUGIN.parents[1]


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


class Manifests(unittest.TestCase):
    def setUp(self):
        self.portable = load(PLUGIN / "plugin.json")
        self.claude = load(PLUGIN / ".claude-plugin" / "plugin.json")
        self.portable_mcp = load(PLUGIN / "mcp.json")
        self.claude_mcp = load(PLUGIN / ".mcp.json")

    def test_name_and_version_agree(self):
        catalogue = load(REPO / ".claude-plugin" / "marketplace.json")
        entry = next(p for p in catalogue["plugins"] if p["name"] == "property")
        self.assertEqual(self.portable["name"], self.claude["name"])
        self.assertEqual(self.portable["version"], self.claude["version"])
        self.assertEqual(self.portable["version"], entry["version"])
        codex = load(PLUGIN / ".codex-plugin" / "plugin.json")
        self.assertEqual(codex["name"], self.portable["name"])
        self.assertEqual(codex["version"], self.portable["version"])

    def test_codex_overlay_matches_portable_interface(self):
        # ChatGPT needs the OpenAI auth block, which the Agent Plugins 1.0.0 schema keeps
        # out of mcp.json; the Codex overlay carries it in .mcp.json instead
        # (paulieb89/bouch-plugins#12, openai/codex#53658). Keep the two in step.
        codex = load(PLUGIN / ".codex-plugin" / "plugin.json")
        self.assertEqual(codex["interface"], self.portable["extensions"]["com.openai"]["interface"])
        self.assertEqual(codex["description"], self.portable["description"])
        self.assertEqual(codex["author"], self.portable["author"])
        self.assertEqual(codex["mcpServers"], "./.mcp.json")
        self.assertEqual(codex["skills"], "./skills/")

    def test_portable_manifest_has_what_chatgpt_requires(self):
        # A ChatGPT upload on 16 Dec 2026 refused manifests missing these (bouch.ai #149).
        self.assertIn("$schema", self.portable)
        self.assertIn("name", self.portable["author"])
        interface = self.portable["extensions"]["com.openai"]["interface"]
        for key in ("displayName", "shortDescription", "developerName", "category"):
            self.assertTrue(interface.get(key), key)
        self.assertNotIn("apps", self.portable["extensions"]["com.openai"],
                         ".app.json mappings are account-specific and can't be submitted publicly")

    def test_portable_and_claude_servers_match(self):
        portable = self.portable_mcp["mcpServers"]
        claude = self.claude_mcp["mcpServers"]
        self.assertEqual(set(portable), set(claude))
        for name, server in portable.items():
            self.assertEqual(server["url"], claude[name]["url"], name)
            self.assertEqual(server["type"], "streamable-http", name)
            # mcp.json follows the Agent Plugins 1.0.0 schema: a remote server has only
            # type and url (and optionally headers). The ChatGPT desktop app enforces
            # this and skips a server with extra fields.
            self.assertEqual(set(server), {"type", "url"}, name)
            # .mcp.json is the Codex/Claude file; OpenAI documents the no-auth block there.
            self.assertEqual(claude[name]["extensions"]["com.openai"]["auth"]["type"], "none", name)


class SkillReferences(unittest.TestCase):
    def test_no_three_percent_surcharge(self):
        # The additional-property surcharge is 5% from 1 April 2025.
        stale = re.compile(r"3% (additional-property|surcharge)|\+3% surcharge|the 3% surcharge")
        hits = [str(p.relative_to(PLUGIN)) for p in PLUGIN.joinpath("skills").rglob("*.md")
                if stale.search(p.read_text(encoding="utf-8"))]
        self.assertEqual(hits, [])

    def test_every_skill_has_frontmatter(self):
        for skill in PLUGIN.joinpath("skills").glob("*/SKILL.md"):
            head = skill.read_text(encoding="utf-8").split("---")[1]
            self.assertIn("name:", head, skill)
            self.assertIn("description:", head, skill)


if __name__ == "__main__":
    unittest.main()
