#!/usr/bin/env python3
"""Pocket Studio CLI: project registry, integration doctor, plugin lint and file-based jobs.

Stdlib only. Run from the repo root:  python plugins/pocket-studio/scripts/studio.py <command>
"""
from __future__ import annotations

import argparse
import datetime as dt
import glob
import html as htmllib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.parse
import webbrowser
from pathlib import Path, PureWindowsPath
from typing import Callable

HOME = Path.home()
CLAUDE = HOME / ".claude"
_here = Path(__file__).resolve()
# The user's own data (config, project registry, knowledge cards). Setup writes "repos" into config.json.
DATA_ROOT = Path(os.environ.get("POCKET_STUDIO_HOME") or HOME / ".pocket-studio")
CONFIG = Path(os.environ.get("POCKET_STUDIO_CONFIG") or DATA_ROOT / "config.json")


def load_config(path: Path = CONFIG) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def save_config(updates: dict, path: Path = CONFIG) -> dict:
    """Merge `updates` into the config file (atomic replace) and return the merged settings."""
    data = {**load_config(path), **updates}
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp, path)
    return data


def _registry_path() -> list[str]:
    """Machine + user PATH as stored in the registry (what a new terminal would get)."""
    import winreg
    parts = []
    for hive, key in ((winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"),
                      (winreg.HKEY_CURRENT_USER, "Environment")):
        try:
            with winreg.OpenKey(hive, key) as k:
                parts += os.path.expandvars(winreg.QueryValueEx(k, "Path")[0]).split(";")
        except OSError:
            pass
    return parts


def refresh_path(read: Callable[[], list[str]] | None = None) -> None:
    """Put registry PATH entries this process lacks in front of its PATH, so tools installed earlier in the same
    Claude session (or a moment ago by setup) are found, and found before the Store `python` stub in
    WindowsApps. The inherited entries keep their order; never fails."""
    if os.name != "nt" and read is None:
        return
    key = lambda p: os.path.normcase(p.rstrip("\\/"))  # noqa: E731
    try:
        current = [p for p in os.environ.get("PATH", "").split(os.pathsep) if p]
        have = {key(p) for p in current}
        new = [p for p in dict.fromkeys((read or _registry_path)()) if p and key(p) not in have]
        os.environ["PATH"] = os.pathsep.join(new + current)  # raises ValueError past 32767 chars on Windows
    except Exception:  # a broken registry or an over-long PATH must never stop the CLI
        return


def _repos_root(environ=os.environ, config: dict | None = None) -> Path:
    """Folder that holds the game projects: POCKET_STUDIO_REPOS, the configured `repos`, else ~/Games."""
    repos = (load_config() if config is None else config).get("repos")
    return Path(environ.get("POCKET_STUDIO_REPOS") or repos or HOME / "Games")


# Pipelines, rules and templates ship inside the plugin; the user's own data lives in DATA_ROOT and survives updates.
PLUGIN_DIR = _here.parents[1]
PIPELINES = PLUGIN_DIR / "pipelines"
RULES = PLUGIN_DIR / "rules"
REGISTRY = DATA_ROOT / "registry"
REPOS_ROOT = _repos_root()  # scan skips missing roots
DEFAULT_ROOTS = [str(REPOS_ROOT)]

VALID_MODELS = {"sonnet", "opus", "haiku", "fable", "inherit"}
VALID_EFFORTS = {"low", "medium", "high", "xhigh"}  # no "max": far more cost for little gain
VALID_COLORS = {"red", "blue", "green", "yellow", "purple", "orange", "pink", "cyan"}
STEP_STATES = ("pending", "running", "review", "approval", "done", "failed", "skipped")


# ---------------------------------------------------------------- helpers

def today() -> str:
    return dt.date.today().isoformat()


def read_json(path: Path, default=None):
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return default


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def frontmatter(text: str) -> dict:
    """Minimal YAML frontmatter reader: scalars, folded (>-) blocks and '- item' lists."""
    m = re.match(r"^---\r?\n(.*?)\r?\n---", text, re.S)
    if not m:
        return {}
    data, key, buf, mode = {}, None, [], None
    for line in m.group(1).splitlines():
        top = re.match(r"^([A-Za-z][\w-]*):\s*(.*)$", line)
        if top and not line.startswith(" "):
            if key is not None:
                data[key] = buf if mode == "list" else " ".join(buf).strip()
            key, val = top.group(1), top.group(2).strip()
            buf, mode = [], None
            if val in (">-", ">", "|", "|-"):
                mode = "block"
            elif val == "":
                mode = "list"
            else:
                data[key], key = val.strip("\"'"), None
        elif key is not None:
            s = line.strip()
            if mode == "list" and s.startswith("- "):
                buf.append(s[2:].strip())
            elif s:
                mode = "block" if mode != "list" else mode
                buf.append(s)
    if key is not None:
        data[key] = buf if mode == "list" else " ".join(buf).strip()
    return data


def git(cwd: Path, *args: str) -> str:
    try:
        out = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True,
                             timeout=10, encoding="utf-8", errors="replace")
        return out.stdout.strip() if out.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def mangle(path: Path) -> str:
    return re.sub(r"[^A-Za-z0-9]", "-", str(path))


# ---------------------------------------------------------------- scan

UNITY_MARKERS = {
    "com.unity.render-pipelines.universal": "URP",
    "com.unity.render-pipelines.high-definition": "HDRP",
    "com.unity.feature.2d": "2D",
    "com.unity.netcode.gameobjects": "NGO",
    "com.unity.multiplayer.playmode": "MP-PlayMode",
    "com.unity.services.multiplayer": "UGS-Multiplayer",
    "com.unity.recorder": "Recorder",
    "com.unity.localization": "Localization",
    "com.unity.inputsystem": "InputSystem",
    "com.unity.addressables": "Addressables",
    "com.unity.purchasing": "IAP",
    "com.unity.cinemachine": "Cinemachine",
    "com.coplaydev.unity-mcp": "MCP-for-Unity",
    "jp.hadashikick.vcontainer": "VContainer",
    "com.cysharp.unitask": "UniTask",
    "com.cysharp.r3": "R3",
    "com.rlabrecque.steamworks.net": "Steamworks.NET",
}
UNITY_FOLDERS = {
    "FishNet": "FishNet", "Plugins/Zenject": "Zenject", "Plugins/VContainer": "VContainer",
    "Plugins/Demigiant": "DOTween", "Plugins/Sirenix": "Odin", "Plugins/FMOD": "FMOD",
    "Steamworks.NET": "Steamworks.NET", "Plugins/Steamworks.NET": "Steamworks.NET",
    "com.rlabrecque.steamworks.net": "Steamworks.NET",
}
WEB_DEPS = ["astro", "next", "nuxt", "react", "vue", "svelte", "@sveltejs/kit", "vite",
            "tailwindcss", "express", "fastify", "discord.js", "electron", "@modelcontextprotocol/sdk"]


