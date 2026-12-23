import importlib.util
import json
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("studiosetup", ROOT / "plugins/pocket-studio/scripts/studiosetup.py")
ss = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ss)

EDITORS = json.dumps({"data": [{"version": "6000.0.40f1", "modules": "Windows Build Support (Mono), Android"}]})


class FakeEnv(ss.Env):
    """Everything a ready machine has; tests override single answers."""

    def __init__(self, root: Path, missing_tools=(), runs=None):
        (root / "repos").mkdir(parents=True)
        super().__init__(config={"repos": str(root / "repos")}, environ={})
        self.missing_tools = set(missing_tools)
        self.runs = {"unity editors --installed --json": (0, EDITORS), **(runs or {})}
        self.calls = []
        self.lives = {}  # live command -> rc or exception
        self.live_calls = []
        self.saved = []

    def which(self, name):
        return None if name in self.missing_tools else f"C:/fake/{name}.exe"

    def run(self, cmd, timeout=15):
        assert timeout <= 15
        self.calls.append(" ".join(cmd))
        answer = self.runs.get(" ".join(cmd), (0, ""))
        if isinstance(answer, Exception):
            raise answer
        return answer

    def live(self, cmd):
        self.live_calls.append(" ".join(cmd))
        answer = self.lives.get(" ".join(cmd), 0)
        if isinstance(answer, Exception):
            raise answer
        return answer

    def refresh_path(self):
        pass

    def open_url(self, url):
        self.live_calls.append("open " + url)

    def save_config(self, updates):
        self.saved.append(updates)
        self.config = {**self.config, **updates}


class ItemsTests(unittest.TestCase):
    def test_reads_every_unity_cli_json_shape(self):
        rows = [{"version": "6000.6.0f1"}]
        for shape in (rows, {"data": rows}, {"data": {"items": rows}}):  # bare, older CLI, CLI 1.x
            self.assertEqual(ss._items(shape), rows)


class CheckTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_ready_machine_all_ok(self):
        result = ss.check(FakeEnv(self.root))
        self.assertEqual([n for n, _ in result], [c.name for c in ss.CHECKS])
        self.assertEqual([n for n, _ in result], ["python", "git", "git-lfs", "uv", "unity-hub", "unity-cli",
                                                  "unity-login", "editor", "projects-folder"])
        self.assertEqual({s for _, s in result}, {"ok"}, result)

    def test_store_python_stub_is_missing_even_when_py_works(self):
        env = FakeEnv(self.root, runs={"python -c import sys": (9009, "Python was not found")})
        self.assertEqual(dict(ss.check(env))["python"], "missing")  # py -3 answers 0 here, but does not count
        self.assertFalse([c for c in env.calls if c.startswith("py ")])

    def test_python_fix_puts_existing_python_on_user_path_instead_of_reinstalling(self):
        stub = {"python -c import sys": (9009, "Python was not found")}
        where = "py -3 -c import sys,os;print(os.path.dirname(sys.executable))"
        env = FakeEnv(self.root, runs={**stub, where: (0, "C:\\Py313\n")})
        refreshed = []
        env.refresh_path = lambda: refreshed.append(True)
        ss._fix_python(env)
        ps = [c for c in env.calls if c.startswith("powershell ")]
        self.assertEqual(len(ps), 1)
        self.assertIn("$add = @('C:\\Py313','C:\\Py313\\Scripts')", ps[0])
        self.assertIn("GetEnvironmentVariable('Path','User')", ps[0])
        self.assertIn("SetEnvironmentVariable('Path', (($add + $keep) -join ';'), 'User')", ps[0])
        self.assertNotIn("setx", ps[0])
        self.assertTrue(refreshed)
        self.assertFalse([c for c in env.live_calls if "winget" in c])

    def test_python_fix_uses_per_user_install_when_no_launcher(self):
        user_py = ss.os.path.expandvars(r"%LOCALAPPDATA%\Programs\Python\Python313\python.exe")
        env = FakeEnv(self.root, missing_tools={"py"},
                      runs={f"{user_py} -c import sys,os;print(os.path.dirname(sys.executable))": (0, "C:\\U\\Py\n")})
        ss._fix_python(env)
        self.assertTrue([c for c in env.calls if c.startswith("powershell ") and "'C:\\U\\Py\\Scripts'" in c])
        self.assertFalse([c for c in env.live_calls if "winget" in c])

    def test_python_fix_installs_with_winget_when_no_python_at_all(self):
        user_py = ss.os.path.expandvars(r"%LOCALAPPDATA%\Programs\Python\Python313\python.exe")
        env = FakeEnv(self.root, missing_tools={user_py},
                      runs={"py -3 -c import sys,os;print(os.path.dirname(sys.executable))": (1, "no Python 3")})
        ss._fix_python(env)
        self.assertFalse([c for c in env.calls if c.startswith("powershell ")])
        self.assertEqual([c for c in env.live_calls if "winget" in c],
                         ["winget install --silent --accept-package-agreements --accept-source-agreements -e --id "
                          "Python.Python.3.13 --custom PrependPath=1"])

    def test_working_bare_python_is_ok_and_not_fixed(self):
        env = FakeEnv(self.root)
        self.assertEqual(dict(ss.check(env))["python"], "ok")
        self.assertFalse([c for c in env.calls if c.startswith(("py ", "powershell "))])

    def test_network_error_is_unknown(self):
        env = FakeEnv(self.root, runs={"unity auth status": subprocess.TimeoutExpired("unity", 15)})
        self.assertEqual(dict(ss.check(env))["unity-login"], "unknown")

    def test_missing_pieces(self):
        (self.root / "x").mkdir()
        env = FakeEnv(self.root / "x", missing_tools={"git-lfs", "Unity Hub"},
                      runs={"unity editors --installed --json": (0, json.dumps({"data": [
                          {"version": "6000.1.0b2", "modules": "Windows"}, {"version": "2022.3.1f1", "modules": "Windows"}]}))})
        env.config = {}
        status = dict(ss.check(env))
        for name in ("git-lfs", "unity-hub", "editor", "projects-folder"):
            self.assertEqual(status[name], "missing", name)



