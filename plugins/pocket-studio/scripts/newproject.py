"""New Unity project bootstrap (`studio new-project`)."""
from __future__ import annotations

import datetime as dt
import importlib.util
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unicodedata
import zipfile
from pathlib import Path

_TR = str.maketrans({"ı": "i", "İ": "I"})


def validate_codename(codename: str) -> str:
    """Return the codename if it is PascalCase ASCII (letters/digits), else raise ValueError."""
    if not re.fullmatch(r"[A-Z][A-Za-z0-9]*", codename):
        raise ValueError(f"invalid codename {codename!r}: must match ^[A-Z][A-Za-z0-9]*$")
    return codename


def product_name(title: str) -> str:
    """Game title -> ASCII PascalCase productName (digit-leading gets a 'Game' prefix)."""
    text = unicodedata.normalize("NFKD", title.translate(_TR))
    text = "".join(c for c in text if not unicodedata.combining(c))
    words = re.split(r"[^A-Za-z0-9]+", text)
    name = "".join(w[:1].upper() + w[1:] for w in words if w)
    return "Game" + name if name[:1].isdigit() else name


def app_id(codename: str, prefix: str) -> str:
    """Android/iOS application id for a codename under the studio's reverse-domain prefix (e.g. com.mystudio)."""
    if not re.fullmatch(r"[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+", prefix):
        raise ValueError(f"invalid app_id_prefix {prefix!r}: use a reverse domain such as com.mystudio")
    return f"{prefix}.{codename.lower()}"


def project_dir(codename: str, parent: Path) -> Path:
    """Project folder path under parent; refuses to reuse an existing folder."""
    path = Path(parent) / f"Project_{codename}"
    if path.exists():
        raise FileExistsError(f"{path} already exists")
    return path


_VERSION = re.compile(r"(\d+)\.(\d+)\.(\d+)f(\d+)")
_MODULE = {"pc": "Windows", "mobile": "Android"}


def pick_editor(editors: list[dict], platforms: list[str], allow_add_modules: bool = False) -> dict:
    """Newest installed stable (6000.*f*) editor carrying the modules the platforms need. With allow_add_modules,
    when none has Android, the newest stable one with Windows is returned with add_modules: ["android"]."""
    need = {_MODULE[p] for p in platforms}
    stable = [(tuple(map(int, m.groups())), e) for e in editors
              if e["version"].startswith("6000.") and (m := _VERSION.fullmatch(e["version"]))]
    fits = [f for f in stable if all(n in f[1].get("modules", "") for n in need)]
    if fits:
        return max(fits, key=lambda f: f[0])[1]
    base = [f for f in stable if "Windows" in f[1].get("modules", "")]
    if allow_add_modules and "Android" in need and base:
        return {**max(base, key=lambda f: f[0])[1], "add_modules": ["android"]}
    have = "; ".join(f"{e['version']} [{e.get('modules', '')}]" for e in editors)
    raise LookupError(f"no installed stable 6000.*f* editor with modules {sorted(need)}; installed: {have}")


def pick_pipeline(dimension: str, platforms: list[str], look: str) -> str:
    """URP by default; HDRP only for PC-only realistic 3D; never Built-in."""
    return "hdrp" if dimension == "3d" and look == "realistic" and set(platforms) == {"pc"} else "urp"


def pick_template(templates: list[dict], pipeline: str, dimension: str) -> str:
    """Template id for pipeline + dimension; prefers blank/empty, core templates only."""
    keys = ("urp", "universal") if pipeline == "urp" else ("hdrp",)
    found = [t for t in templates
             if t.get("type") == "CORE"
             and any(k in t["name"] for k in keys)
             and (("2d" in t["name"]) == (dimension == "2d"))]
    if not found:
        raise LookupError(f"no core {pipeline} {dimension} template; available: {[t['name'] for t in templates]}")
    found.sort(key=lambda t: not any(w in t["name"] for w in ("blank", "empty")))
    return found[0]["name"]


ASSET_STORE = Path(os.environ.get("APPDATA", "")) / "Unity" / "Asset Store-5.x"