SKIP_DIRS = {"node_modules", "Library", "Assets", "Packages", "Temp", "Logs", "obj", "dist", "Builds", ".git",
             "examples", "tests", "test", "fixtures", "spikes", "samples"}  # fixture projects aren't the repo's kind


def find_unity_root(repo: Path, depth: int = 3) -> Path | None:
    level = [repo]
    for _ in range(depth + 1):
        for cand in level:
            if (cand / "ProjectSettings" / "ProjectVersion.txt").exists() and (cand / "Assets").is_dir():
                return cand
        level = [c for d in level for c in d.iterdir()
                 if c.is_dir() and not c.name.startswith(".") and c.name not in SKIP_DIRS]
    return None


def detect_unity(root: Path) -> dict:
    ver = ""
    m = re.search(r"m_EditorVersion:\s*(\S+)",
                  (root / "ProjectSettings" / "ProjectVersion.txt").read_text(encoding="utf-8", errors="replace"))
    if m:
        ver = m.group(1)
    deps = (read_json(root / "Packages" / "manifest.json", {}) or {}).get("dependencies", {})
    stack = sorted({tag for pkg, tag in UNITY_MARKERS.items() if pkg in deps})
    for folder, tag in UNITY_FOLDERS.items():
        if (root / "Assets" / folder).exists() and tag not in stack:
            stack.append(tag)
    nuget = root / "Assets" / "packages.config"
    if nuget.exists():
        text = nuget.read_text(encoding="utf-8", errors="replace")
        stack += [t for t in ("UniTask", "R3") if f'id="{t}' in text and t not in stack]
    if "Built-in" not in stack and not {"URP", "HDRP"} & set(stack):
        stack.append("Built-in")
    all_asmdefs = list((root / "Assets").glob("**/*.asmdef"))
    own = [p for p in all_asmdefs if {"_Game", "Code", "Scripts"} & set(p.parts)]
    asmdefs = sorted({p.stem for p in (own or all_asmdefs) if "Plugins" not in p.parts})[:20]
    settings = root / "ProjectSettings" / "ProjectSettings.asset"
    text = settings.read_text(encoding="utf-8", errors="replace") if settings.exists() else ""
    product = re.search(r"^\s*productName:\s*(.+)$", text, re.M)
    company = re.search(r"^\s*companyName:\s*(.+)$", text, re.M)
    return {"unity_version": ver, "unity_root": str(root), "stack": sorted(set(stack)), "asmdefs": asmdefs,
            "product_name": product.group(1).strip().strip('"') if product else "",
            "company_name": company.group(1).strip().strip('"') if company else ""}


def detect(repo: Path) -> dict:
    info: dict = {"kinds": [], "stack": []}
    unity = find_unity_root(repo)
    if unity:
        info["kinds"].append("unity")
        info.update(detect_unity(unity))
    pkg = read_json(repo / "package.json")
    if isinstance(pkg, dict):
        if "unity" in pkg and pkg.get("name", "").count(".") >= 2:
            info["kinds"].append("upm-package")
        else:
            deps = {**pkg.get("dependencies", {}), **pkg.get("devDependencies", {})}
            found = [d for d in WEB_DEPS if d in deps]
            info["kinds"].append("node-mcp" if "@modelcontextprotocol/sdk" in found else "web/node")
            info["stack"] += found
    if any((repo / f).exists() for f in ("hugo.toml", "hugo.yaml")) or \
            ((repo / "config.toml").exists() and (repo / "content").is_dir()):
        info["kinds"].append("web/hugo")
    if (repo / "composer.json").exists() or (repo / "wp-config.php").exists() or \
            any(repo.glob("*.php")):
        info["kinds"].append("web/php")
    if not info["kinds"] and (repo / "index.html").exists():
        info["kinds"].append("web/static")
    if (repo / "pubspec.yaml").exists():
        info["kinds"].append("flutter")
    if (repo / "pyproject.toml").exists() or (repo / "requirements.txt").exists():
        text = (repo / "pyproject.toml").read_text(encoding="utf-8", errors="replace") \
            if (repo / "pyproject.toml").exists() else ""
        info["kinds"].append("python-mcp" if re.search(r"\bmcp\b|fastmcp", text) else "python")
    if not unity and (any(repo.glob("*.sln")) or any(repo.glob("*.csproj"))):
        info["kinds"].append("dotnet")
    if (repo / ".claude-plugin" / "marketplace.json").exists() or (repo / "plugins").is_dir() and \
            any(repo.glob("plugins/*/.claude-plugin/plugin.json")):
        info["kinds"].append("claude-plugin")
    if not info["kinds"]:
        info["kinds"].append("docs/other")
    info["claude_md"] = (repo / "CLAUDE.md").exists()
    info["agents"] = sorted(p.stem for p in (repo / ".claude" / "agents").glob("*.md"))
    info["skills"] = sorted(p.name for p in (repo / ".claude" / "skills").glob("*") if p.is_dir())
    info["has_docs"] = (repo / "Docs").is_dir() or (repo / "docs").is_dir()
    remote = git(repo, "remote", "get-url", "origin")
    info["remote"] = re.sub(r"//[^@/]+@", "//", remote)  # never store credentials
    info["last_commit"] = git(repo, "log", "-1", "--format=%cs")
    hist = CLAUDE / "projects" / mangle(repo)
    sessions = sorted(hist.glob("*.jsonl"), key=os.path.getmtime) if hist.is_dir() else []
    info["claude_sessions"] = len(sessions)
    info["last_session"] = dt.date.fromtimestamp(os.path.getmtime(sessions[-1])).isoformat() if sessions else ""
    return info


def cmd_scan(args) -> int:
    roots = args.roots or DEFAULT_ROOTS
    overrides = read_json(REGISTRY / "overrides.json", {}) or {}
    projects = {}
    for root in map(Path, roots):
        if not root.is_dir():
            continue
        repos = [root] if (root / ".git").exists() or (root / "CLAUDE.md").exists() else \
            sorted(p for p in root.iterdir() if p.is_dir() and not p.name.startswith((".", "_")))
        for repo in repos:
            slug = re.sub(r"[^a-z0-9]+", "-", repo.name.lower()).strip("-")
            try:
                info = detect(repo)
            except OSError as e:
                info = {"error": str(e)}
            info["path"] = str(repo)
            info.update(overrides.get(slug, {}))
            projects[slug] = info
    # keep entries from other machines/roots; only entries inside a scanned root are replaced
    norm = lambda q: os.path.normcase(os.path.realpath(q))
    scanned = [norm(r) for r in roots if Path(r).is_dir()]  # a root missing here is not "scanned"
    reg_file = REGISTRY / "projects.json"
    old = read_json(reg_file, ...)
    if old is ... and reg_file.exists():  # exists but unreadable/unparseable: never overwrite it
        print(f"{reg_file} is not valid JSON (merge conflict?). Fix it or restore it from git, then scan again.")
        return 1
    old = {} if old is ... else old
    old = old.get("projects") if isinstance(old, dict) else None
    kept = {k: v for k, v in (old if isinstance(old, dict) else {}).items()
            if isinstance(v, dict) and (not v.get("path") or
            not any(norm(v["path"]) == r or norm(v["path"]).startswith(r + os.sep) for r in scanned))}
    projects = {**kept, **projects}
    write_json(REGISTRY / "projects.json", {"generated": today(), "roots": roots, "projects": projects})
    rows = sorted(projects.items(), key=lambda kv: kv[1].get("last_session") or kv[1].get("last_commit") or "",
                  reverse=True)
    for slug, p in rows[: args.limit]:
        print(f"{slug:34} {','.join(p.get('kinds', [])):22} {p.get('unity_version', ''):14} "
              f"{p.get('brand', '?'):14} {p.get('status', '?'):11} last={p.get('last_session') or p.get('last_commit') or '-'}")
    print(f"\n{len(projects)} projects -> {REGISTRY / 'projects.json'}")
    return 0


