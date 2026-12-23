"""First-run setup: each probe answers "ok", "missing" or "unknown" (could not tell, e.g. offline); setup() fixes
what is missing and prints a checklist."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Callable, NamedTuple

sys.path.insert(0, str(Path(__file__).resolve().parent))  # siblings importable however this file was loaded

TIMEOUT = 15
# Not on PATH after a normal install (winget may install Unity Hub per user).
EXTRA = {"Unity Hub": [os.path.expandvars(r"%ProgramFiles%\Unity Hub\Unity Hub.exe"),
                       os.path.expandvars(r"%LOCALAPPDATA%\Programs\Unity Hub\Unity Hub.exe"),
                       # Microsoft Store install: only its app execution alias is reachable
                       os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\WindowsApps\unityhub.exe")]}
# Unity's official CLI installer (Unity's unity-cli skill); it adds %LOCALAPPDATA%\Unity\bin to the user PATH.
UNITY_CLI_INSTALL = ("$env:UNITY_CLI_CHANNEL='beta'; "
                     "irm https://public-cdn.cloud.unity3d.com/hub/prod/cli/install.ps1 | iex")


def _np():
    import newproject
    return newproject


class Env:
    """The machine as the probes see it; tests pass a subclass with fake which/run."""

    def __init__(self, config: dict | None = None, environ=None):
        if config is None:
            import studio
            config = studio.load_config(studio.CONFIG)
        self.config = config
        self.environ = os.environ if environ is None else environ
        self.ask_folder: Callable[[], str | None] | None = None  # set by setup() for the projects-folder fix

    def which(self, name: str) -> str | None:
        import studio
        return studio.which(name, EXTRA.get(name, [])) or None

    def run(self, cmd: list[str], timeout: int = TIMEOUT) -> tuple[int, str]:
        """(returncode, stdout+stderr); never waits for a credential prompt."""
        return _np().run_bounded(cmd, timeout)

    def live(self, cmd: list[str]) -> int:
        """Long or browser-opening step: output shown as it comes, no timeout, Git Credential Manager may open
        its login window. No stdin, so no tool waits on a terminal question."""
        exe = shutil.which(cmd[0]) or cmd[0]
        sys.stdout.flush()
        quiet = ("GIT_TERMINAL_PROMPT", "GCM_INTERACTIVE")
        return subprocess.run([exe, *cmd[1:]], stdin=subprocess.DEVNULL,
                              env={k: v for k, v in os.environ.items() if k not in quiet}).returncode

    def refresh_path(self) -> None:
        """Re-read PATH from the registry so tools installed a moment ago are found by this process."""
        import studio
        studio.refresh_path()

    def open_url(self, url: str) -> None:
        import webbrowser
        webbrowser.open(url)

    def save_config(self, updates: dict) -> None:
        import studio
        self.config = studio.save_config(updates)


def _tool(name: str) -> Callable[[Env], str]:
    return lambda env: "ok" if env.which(name) else "missing"


def _python(env: Env) -> str:
    # Only bare `python` counts: the plugin's guard hook runs it by name. The Microsoft Store stub is on PATH
    # but exits 9009; a Python only `py -3` reaches is fixed by _fix_python.
    return "ok" if env.which("python") and env.run(["python", "-c", "import sys"])[0] == 0 else "missing"


def _rc(*cmd: str) -> Callable[[Env], str]:
    return lambda env: "ok" if env.run(list(cmd))[0] == 0 else "missing"


def _items(data) -> list:
    """Unity CLI 1.x answers {"data": {"items": [...]}}; older ones a bare list or {"data": [...]}."""
    data = data["data"] if isinstance(data, dict) else data
    return data["items"] if isinstance(data, dict) else data


def _editor(env: Env) -> str:
    rc, out = env.run(["unity", "editors", "--installed", "--json"])
    if rc:
        return "unknown"
    data = json.loads(out)
    try:
        _np().pick_editor(_items(data), ["pc"])
    except LookupError:
        return "missing"
    return "ok"


def _projects_folder(env: Env) -> str:
    folder = env.environ.get("POCKET_STUDIO_REPOS") or env.config.get("repos")
    return "ok" if folder and Path(folder).is_dir() else "missing"


# ---------------------------------------------------------------- fixes (run only for a "missing" check)

def _winget(pkg: str, *extra: str) -> Callable[[Env], None]:
    def fix(env: Env) -> None:
        env.live(["winget", "install", "--silent", "--accept-package-agreements", "--accept-source-agreements",
                  "-e", "--id", pkg, *extra])
        env.refresh_path()
    return fix


def _fix_python(env: Env) -> None:
    """A Python that `py -3` or the per-user install path reaches goes in front of the user Path (no reinstall);
    no Python at all → winget."""
    for cmd in (["py", "-3"], [os.path.expandvars(r"%LOCALAPPDATA%\Programs\Python\Python313\python.exe")]):
        if not env.which(cmd[0]):
            continue
        rc, out = env.run([*cmd, "-c", "import sys,os;print(os.path.dirname(sys.executable))"])
        folder = out.strip().splitlines()[-1].strip() if rc == 0 and out.strip() else ""
        if folder:
            add = [folder, folder.rstrip("\\") + "\\Scripts"]
            quoted = ",".join("'" + p.replace("'", "''") + "'" for p in add)
            # never setx (truncates at 1024); SetEnvironmentVariable also tells Explorer about the change
            env.run(["powershell", "-NoProfile", "-Command",
                     f"$add = @({quoted}); $old = [Environment]::GetEnvironmentVariable('Path','User'); "
                     "$keep = @(\"$old\" -split ';' | Where-Object { $_ -and ($add -notcontains $_.TrimEnd('\\')) }); "
                     "[Environment]::SetEnvironmentVariable('Path', (($add + $keep) -join ';'), 'User')"])
            env.refresh_path()
            return
    _winget("Python.Python.3.13", "--custom", "PrependPath=1")(env)


def _fix_git(env: Env) -> None:
    _winget("Git.Git")(env)  # Git for Windows ships git-lfs
    env.run(["git", "lfs", "install"])


def _fix_unity_cli(env: Env) -> None:
    env.live(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", UNITY_CLI_INSTALL])
    env.refresh_path()


def newest_unity6(releases: list[dict]) -> str:
    stable = [m for r in releases if r["version"].startswith("6000.") and (m := _np()._VERSION.fullmatch(r["version"]))]
    return max(stable, key=lambda m: tuple(map(int, m.groups()))).group(0)


def _fix_editor(env: Env) -> None:
    rc, out = env.run(["unity", "editors", "--releases", "--json"])
    data = json.loads(out)
    version = newest_unity6(_items(data))
    env.live(["unity", "install", version, "--module", "windows-il2cpp", "--accept-eula", "-y"])


def _fix_projects_folder(env: Env) -> None:
    folder = env.ask_folder() if env.ask_folder else None
    if folder:
        path = Path(folder).expanduser().resolve()
        path.mkdir(parents=True, exist_ok=True)
        env.save_config({"repos": str(path)})


class Check(NamedTuple):
    name: str
    label: str
    probe: Callable[[Env], str]
    fix: Callable[[Env], None] | None
    need: str | Callable[[Env], str] = ""  # the "you:" line when it is still missing after the fix


def _again(what: str) -> str:
    return f"{what}, then run setup again"


def _install_need(label: str) -> str:
    return _again(f"{label} could not be installed: approve the installer windows that open")


_TOOLS = [("python", "Python", _python, _fix_python),
          ("git", "Git", _tool("git"), _fix_git),
          ("git-lfs", "Git LFS", _tool("git-lfs"), _fix_git),
          ("uv", "uv", _tool("uv"), _winget("astral-sh.uv")),
          ("unity-hub", "Unity Hub", _tool("Unity Hub"), _winget("Unity.UnityHub")),
          ("unity-cli", "Unity CLI", _tool("unity"), _fix_unity_cli)]

# Fix order: tools before the login, the login before what needs it.
CHECKS: list[Check] = [Check(n, label, probe, fix, _install_need(label)) for n, label, probe, fix in _TOOLS] + [
    Check("unity-login", "Unity sign-in", _rc("unity", "auth", "status"),
          lambda env: env.live(["unity", "auth", "login"]), _again("Sign in on the Unity page that opened in your browser")),
    Check("editor", "Unity 6 editor (with the Windows module)", _editor,
          _fix_editor, _again("Unity 6 could not be downloaded: check your internet connection")),
    Check("projects-folder", "Game projects folder", _projects_folder,
          _fix_projects_folder, "Which folder should your game projects live in?"),
]


def _probe(c: Check, env: Env) -> str:
    try:
        return c.probe(env)
    except (OSError, subprocess.TimeoutExpired, ValueError, KeyError, TypeError):
        return "unknown"


def check(env: Env) -> list[tuple[str, str]]:
    """(name, status) for every check in fix order; a probe that cannot run or times out is "unknown"."""
    return [(c.name, _probe(c, env)) for c in CHECKS]


def setup(env: Env, check_only: bool = False, ask_folder: Callable[[], str | None] | None = None,
          out: Callable[[str], None] = print) -> int:
    """Probe every check (in order, fixing each missing one unless check_only), re-check everything, print the
    checklist. 0 when nothing is left for the person, else 1."""
    before, errors = {}, {}
    if check_only:
        before = dict(check(env))
    else:
        env.ask_folder = ask_folder
        for c in CHECKS:  # probed in order so each sees the earlier fixes 
            before[c.name] = _probe(c, env)
            if before[c.name] == "missing" and c.fix:
                try:
                    c.fix(env)
                except Exception as e:  # a failed fix is a "you:" line, never the end of setup
                    errors[c.name] = f"{type(e).__name__}: {e}"
    left = 0
    for c, (_, status) in zip(CHECKS, before.items() if check_only else check(env)):
        need = c.need(env) if callable(c.need) else c.need
        if status == "ok":
            line = f"fixed: {c.label}" if before[c.name] == "missing" else f"✓ {c.label}"
        elif check_only:
            line = f"{'missing' if status == 'missing' else 'could not check'}: {c.label}"
        elif status == "missing":
            line = f"you: {need}" + (f" ({errors[c.name]})" if c.name in errors else "")
        else:
            line = f"could not check: {c.label} (check your internet connection)"
        left += status != "ok"
        out(line)
    if not left:
        out("Ready.")
    return 1 if left else 0