def pack_roots(env=os.environ, config: dict | None = None) -> list[Path]:
    """Where bought asset packs may already be: Unity's Asset Store cache and, if set, the user's own packs folder
    (POCKET_STUDIO_ASSET_PACKS or `asset_packs` in config.json)."""
    own = env.get("POCKET_STUDIO_ASSET_PACKS") or (_config() if config is None else config).get("asset_packs")
    return [ASSET_STORE] + ([Path(own)] if own else [])


def _studio():
    spec = importlib.util.spec_from_file_location("studio", Path(__file__).with_name("studio.py"))
    studio = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(studio)  # loaded fresh so POCKET_STUDIO_HOME is read now
    return studio


def _config() -> dict:
    studio = _studio()
    return studio.load_config(studio.CONFIG)


# Optional extras. Source order: GitHub UPM (latest tag) > the user's packs folder > Asset Store cache.
SOURCES = {
    "dotween-pro": {"git": None, "pattern": r"DOTween Pro"},
    "odin": {"git": None, "pattern": r"Odin Inspector"},
    "zenject": {"pattern": r"Extenject",
                "git": "https://github.com/Mathijs-Bakker/Extenject.git?path=UnityProject/Assets/Plugins/Zenject/Source"},
    "fishnet": {"pattern": r"FishNet",
                "git": "https://github.com/FirstGearGames/FishNet.git?path=Assets/FishNet"},
    "fishysteamworks": {"pattern": r"FishySteamworks",
                        "git": "https://github.com/FirstGearGames/FishySteamworks.git?path=FishNet/Plugins/FishySteamworks"},
}


def _guess_pipeline(name: str) -> str:
    # shortcut: name-based pipeline guess, read the package's shaders if guesses mislead
    n = name.lower()
    if "hdrp" in n:
        return "hdrp"
    if "urp" in n or "universal" in n:
        return "urp"
    if re.search(r"built-?in|birp", n):
        return "built-in"
    return "unknown"


def owned_packages(roots: list[Path]) -> list[dict]:
    """.unitypackage (recursive) and .zip files under each existing root."""
    found = []
    for root in map(Path, roots):
        if not root.is_dir():
            continue
        source = "asset-store" if root == ASSET_STORE else "folder"
        for f in sorted(p for p in root.rglob("*") if p.is_file() and p.suffix.lower() in (".unitypackage", ".zip")):
            found.append({"name": f.stem, "path": str(f), "source": source, "pipeline": _guess_pipeline(f.stem)})
    return found


def find_owned(packages: list[dict], pattern: str) -> dict | None:
    """First pack matching pattern, a copy in the user's packs folder before an Asset Store cache copy."""
    hits = [p for p in packages if re.search(pattern, p["name"], re.I)]
    return min(hits, key=lambda p: p["source"] != "folder", default=None)


def pick_latest_tag(ls_remote_output: str) -> str | None:
    """Highest version-like tag in `git ls-remote --tags --refs` output; non-numeric tags ignored."""
    best = None
    for m in re.finditer(r"refs/tags/(v?(\d+(?:\.\d+)*))\s*$", ls_remote_output, re.M):
        key = tuple(map(int, m.group(2).split(".")))
        if best is None or key > best[0]:
            best = (key, m.group(1))
    return best[1] if best else None


def _kill_tree(proc: subprocess.Popen) -> None:
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True, timeout=10)
    else:
        os.killpg(proc.pid, signal.SIGKILL)
    proc.wait(timeout=5)


def run_bounded(cmd: list[str], timeout: int) -> tuple[int, str]:
    """(returncode, stdout+stderr); never waits for a credential prompt or window; raises TimeoutExpired."""
    exe = shutil.which(cmd[0]) or cmd[0]  # resolves .cmd shims without going through a shell
    # A temp file, not a pipe: a grandchild (git-remote-https) holding a pipe open would outlive the timeout.
    with tempfile.TemporaryFile() as buf:
        proc = subprocess.Popen([exe, *cmd[1:]], stdout=buf, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                env={**os.environ, "GIT_TERMINAL_PROMPT": "0", "GCM_INTERACTIVE": "never"},
                                start_new_session=os.name != "nt")
        try:
            rc = proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            _kill_tree(proc)
            raise
        buf.seek(0)
        return rc, buf.read().decode("utf-8", "replace")