# ---------------------------------------------------------------- doctor

BINARIES = {
    "unity": [], "ffmpeg": [], "ffprobe": [], "git": [], "gh": [], "node": [], "npx": [],
    "python": [], "uvx": [], "dotnet": [], "flutter": [],
    # Microsoft Store install: only the WindowsApps execution alias is runnable (stdout not forwarded)
    "blender": [os.environ.get("POCKET_STUDIO_BLENDER", ""),
                str(HOME / "AppData" / "Local" / "Microsoft" / "WindowsApps" / "blender-launcher.exe"),
                r"C:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe",
                r"C:\Program Files\Blender Foundation\*\blender.exe"],
    "aerender": [r"C:\Program Files\Adobe\Adobe After Effects *\Support Files\aerender.exe"],
    "steamcmd": [r"C:\steamcmd\steamcmd.exe"],
    "lighthouse": [],
}


def which(name: str, extra: list[str]) -> str:
    found = shutil.which(name)
    if found:
        return found
    for pattern in filter(None, extra):
        hits = sorted(glob.glob(pattern))
        if hits:
            return hits[-1]
    return ""


def cmd_doctor(args) -> int:
    report = {"generated": today(), "binaries": {}, "mcp": {}, "plugins": {}}
    for name, extra in BINARIES.items():
        report["binaries"][name] = which(name, extra) or None
    cfg = read_json(HOME / ".claude.json", {}) or {}
    for name, srv in (cfg.get("mcpServers") or {}).items():
        report["mcp"][name] = {"scope": "user", "command": srv.get("command") or srv.get("url")}
    for proj, pv in (cfg.get("projects") or {}).items():
        for name, srv in (pv.get("mcpServers") or {}).items():
            entry = report["mcp"].setdefault(name, {"scope": "project", "projects": []})
            entry.setdefault("projects", []).append(proj)
            args_ = " ".join(srv.get("args", []))
            m = re.search(r"mcpforunityserver==([\d.]+)", args_)
            if m:
                entry.setdefault("versions", {})[proj] = m.group(1)
    settings = read_json(CLAUDE / "settings.json", {}) or {}
    report["plugins"] = settings.get("enabledPlugins", {})
    write_json(REGISTRY / "integrations.json", report)
    print("Binaries:")
    for k, v in report["binaries"].items():
        print(f"  {'OK ' if v else '-- '} {k:11} {v or 'not found'}")
    print("MCP servers configured:")
    for k, v in report["mcp"].items():
        extra = f" ({len(v.get('projects', []))} projects)" if v.get("projects") else ""
        print(f"  {k:14} {v['scope']}{extra}")
    print("Plugins enabled:", ", ".join(k for k, on in report["plugins"].items() if on))
    print(f"\nConfigured != working: live checks happen inside a session. -> {REGISTRY / 'integrations.json'}")
    return 0


# ---------------------------------------------------------------- lint

def installed_skill_names() -> set[str]:
    names = set()
    patterns = [CLAUDE / "skills" / "**" / "SKILL.md", CLAUDE / "plugins" / "**" / "SKILL.md",
                PLUGIN_DIR / "skills" / "*" / "SKILL.md"]
    # directory-source marketplaces live outside ~/.claude 
    known = read_json(CLAUDE / "plugins" / "known_marketplaces.json", {}) or {}
    for m in known.values():
        loc = m.get("installLocation")
        if loc and not str(loc).startswith(str(CLAUDE)):
            patterns.append(Path(loc) / "**" / "SKILL.md")
    for pat in patterns:
        for f in glob.glob(str(pat), recursive=True):
            fm = frontmatter(Path(f).read_text(encoding="utf-8", errors="replace"))
            names.add(Path(f).parent.name)
            if fm.get("name"):
                names.add(fm["name"])
    return names


def cmd_lint(args) -> int:
    errors, warns = [], []
    agents = sorted((PLUGIN_DIR / "agents").glob("*.md"))
    agent_names = {a.stem for a in agents}
    skills = installed_skill_names()
    for a in agents:
        text = a.read_text(encoding="utf-8")
        fm = frontmatter(text)
        where = a.name
        if fm.get("name") != a.stem:
            errors.append(f"{where}: name '{fm.get('name')}' != file name")
        desc = fm.get("description", "")
        if not 80 <= len(desc) <= 600:
            warns.append(f"{where}: description length {len(desc)} (aim 80-600)")
        if fm.get("model") not in VALID_MODELS:
            errors.append(f"{where}: model '{fm.get('model')}' invalid")
        if fm.get("effort") not in VALID_EFFORTS:
            errors.append(f"{where}: effort '{fm.get('effort')}' invalid (use {', '.join(sorted(VALID_EFFORTS))})")
        if fm.get("color") and fm["color"] not in VALID_COLORS:
            errors.append(f"{where}: color '{fm['color']}' invalid")
        if not str(fm.get("maxTurns", "")).isdigit():
            warns.append(f"{where}: no integer maxTurns")
        if "pocket-studio:studio-protocol" not in text:
            errors.append(f"{where}: does not load pocket-studio:studio-protocol")
        for ref in set(re.findall(r"`pocket-studio:([a-z0-9-]+)`", text)):
            if ref not in agent_names and ref not in skills:
                errors.append(f"{where}: unknown pocket-studio ref '{ref}'")
        for ref in set(re.findall(r"`((?:[a-z0-9-]+:)?(?:unity|blender|steam|seo|game|moda|design)[a-z0-9:-]*)`", text)):
            base = ref.split(":")[-1]
            if ref.startswith("pocket-studio:"):
                continue
            if base not in skills and ref not in skills:
                warns.append(f"{where}: skill '{ref}' not found on disk (not installed or not a skill)")
    for s in (PLUGIN_DIR / "skills").glob("*/SKILL.md"):
        fm = frontmatter(s.read_text(encoding="utf-8"))
        if fm.get("name") != s.parent.name:
            errors.append(f"skills/{s.parent.name}: name mismatch")
        for ref in set(re.findall(r"`pocket-studio:([a-z0-9-]+)`", s.read_text(encoding="utf-8"))):
            if ref not in agent_names and ref not in skills:
                errors.append(f"skills/{s.parent.name}: unknown ref '{ref}'")
    library = read_json(PIPELINES / "_stages.json")
    if library is None:
        errors.append("pipelines/_stages.json: missing or invalid JSON")
    pipe_files = [p for p in PIPELINES.glob("*.json") if not p.name.startswith("_")]
    for p in pipe_files:
        try:
            pipe = load_pipeline(p.stem)
        except ValueError as e:
            errors.append(str(e))
            continue
        if not pipe:
            errors.append(f"pipelines/{p.name}: invalid JSON")
            continue
        ids = [s["id"] for s in pipe["stages"]]
        if len(ids) != len(set(ids)):
            errors.append(f"pipelines/{p.name}: duplicate stage ids")
        for s in pipe["stages"]:
            if s.get("role") not in agent_names | {"owner", "producer", "notion-sync"}:
                errors.append(f"pipelines/{p.name}: stage {s['id']} unknown role {s.get('role')}")
            for n in s.get("needs", []):
                if n not in ids or ids.index(n) >= ids.index(s["id"]):
                    errors.append(f"pipelines/{p.name}: stage {s['id']} needs {n} (unknown or not earlier)")
    overrides = read_json(REGISTRY / "overrides.json", {}) or {}
    for slug, o in overrides.items():
        for key in ("card", "brand_card"):
            if o.get(key) and not (DATA_ROOT / o[key]).exists():
                errors.append(f"registry/overrides.json: {slug} {key} missing: {o[key]}")
    for e in errors:
        print("ERROR", e)
    for w in warns:
        print("WARN ", w)
    print(f"\n{len(agents)} agents, {len(pipe_files)} pipelines: "
          f"{len(errors)} errors, {len(warns)} warnings")
    return 1 if errors else 0


