import contextlib
import importlib.util
import io
import json
import os
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("newproject", ROOT / "plugins/pocket-studio/scripts/newproject.py")
np = importlib.util.module_from_spec(spec)
spec.loader.exec_module(np)


class NamingTests(unittest.TestCase):
    def test_product_name(self):
        self.assertEqual(np.product_name("The Last Lamp is Out"), "TheLastLampIsOut")
        self.assertEqual(np.product_name("Çılgın Şef: İkinci Tur!"), "CilginSefIkinciTur")
        self.assertEqual(np.product_name("2 Fast 2 Grill"), "Game2Fast2Grill")
        self.assertEqual(np.product_name("NOVA"), "NOVA")

    def test_app_id(self):
        self.assertEqual(np.app_id("EmberCrew", "com.mystudio"), "com.mystudio.embercrew")
        for bad in ("mystudio", "com.My Studio", ""):
            with self.assertRaises(ValueError):
                np.app_id("EmberCrew", bad)

    def test_codename_rules(self):
        for bad in ("emberCrew", "Ember Crew", "Fire-1", ""):
            with self.assertRaises(ValueError):
                np.validate_codename(bad)
        self.assertEqual(np.validate_codename("EmberCrew"), "EmberCrew")

    def test_existing_folder_refused(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "Project_Taken").mkdir()
            with self.assertRaises(FileExistsError):
                np.project_dir("Taken", Path(d))
            self.assertEqual(np.project_dir("Fresh", Path(d)), Path(d) / "Project_Fresh")

EDITORS = [{"version": "6000.6.0f1", "location": "a", "modules": "Web, Windows"},
           {"version": "6000.5.7f1", "location": "b", "modules": "Android, Android SDK & NDK Tools, OpenJDK, Web, Windows"},
           {"version": "6000.7.0b2", "location": "c", "modules": "Android, Windows"},
           {"version": "6000.3.10f1", "location": "d", "modules": "Android, Windows"}]
TEMPLATES = json.loads((Path(__file__).parent / "fixtures/unity-templates.json").read_text(encoding="utf-8"))["data"]


class ChoiceTests(unittest.TestCase):
    def test_pick_editor(self):
        self.assertEqual(np.pick_editor(EDITORS, ["pc"])["version"], "6000.6.0f1")
        self.assertEqual(np.pick_editor(EDITORS, ["mobile"])["version"], "6000.5.7f1")  # beta skipped
        self.assertEqual(np.pick_editor(EDITORS, ["pc", "mobile"])["version"], "6000.5.7f1")
        with self.assertRaisesRegex(LookupError, "6000.6.0f1"):
            np.pick_editor(EDITORS[:1], ["mobile"])

    def test_pick_pipeline(self):
        self.assertEqual(np.pick_pipeline("3d", ["pc"], "realistic"), "hdrp")
        self.assertEqual(np.pick_pipeline("3d", ["pc", "mobile"], "realistic"), "urp")
        self.assertEqual(np.pick_pipeline("2d", ["pc"], "realistic"), "urp")
        self.assertEqual(np.pick_pipeline("3d", ["pc"], "stylized"), "urp")

    def test_pick_template(self):
        self.assertEqual(np.pick_template(TEMPLATES, "urp", "3d"), "com.unity.template.urp-blank")
        self.assertEqual(np.pick_template(TEMPLATES, "urp", "2d"), "com.unity.template.universal-2d")
        self.assertEqual(np.pick_template(TEMPLATES, "hdrp", "3d"), "com.unity.template.hdrp-blank")
        with self.assertRaises(LookupError):
            np.pick_template(TEMPLATES, "hdrp", "2d")