def latest_tag(url: str) -> str | None:
    try:
        # UPM's ?path= query is not part of the git remote; GitHub answers 403 when it is passed along
        rc, out = run_bounded(["git", "ls-remote", "--tags", "--refs", url.split("?")[0]], 30)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return pick_latest_tag(out) if rc == 0 else None


def _tagged(url: str, tags=latest_tag) -> str:
    t = tags(url)
    return f"{url}#{t}" if t else url


def pick_source(key: str, owned: list[dict], tags=latest_tag) -> tuple[str, str] | None:
    """First source that has SOURCES[key]: ("git", url#tag), ("folder", path), ("cache", path)."""
    src = SOURCES[key]
    if src["git"]:
        return "git", _tagged(src["git"], tags)
    hit = find_owned(owned, src["pattern"]) if src["pattern"] else None
    if hit:
        return ("folder" if hit["source"] == "folder" else "cache"), hit["path"]
    return None


COPLAY = "https://github.com/CoplayDev/unity-mcp.git?path=/MCPForUnity#main"
_COMMON_REGISTRY = ["com.unity.inputsystem", "com.unity.cinemachine", "com.unity.timeline",
                    "com.unity.test-framework", "com.unity.localization", "com.unity.recorder"]
_NGO = ["com.unity.netcode.gameobjects", "com.unity.transport",
        "com.unity.multiplayer.playmode", "com.unity.multiplayer.tools"]
_VCONTAINER = "https://github.com/hadashiA/VContainer.git?path=VContainer/Assets/VContainer"
_NUGET = "https://github.com/GlitchEnzo/NuGetForUnity.git?path=/src/NuGetForUnity"
# answers["extras"]: git packages and asmdef references each one adds. Nothing here is installed unless asked for.
EXTRAS = {
    "unitask": (["https://github.com/Cysharp/UniTask.git?path=src/UniTask/Assets/Plugins/UniTask"], ["UniTask"]),
    "r3": (["https://github.com/Cysharp/R3.git?path=src/R3.Unity/Assets/R3.Unity", _NUGET], ["R3.Unity"]),
    "steamworks.net": (["https://github.com/rlabrecque/Steamworks.NET.git?path=/com.rlabrecque.steamworks.net"], []),
    "dotween-pro": ([], []),
    "odin": ([], []),
}
DI = ("none", "vcontainer", "zenject")


def resolve(answers: dict, editors: list[dict], templates: list[dict], owned: list[dict], parent: Path,
            tags=latest_tag) -> dict:
    """Turn the skill's answers plus the machine's state into the full bootstrap plan."""
    codename = validate_codename(answers["codename"])
    title = answers["title"]
    pname = product_name(title)
    if not pname:
        raise ValueError("title gives an empty productName")
    folder = project_dir(codename, parent)
    platforms, dimension = answers["platforms"], answers["dimension"]
    pc = "pc" in platforms
    pipeline = pick_pipeline(dimension, platforms, answers["look"])
    mp, di = answers.get("multiplayer"), answers.get("di") or "none"
    if di not in DI:
        raise ValueError(f"unknown di {di!r}: use one of {', '.join(DI)}")
    extras = list(dict.fromkeys(answers.get("extras") or []))
    unknown = [x for x in extras if x not in EXTRAS]
    if unknown:
        raise ValueError(f"unknown extras {unknown}: use {', '.join(EXTRAS)}")
    company = answers.get("company") or "DefaultCompany"

    registry = list(_COMMON_REGISTRY)
    if dimension == "2d":
        registry.append("com.unity.feature.2d")
    if mp == "ngo":
        registry += _NGO
    git = [u for x in extras for u in EXTRAS[x][0]]
    if di == "vcontainer":
        git.append(_VCONTAINER)
    upm = registry + [_tagged(u, tags) for u in git]

    wanted = [x for x in extras if x in SOURCES] + (["zenject"] if di == "zenject" else [])
    if mp == "fishnet":
        wanted += ["fishnet"] + (["fishysteamworks"] if pc else [])
    packs, missing = [], []
    for key in wanted:
        hit = pick_source(key, owned, tags)
        if hit is None:
            missing.append(key)
        else:
            (upm if hit[0] == "git" else packs).append(hit[1])
    upm.append(COPLAY)
    packs += list(answers.get("environment", [])) + list(answers.get("characters", []))

    refs = ["Unity.InputSystem", "Unity.TextMeshPro"] + [r for x in extras for r in EXTRAS[x][1]]
    if di != "none":
        refs.append({"vcontainer": "VContainer", "zenject": "Zenject"}[di])
    if mp == "ngo":
        refs.append("Unity.Netcode.Runtime")
    elif mp == "fishnet":
        refs.append("FishNet.Runtime")  # asmdef name in FishNet's Assets/FishNet/Runtime (GitHub UPM package)

    return {"codename": codename, "title": title, "project_dir": folder, "product_name": pname,
            "app_id": app_id(codename, answers.get("app_id_prefix") or "com.defaultcompany"), "company": company,
            "editor": pick_editor(editors, platforms, allow_add_modules=True),
            "pipeline": pipeline, "template": pick_template(templates, pipeline, dimension),
            "build_target": "StandaloneWindows64" if pc else "Android", "upm": upm,
            "unitypackages": packs, "missing": missing, "asmdef_refs": refs, "answers": {**answers, "di": di, "extras": extras}}