# ---------------------------------------------------------------- jobs

def load_pipeline(name: str) -> dict | None:
    """Pipeline with every stage's "use" resolved against pipelines/_stages.json."""
    pipe = read_json(PIPELINES / f"{name}.json")
    if not pipe:
        return None
    library = (read_json(PIPELINES / "_stages.json", {}) or {}).get("stages", {})
    stages = []
    for st in pipe.get("stages", []):
        base = dict(library.get(st["use"], {})) if st.get("use") else {}
        if st.get("use") and not base:
            raise ValueError(f"pipeline {name}: stage {st['id']} uses unknown '{st['use']}'")
        base.update({k: v for k, v in st.items() if k != "use"})
        base.setdefault("needs", [])
        stages.append(base)
    return {**pipe, "stages": stages}


def jobs_dir(project: Path) -> Path:
    return project / ".studio" / "jobs"


def load_job(project: Path, job_id: str) -> tuple[Path, dict]:
    path = jobs_dir(project) / job_id / "job.json"
    job = read_json(path)
    if not job:
        sys.exit(f"job not found: {path}")
    return path, job


def ready_steps(job: dict) -> list[dict]:
    done = {s["id"] for s in job["steps"] if s["status"] in ("done", "skipped")}
    return [s for s in job["steps"] if s["status"] == "pending" and set(s.get("needs", [])) <= done]


def cmd_job_new(args) -> int:
    pipe = load_pipeline(args.pipeline)
    if not pipe:
        sys.exit(f"unknown pipeline '{args.pipeline}' (see {PIPELINES})")
    role_over = dict(r.split("=", 1) for r in (args.role or []))
    for st in pipe["stages"]:
        st["role"] = role_over.get(st["id"], st["role"])
    project = Path(args.project).resolve()
    job_id = f"{today()}-{re.sub(r'[^a-z0-9]+', '-', args.slug.lower()).strip('-')}"
    path = jobs_dir(project) / job_id / "job.json"
    if path.exists():
        sys.exit(f"job exists: {path}")
    briefs = args.briefs_dir or ("Docs/Briefs" if (project / "Docs").is_dir() else ".studio/briefs")
    by_id = {st["id"]: st for st in pipe["stages"]}
    kept = set(args.only) if args.only else set(by_id)

    def kept_needs(sid: str) -> list[str]:
        # a dropped stage passes its own dependencies through, so order survives --only
        out = []
        for n in by_id[sid].get("needs", []):
            for k in ([n] if n in kept else kept_needs(n)):
                if k not in out:
                    out.append(k)
        return out

    steps = []
    for st in pipe["stages"]:
        if st["id"] not in kept:
            continue
        steps.append({**st, "needs": kept_needs(st["id"]), "status": "pending",
                      "brief": f"{briefs}/{job_id}-{st['id']}.md",
                      "report": f"{briefs}/{job_id}-{st['id']}_REPORT.md",
                      "history": []})
    job = {"id": job_id, "title": args.title or args.slug, "pipeline": args.pipeline,
           "project": str(project), "created": today(), "goal": args.goal or "", "steps": steps}
    write_json(path, job)
    print(f"created {path}")
    return cmd_job_next(argparse.Namespace(project=str(project), job=job_id))


def cmd_job_status(args) -> int:
    project = Path(args.project).resolve()
    ids = [args.job] if args.job else sorted(p.name for p in jobs_dir(project).glob("*") if p.is_dir())
    for jid in ids:
        _, job = load_job(project, jid)
        done = sum(s["status"] in ("done", "skipped") for s in job["steps"])
        print(f"{jid}  [{done}/{len(job['steps'])}]  {job['title']}  ({job['pipeline']})")
        if args.job:
            for s in job["steps"]:
                gate = " [owner approval]" if s.get("gate") == "owner-approval" else ""
                print(f"   {s['status']:9} {s['id']:18} {s['role']:26}{gate}")
    return 0


def cmd_job_next(args) -> int:
    project = Path(args.project).resolve()
    _, job = load_job(project, args.job)
    waiting = [s for s in job["steps"] if s["status"] in ("running", "review", "approval")]
    for s in waiting:
        print(f"IN PROGRESS {s['id']} ({s['role']}): {s['status']}")
    ready = ready_steps(job)
    if not ready and not waiting:
        failed = [s["id"] for s in job["steps"] if s["status"] == "failed"]
        print("FAILED steps: " + ", ".join(failed) if failed else "job complete")
        return 0
    resources = {}
    for s in ready:
        resources.setdefault(s.get("resource") or s["id"], []).append(s)
    print("READY (one per resource may run in parallel):")
    for res, steps in resources.items():
        for i, s in enumerate(steps):
            mark = "" if i == 0 else "  (wait: same resource)"
            print(f"  - {s['id']} -> pocket-studio:{s['role']}  brief={s['brief']}  report={s['report']}{mark}")
            if s.get("does"):
                print(f"      does: {s['does']}")
            if s.get("outputs"):
                print(f"      outputs: {', '.join(s['outputs'])}")
    return 0


