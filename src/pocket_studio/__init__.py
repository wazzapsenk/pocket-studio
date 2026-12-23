"""`uvx pocket-studio install` adds the plugin to Claude Code; every other command goes to the studio CLI."""
import runpy
import shutil
import subprocess
import sys
from pathlib import Path

REPO = "wazzapsenk/pocket-studio"
PLUGIN = "pocket-studio@pocket-studio"
HELP = """usage: pocket-studio install      add the plugin to Claude Code (or update it)
       pocket-studio <command>    run a studio command: setup, board, job, lint, ... (`pocket-studio --help` lists them)"""


def install() -> int:
    claude = shutil.which("claude")
    if not claude:
        print("Claude Code is not installed or not on PATH: https://claude.com/claude-code\n"
              "Or run these two lines inside Claude Code:\n"
              f"  /plugin marketplace add {REPO}\n  /plugin install {PLUGIN}")
        return 1
    # add/install are no-ops when already present, so update brings an old copy to the latest version
    for args in (["marketplace", "add", REPO], ["marketplace", "update", "pocket-studio"], ["install", PLUGIN], ["update", PLUGIN]):
        code = subprocess.run([claude, "plugin", *args]).returncode
        if code:
            print(f"`claude plugin {' '.join(args)}` failed (exit {code})")
            return code
    print("\nReady. Restart Claude Code, then write your game idea in one sentence.")
    return 0


def main() -> int:
    if len(sys.argv) < 2:
        print(HELP)
        return 0
    if sys.argv[1] == "install":
        return install()
    script = Path(__file__).parent / "plugin" / "scripts" / "studio.py"
    sys.argv[0] = str(script)
    runpy.run_path(str(script), run_name="__main__")  # ends with sys.exit(code)
    return 0