_ASMDEF_DEPS = {"Core": [], "Gameplay": ["Core"], "UI": ["Core", "Gameplay"],
                "Editor": ["Core", "Gameplay", "UI"], "Tests": ["Core", "Gameplay", "UI", "Editor"]}


def asmdefs(plan: dict) -> dict[str, dict]:
    """Game asmdefs keyed by project-relative path ."""
    c, out = plan["codename"], {}
    for part, deps in _ASMDEF_DEPS.items():
        d = {"name": f"{c}.{part}", "rootNamespace": "Game",
             "references": [f"{c}.{p}" for p in deps] + plan["asmdef_refs"],
             "includePlatforms": ["Editor"] if part in ("Editor", "Tests") else [], "excludePlatforms": [],
             "allowUnsafeCode": False, "overrideReferences": False, "precompiledReferences": [],
             "autoReferenced": True, "defineConstraints": [], "versionDefines": [], "noEngineReferences": False}
        if part == "Tests":
            d.update(references=d["references"] + ["UnityEngine.TestRunner", "UnityEditor.TestRunner"],
                     overrideReferences=True, precompiledReferences=["nunit.framework.dll"],
                     autoReferenced=False, defineConstraints=["UNITY_INCLUDE_TESTS"])
        out[f"Assets/_Game/Scripts/{part}/{c}.{part}.asmdef"] = d
    return out


# ---------------------------------------------------------------- run

STEPS = ["create", "folders", "packages", "unitypackages", "settings", "scenes", "verify", "git", "studio", "mcp",
         "commit"]
TEMPLATES = Path(__file__).resolve().parents[1] / "templates" / "unity"
GAME_FOLDERS = ["Characters", "FX", "Gameplay", "MaterialLibrary", "Models", "Objects", "Scripts", "Settings", "Sound",
                "UI", "_Levels"]
PHASE_TIMEOUT = 1800


def subprocess_runner(cmd: list[str], cwd: Path, timeout: int) -> int:
    exe = shutil.which(cmd[0]) or cmd[0]  # finds .exe/.cmd shims without a shell
    try:
        return subprocess.run([exe, *cmd[1:]], cwd=cwd, timeout=timeout, stdin=subprocess.DEVNULL).returncode
    except subprocess.TimeoutExpired:
        return 124


def _call(runner, cmd: list, cwd: Path, timeout: int = 120, what: str = "") -> None:
    cmd = [str(c) for c in cmd]
    rc = runner(cmd, Path(cwd), timeout)
    if rc != 0:
        raise RuntimeError(f"{what or cmd[0]}: `{' '.join(cmd)}` exited {rc}")


def _editor(plan: dict, step: str, *args) -> list[str]:
    d = Path(plan["project_dir"])
    return [str(c) for c in (plan["editor"]["location"], "-batchmode", "-projectPath", d,
                             "-buildTarget", plan["build_target"], *args, "-logFile", f"{d}/Logs/studio-{step}.log")]