def set_status(args, status: str, note: str = "", approved: bool = False) -> int:
    project = Path(args.project).resolve()
    path, job = load_job(project, args.job)
    step = next((s for s in job["steps"] if s["id"] == args.step), None)
    if not step:
        sys.exit(f"no step {args.step}")
    if status == "done" and step.get("gate") == "owner-approval" and not approved:
        status = "approval"
        note = (note + " awaiting owner approval").strip()
    step["status"] = status
    step["history"].append({"at": dt.datetime.now().isoformat(timespec="seconds"), "status": status, "note": note})
    write_json(path, job)
    print(f"{args.step}: {status}{' - ' + note if note else ''}")
    return 0


def cmd_job_start(args) -> int:
    return set_status(args, "running", args.note or "")


def cmd_job_done(args) -> int:
    project = Path(args.project).resolve()
    _, job = load_job(project, args.job)
    step = next((s for s in job["steps"] if s["id"] == args.step), None)
    if not step:
        sys.exit(f"no step {args.step}")
    report = project / step["report"]
    if not args.force:
        problems = validate_report(report, project)
        if any(p.startswith("ERROR") for p in problems):
            print("\n".join(problems))
            print("report invalid: fix it or pass --force")
            return 1
        for p in problems:
            print(p)
        for out in step.get("outputs", []):
            hits = glob.glob(str(project / out))
            if not hits:
                print(f"ERROR declared output missing: {out}")
                return 1
    return set_status(args, "done", args.note or "")


def cmd_job_approve(args) -> int:
    return set_status(args, "done", f"approved by owner{': ' + args.note if args.note else ''}", approved=True)


def cmd_job_fail(args) -> int:
    return set_status(args, "failed", args.note or "")


def cmd_job_reset(args) -> int:
    return set_status(args, "pending", args.note or "reset")


REQUIRED_SECTIONS = ["## Result", "## Evidence", "## Needs approval"]


def validate_report(report: Path, project: Path) -> list[str]:
    if not report.exists():
        return [f"ERROR report missing: {report}"]
    text = report.read_text(encoding="utf-8", errors="replace")
    out = []
    for sec in REQUIRED_SECTIONS:
        if sec not in text:
            out.append(f"ERROR missing section '{sec}'")
    m = re.search(r"Status:\s*(DONE|PARTIAL|BLOCKED)", text)
    if not m:
        out.append("ERROR 'Status: DONE|PARTIAL|BLOCKED' missing")
    evid = text.split("## Evidence", 1)[1].split("\n## ", 1)[0] if "## Evidence" in text else ""
    # evidence folder convention: <report name without _REPORT>/ next to the report
    evidence_dir = report.with_name(re.sub(r"_REPORT$", "", report.stem))
    found = 0
    for ref in re.findall(r"`([^`\s]+\.(?:png|jpg|gif|mp4|webm|csv|json|md|txt|log|html|xml|py))`", evid):
        if ref.startswith(("http://", "https://")) or (ref.startswith("/") and not Path(ref).drive):
            continue  # URL or site path, not a local file
        p = Path(ref)
        candidates = [p] if p.is_absolute() else [project / p, report.parent / p, evidence_dir / p]
        if any(c.exists() for c in candidates):
            found += 1
        elif "/" not in ref and "\\" not in ref:
            continue  # bare name: usually a file the report talks about (e.g. a missing asset), not evidence
        else:
            out.append(f"WARN evidence not found: {ref}")
    # PASS needs proof somewhere in the section (a verified line or an existing evidence file), not on every line
    if re.search(r"\bPASS\b", evid) and not found and "VERIFIED" not in evid:
        out.append("WARN PASS claimed but the Evidence section has no existing evidence file and no VERIFIED line")
    return out


def cmd_validate(args) -> int:
    project = Path(args.project).resolve() if args.project else Path(args.report).resolve().parent
    problems = validate_report(Path(args.report).resolve(), project)
    print("\n".join(problems) if problems else "report OK")
    return 1 if any(p.startswith("ERROR") for p in problems) else 0


# ---------------------------------------------------------------- rules

def cmd_rules_install(args) -> int:
    if args.user:
        target, kinds = CLAUDE / "rules" / "pocket-studio", ["common"]
    else:
        project = Path(args.project).resolve()
        target = project / ".claude" / "rules" / "pocket-studio"
        kinds = args.kinds
        if not kinds:
            info = detect(project)
            tool_kinds = {"python-mcp", "node-mcp", "claude-plugin", "upm-package", "dotnet"}
            kinds = (["unity"] if "unity" in info["kinds"] else []) + \
                    (["tools"] if tool_kinds & set(info["kinds"]) else [])
    if not kinds:
        print("nothing to install (no Unity or tools project detected; pass --kinds)")
        return 1
    for kind in kinds:
        for src in sorted((RULES / kind).glob("*.md")):
            dst = target / f"{kind}-{src.name}"
            dst.parent.mkdir(parents=True, exist_ok=True)
            changed = not dst.exists() or dst.read_bytes() != src.read_bytes()
            if changed and not args.dry_run:
                shutil.copyfile(src, dst)
            print(f"{'would write' if args.dry_run else ('wrote' if changed else 'up to date')}: {dst}")
    return 0


# ---------------------------------------------------------------- blender

BLENDER_RUNNER = """\
import runpy, sys, traceback
log = open({log!r}, "w", encoding="utf-8", buffering=1)
sys.stdout = sys.stderr = log
sys.argv = [{script!r}] + {argv!r}
code = 0
try:
    runpy.run_path({script!r}, run_name="__main__")
except SystemExit as e:
    code = e.code if isinstance(e.code, int) else (0 if e.code is None else 1)
except BaseException:
    traceback.print_exc()
    code = 1
log.flush()
open({log!r} + ".code", "w").write(str(code))
"""


def cmd_blender(args) -> int:
    """Run a bpy script headless and print its output (the Store launcher doesn't forward stdout)."""
    exe = which("blender", BINARIES["blender"])
    if not exe:
        sys.exit("blender not found (install it or set POCKET_STUDIO_BLENDER to blender.exe)")
    script = str(Path(args.script).resolve())
    import tempfile
    work = Path(tempfile.mkdtemp(prefix="studio-blender-"))
    log = str(work / "output.log")
    runner = work / "runner.py"
    runner.write_text(BLENDER_RUNNER.format(log=log, script=script, argv=list(args.args)), encoding="utf-8")
    cmd = [exe, "--background"]
    if not args.prefs:
        cmd.append("--factory-startup")
    if args.blend:
        cmd.append(str(Path(args.blend).resolve()))
    cmd += ["--python", str(runner)]
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=args.timeout)
    out = Path(log).read_text(encoding="utf-8", errors="replace") if Path(log).exists() else ""
    sys.stdout.write(out)
    code_file = Path(log + ".code")
    if not code_file.exists():
        print("studio blender: the script did not finish (Blender failed to start or crashed)")
        return 1
    return int(code_file.read_text() or 0)