class PlanTests(unittest.TestCase):
    OWNED = [{"name": n, "path": f"C:/store/{n}.unitypackage", "source": "asset-store", "pipeline": "unknown"}
             for n in ("DOTween Pro", "Odin Inspector and Serializer", "Extenject Dependency Injection IOC",
                       "FishNet Networking Evolved")]

    def resolve(self, **over):
        a = {"codename": "EmberCrew", "title": "Ember Crew", "dimension": "3d", "platforms": ["pc"],
             "multiplayer": None, "look": "stylized", "di": "vcontainer", "camera": "third-person",
             "environment": ["C:/env.unitypackage"], "characters": [], "extras": list(np.EXTRAS)}
        owned = over.pop("owned", self.OWNED)
        a.update(over)
        with tempfile.TemporaryDirectory() as d:
            return np.resolve(a, EDITORS, TEMPLATES, owned, Path(d), tags=lambda url: "v9.9.9")

    def test_pick_latest_tag(self):
        out = "a\trefs/tags/v1.1.2\nb\trefs/tags/v1.10.0\nc\trefs/tags/v1.9.9\nd\trefs/tags/nightly\n"
        self.assertEqual(np.pick_latest_tag(out), "v1.10.0")
        self.assertIsNone(np.pick_latest_tag("d\trefs/tags/nightly\n"))

    def test_latest_tag_drops_upm_path_query(self):
        with mock.patch.object(np, "run_bounded", return_value=(0, "a\trefs/tags/2.5.10\n")) as run:
            self.assertEqual(np.latest_tag("https://github.com/Cysharp/UniTask.git?path=src/UniTask"), "2.5.10")
        self.assertEqual(run.call_args[0][0][-1], "https://github.com/Cysharp/UniTask.git")

    def test_latest_tag_never_opens_credential_window_and_gives_up_on_timeout(self):
        seen = {}

        class HangingGit:  # GCM account picker open: the process never ends on its own
            def __init__(self, cmd, **kw):
                seen.update(kw["env"])
                self.pid = 0

            def wait(self, timeout=None):
                raise subprocess.TimeoutExpired("git", timeout)

        with mock.patch.object(np.subprocess, "Popen", HangingGit), \
                mock.patch.object(np, "_kill_tree", lambda proc: seen.setdefault("killed", True)):
            self.assertIsNone(np.latest_tag("https://github.com/example/package.git"))
        self.assertEqual((seen["GCM_INTERACTIVE"], seen["GIT_TERMINAL_PROMPT"], seen["killed"]), ("never", "0", True))

    def test_resolve_pc_single_vcontainer(self):
        plan = self.resolve(platforms=["pc"], dimension="3d", di="vcontainer", multiplayer=None)
        self.assertIn("https://github.com/CoplayDev/unity-mcp.git?path=/MCPForUnity#main", plan["upm"])
        self.assertTrue(any("Steamworks.NET" in u for u in plan["upm"]))
        self.assertTrue(any("VContainer.git" in u and u.endswith("#v9.9.9") for u in plan["upm"]))
        self.assertEqual(plan["build_target"], "StandaloneWindows64")
        self.assertNotIn("com.unity.feature.2d", plan["upm"])
        self.assertEqual(plan["unitypackages"][-1], "C:/env.unitypackage")

    def test_mobile_plan_adds_android_when_missing(self):
        a = {"codename": "Fresh", "title": "Fresh", "dimension": "3d", "platforms": ["mobile"], "multiplayer": None,
             "look": "stylized", "di": "vcontainer"}
        with tempfile.TemporaryDirectory() as d:
            plan = np.resolve(a, EDITORS[:1], TEMPLATES, [], Path(d), tags=lambda url: "v9.9.9")
            self.assertEqual((plan["editor"]["version"], plan["editor"]["add_modules"]), ("6000.6.0f1", ["android"]))
            plan = np.resolve(a, EDITORS, TEMPLATES, [], Path(d), tags=lambda url: "v9.9.9")
        self.assertEqual(plan["editor"], EDITORS[1])  # an editor that already has Android wins, nothing to add
        self.assertNotIn("add_modules", EDITORS[0])
        with self.assertRaises(LookupError):  # still needs a stable Unity 6 with Windows to add Android to
            np.pick_editor([{"version": "6000.6.0f1", "location": "a", "modules": "Web"}], ["mobile"], True)

    def test_minimal_plan_needs_only_unity_packages_and_the_mcp(self):
        a = {"codename": "Tiny", "title": "Tiny", "dimension": "2d", "platforms": ["mobile"], "look": "stylized"}
        with tempfile.TemporaryDirectory() as d:
            plan = np.resolve(a, EDITORS, TEMPLATES, [], Path(d), tags=lambda url: "v9.9.9")
        self.assertEqual([u for u in plan["upm"] if "://" in u], [np.COPLAY])
        self.assertIn("com.unity.feature.2d", plan["upm"])
        self.assertEqual((plan["missing"], plan["unitypackages"], plan["build_target"]), ([], [], "Android"))
        self.assertEqual(plan["asmdef_refs"], ["Unity.InputSystem", "Unity.TextMeshPro"])
        self.assertEqual((plan["answers"]["di"], plan["company"], plan["app_id"]),
                         ("none", "DefaultCompany", "com.defaultcompany.tiny"))

    def test_unknown_di_or_extra_is_refused(self):
        for over in ({"di": "magic"}, {"extras": ["nope"]}):
            with self.assertRaises(ValueError):
                self.resolve(**over)

    def test_resolve_ngo(self):
        plan = self.resolve(multiplayer="ngo")
        for pkg in ("com.unity.netcode.gameobjects", "com.unity.transport",
                    "com.unity.multiplayer.playmode", "com.unity.multiplayer.tools"):
            self.assertIn(pkg, plan["upm"])
        self.assertIn("Unity.Netcode.Runtime", plan["asmdef_refs"])

    def test_missing_owned_pack_is_listed(self):
        plan = self.resolve(owned=[])
        self.assertIn("dotween-pro", plan["missing"])
        self.assertIn("odin", plan["missing"])

    def test_fishnet_pc_wants_fishysteamworks(self):
        plan = self.resolve(multiplayer="fishnet")
        self.assertIn("https://github.com/FirstGearGames/FishNet.git?path=Assets/FishNet#v9.9.9", plan["upm"])
        self.assertTrue(any(u.startswith("https://github.com/FirstGearGames/FishySteamworks.git") for u in plan["upm"]))
        self.assertFalse({"fishnet", "fishysteamworks"} & set(plan["missing"]))
        self.assertIn("FishNet.Runtime", plan["asmdef_refs"])

    def test_tags_none_means_no_suffix(self):
        a = {"codename": "X", "title": "X", "dimension": "3d", "platforms": ["pc"], "multiplayer": None,
             "look": "stylized", "di": "vcontainer", "environment": [], "characters": []}
        with tempfile.TemporaryDirectory() as d:
            plan = np.resolve(a, EDITORS, TEMPLATES, self.OWNED, Path(d), tags=lambda url: None)
        self.assertIn(np._VCONTAINER, plan["upm"])

    def test_resolve_rejects_bad_codename_and_empty_title(self):
        with self.assertRaises(ValueError):
            self.resolve(codename="bad name")
        with self.assertRaisesRegex(ValueError, "empty productName"):
            self.resolve(title="!!!")

    def test_asmdefs_vcontainer(self):
        files = np.asmdefs(self.resolve(codename="Fresh"))
        parts = ["Core", "Gameplay", "UI", "Editor", "Tests"]
        self.assertEqual(list(files), [f"Assets/_Game/Scripts/{p}/Fresh.{p}.asmdef" for p in parts])
        self.assertEqual([d["name"] for d in files.values()], [f"Fresh.{p}" for p in parts])
        for d in files.values():
            self.assertEqual(d["rootNamespace"], "Game")
        json.dumps(files)
        core = files["Assets/_Game/Scripts/Core/Fresh.Core.asmdef"]["references"]
        for ref in ("VContainer", "UniTask", "R3.Unity"):
            self.assertIn(ref, core)
        self.assertIn("Fresh.Core", files["Assets/_Game/Scripts/UI/Fresh.UI.asmdef"]["references"])
        self.assertEqual(files["Assets/_Game/Scripts/Editor/Fresh.Editor.asmdef"]["includePlatforms"], ["Editor"])
        tests = files["Assets/_Game/Scripts/Tests/Fresh.Tests.asmdef"]
        self.assertEqual(tests["includePlatforms"], ["Editor"])
        self.assertEqual(tests["defineConstraints"], ["UNITY_INCLUDE_TESTS"])
        self.assertTrue(tests["overrideReferences"])
        self.assertEqual(tests["precompiledReferences"], ["nunit.framework.dll"])

        zen = np.asmdefs(self.resolve(codename="Fresh", di="zenject"))["Assets/_Game/Scripts/Core/Fresh.Core.asmdef"]
        self.assertIn("Zenject", zen["references"])
        self.assertNotIn("VContainer", zen["references"])
        ngo = np.asmdefs(self.resolve(codename="Fresh", multiplayer="ngo"))["Assets/_Game/Scripts/Core/Fresh.Core.asmdef"]
        self.assertIn("Unity.Netcode.Runtime", ngo["references"])

    def test_owned_packages_scans_and_skips_missing_roots(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "pub").mkdir()
            (Path(d) / "pub" / "Nice Pack URP.unitypackage").write_bytes(b"")
            (Path(d) / "Other.zip").write_bytes(b"")
            (Path(d) / "readme.txt").write_text("x")
            got = np.owned_packages([Path(d), Path(d) / "nope"])
        self.assertEqual(sorted(p["name"] for p in got), ["Nice Pack URP", "Other"])
        self.assertEqual({p["name"]: p["pipeline"] for p in got}["Nice Pack URP"], "urp")
        self.assertEqual(np.find_owned(got, "other")["name"], "Other")

    def test_zenject_comes_from_github_when_repo_has_upm(self):
        plan = self.resolve(di="zenject")
        self.assertTrue(any(u.startswith("https://github.com/Mathijs-Bakker/Extenject.git") for u in plan["upm"]))
        self.assertFalse(any("Extenject" in p for p in plan["unitypackages"]))

    def test_own_folder_copy_beats_cache_copy(self):
        owned = self.OWNED + [{"name": "DOTween Pro", "path": "D:/packs/DOTween Pro.unitypackage", "source": "folder",
                               "pipeline": "unknown"}]
        plan = self.resolve(owned=owned)
        self.assertIn("D:/packs/DOTween Pro.unitypackage", plan["unitypackages"])
        self.assertNotIn("C:/store/DOTween Pro.unitypackage", plan["unitypackages"])

    def test_pick_source_order(self):
        owned = [{"name": "Fake Pack", "path": "C:/store/Fake.unitypackage", "source": "asset-store", "pipeline": "x"},
                 {"name": "Fake Pack", "path": "D:/packs/Fake.unitypackage", "source": "folder", "pipeline": "x"}]
        tags = lambda url: "1.2.3"
        full = {"git": "https://github.com/o/fake.git?path=Pkg", "pattern": "Fake"}
        cases = [(full, ("git", "https://github.com/o/fake.git?path=Pkg#1.2.3")),
                 ({**full, "git": None}, ("folder", "D:/packs/Fake.unitypackage")),
                 ({**full, "git": None, "pattern": "Nope"}, None)]
        for entry, want in cases:
            with mock.patch.dict(np.SOURCES, {"fake": entry}):
                self.assertEqual(np.pick_source("fake", owned, tags), want)
        with mock.patch.dict(np.SOURCES, {"fake": {**full, "git": None}}):
            self.assertEqual(np.pick_source("fake", owned[:1], tags), ("cache", "C:/store/Fake.unitypackage"))