def _phase(plan: dict, runner, step: str, method: str) -> dict:
    """Run one StudioProjectSetup entry point; it reports through Library/StudioSetup/<step>.json."""
    d = Path(plan["project_dir"])
    setup = d / "Library" / "StudioSetup"
    setup.mkdir(parents=True, exist_ok=True)
    (setup / "plan.json").write_text(json.dumps(plan, default=str, indent=2), encoding="utf-8")
    out = setup / f"{step}.json"
    out.unlink(missing_ok=True)  # a stale result must not pass for this run
    rc = runner(_editor(plan, step, "-executeMethod", f"Studio.ProjectSetup.StudioProjectSetup.{method}"),
                d, PHASE_TIMEOUT)
    data = json.loads(out.read_text(encoding="utf-8")) if out.exists() else None
    if rc != 0 or not data or data.get("ok") is not True:
        reason = (data or {}).get("error") or (f"{out.name} missing" if data is None else f"exit {rc}")
        raise RuntimeError(f"{step}: {method} failed ({reason}); log: {d}/Logs/studio-{step}.log")
    for item in data.get("unavailable", []):  # kept in the state file and shown in the summary
        if f"{step}: {item}" not in plan["missing"]:
            plan["missing"].append(f"{step}: {item}")
    return data


def _registered(upm_id: str, installed: list[str]) -> bool:
    if "://" in upm_id or "@" in upm_id:  # git dependency: packageId is "<name>@<url>"
        return any("@" + upm_id.split("#")[0] in i for i in installed)
    return any(i.startswith(upm_id + "@") for i in installed)


def _copy(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)


def step_create(plan, runner):
    d = Path(plan["project_dir"])
    if plan["editor"].get("add_modules"):  # Android on demand; --child-modules brings SDK/NDK and OpenJDK
        ed = plan["editor"]
        _call(runner, ["unity", "install-modules", "--editor-version", ed["version"], "-m", *ed["add_modules"], "--child-modules",
                       "--accept-eula"], d.parent, PHASE_TIMEOUT, "install-modules")
    # Unity CLI 1.x: --bare = template only (we add our own folders); --no-cloud = never create a Unity Cloud project
    _call(runner, ["unity", "projects", "create", d.name, "--output-dir", d.parent, "--editor-version",
                   plan["editor"]["version"], "--template", plan["template"], "--bare", "--no-cloud",
                   "--non-interactive"],
          d.parent, PHASE_TIMEOUT, "create")
    if not (d / "ProjectSettings" / "ProjectVersion.txt").exists():
        raise RuntimeError(f"create: no Unity project at {d}")


def step_folders(plan, runner):
    d = Path(plan["project_dir"])
    for name in GAME_FOLDERS:
        (d / "Assets" / "_Game" / name).mkdir(parents=True, exist_ok=True)
    for src in (TEMPLATES / "ProjectSetup").iterdir():
        _copy(src, d / "Assets/_Game/Scripts/Editor/ProjectSetup" / src.name)
    r3 = next((u for u in plan["upm"] if "github.com/Cysharp/R3.git" in u), None)
    if r3:  # NuGetForUnity restores it when it first loads; R3 core must match the R3.Unity tag
        config = (TEMPLATES / "packages.config").read_text(encoding="utf-8")
        if "#" in r3:
            config = re.sub(r'(id="R3" version=")[^"]+', rf'\g<1>{r3.split("#")[1].lstrip("v")}', config)
        (d / "Assets" / "packages.config").write_text(config, encoding="utf-8")


def step_packages(plan, runner):
    data = _phase(plan, runner, "packages", "InstallPackages")
    lost = [u for u in plan["upm"] if not _registered(u, data.get("installed", []))]
    if lost:
        raise RuntimeError(f"packages: not registered after the install: {', '.join(lost)}")


def _import(plan, runner, pack: Path) -> None:
    d = Path(plan["project_dir"])
    if runner(["unity", "assets", "import", str(pack), "--project-path", str(d)], d, PHASE_TIMEOUT) == 0:
        return
    _call(runner, _editor(plan, "import", "-importPackage", pack, "-quit"), d, PHASE_TIMEOUT, f"import {pack.name}")


