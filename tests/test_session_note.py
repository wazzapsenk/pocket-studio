import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[1] / "plugins" / "pocket-studio"
SCRIPT = PLUGIN / "scripts" / "session_note.py"
HOOKS = PLUGIN / "hooks" / "hooks.json"


def run(env_extra=None):
    env = dict(os.environ, **(env_extra or {}))
    return subprocess.run([sys.executable, str(SCRIPT)], capture_output=True, env=env)


class SessionNoteTest(unittest.TestCase):
    def note(self, env_extra=None):
        p = run(env_extra)
        self.assertEqual(p.returncode, 0, p.stderr)
        out = json.loads(p.stdout.decode("ascii"))["hookSpecificOutput"]
        self.assertEqual(out["hookEventName"], "SessionStart")
        return out["additionalContext"]

    def test_note_content(self):
        n = self.note()
        self.assertIn("pocket-studio:producer", n)
        self.assertIn("show the board", n)
        self.assertIn("command", n)
        self.assertIn("ignore", n)
        self.assertIn("that wins over this note", n)
        self.assertLessEqual(len(n.splitlines()), 10)

    def test_cp1252_console(self):
        self.assertIn("show the board", self.note({"PYTHONIOENCODING": "cp1252"}))

    def test_hooks_json(self):
        hooks = json.loads(HOOKS.read_text(encoding="utf-8"))["hooks"]
        entry = hooks["SessionStart"][0]
        self.assertEqual(entry["matcher"], "startup|resume|clear|compact")
        h = entry["hooks"][0]
        self.assertEqual(h["command"], 'python "${CLAUDE_PLUGIN_ROOT}/scripts/session_note.py"')
        self.assertEqual(h["timeout"], 10)
        pre = hooks["PreToolUse"][0]
        self.assertEqual(pre["matcher"], "Bash|PowerShell|mcp__.*")
        self.assertEqual(pre["hooks"][0]["command"], 'python "${CLAUDE_PLUGIN_ROOT}/scripts/guard.py"')


if __name__ == "__main__":
    unittest.main()
