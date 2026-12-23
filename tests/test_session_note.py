import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[1] / "plugins" / "pocket-studio"
SCRIPT = PLUGIN / "scripts" / "session_note.py"
HOOKS = PLUGIN / "hooks" / "hooks.json"


def run(env_extra=None, files=()):
    """The hook as Claude Code starts it, in a new folder holding `files`."""
    env = dict(os.environ, **(env_extra or {}))
    with tempfile.TemporaryDirectory() as d:
        for f in files:
            (Path(d) / f).parent.mkdir(parents=True, exist_ok=True)
            (Path(d) / f).write_text("x", encoding="utf-8")
        return subprocess.run([sys.executable, str(SCRIPT)], capture_output=True, env=env,
                              input=json.dumps({"cwd": d}).encode())


class SessionNoteTest(unittest.TestCase):
    def note(self, env_extra=None):
        p = run(env_extra)
        self.assertEqual(p.returncode, 0, p.stderr)
        out = json.loads(p.stdout.decode("ascii"))["hookSpecificOutput"]
        self.assertEqual(out["hookEventName"], "SessionStart")
        return out["additionalContext"]

    def test_silent_in_other_projects(self):
        p = run(files=["package.json", "src/index.js"])
        self.assertEqual((p.returncode, p.stdout), (0, b""))
        self.assertTrue(run(files=["ProjectSettings/ProjectVersion.txt"]).stdout)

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

    @staticmethod
    def either(name):  # `python` on Windows, `python3` where that is the only name
        script = f'"${{CLAUDE_PLUGIN_ROOT}}/scripts/{name}.py"'
        return f"python {script} || python3 {script}"

    def test_hooks_json(self):
        hooks = json.loads(HOOKS.read_text(encoding="utf-8"))["hooks"]
        entry = hooks["SessionStart"][0]
        self.assertEqual(entry["matcher"], "startup|resume|clear|compact")
        h = entry["hooks"][0]
        self.assertEqual(h["command"], self.either("session_note"))
        self.assertEqual(h["timeout"], 10)
        pre = hooks["PreToolUse"][0]
        self.assertEqual(pre["matcher"], "Bash|PowerShell|mcp__.*")
        self.assertEqual(pre["hooks"][0]["command"], self.either("guard"))


if __name__ == "__main__":
    unittest.main()