PHASES ={"InstallPackages": "packages", "ApplySettings": "settings", "CreateScenes": "scenes", "Verify": "verify"}


class RunTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)  # git leaves read-only objects on Windows
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.verify_over = {}
        env = mock.patch.dict(os.environ, {"POCKET_STUDIO_HOME": str(self.tmp / "no-studio")})
        env.start()  # a run that forgets skip= can never write the real registry
        self.addCleanup(env.stop)

    def plan_in_tmp(self, **over):
        packs = self.tmp / "packs"
        packs.mkdir(exist_ok=True)
        with zipfile.ZipFile(packs / "Docs Only.zip", "w") as z:
            z.writestr("readme.txt", "no unitypackage here")
        with zipfile.ZipFile(packs / "Zipped Env.zip", "w") as z:
            z.writestr("inner/Zipped Env.unitypackage", b"pkg")
        (packs / "Hero.unitypackage").write_bytes(b"pkg")
        a = {"codename": "Fresh", "title": "Fresh Game", "dimension": "3d", "platforms": ["pc"],
             "multiplayer": None, "look": "stylized", "di": "vcontainer", "camera": "third-person",
             "extras": ["unitask", "r3"], "company": "Moss Lantern", "app_id_prefix": "com.mosslantern",
             "environment": [str(packs / "Zipped Env.zip"), str(packs / "Docs Only.zip")],
             "characters": [str(packs / "Hero.unitypackage"), str(packs / "Gone.unitypackage")]}
        a.update(over)
        return np.resolve(a, EDITORS, TEMPLATES, [], self.tmp / "work", tags=lambda url: "v9.9.9")

    def fake(self, stub):
        """Stubbed Unity/claude; git runs for real. create makes the folder, phases write passing results."""
        def runner(cmd, cwd, timeout):
            if cmd[0] == "git":
                return np.subprocess_runner(cmd, cwd, timeout)
            rc = stub(cmd, cwd, timeout)
            if rc:
                return rc
            if cmd[:3] == ["unity", "projects", "create"]:
                d = Path(cmd[cmd.index("--output-dir") + 1]) / cmd[3]
                (d / "ProjectSettings").mkdir(parents=True)
                (d / "ProjectSettings/ProjectVersion.txt").write_text("m_EditorVersion: 6000.6.0f1\n")
            if "-executeMethod" in cmd:
                setup = Path(cwd) / "Library/StudioSetup"
                plan = json.loads((setup / "plan.json").read_text(encoding="utf-8"))
                phase = PHASES[cmd[cmd.index("-executeMethod") + 1].rsplit(".", 1)[1]]
                installed = [u + "@1.0.0" if "://" not in u and "@" not in u else "pkg@" + u for u in plan["upm"]]
                data = {"ok": True, "installed": installed}
                if phase == "verify":
                    data.update({"companyName": plan["company"], "productName": plan["product_name"],
                                 "appIds": {"Standalone": plan["app_id"]}, "backends": {"Standalone": "IL2CPP"},
                                 "colorSpace": "Linear", "activeInputHandler": 1, "windowsApis": ["Direct3D11"],
                                 "scenes": ["Assets/_Game/_Levels/Bootstrap.unity", "Assets/_Game/_Levels/MainMenu.unity"],
                                 "packages": installed, "compileFailed": False, "pinkMaterials": []}, **self.verify_over)
                (setup / f"{phase}.json").write_text(json.dumps(data), encoding="utf-8")
            return 0
        return runner

    def test_run_resumes_after_failure(self):
        calls, failed = [], []

        def runner(cmd, cwd, timeout):
            calls.append(cmd)
            if "ApplySettings" in " ".join(cmd) and not failed:
                failed.append(1)
                return 1  # first ApplySettings crashes, the retry works
            return 0
        plan = self.plan_in_tmp()
        d = Path(plan["project_dir"])
        with self.assertRaisesRegex(RuntimeError, "settings"):
            np.run(plan, runner=self.fake(runner), skip={"studio", "mcp"})
        state = json.loads((d / ".studio/new-project.json").read_text())
        self.assertEqual(state["done"], ["create", "folders", "packages", "unitypackages"])
        self.assertTrue((d / "Assets/_Game/Scripts/Editor/ProjectSetup/StudioProjectSetup.cs").exists())
        self.assertTrue((d / "Assets/packages.config").exists())
        self.assertTrue((d / "Assets/_Game/_Levels").is_dir())
        imported = [c[3] for c in calls if c[:3] == ["unity", "assets", "import"]]
        self.assertEqual([Path(f).name for f in imported], ["Zipped Env.unitypackage", "Hero.unitypackage"])
        create = calls[0]
        self.assertEqual(create[:4], ["unity", "projects", "create", "Project_Fresh"])
        self.assertEqual(create[create.index("--template") + 1], plan["template"])
        phase = next(c for c in calls if "-executeMethod" in c)
        self.assertEqual(phase[0], "a")  # the editor binary itself, not `unity run`
        self.assertEqual(phase[phase.index("-buildTarget") + 1], "StandaloneWindows64")

        calls.clear()
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            result = np.run(plan, runner=self.fake(runner), skip={"studio", "mcp"})
        lines = buf.getvalue().splitlines()
        self.assertIn("[new-project] create: already done", lines)
        self.assertIn("[new-project] studio: skipped", lines)
        self.assertTrue(any(l.startswith("[new-project] settings: done (") for l in lines))
        self.assertFalse(any(c[:3] == ["unity", "projects", "create"] for c in calls))
        self.assertFalse(any("InstallPackages" in " ".join(c) for c in calls))
        self.assertEqual(result["done"], ["create", "folders", "packages", "unitypackages", "settings", "scenes",
                                          "verify", "git", "commit"])
        self.assertEqual(result["skipped"], ["studio", "mcp"])
        self.assertIn("manual import: Docs Only.zip", result["missing"])
        self.assertTrue(any("Gone.unitypackage" in m for m in result["missing"]))
        self.assertEqual(result["verify"]["colorSpace"], "Linear")
        self.assertTrue((d / "Assets/_Game/Scripts/Core/GameLifetimeScope.cs").exists())
        self.assertTrue((d / "Assets/_Game/Scripts/Core/DebugFlyCamera.cs").exists())
        self.assertTrue((d / "Assets/_Game/Scripts/Core/Fresh.Core.asmdef").exists())

    def test_plain_project_gets_the_bootstrap_and_a_first_registry(self):
        plan = self.plan_in_tmp(di="none", extras=[])
        home = self.tmp / "home"  # does not exist yet: a new user's data folder
        with mock.patch.dict(os.environ, {"POCKET_STUDIO_HOME": str(home)}):
            np.run(plan, runner=self.fake(lambda *a: 0), skip={"mcp"})
        core = Path(plan["project_dir"]) / "Assets/_Game/Scripts/Core"
        self.assertTrue((core / "GameBootstrap.cs").exists())
        self.assertFalse((core / "GameLifetimeScope.cs").exists())
        self.assertFalse((core.parents[2] / "packages.config").exists())
        self.assertEqual(list(json.loads((home / "registry/overrides.json").read_text(encoding="utf-8"))), ["project-fresh"])
        self.assertIn("Moss Lantern", (home / "knowledge/projects/fresh.md").read_text(encoding="utf-8"))

    def test_run_refuses_foreign_folder(self):
        plan = self.plan_in_tmp()
        d = Path(plan["project_dir"])
        d.mkdir(parents=True)
        (d / "keep.txt").write_text("not ours")
        with self.assertRaises(FileExistsError):
            np.run(plan, runner=self.fake(lambda *a: 0), skip={"studio", "mcp"})
        self.assertEqual([p.name for p in d.iterdir()], ["keep.txt"])

    def test_packages_fail_when_one_is_not_registered(self):
        plan = self.plan_in_tmp()
        real = self.fake(lambda *a: 0)

        def runner(cmd, cwd, timeout):
            rc = real(cmd, cwd, timeout)
            out = Path(cwd) / "Library/StudioSetup/packages.json"
            if "-executeMethod" in cmd and out.exists():
                data = json.loads(out.read_text())
                data["installed"] = [i for i in data["installed"] if "UniTask" not in i]
                out.write_text(json.dumps(data))
            return rc
        with self.assertRaisesRegex(RuntimeError, "UniTask"):
            np.run(plan, runner=runner, skip={"studio", "mcp"})

    def test_verify_rejects_wrong_settings(self):
        self.verify_over = {"colorSpace": "Gamma"}
        with self.assertRaisesRegex(RuntimeError, "colorSpace"):
            np.run(self.plan_in_tmp(), runner=self.fake(lambda *a: 0), skip={"studio", "mcp"})

    def test_create_installs_modules_first(self):
        plan = self.plan_in_tmp(platforms=["mobile"])
        plan["editor"] = {**EDITORS[0], "add_modules": ["android"]}
        calls = []
        np.step_create(plan, self.fake(lambda cmd, cwd, timeout: calls.append(cmd) or 0))
        self.assertEqual(calls[0], ["unity", "install-modules", "--editor-version", "6000.6.0f1", "-m", "android",
                                    "--child-modules", "--accept-eula"])
        self.assertEqual(calls[1][:3], ["unity", "projects", "create"])
        self.assertEqual(len(calls), 2)

    def test_commit_message_and_clean_tree(self):
        plan = self.plan_in_tmp()
        np.run(plan, runner=self.fake(lambda *a: 0), skip={"studio", "mcp"})
        d = Path(plan["project_dir"])
        msg = subprocess.run(["git", "log", "-1", "--format=%B"], cwd=d, capture_output=True, text=True).stdout
        self.assertEqual(msg.strip(), "chore: new project Fresh Game")
        self.assertTrue((d / ".gitattributes").exists())
        tracked = subprocess.run(["git", "ls-files"], cwd=d, capture_output=True, text=True).stdout
        self.assertIn(".studio/new-project.json", tracked)
        status = subprocess.run(["git", "status", "--porcelain"], cwd=d, capture_output=True, text=True).stdout
        self.assertEqual(status, "")  # the committed state file already says commit is done

    def test_commit_works_without_a_git_identity(self):
        plan = self.plan_in_tmp()
        empty = self.tmp / "gitconfig"
        empty.write_text("", encoding="utf-8")
        with mock.patch.dict(os.environ, {"GIT_CONFIG_GLOBAL": str(empty), "GIT_CONFIG_NOSYSTEM": "1"}):
            result = np.run(plan, runner=self.fake(lambda *a: 0), skip={"studio", "mcp"})
        self.assertIn("commit", result["done"])

    def test_failed_commit_is_retried_on_resume(self):
        plan = self.plan_in_tmp()
        real = self.fake(lambda *a: 0)
        fail = [True]

        def runner(cmd, cwd, timeout):
            if cmd[0] == "git" and "commit" in cmd and fail:
                fail.clear()
                return 1  # first commit fails
            return real(cmd, cwd, timeout)
        with self.assertRaisesRegex(RuntimeError, "commit"):
            np.run(plan, runner=runner, skip={"studio", "mcp"})
        d = Path(plan["project_dir"])
        self.assertNotIn("commit", json.loads((d / ".studio/new-project.json").read_text())["done"])
        self.assertIn("commit", np.run(plan, runner=runner, skip={"studio", "mcp"})["done"])

    def test_phase_unavailable_goes_to_missing(self):
        plan = self.plan_in_tmp()
        real = self.fake(lambda *a: 0)

        def runner(cmd, cwd, timeout):
            rc = real(cmd, cwd, timeout)
            if "-executeMethod" in cmd and cmd[cmd.index("-executeMethod") + 1].endswith("CreateScenes"):
                (Path(cwd) / "Library/StudioSetup/scenes.json").write_text(
                    json.dumps({"ok": True, "unavailable": ["TestLevel has no pack content"]}))
            return rc
        result = np.run(plan, runner=runner, skip={"studio", "mcp"})
        self.assertEqual(result["missing"].count("scenes: TestLevel has no pack content"), 1)
        state = json.loads((Path(plan["project_dir"]) / ".studio/new-project.json").read_text())
        self.assertIn("scenes: TestLevel has no pack content", state["plan"]["missing"])

    def test_packages_config_follows_r3_tag(self):
        plan = self.plan_in_tmp()  # tags resolve to v9.9.9
        (Path(plan["project_dir"]) / "Assets").mkdir(parents=True)
        np.step_folders(plan, None)
        config = (Path(plan["project_dir"]) / "Assets/packages.config").read_text(encoding="utf-8")
        self.assertIn('<package id="R3" version="9.9.9" manuallyInstalled="true" />', config)
        self.assertIn('id="Microsoft.Bcl.TimeProvider" version="8.0.0"', config)
        plan["upm"] = [u.split("#")[0] if "Cysharp/R3" in u else u for u in plan["upm"]]
        np.step_folders(plan, None)
        config = (Path(plan["project_dir"]) / "Assets/packages.config").read_text(encoding="utf-8")
        self.assertIn('id="R3" version="1.3.1"', config)  # untagged: the template's version

    def test_studio_and_mcp_steps(self):
        studio = self.tmp / "studio"
        (studio / "registry").mkdir(parents=True)
        (studio / "knowledge/projects").mkdir(parents=True)
        (studio / "registry/overrides.json").write_text(
            '{\n  "a": {"brand": "x"},\n  "b": {"brand": "y"}\n}\n', encoding="utf-8")
        calls = []

        def stub(cmd, cwd, timeout):
            calls.append(cmd)
            return 1 if cmd[:3] == ["claude", "mcp", "get"] else 0
        plan = self.plan_in_tmp(codename="NewOne", title="New One")
        with mock.patch.dict(os.environ, {"POCKET_STUDIO_HOME": str(studio)}):
            np.run(plan, runner=self.fake(stub))
        d = Path(plan["project_dir"])
        self.assertIn("knowledge/projects/newone.md", (d / "CLAUDE.md").read_text(encoding="utf-8"))
        text = (studio / "registry/overrides.json").read_text(encoding="utf-8")
        self.assertEqual(json.loads(text)["project-newone"],
                         {"product": "New One", "status": "active", "card": "knowledge/projects/newone.md"})
        self.assertEqual(len(text.splitlines()), 5)  # one entry per line kept
        self.assertIn("# New One (`Project_NewOne`)", (studio / "knowledge/projects/newone.md").read_text(encoding="utf-8"))
        joined = [" ".join(c) for c in calls]
        rules = next(c for c in calls if c[2:4] == ["rules", "install"])
        self.assertEqual(rules[4:], [str(d)])  # project is positional
        with mock.patch.dict(os.environ, {"POCKET_STUDIO_HOME": str(studio)}):
            parsed = subprocess.run([*rules, "--dry-run"], capture_output=True, text=True)
        self.assertNotEqual(parsed.returncode, 2, parsed.stderr)  # the real studio.py parser accepts it
        self.assertTrue(any(j.endswith("studio.py scan") for j in joined))
        self.assertIn(["claude", "mcp", "add", "UnityMCP", "--scope", "local", "--", "uvx", "--from",
                       "mcpforunityserver", "mcp-for-unity"], calls)



class PackRootsTests(unittest.TestCase):
    def test_only_the_asset_store_cache_by_default(self):
        self.assertEqual(np.pack_roots({}, {}), [np.ASSET_STORE])

    def test_own_folder_from_env_or_config(self):
        self.assertEqual(np.pack_roots({}, {"asset_packs": "packs"})[-1], Path("packs"))
        self.assertEqual(np.pack_roots({"POCKET_STUDIO_ASSET_PACKS": "mine"}, {"asset_packs": "packs"})[-1], Path("mine"))


if __name__ == "__main__":
    unittest.main()
