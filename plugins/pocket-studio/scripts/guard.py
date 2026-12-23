#!/usr/bin/env python3
"""PreToolUse guard for the studio's safety gates (protocol §4).

Reads the hook JSON on stdin and prints a permission decision. It works only in game projects (scope.py) and for the
studio's own subagents; in any other folder it stays silent:
- deny: git history writes from pocket-studio subagents (only the producer commits)
- ask:  irreversible or paid actions (push, Steam set-live/apply, live scheduling, paid generation) and commands
        that wipe work (recursive delete of project folders, git reset --hard, git clean -f, git checkout -- .)
        The design is "ask, never block": in modes that don't show prompts (auto/bypass) the ask
        passes through, and the protocol makes roles ask the owner in chat first.
Anything else: no output (normal permission flow).
"""
import contextlib
import json
import os
import re
import sys
import time
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parent))
from scope import in_game_project  # noqa: E402


def at_command(body: str) -> str:
    """Match `body` only where a command starts (line start or after ; & | ( ), allowing
    VAR=value prefixes, `timeout N` / `time` / `nice` wrappers and `git -C <dir>`; not inside echo'd text."""
    return (r"(?:^|[;&|(\n])\s*(?:\w+=\S*\s+)*(?:(?:timeout\s+\S+|time|nice)\s+)*"
            + body.replace(r"git\s+", r"git(?:\s+-C\s+(?:\"[^\"]*\"|'[^']*'|\S+))?\s+"))


ASK_BASH = [
    (at_command(r"git\s+push\b"), "git push publishes commits"),
    (at_command(r"steamcmd\b"), "steamcmd can upload builds to Steam"),
    (at_command(r"gh\s+release\s+create\b"), "creates a public GitHub release"),
    (at_command(r"gh\s+pr\s+merge\b"), "merges a pull request"),
    (at_command(r"(?:npm\s+publish|twine\s+upload|uv\s+publish|dotnet\s+nuget\s+push)\b"), "publishes a package"),
    (at_command(r"git\s+(?:reset\s+(?:\S+\s+)*--hard|clean\s+(?:\S+\s+)*-[a-zA-Z]*f|checkout\s+(?:--\s+)?\.(?:\s|$)|restore\s+(?:--\s+)?\.(?:\s|$))"),
     "throws away uncommitted work"),
]
# Recursive deletes of what a game can't be rebuilt from. Library, Temp, Logs and Builds are safe to delete.
PRECIOUS = re.compile(r"(?:^|[\\/])(?:Assets|ProjectSettings|Packages|Docs|\.git|\.studio)[\\/]?\*?$|^(?:\.{1,2}|\*|~|/|[A-Za-z]:)[\\/]?\*?$", re.I)
DELETE = re.compile(at_command(r"(rm|rmdir|rd|del|erase|ri|remove-item)\b([^;&|\n]*)"), re.I)
RECURSIVE = re.compile(r"(?:^|\s)(?:-[a-z]*r[a-z]*|--recursive|/s)(?=\s|$)", re.I)


def wipes_project(cmd: str) -> bool:
    for m in DELETE.finditer(cmd):
        args = m.group(2)
        if RECURSIVE.search(args) and any(PRECIOUS.search(a.strip("\"',")) for a in re.findall(r"\"[^\"]*\"|'[^']*'|[^\s,]+", args)):
            return True
    return False


DENY_BASH_SUBAGENT = (at_command(r"git\s+(?:commit|push|reset\s+--hard|rebase|merge|checkout\s+-B|branch\s+-D|tag)\b")
                      # best-effort: a determined subagent can bypass this regex; the protocol rule (only the main session records approvals, after the owner's yes) is the real control.
                      # only the main session records the owner's yes: `studio[.cmd] batch approve|clear`, `python .../studio.py batch ...`
                      + "|" + at_command(r"(?:(?:python3?|py)(?:\.exe)?\s+(?:-\S+\s+)*)?[\"']?\S*studio(?:\.py|\.cmd|\.exe)?[\"']?\s+batch\s+(?:approve|clear)\b"))
HOME = Path(os.environ.get("POCKET_STUDIO_HOME") or Path.home() / ".pocket-studio")
# Batch approvals: the owner says yes once to a plan in chat, the main session records it, and paid calls
# inside it pass without a prompt. Anything uncertain (missing/corrupt file, expired, wrong gate) still asks.
APPROVALS = Path(os.environ.get("POCKET_STUDIO_APPROVALS") or HOME / "approvals.json")
BATCH_GATES = ("picsart", "tripo", "elevenlabs", "generate_3d")
ASK_TOOLS = [
    (r"^mcp__steamworks__set_build_live$", "sets a Steam branch live", None),
    (r"^mcp__metricool__(createScheduledPost|updateScheduledPost)$", "schedules a live social post", None),
    (r"generate_3d$", "3D generation can spend credits", "generate_3d"),
    (r"^mcp__[^_]+.*picsart_(generate|image_)", "Picsart generation spends credits", "picsart"),
    (r"^mcp__.+__tripo_(text_to_model|image_to_model|multiview_to_model|generate_multiview_images|rig_model"
     r"|retarget_model|text_to_motion|texture_model|generate_pbr|remesh_model|smart_low_poly_model|segment_model"
     r"|complete_model|texture_upscale|upscale_image|split_image|uv_unwrap)$", "Tripo generation spends credits", "tripo"),
    # ElevenLabs connector prefix varies per machine (UUID, claude_ai_..., plugin_...), so match the tool part only.
    (r"^mcp__.+__creative_(generate_|edit_image|design_voice|transcribe_audio|run_app|run_flow_nodes)", "ElevenLabs generation spends credits", "elevenlabs"),
]