def step_unitypackages(plan, runner):
    for pack in map(Path, plan["unitypackages"]):
        if not pack.is_file():
            plan["missing"].append(f"not found: {pack}")
        elif pack.suffix.lower() != ".zip":
            _import(plan, runner, pack)
        else:
            with zipfile.ZipFile(pack) as z, tempfile.TemporaryDirectory() as tmp:
                inner = sorted(n for n in z.namelist() if n.lower().endswith(".unitypackage"))
                if not inner:
                    plan["missing"].append(f"manual import: {pack.name}")
                    continue
                _import(plan, runner, Path(z.extract(inner[0], tmp)))


def step_settings(plan, runner):
    d = Path(plan["project_dir"])
    di = {"none": "Plain", "vcontainer": "VContainer", "zenject": "Zenject"}[plan["answers"]["di"]]
    for src in [*(TEMPLATES / "Bootstrap" / di).glob("*.cs"), TEMPLATES / "Bootstrap" / "DebugFlyCamera.cs"]:
        _copy(src, d / "Assets/_Game/Scripts/Core" / src.name)
    for rel, asmdef in asmdefs(plan).items():
        (d / rel).parent.mkdir(parents=True, exist_ok=True)
        (d / rel).write_text(json.dumps(asmdef, indent=4) + "\n", encoding="utf-8")
    _phase(plan, runner, "settings", "ApplySettings")


def step_scenes(plan, runner):
    _phase(plan, runner, "scenes", "CreateScenes")


def step_verify(plan, runner):
    v = _phase(plan, runner, "verify", "Verify")
    targets = ["Standalone"] + (["Android", "iPhone"] if "mobile" in plan["answers"]["platforms"] else [])
    want = {"companyName": plan["company"], "productName": plan["product_name"],
            "appIds": {t: plan["app_id"] for t in targets}, "backends": {t: "IL2CPP" for t in targets},
            "colorSpace": "Linear", "activeInputHandler": 1, "windowsApis": ["Direct3D11"], "compileFailed": False}
    if plan["pipeline"] != "hdrp":  # HDRP packs wait for the owner's HDRP Wizard; their pink list goes to the summary
        want["pinkMaterials"] = []
    bad = [f"{k} is {v.get(k)!r}, expected {w!r}" for k, w in want.items() if v.get(k) != w]
    if not str((v.get("scenes") or [""])[0]).endswith("/Bootstrap.unity"):
        bad.append(f"scenes {v.get('scenes')!r} do not start with Bootstrap")
    if bad:
        raise RuntimeError("verify: " + "; ".join(bad))


def step_git(plan, runner):
    d = Path(plan["project_dir"])
    if not (d / ".git").exists():
        _call(runner, ["git", "init", "-q", "-b", "main"], d, what="git")
    shutil.copyfile(TEMPLATES / "gitignore", d / ".gitignore")
    shutil.copyfile(TEMPLATES / "gitattributes", d / ".gitattributes")
    _call(runner, ["git", "lfs", "install", "--local"], d, what="git")


