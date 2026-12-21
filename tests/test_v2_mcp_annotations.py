#!/usr/bin/env python3
"""MCP tool annotations (4 explicit boolean hints) and per-tool coverage."""

import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "skills" / "antigravity-quota-radar" / "scripts"))
sys.path.insert(0, str(REPO_ROOT / "plugin" / "bin"))

import mcp_server  # noqa: E402

EXPECTED_TOOLS = {
    "open_quota_radar",
    "get_quota_status",
    "reset_quota_baseline",
    "estimate_task_tokens",
    "scan_junk_reads",
    "check_cache_ttl",
    "get_quota_autopsy",
    "run_doctor",
}
HINTS = ("readOnlyHint", "destructiveHint", "idempotentHint", "openWorldHint")


class TestMcpAnnotations(unittest.TestCase):
    def test_tool_list_is_exactly_the_documented_eight(self):
        names = {t["name"] for t in mcp_server.TOOLS}
        self.assertEqual(names, EXPECTED_TOOLS)

    def test_every_tool_has_four_explicit_boolean_hints(self):
        for tool in mcp_server.TOOLS:
            ann = tool.get("annotations")
            self.assertIsInstance(ann, dict, tool["name"])
            for hint in HINTS:
                self.assertIn(hint, ann, f"{tool['name']} missing {hint}")
                self.assertIsInstance(ann[hint], bool, f"{tool['name']}.{hint}")

    def test_pure_tools_are_declared_read_only_and_non_destructive(self):
        by_name = {t["name"]: t["annotations"] for t in mcp_server.TOOLS}
        for name in ("estimate_task_tokens", "scan_junk_reads", "check_cache_ttl", "get_quota_autopsy"):
            self.assertTrue(by_name[name]["readOnlyHint"], name)
            self.assertFalse(by_name[name]["destructiveHint"], name)
            self.assertFalse(by_name[name]["openWorldHint"], name)

    def test_no_tool_is_destructive_and_agy_tools_are_open_world(self):
        by_name = {t["name"]: t["annotations"] for t in mcp_server.TOOLS}
        for name, ann in by_name.items():
            self.assertFalse(ann["destructiveHint"], name)
        for name in ("get_quota_status", "open_quota_radar", "run_doctor"):
            self.assertTrue(by_name[name]["openWorldHint"], name)

    def test_pure_tools_actually_run(self):
        res = mcp_server.handle_tool_call("estimate_task_tokens", {"text": "hello world", "subagents": 1, "turns": 2})
        self.assertFalse(res["isError"])
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "yarn.lock").write_text("x\n" * 10, encoding="utf-8")
            res = mcp_server.handle_tool_call("scan_junk_reads", {"paths": [tmp]})
            self.assertFalse(res["isError"])
            self.assertEqual(res["structuredContent"]["flagged_count"], 1)
        res = mcp_server.handle_tool_call("check_cache_ttl", {"idle_seconds": 260, "context_tokens": 100000})
        self.assertEqual(res["structuredContent"]["state"], "EXPIRING")
        fixture = REPO_ROOT / "tests" / "fixtures" / "sample_sessions.jsonl"
        res = mcp_server.handle_tool_call("get_quota_autopsy", {"sessions_path": str(fixture)})
        self.assertEqual(res["structuredContent"]["autopsy"]["session_count"], 4)


if __name__ == "__main__":
    unittest.main()