# ---------------------------------------------------------------- new-project

DEFAULT_PARENT = str(REPOS_ROOT)


def cmd_av_check(args) -> int:
    """Frames and sound of a video or audio file, reviewed through Codex (scripts/avcheck.py)."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import avcheck
    media = Path(args.media).resolve()
    if not media.is_file():
        print(f"file not found: {media}")
        return 1
    try:
        text, code = avcheck.check(media, args.start, args.end, args.frames, args.ask)
    except avcheck.AvError as e:
        print(f"av-check: {e}")
        return 1
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(text, encoding="utf-8")
    print(text)
    return code


def _np():
    sys.path.insert(0, str(Path(__file__).resolve().parent))  # importable however studio.py was loaded
    import newproject
    return newproject


def _guard():
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import guard
    return guard


def cmd_batch(args) -> int:
    g = _guard()
    env = os.environ.get("POCKET_STUDIO_APPROVALS")  # guard reads it at import time; honour it at call time too
    path = Path(env) if env else g.APPROVALS
    if args.bcmd == "approve":
        try:
            b = g.approve_batch(args.gate, args.count, hours=args.hours, note=args.note, path=path)
        except ValueError as e:
            print(f"cannot approve: {e}. Allowed gates: {', '.join(g.BATCH_GATES)}")
            return 1
        except TimeoutError as e:
            print(f"cannot approve: {e}")
            return 1
        exp = time.strftime("%Y-%m-%d %H:%M", time.localtime(b["expires"]))
        print(f"Approved {b['remaining']} {b['gate']} call(s) until {exp}" + (f" ({b['note']})" if b["note"] else ""))
    elif args.bcmd == "list":
        rows = g.list_batches(path=path)
        for b in rows:
            exp = time.strftime("%Y-%m-%d %H:%M", time.localtime(b["expires"]))
            print(f"{b['gate']}: {b['remaining']} left, expires {exp}" + (f" ({b['note']})" if b.get("note") else ""))
        if not rows:
            print("no active batch approvals")
    else:
        try:
            print(f"cleared {g.clear_batches(path=path)} batch approval(s)")
        except TimeoutError as e:
            print(f"cannot clear: {e}")
            return 1
    return 0


def _unity_json(*cmd) -> list:
    out = subprocess.run(["unity", *cmd, "--json"], capture_output=True, text=True, timeout=120, shell=os.name == "nt")
    if out.returncode:
        raise RuntimeError(f"unity {' '.join(cmd)} failed: {(out.stderr or out.stdout).strip()[:300]}")
    data = json.loads(out.stdout)["data"]
    return data["items"] if isinstance(data, dict) else data  # Unity CLI 1.x wraps lists in {"items": [...]}


def cmd_np_sources(args) -> int:
    np = _np()
    print(json.dumps(np.owned_packages(np.pack_roots()), indent=2))
    return 0


def _np_answers(path: str) -> dict:
    """The skill's answers; company and app_id_prefix are remembered in config.json after the first project."""
    answers = json.loads(Path(path).read_text(encoding="utf-8"))
    config = load_config(CONFIG)
    given = {k: answers[k] for k in ("company", "app_id_prefix") if answers.get(k)}
    if any(config.get(k) != v for k, v in given.items()):
        save_config(given, CONFIG)
    return {**{k: config[k] for k in ("company", "app_id_prefix") if config.get(k)},
            **{k: v for k, v in answers.items() if v or k not in ("company", "app_id_prefix")}}


def cmd_np_plan(args) -> int:
    np = _np()
    try:
        answers = _np_answers(args.answers)
        # cheap checks first so a bad answer never starts the Unity CLI
        np.validate_codename(answers["codename"])
        if not np.product_name(answers["title"]):
            raise ValueError("title gives an empty productName")
        np.project_dir(answers["codename"], Path(args.parent))
        editors = _unity_json("editors", "--installed")
        editor = np.pick_editor(editors, answers["platforms"], allow_add_modules=True)
        templates = _unity_json("templates", "--editor-version", editor["version"], "--type", "all")
        plan = np.resolve(answers, editors, templates, np.owned_packages(np.pack_roots()),
                          Path(args.parent))
    except (ValueError, FileExistsError, LookupError, KeyError, RuntimeError, OSError) as e:
        print(f"new-project plan: {e}")
        return 1
    print(json.dumps(plan, indent=2, default=str))
    if plan["editor"].get("add_modules"):  # stderr keeps stdout plain JSON
        print(f"note: `new-project run` will add the {', '.join(plan['editor']['add_modules'])} module (with SDK/NDK "
              f"and OpenJDK) to Unity {plan['editor']['version']} before create", file=sys.stderr)
    return 0


def cmd_np_run(args) -> int:
    np = _np()
    skip = {s for s in args.skip.split(",") if s}
    bad = sorted(skip - set(np.STEPS))
    if bad:
        print(f"new-project run: unknown step(s) {bad}; valid: {np.STEPS}")
        return 1
    try:
        answers = _np_answers(args.answers)
        state = Path(args.parent) / f"Project_{np.validate_codename(answers['codename'])}" / ".studio" / "new-project.json"
        if state.exists():  # resume: resolve() refuses an existing folder
            plan = json.loads(state.read_text(encoding="utf-8"))["plan"]
        else:
            editors = _unity_json("editors", "--installed")
            editor = np.pick_editor(editors, answers["platforms"], allow_add_modules=True)
            templates = _unity_json("templates", "--editor-version", editor["version"], "--type", "all")
            plan = np.resolve(answers, editors, templates, np.owned_packages(np.pack_roots()),
                              Path(args.parent))
        result = np.run(plan, skip=skip)
    except (ValueError, FileExistsError, LookupError, KeyError, RuntimeError, OSError) as e:
        print(f"new-project run: {e}")
        return 1
    print(json.dumps(result, indent=2, default=str))
    return 0


def cmd_home(args) -> int:
    """Print the user's data folder, creating its layout, so roles never have to work the path out."""
    for sub in ("registry", "knowledge/projects", "knowledge/brands", "knowledge/concepts", "knowledge/market"):
        (DATA_ROOT / sub).mkdir(parents=True, exist_ok=True)
    print(DATA_ROOT.resolve())
    return 0


def cmd_setup(args) -> int:
    _np()  # puts this folder on sys.path
    import studiosetup

    def ask() -> str:
        if args.repos:
            return args.repos
        return input(f"Which folder should your game projects live in? [{REPOS_ROOT}] ").strip() or str(REPOS_ROOT)
    return studiosetup.setup(studiosetup.Env(), args.check, ask)


# ---------------------------------------------------------------- board (Docs/STATUS.md -> STATUS.html)