def _load(path):
    try:
        batches = json.loads(path.read_text(encoding="utf-8"))["batches"]
        return [b for b in batches if isinstance(b, dict)] if isinstance(batches, list) else []
    except (OSError, ValueError, KeyError, TypeError):
        return []


def _live(b, now):
    try:
        return b["remaining"] > 0 and b["expires"] > now
    except (KeyError, TypeError):
        return False


def _save(path, batches):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps({"batches": batches}, indent=2), encoding="utf-8")
    os.replace(tmp, path)


LOCK_WAIT, LOCK_STALE = 2.0, 5.0  # seconds: give up after LOCK_WAIT; a lock older than LOCK_STALE is a dead holder's


@contextlib.contextmanager
def _locked(path):
    """Exclusive lock around a load-modify-save of the approvals file (parallel hooks would double-spend)."""
    lock = path.with_name(path.name + ".lock")
    path.parent.mkdir(parents=True, exist_ok=True)
    deadline = time.monotonic() + LOCK_WAIT
    while True:
        try:
            os.close(os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
            break
        except (FileExistsError, PermissionError):  # Windows: PermissionError while the old lock is being deleted
            try:
                if time.time() - lock.stat().st_mtime > LOCK_STALE:
                    lock.unlink()
                    continue
            except OSError:
                pass
            if time.monotonic() >= deadline:
                raise TimeoutError(f"the approvals file is busy (lock {lock}); try again in a few seconds")
            time.sleep(0.05)
    try:
        yield
    finally:
        try:
            lock.unlink()
        except OSError:
            pass


def approve_batch(gate, count, hours=12, note="", path=None, now=None):
    if gate not in BATCH_GATES:
        raise ValueError(f"gate must be one of {BATCH_GATES}")
    if isinstance(count, bool) or not isinstance(count, int):
        raise ValueError("count must be an integer")
    if isinstance(hours, bool) or not isinstance(hours, (int, float)):
        raise ValueError("hours must be a number")
    if not 1 <= count <= 500:
        raise ValueError("count must be 1..500")
    if not 0 < hours <= 72:
        raise ValueError("hours must be >0 and <=72")
    path = path or APPROVALS
    now = time.time() if now is None else now
    batch = {"gate": gate, "remaining": int(count), "expires": now + hours * 3600, "note": note}
    # shortcut: a holder stuck past LOCK_STALE loses its lock to the next caller; fine for sub-second hook writes, revisit if writes ever get slow.
    with _locked(path):
        _save(path, [b for b in _load(path) if _live(b, now)] + [batch])
    return batch


def take_batch(gate, path=None, now=None):
    path = path or APPROVALS
    now = time.time() if now is None else now
    try:
        with _locked(path):
            batches = [b for b in _load(path) if _live(b, now)]
            for b in batches:  # a live batch always has a numeric remaining and a gate string or None
                if b.get("gate") == gate:
                    b["remaining"] -= 1
                    _save(path, [x for x in batches if x["remaining"] > 0])
                    return True
    except OSError:
        return False  # could not lock or record the use: ask instead
    return False


def list_batches(path=None, now=None):
    now = time.time() if now is None else now
    return [b for b in _load(path or APPROVALS) if _live(b, now)]


def clear_batches(path=None):
    path = path or APPROVALS
    with _locked(path):
        n = len(_load(path))
        _save(path, [])
    return n


def decide(event: dict):
    """Return (decision, reason) or None. decision is "deny" or "ask"."""
    tool = event.get("tool_name", "")
    data = event.get("tool_input") or {}
    agent = event.get("agent_type") or ""
    if not agent.startswith("pocket-studio:") and "cwd" in event and not in_game_project(event["cwd"]):
        return None
    if tool in ("Bash", "PowerShell"):
        cmd = data.get("command", "")
        if agent.startswith("pocket-studio:") and re.search(DENY_BASH_SUBAGENT, cmd):
            return "deny", f"{agent} may not write git history or record batch approvals; only the producer/main session does (studio protocol §4)."
        if wipes_project(cmd):
            return "ask", "Studio gate: deletes a project folder with everything in it. Needs the owner's explicit yes."
        for pattern, why in ASK_BASH:
            if re.search(pattern, cmd):
                return "ask", f"Studio gate: {why}. Needs the owner's explicit yes."
        return None
    if tool == "mcp__steamworks__apply" and data.get("user_confirmed") is True:
        return "ask", "Studio gate: steamworks apply with user_confirmed=true writes to Steamworks."
    for pattern, why, gate in ASK_TOOLS:
        if re.search(pattern, tool):
            try:
                if gate and take_batch(gate):
                    return None
            except Exception:  # fail closed: any batch trouble means ask, never crash, never allow
                pass
            return "ask", f"Studio gate: {why}. Needs the owner's explicit yes."
    return None


def main():
    try:
        event = json.load(sys.stdin)
    except ValueError:
        return 0  # never block on malformed input
    result = decide(event)
    if result:
        decision, reason = result
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                                 "permissionDecision": decision,
                                                 "permissionDecisionReason": reason}}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