WINGET_GIT = ("winget install --silent --accept-package-agreements --accept-source-agreements -e --id Git.Git")


class SetupTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.lines = []
        self.no_ask = lambda: self.fail("asked for a folder")

    def tearDown(self):
        self._tmp.cleanup()

    def test_second_run_changes_nothing(self):
        env = FakeEnv(self.root)
        self.assertEqual(ss.setup(env, check_only=False, ask_folder=self.no_ask, out=self.lines.append), 0)
        self.assertEqual((env.live_calls, env.saved), ([], []))
        self.assertTrue(all(l.startswith("✓ ") for l in self.lines[:-1]), self.lines)

    def test_failed_winget_continues(self):
        env = FakeEnv(self.root, missing_tools={"git"})
        env.lives[WINGET_GIT] = 1
        self.assertEqual(ss.setup(env, check_only=False, ask_folder=self.no_ask, out=self.lines.append), 1)
        self.assertIn(WINGET_GIT, env.live_calls)
        self.assertTrue(any(l.startswith("you:") and "Git" in l for l in self.lines), self.lines)
        self.assertIn("✓ Unity sign-in", self.lines)  # later checks still ran
        env = FakeEnv(self.root / "x", missing_tools={"git"})
        env.lives[WINGET_GIT] = OSError("winget not found")
        self.assertEqual(ss.setup(env, check_only=False, ask_folder=self.no_ask, out=self.lines.append), 1)

    def test_new_machine_asks_for_the_projects_folder_once(self):
        env = FakeEnv(self.root)
        env.config = {}
        repos = self.root / "games"
        ss.setup(env, check_only=False, ask_folder=lambda: str(repos), out=self.lines.append)
        self.assertTrue(repos.is_dir())
        self.assertEqual(env.saved, [{"repos": str(repos.resolve())}])
        self.assertEqual(env.live_calls, [])

    def test_check_only_never_fixes(self):
        env = FakeEnv(self.root, missing_tools={"git", "uv"})
        env.config = {}
        self.assertEqual(ss.setup(env, check_only=True, ask_folder=self.no_ask, out=self.lines.append), 1)
        self.assertEqual((env.live_calls, env.saved), ([], []))
        self.assertFalse([c for c in env.calls if any(w in c for w in ("winget", "unity install", "auth login",
                                                                         "lfs install", "--releases"))])
        self.assertIn("missing: Git", self.lines)

    def test_editor_fix_installs_newest_stable_unity6(self):
        releases = json.dumps({"data": [{"version": v} for v in
                                        ("7000.0.0a12", "6000.7.0b7", "6000.3.27f1", "6000.3.9f1", "2022.3.62f1")]})
        env = FakeEnv(self.root, runs={"unity editors --installed --json": (0, json.dumps({"data": []})),
                                       "unity editors --releases --json": (0, releases)})
        ss.setup(env, check_only=False, ask_folder=self.no_ask, out=self.lines.append)
        self.assertIn("unity install 6000.3.27f1 --module windows-il2cpp --accept-eula -y", env.live_calls)


class RunnerTests(unittest.TestCase):
    def test_timeout_bounds_grandchild_holding_output(self):
        # child spawns a grandchild that inherits stdout and outlives the child (like git-remote-https)
        child = ("import subprocess, sys, time; "
                 "subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(5)']); time.sleep(5)")
        env = ss.Env(config={}, environ={})
        start = time.monotonic()
        with self.assertRaises(subprocess.TimeoutExpired):
            env.run([sys.executable, "-c", child], timeout=1)
        self.assertLess(time.monotonic() - start, 4)

    def test_output_captured(self):
        env = ss.Env(config={}, environ={})
        rc, out = env.run([sys.executable, "-c", "import sys; print('hi'); sys.exit(3)"])
        self.assertEqual((rc, out.strip()), (3, "hi"))


if __name__ == "__main__":
    unittest.main()