def step_studio(plan, runner):
    d, a = Path(plan["project_dir"]), plan["answers"]
    root, script = _studio().DATA_ROOT, Path(__file__).with_name("studio.py")
    slug = plan["codename"].lower()
    card = f"knowledge/projects/{slug}.md"
    (d / "CLAUDE.md").write_text((TEMPLATES / "CLAUDE.md.tmpl").read_text(encoding="utf-8").format(
        title=plan["title"], codename=plan["codename"], card=slug, pipeline=plan["pipeline"].upper(),
        platforms=", ".join(a["platforms"]), multiplayer=a.get("multiplayer") or "none", di=a["di"],
        camera=a.get("camera") or "n/a", extras=", ".join(a["extras"]) or "none"), encoding="utf-8")
    _call(runner, [sys.executable, script, "rules", "install", d], d, what="studio rules install")

    overrides = root / "registry" / "overrides.json"
    (root / "knowledge" / "projects").mkdir(parents=True, exist_ok=True)
    if not overrides.exists():
        overrides.parent.mkdir(parents=True, exist_ok=True)
        overrides.write_text("{}\n", encoding="utf-8")
    text = overrides.read_text(encoding="utf-8")
    if f"project-{slug}" not in json.loads(text):
        entry = {"product": plan["title"], "status": "active", "card": card}
        body = text.rstrip()
        if not body.endswith("}"):
            raise RuntimeError(f"studio: unexpected {overrides} layout")
        new = body[:-1].rstrip() + ("" if body[:-1].strip() == "{" else ",") + f'\n  "project-{slug}": {json.dumps(entry, ensure_ascii=False)}\n}}\n'
        json.loads(new)  # never write a broken registry
        overrides.write_text(new, encoding="utf-8")

    card_path = root / card
    if not card_path.exists():
        filled = (TEMPLATES.parent / "knowledge" / "project.md").read_text(encoding="utf-8")
        for old, value in {"<Product name>": plan["title"], "<repo>": d.name,
                           "<brand>": plan["company"],
                           "<active | maintenance | paused | prototype>": "active",
                           "<yyyy-mm-dd>": dt.date.today().isoformat()}.items():
            filled = filled.replace(old, value)
        card_path.write_text(filled, encoding="utf-8")
    _call(runner, [sys.executable, script, "scan"], root, what="studio scan")


def step_mcp(plan, runner):
    d = Path(plan["project_dir"])
    if runner(["claude", "mcp", "get", "UnityMCP"], d, 60) == 0:
        return
    _call(runner, ["claude", "mcp", "add", "UnityMCP", "--scope", "local", "--", "uvx", "--from", "mcpforunityserver",
                   "mcp-for-unity"], d, what="mcp")


def step_commit(plan, runner):
    d = Path(plan["project_dir"])
    # safecrlf off: with autocrlf=true git warns once per text file (thousands of lines for a Unity project)
    _call(runner, ["git", "-c", "core.safecrlf=false", "add", "-A"], d, 600, "commit")
    # A new user may have no git identity yet: use a placeholder for this one commit and leave their config alone.
    who = [] if runner(["git", "config", "user.email"], d, 60) == 0 else \
        ["-c", "user.name=Pocket Studio", "-c", "user.email=pocket-studio@localhost"]
    _call(runner, ["git", *who, "commit", "-q", "-m", f"chore: new project {plan['title']}"], d, 600, "commit")


def run(plan: dict, runner=subprocess_runner, skip: set[str] = frozenset()) -> dict:
    """Run the bootstrap steps in order, skipping finished ones; state lives in <project>/.studio/new-project.json."""
    d = Path(plan["project_dir"])
    state_file = d / ".studio" / "new-project.json"
    plan = {**plan, "missing": list(plan["missing"])}
    done = []
    if state_file.exists():
        state = json.loads(state_file.read_text(encoding="utf-8"))
        done = state["done"]
        plan["missing"] += [m for m in state["plan"].get("missing", []) if m not in plan["missing"]]
    elif d.exists() and any(d.iterdir()):
        raise FileExistsError(f"{d} exists and was not started by new-project; refusing to touch it")
    def save(steps):
        state_file.parent.mkdir(parents=True, exist_ok=True)
        state_file.write_text(json.dumps({"plan": plan, "done": steps}, default=str, indent=2), encoding="utf-8")

    skipped = []
    for step in STEPS:
        if step in done:
            print(f"[new-project] {step}: already done", flush=True)
            continue
        if step in skip:
            skipped.append(step)
            print(f"[new-project] {step}: skipped", flush=True)
            continue
        t0 = time.monotonic()
        if step == "commit":  # the state file goes into this commit, so it says "done" up front (clean tree after)
            save(done + [step])
        try:
            globals()[f"step_{step}"](plan, runner)
        except BaseException:
            if step == "commit":
                save(done)
            raise
        done.append(step)
        print(f"[new-project] {step}: done ({time.monotonic() - t0:.0f} s)", flush=True)
        save(done)
    verify = d / "Library" / "StudioSetup" / "verify.json"
    return {"done": done, "skipped": skipped, "missing": plan["missing"],
            "verify": json.loads(verify.read_text(encoding="utf-8")) if verify.exists() else {}}