_SECTIONS = {"Now": "now", "Done": "done", "Next": "next", "Blocked": "blocked",
             "Waiting for your decision": "decisions", "Previews": "previews"}
_PCT = re.compile(r"%\s*(\d+)|(\d+)\s*%")


def _split_sep(text: str, maxsplit: int = 0) -> list[str]:
    """Split on an em dash; only when there is none, on a plain ' - ' (paths may contain hyphens)."""
    parts = re.split(r"\s+—\s+", text, maxsplit=maxsplit)
    return parts if len(parts) > 1 else re.split(r"\s+-\s+", text, maxsplit=maxsplit)


def read_status_text(path: Path) -> str:
    raw = path.read_bytes()
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):  # PowerShell 5.1 Out-File
        return raw.decode("utf-16", errors="replace")
    return raw.decode("utf-8-sig", errors="replace")


def parse_status(text: str) -> dict:
    st = {"title": "", "updated": None, "milestone": None, "percent": None, "now": "",
          "done": [], "next": [], "blocked": [], "decisions": [], "previews": []}
    sec, now = None, []
    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith("## "):
            sec = _SECTIONS.get(line[3:].strip())
        elif line.startswith("# "):
            st["title"] = re.sub(r"^Status\s*[—-]?\s*", "", line[2:].strip())
        elif sec is None and line.startswith("Updated:"):
            st["updated"] = line.split(":", 1)[1].strip() or None
        elif sec is None and line.startswith("Milestone:"):
            val = line.split(":", 1)[1].strip()
            parts = _split_sep(val)
            name = val
            m = _PCT.search(parts[-1]) if len(parts) > 1 else _PCT.fullmatch(val)
            if m:
                st["percent"] = min(100, int(m.group(1) or m.group(2)))
                name = " — ".join(parts[:-1]) if len(parts) > 1 else ""
            st["milestone"] = name or None
        elif sec == "now":
            if line:
                now.append(line)
        elif sec and line.startswith("- "):
            item = line[2:].strip()
            if sec == "previews":
                path, cap = (_split_sep(item, 1) + [""])[:2]
                st["previews"].append((path.strip(), cap.strip()))
            elif item:
                st[sec].append(item)
    st["now"] = " ".join(now)
    return st


def _age_text(updated: str | None, today: dt.date) -> str:
    try:
        days = (today - dt.date.fromisoformat((updated or "")[:10])).days
    except ValueError:
        return ""
    return "today" if days <= 0 else "yesterday" if days == 1 else f"{days} days ago"


# previews are local files: on another machine they fail to load, so say so (path read from data-path, never built into JS)
_ONERROR = ("var s=document.createElement('span');s.className='miss';"
            "s.textContent='not on this computer: '+this.dataset.path;this.replaceWith(s)")
# the committed page outlives its render: recompute the age in the viewer's local date (no network)
_AGE_JS = ("(function(){var m=document.querySelector('[data-updated]');if(!m)return;var p=m.dataset.updated.split('-');"
           "var n=new Date();var k=Math.round((new Date(n.getFullYear(),n.getMonth(),n.getDate())-new Date(+p[0],p[1]-1,+p[2]))/864e5);"
           "if(isNaN(k))return;m.textContent='Updated: '+m.dataset.updated+' ('+(k<=0?'today':k==1?'yesterday':k+' days ago')+')'})()")


def _preview_html(path: str, caption: str, repo: Path) -> str:
    e = htmllib.escape
    cap = f"<figcaption>{e(caption)}</figcaption>" if caption else ""
    posix = path.replace("\\", "/")
    root = repo.resolve()
    inside = not (Path(posix).is_absolute() or PureWindowsPath(posix).is_absolute() or posix.startswith("/"))
    if inside:
        try:
            full = (root / posix).resolve()
            full.relative_to(root)
        except ValueError:
            inside = False
    if not inside:
        return f'<figure class="miss"><p>Invalid path (outside the project): {e(path)}</p>{cap}</figure>'
    if not full.is_file():
        return f'<figure class="miss"><p>not found: {e(path)}</p>{cap}</figure>'
    url = e("../" + urllib.parse.quote(posix, safe="/"))
    attrs = f'data-path="{e(path)}" onerror="{_ONERROR}"'
    if full.suffix.lower() in (".mp4", ".webm"):
        media = f'<video controls muted preload="metadata" src="{url}" {attrs}></video>'
    else:
        media = f'<a href="{url}"><img src="{url}" alt="{e(caption or path)}" loading="lazy" {attrs}></a>'
    return f"<figure>{media}{cap}</figure>"


_CSS = """body{font:17px/1.5 system-ui,Segoe UI,sans-serif;max-width:960px;margin:2rem auto;padding:0 1rem;color:#1d2330;background:#f6f7f9}
h1{font-size:2.2rem;margin:0 0 .2rem}h2{margin:1.8rem 0 .5rem;font-size:1.3rem}.meta{color:#667;font-size:.9rem}
.bar{background:#dde1e8;border-radius:999px;height:22px;overflow:hidden;margin:.6rem 0}
.bar div{background:#2e9e5b;height:100%}.card{background:#fff;border-radius:10px;padding:1rem 1.2rem;box-shadow:0 1px 3px #0002}
.decide{background:#fff4d6;border-left:5px solid #e0a100}ul{margin:.3rem 0;padding-left:1.3rem}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:12px}
figure{margin:0;background:#fff;border-radius:8px;overflow:hidden;box-shadow:0 1px 3px #0002}
figure img,figure video{width:100%;height:160px;object-fit:cover;display:block}
figcaption,figure p{margin:0;padding:.4rem .6rem;font-size:.85rem}.miss{color:#a33}"""


def render_status(status: dict, repo: Path, today: dt.date | None = None) -> str:
    e = htmllib.escape
    today = today or dt.date.today()
    pct = status["percent"]
    bar = f'<div class="bar"><div style="width:{pct}%"></div></div>' if pct is not None else ""
    ms = e(status["milestone"] or "")
    if pct is not None:
        ms = f"{ms} — {pct}%" if ms else f"{pct}%"
    age = _age_text(status["updated"], today)
    day = (status["updated"] or "")[:10]
    try:
        dt.date.fromisoformat(day)
    except ValueError:
        day = ""
    if day:
        upd = f'<span data-updated="{day}">Updated: {e(status["updated"])}' + (f" ({age})" if age else "") + "</span>"
    else:
        upd = '<strong class="miss">No update date — this page may be out of date</strong>'

    def ul(title: str, items: list, cls: str = "") -> str:
        if not items:
            return ""
        li = "".join(f"<li>{e(i)}</li>" for i in items)
        return f'<h2>{title}</h2><div class="card {cls}"><ul>{li}</ul></div>'

    previews = "".join(_preview_html(p, c, repo) for p, c in status["previews"])
    return (f'<!doctype html><html lang="en"><meta charset="utf-8"><title>Status — {e(status["title"])}</title>'
            f'<style>{_CSS}</style><body><h1>Where are we now?</h1><p class="meta">{e(status["title"])}</p>'
            f'<div class="card"><strong>{ms}</strong>{bar}<p>{e(status["now"])}</p><p class="meta">{upd}</p></div>'
            + ul("Waiting for your decision", status["decisions"], "decide") + ul("Next", status["next"])
            + ul("Blocked", status["blocked"]) + ul("Done", status["done"])
            + (f'<h2>Previews</h2><div class="grid">{previews}</div>' if previews else "") + f"<script>{_AGE_JS}</script></body></html>")


def cmd_board(args) -> int:
    repo = Path(args.project or ".").resolve()
    md = repo / "Docs" / "STATUS.md"
    if not md.is_file():
        print(f"Docs/STATUS.md not found: {md}")
        return 1
    out = repo / "Docs" / "STATUS.html"
    out.write_text(render_status(parse_status(read_status_text(md)), repo), encoding="utf-8")
    print(out)
    if not args.no_open:
        webbrowser.open(out.as_uri())
    return 0


# ---------------------------------------------------------------- main

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="studio", description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("scan", help="detect projects and stacks into registry/projects.json")
    p.add_argument("--roots", nargs="*")
    p.add_argument("--limit", type=int, default=40)
    p.set_defaults(fn=cmd_scan)

    p = sub.add_parser("doctor", help="integration inventory into registry/integrations.json")
    p.set_defaults(fn=cmd_doctor)

    p = sub.add_parser("lint", help="validate agents, skills and pipelines of the plugin")
    p.set_defaults(fn=cmd_lint)

    p = sub.add_parser("validate", help="validate a role report")
    p.add_argument("report")
    p.add_argument("--project")
    p.set_defaults(fn=cmd_validate)

    p = sub.add_parser("rules", help="install studio rules into a project's .claude/rules/pocket-studio/")
    rsub = p.add_subparsers(dest="rcmd", required=True)
    p = rsub.add_parser("install")
    p.add_argument("project", nargs="?")
    p.add_argument("--kinds", nargs="*", choices=["unity", "tools", "common"])
    p.add_argument("--user", action="store_true", help="install common rules into ~/.claude/rules/pocket-studio")
    p.add_argument("--dry-run", action="store_true")
    p.set_defaults(fn=cmd_rules_install)

    p = sub.add_parser("blender", help="run a bpy script headless and print its output")
    p.add_argument("script")
    p.add_argument("args", nargs="*", help="passed to the script as sys.argv[1:] (put them after --)")
    p.add_argument("--blend", help=".blend file to open first")
    p.add_argument("--prefs", action="store_true", help="use your Blender preferences/add-ons (default: factory startup)")
    p.add_argument("--timeout", type=int, default=1800)
    p.set_defaults(fn=cmd_blender)

    p = sub.add_parser("av-check", help="optional: Codex (ChatGPT plan) looks at the frames and listens to the sound of a file")
    p.add_argument("media")
    p.add_argument("--ask", default="", help="a specific question, e.g. 'does each impact sound land on its hit?'")
    p.add_argument("--start", type=float, default=0, help="seconds")
    p.add_argument("--end", type=float, help="seconds")
    p.add_argument("--frames", type=int, default=32, help="frames per part of at most 30 s (default 32)")
    p.add_argument("--out", help="also write the notes to this markdown file")
    p.set_defaults(fn=cmd_av_check)

    npj = sub.add_parser("new-project", help="bootstrap a new Unity game project (used by the new-unity-project skill)")
    nsub = npj.add_subparsers(dest="ncmd", required=True)
    p = nsub.add_parser("sources", help="owned asset packs (Asset Store cache + your packs folder) as JSON")
    p.set_defaults(fn=cmd_np_sources)
    for name, fn in (("plan", cmd_np_plan), ("run", cmd_np_run)):
        p = nsub.add_parser(name)
        p.add_argument("--answers", required=True, help="answers.json written by the skill")
        p.add_argument("--parent", default=DEFAULT_PARENT)
        if name == "run":
            p.add_argument("--skip", default="", help="comma list of steps to skip")
        p.set_defaults(fn=fn)

    p = sub.add_parser("home", help="print the studio data folder (project cards, concepts, settings), creating it if needed")
    p.set_defaults(fn=cmd_home)

    p = sub.add_parser("setup", help="check and fix first-run prerequisites (checklist)")
    p.add_argument("--check", action="store_true", help="only check: fast, never installs or prompts")
    p.add_argument("--repos", help="game projects folder, instead of asking")
    p.set_defaults(fn=cmd_setup)

    p = sub.add_parser("batch", help="batch approvals for paid generation (main session only)")
    bsub = p.add_subparsers(dest="bcmd", required=True)
    q = bsub.add_parser("approve", help="record the owner's yes for COUNT calls of GATE")
    q.add_argument("gate")
    q.add_argument("count", type=int)
    q.add_argument("--hours", type=float, default=12)
    q.add_argument("--note", default="")
    q.set_defaults(fn=cmd_batch)
    for name in ("list", "clear"):
        bsub.add_parser(name).set_defaults(fn=cmd_batch)

    p = sub.add_parser("board", help="render Docs/STATUS.md into a self-contained Docs/STATUS.html")
    p.add_argument("project", nargs="?")
    p.add_argument("--no-open", action="store_true", help="do not open the browser")
    p.set_defaults(fn=cmd_board)

    job = sub.add_parser("job", help="file-based jobs in <project>/.studio/jobs")
    jsub = job.add_subparsers(dest="jcmd", required=True)
    p = jsub.add_parser("new")
    p.add_argument("project")
    p.add_argument("pipeline")
    p.add_argument("slug")
    p.add_argument("--title")
    p.add_argument("--goal")
    p.add_argument("--only", nargs="*", help="keep only these stage ids")
    p.add_argument("--role", nargs="*", help="override roles: stage=role")
    p.add_argument("--briefs-dir")
    p.set_defaults(fn=cmd_job_new)
    for name, fn in (("status", cmd_job_status), ("next", cmd_job_next)):
        p = jsub.add_parser(name)
        p.add_argument("project")
        p.add_argument("job", nargs="?" if name == "status" else None)
        p.set_defaults(fn=fn)
    for name, fn in (("start", cmd_job_start), ("done", cmd_job_done), ("approve", cmd_job_approve),
                     ("fail", cmd_job_fail), ("reset", cmd_job_reset)):
        p = jsub.add_parser(name)
        p.add_argument("project")
        p.add_argument("job")
        p.add_argument("step")
        p.add_argument("--note")
        if name == "done":
            p.add_argument("--force", action="store_true")
        p.set_defaults(fn=fn)

    args = ap.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")  # non-ASCII names and ✓ through a cp1252 pipe
    return args.fn(args)


if __name__ == "__main__":
    refresh_path()  # tools `studio setup` installed earlier in this session are not on the inherited PATH
    sys.exit(main())
