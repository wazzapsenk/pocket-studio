import datetime as dt
import importlib.util
import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("studio", ROOT / "plugins/pocket-studio/scripts/studio.py")
studio = importlib.util.module_from_spec(spec)
spec.loader.exec_module(studio)

GOOD_REPORT = """## Result
Status: DONE — done

## Evidence
- [VERIFIED] `evidence/shot.png` — screenshot
- Acceptance 1: PASS — `evidence/shot.png`

## Needs approval
- none
"""


def run(*argv):
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = studio.main(list(argv))
    return code, buf.getvalue()


class FrontmatterTest(unittest.TestCase):
    def test_folded_scalar_and_list(self):
        fm = studio.frontmatter("---\nname: x\ndescription: >-\n  a b\n  c\nskills:\n  - s1\n  - s2\nmaxTurns: 5\n---\nbody")
        self.assertEqual(fm["name"], "x")
        self.assertEqual(fm["description"], "a b c")
        self.assertEqual(fm["skills"], ["s1", "s2"])
        self.assertEqual(fm["maxTurns"], "5")


class AgentEffortTest(unittest.TestCase):
    def lint_with_effort(self, line):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "agents").mkdir()
            (Path(d) / "agents/x.md").write_text(
                f"---\nname: x\ndescription: {'d' * 90}\nmodel: inherit\n{line}maxTurns: 5\n---\n"
                "`pocket-studio:studio-protocol`\n", encoding="utf-8")
            with mock.patch.object(studio, "PLUGIN_DIR", Path(d)):
                return run("lint")[1]

    def test_lint_checks_effort(self):
        self.assertNotIn("x.md: effort", self.lint_with_effort("effort: medium\n"))
        self.assertIn("x.md: effort", self.lint_with_effort("effort: max\n"))
        self.assertIn("x.md: effort", self.lint_with_effort(""))


class PipelineTest(unittest.TestCase):
    def test_all_pipelines_resolve_with_known_roles(self):
        agents = {p.stem for p in (studio.PLUGIN_DIR / "agents").glob("*.md")} | {"owner", "producer"}
        for p in studio.PIPELINES.glob("*.json"):
            if p.name.startswith("_"):
                continue
            pipe = studio.load_pipeline(p.stem)
            for st in pipe["stages"]:
                self.assertIn(st["role"], agents, f"{p.name}:{st['id']}")

    def test_visual_pipelines_have_a_fresh_critique_before_what_follows(self):
        for name, after in (("blender-asset", "import"), ("reel", "post")):
            stages = {s["id"]: s for s in studio.load_pipeline(name)["stages"]}
            self.assertIn("critique", stages[after]["needs"], name)
            maker = stages["critique"]["needs"][0]
            self.assertNotEqual(stages["critique"]["role"], stages[maker]["role"], name)

    def test_use_merges_and_overrides(self):
        pipe = studio.load_pipeline("coop-feature")
        qa = next(s for s in pipe["stages"] if s["id"] == "qa")
        self.assertEqual(qa["role"], "qa-tester")
        self.assertEqual(qa["resource"], "unity-editor")
        self.assertIn("late join", qa["does"])


class JobLifecycleTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.project = Path(self.tmp.name)
        (self.project / "Docs").mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def job(self):
        jid = next((self.project / ".studio" / "jobs").iterdir()).name
        return jid, json.loads((self.project / ".studio/jobs" / jid / "job.json").read_text(encoding="utf-8"))

    def write_report(self, step):
        report = self.project / step["report"]
        report.parent.mkdir(parents=True, exist_ok=True)
        (self.project / "evidence").mkdir(exist_ok=True)
        (self.project / "evidence/shot.png").write_bytes(b"x")
        report.write_text(GOOD_REPORT, encoding="utf-8")

    def test_full_flow_with_gate(self):
        code, out = run("job", "new", str(self.project), "feature", "Test Thing")
        self.assertEqual(code, 0)
        self.assertIn("spec -> pocket-studio:game-designer", out)
        jid, job = self.job()
        self.assertTrue(job["steps"][0]["brief"].startswith("Docs/Briefs/"))

        # done without a report is refused
        code, out = run("job", "done", str(self.project), jid, "spec")
        self.assertEqual(code, 1)

        self.write_report(job["steps"][0])
        self.assertEqual(run("job", "done", str(self.project), jid, "spec")[0], 0)

        # gate step goes to approval, not done
        spec_ok = job["steps"][1]
        self.write_report(spec_ok)
        run("job", "done", str(self.project), jid, "spec-ok")
        _, job = self.job()
        self.assertEqual(job["steps"][1]["status"], "approval")
        self.assertNotIn("arch", [s["id"] for s in studio.ready_steps(job)])

        run("job", "approve", str(self.project), jid, "spec-ok")
        _, job = self.job()
        self.assertEqual([s["id"] for s in studio.ready_steps(job)], ["arch"])

    def test_approve_pending_gate_completes_it(self):
        run("job", "new", str(self.project), "feature", "gate check", "--only", "spec-ok", "arch")
        jid, _ = self.job()
        run("job", "approve", str(self.project), jid, "spec-ok")
        _, job = self.job()
        self.assertEqual(job["steps"][0]["status"], "done")
        self.assertEqual([s["id"] for s in studio.ready_steps(job)], ["arch"])

    def test_only_and_role_override(self):
        run("job", "new", str(self.project), "blender-asset", "hero rig", "--only", "model", "qa",
            "--role", "model=blender-character-artist")
        _, job = self.job()
        self.assertEqual([s["id"] for s in job["steps"]], ["model", "qa"])
        self.assertEqual(job["steps"][0]["role"], "blender-character-artist")
        self.assertEqual(job["steps"][0]["needs"], [])
        self.assertEqual(job["steps"][1]["needs"], ["model"])


class BlenderRunnerTest(unittest.TestCase):
    """The runner that `studio blender` hands to Blender, executed here with plain Python."""

    def run_runner(self, body, argv):
        import subprocess, sys
        with tempfile.TemporaryDirectory() as d:
            script, log = Path(d) / "s.py", str(Path(d) / "out.log")
            script.write_text(body, encoding="utf-8")
            runner = Path(d) / "runner.py"
            runner.write_text(studio.BLENDER_RUNNER.format(log=log, script=str(script), argv=argv), encoding="utf-8")
            subprocess.run([sys.executable, str(runner)], check=True)
            return Path(log).read_text(encoding="utf-8"), Path(log + ".code").read_text()

    def test_output_and_args_captured(self):
        out, code = self.run_runner("import sys\nprint('hi', sys.argv[1:])\n", ["a", "b"])
        self.assertIn("hi ['a', 'b']", out)
        self.assertEqual(code, "0")

    def test_exception_gives_code_1_and_traceback(self):
        out, code = self.run_runner("raise RuntimeError('boom')\n", [])
        self.assertIn("RuntimeError: boom", out)
        self.assertEqual(code, "1")


class ReportValidationTest(unittest.TestCase):
    def test_missing_sections_and_status(self):
        with tempfile.TemporaryDirectory() as d:
            r = Path(d) / "r.md"
            r.write_text("## Result\nok\n", encoding="utf-8")
            problems = studio.validate_report(r, Path(d))
            self.assertTrue(any("## Evidence" in p for p in problems))
            self.assertTrue(any("Status" in p for p in problems))

    def test_bare_names_resolve_in_evidence_folder_and_site_paths_skipped(self):
        with tempfile.TemporaryDirectory() as d:
            r = Path(d) / "job-audit_REPORT.md"
            (Path(d) / "job-audit").mkdir()
            (Path(d) / "job-audit" / "home_raw.html").write_text("x", encoding="utf-8")
            r.write_text(GOOD_REPORT.replace("`evidence/shot.png`", "`home_raw.html` `/og-cover.png`"),
                         encoding="utf-8")
            problems = studio.validate_report(r, Path(d))
            self.assertFalse(any("evidence not found" in p for p in problems), problems)

    def test_pass_without_any_proof_warns_once(self):
        with tempfile.TemporaryDirectory() as d:
            r = Path(d) / "r.md"
            r.write_text("## Result\nStatus: DONE — x\n\n## Evidence\n- Acceptance 1: PASS\n- Acceptance 2: PASS\n\n## Needs approval\n- none\n",
                         encoding="utf-8")
            warns = [p for p in studio.validate_report(r, Path(d)) if "PASS claimed" in p]
            self.assertEqual(len(warns), 1)

    def test_pass_lines_ok_when_section_has_evidence(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "ev").mkdir()
            (Path(d) / "ev" / "check.txt").write_text("ok", encoding="utf-8")
            r = Path(d) / "r.md"
            r.write_text("## Result\nStatus: DONE — x\n\n## Evidence\n- `ev/check.txt` — output\n"
                         "- Acceptance 1: PASS — see above\n- Missing asset `og-cover.png` was the finding\n\n"
                         "## Needs approval\n- none\n", encoding="utf-8")
            self.assertEqual(studio.validate_report(r, Path(d)), [])

    def test_missing_evidence_is_warned(self):
        with tempfile.TemporaryDirectory() as d:
            r = Path(d) / "r.md"
            r.write_text(GOOD_REPORT, encoding="utf-8")
            problems = studio.validate_report(r, Path(d))
            self.assertTrue(any(p.startswith("WARN evidence not found") for p in problems))
            self.assertFalse(any(p.startswith("ERROR") for p in problems))


def fresh_studio(config: Path, **env):
    """Load studio.py anew with POCKET_STUDIO_CONFIG at `config` and only the given studio env vars set."""
    clean = {k: v for k, v in os.environ.items() if k not in ("POCKET_STUDIO_HOME", "POCKET_STUDIO_REPOS")}
    with mock.patch.dict(os.environ, {**clean, "POCKET_STUDIO_CONFIG": str(config), **env}, clear=True):
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
    return m


class ConfigTest(unittest.TestCase):
    def test_user_data_lives_outside_the_plugin(self):
        m = fresh_studio(Path("none.json"), POCKET_STUDIO_HOME="data")
        self.assertEqual((m.DATA_ROOT, m.REGISTRY), (Path("data"), Path("data") / "registry"))
        self.assertEqual(fresh_studio(Path("none.json")).DATA_ROOT, Path.home() / ".pocket-studio")
        for shipped in (m.PIPELINES, m.RULES, m.PLUGIN_DIR / "templates"):
            self.assertTrue(shipped.is_dir(), shipped)
    def test_config_repos_sets_repos_root(self):
        with tempfile.TemporaryDirectory() as d:
            cfg = Path(d) / "pocket-studio.json"
            cfg.write_text(json.dumps({"repos": d}), encoding="utf-8")
            m = fresh_studio(cfg)
            self.assertEqual(m.REPOS_ROOT, Path(d))
            self.assertEqual(m.DEFAULT_PARENT, d)
            self.assertEqual(fresh_studio(cfg, POCKET_STUDIO_REPOS=r"X:\repos").REPOS_ROOT, Path(r"X:\repos"))

    def test_save_config_merges_and_survives_corrupt_file(self):
        with tempfile.TemporaryDirectory() as d:
            cfg = Path(d) / "sub" / "pocket-studio.json"
            cfg.parent.mkdir()
            cfg.write_text("{not json", encoding="utf-8")
            m = fresh_studio(cfg)
            self.assertEqual(m.load_config(cfg), {})
            self.assertEqual(m.CONFIG, cfg)
            m.save_config({"repos": "A"}, cfg)
            self.assertEqual(m.save_config({"company": "B"}, cfg), {"repos": "A", "company": "B"})
            self.assertEqual(m.load_config(cfg), {"repos": "A", "company": "B"})
            self.assertEqual(m.load_config(Path(d) / "missing.json"), {})


class RefreshPathTest(unittest.TestCase):
    def test_registry_only_tool_dir_becomes_visible(self):
        with tempfile.TemporaryDirectory() as d:
            tool = Path(d) / ("psfaketool.exe" if os.name == "nt" else "psfaketool")
            tool.write_text("", encoding="utf-8")
            tool.chmod(0o755)
            same_b = "bdir\\" if os.name == "nt" else "Bdir/"  # case / trailing separator: already present
            with mock.patch.dict(os.environ, {"PATH": os.pathsep.join(["A", "Bdir"])}):
                self.assertIsNone(studio.shutil.which("psfaketool"))
                studio.refresh_path(read=lambda: [same_b, d, d, ""])
                self.assertEqual(os.environ["PATH"], os.pathsep.join([d, "A", "Bdir"]))  # new first, rest kept
                self.assertTrue(studio.shutil.which("psfaketool"))

    def test_new_python_beats_store_stub_already_on_path(self):
        with tempfile.TemporaryDirectory() as stub, tempfile.TemporaryDirectory() as real:
            name = "python.exe" if os.name == "nt" else "python"
            for folder in (stub, real):
                (Path(folder) / name).write_text("", encoding="utf-8")
                (Path(folder) / name).chmod(0o755)
            with mock.patch.dict(os.environ, {"PATH": stub}):
                studio.refresh_path(read=lambda: [real])
                found = studio.shutil.which("python")
                self.assertEqual(os.path.normcase(str(Path(found).parent)), os.path.normcase(real))

    def test_broken_registry_or_overlong_path_leaves_path_alone(self):
        def boom():
            raise OSError("no registry")
        with mock.patch.dict(os.environ, {"PATH": "A"}):
            studio.refresh_path(read=boom)
            self.assertEqual(os.environ["PATH"], "A")
            studio.refresh_path(read=lambda: ["X" * 40000])  # Windows refuses > 32767 chars: must not raise
            if os.name == "nt":
                self.assertEqual(os.environ["PATH"], "A")


class NewProjectCliTest(unittest.TestCase):
    def test_new_project_plan_refuses_existing(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "Project_X").mkdir()
            f = Path(d) / "answers.json"
            f.write_text(json.dumps({"codename": "X", "title": "X", "dimension": "3d", "platforms": ["pc"],
                                     "look": "stylized", "di": "vcontainer"}), encoding="utf-8")
            code, out = run("new-project", "plan", "--answers", str(f), "--parent", d)
        self.assertEqual(code, 1)
        self.assertIn("exists", out)

    def test_new_project_run_rejects_unknown_skip(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "answers.json"
            f.write_text("{}", encoding="utf-8")
            code, out = run("new-project", "run", "--answers", str(f), "--parent", d, "--skip", "bogus")
        self.assertEqual(code, 1)
        self.assertIn("bogus", out)


class HomeTest(unittest.TestCase):
    def test_home_creates_the_layout_and_prints_the_path(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(studio, "DATA_ROOT", Path(d) / "new"):
            code, out = run("home")
            self.assertEqual((code, Path(out.strip())), (0, (Path(d) / "new").resolve()))
            self.assertTrue((Path(d) / "new/knowledge/concepts").is_dir())


class RememberedAnswersTest(unittest.TestCase):
    def test_company_is_asked_once(self):
        with tempfile.TemporaryDirectory() as d:
            m = fresh_studio(Path(d) / "config.json")
            first, second = Path(d) / "a.json", Path(d) / "b.json"
            first.write_text('{"codename": "A", "company": "Moss", "app_id_prefix": "com.moss"}', encoding="utf-8")
            second.write_text('{"codename": "B", "company": null}', encoding="utf-8")
            m._np_answers(str(first))
            self.assertEqual(m._np_answers(str(second)), {"codename": "B", "company": "Moss", "app_id_prefix": "com.moss"})


class BatchCliTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "approvals.json"
        p = mock.patch.dict(os.environ, {"POCKET_STUDIO_APPROVALS": str(self.path)})
        p.start()
        self.addCleanup(p.stop)

    def test_approve_list_clear(self):
        code, out = run("batch", "approve", "tripo", "3", "--note", "table props")
        self.assertEqual(code, 0)
        self.assertIn("tripo", out)
        batches = json.loads(self.path.read_text(encoding="utf-8"))["batches"]
        self.assertEqual([(b["gate"], b["remaining"]) for b in batches], [("tripo", 3)])
        code, out = run("batch", "list")
        self.assertEqual(code, 0)
        self.assertIn("tripo", out)
        self.assertIn("3", out)
        code, _ = run("batch", "clear")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(self.path.read_text(encoding="utf-8"))["batches"], [])

    def test_bad_gate_lists_allowed(self):
        code, out = run("batch", "approve", "steam", "1")
        self.assertNotEqual(code, 0)
        self.assertIn("picsart", out)
        self.assertFalse(self.path.exists())

    def test_list_empty(self):
        code, out = run("batch", "list")
        self.assertEqual(code, 0)
        self.assertIn("no", out.lower())


SAMPLE_STATUS = """# Status — Mossgate
Updated: 2026-12-10 09:30
Milestone: v0.1 playable — %60

## Now
Building the garden scene.

## Done
- Character movement

## Next
- Main menu
- Sound

## Blocked
- Waiting for the Steam key

## Waiting for your decision
- Price: 5$ or 7$?

## Previews
- Docs/Previews/garden.png — Garden
- Docs/Previews/clip.mp4 — Short video
- Docs/Previews/gone.png — Missing picture
"""


class BoardTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.repo = Path(self._tmp.name)
        (self.repo / "Docs" / "Previews").mkdir(parents=True)
        (self.repo / "Docs" / "Previews" / "garden.png").write_bytes(b"\x89PNG\r\n")
        (self.repo / "Docs" / "Previews" / "clip.mp4").write_bytes(b"x")

    def render(self, text, today=None):
        return studio.render_status(studio.parse_status(text), self.repo, today)

    def test_full_sample_order_and_content(self):
        html = self.render(SAMPLE_STATUS)
        marks = ["Where are we now?", "Building the garden", "Waiting for your decision", "Price: 5$", "<h2>Next", "Main menu",
                 "<h2>Blocked", "Waiting for the Steam key", "<h2>Done", "Character movement", "<h2>Previews", "garden.png"]
        pos = [html.index(m) for m in marks]
        self.assertEqual(pos, sorted(pos))
        self.assertIn("60%", html)
        self.assertIn("width:60%", html)
        self.assertIn("not found", html)
        self.assertIn("Docs/Previews/gone.png", html)
        self.assertIn("<video", html)
        self.assertIn("../Docs/Previews/garden.png", html)

    def test_escapes(self):
        html = self.render(SAMPLE_STATUS.replace("Main menu", "<script>alert(1)</script> & co"))
        self.assertNotIn("<script>alert", html)
        self.assertIn("&lt;script&gt;", html)
        self.assertIn("&amp; co", html)

    def test_missing_section_and_no_percent(self):
        text = SAMPLE_STATUS.replace("Milestone: v0.1 playable — %60", "Milestone: v0.1 playable")
        text = text.replace("## Blocked\n- Waiting for the Steam key\n\n", "")
        st = studio.parse_status(text)
        self.assertIsNone(st["percent"])
        self.assertEqual(st["milestone"], "v0.1 playable")
        self.assertEqual(st["blocked"], [])
        self.assertIn("v0.1 playable", studio.render_status(st, self.repo))

    def test_percent_clamped(self):
        self.assertEqual(studio.parse_status(SAMPLE_STATUS.replace("%60", "%140"))["percent"], 100)

    def test_hyphen_separators(self):
        st = studio.parse_status(SAMPLE_STATUS.replace("Milestone: v0.1 playable — %60", "Milestone: v0.1 - 40%")
                                 .replace("garden.png — Garden", "garden.png - Garden"))
        self.assertEqual((st["milestone"], st["percent"]), ("v0.1", 40))
        self.assertEqual(st["previews"][0], ("Docs/Previews/garden.png", "Garden"))

    def test_path_quoted(self):
        (self.repo / "Docs" / "Önizleme dosya.png").write_bytes(b"x")
        html = self.render("# Status — X\n## Previews\n- Docs/Önizleme dosya.png — a\n")
        self.assertIn("../Docs/%C3%96nizleme%20dosya.png", html)

    def test_outside_repo_not_linked(self):
        html = self.render("# Status — X\n## Previews\n- ../../x.png — a\n- C:/abs/y.png — b\n")
        self.assertNotIn('src="', html)
        self.assertNotIn('href="', html)
        self.assertIn("../../x.png", html)

    def test_age(self):
        d = dt.date(2026, 12, 10)
        self.assertIn("3 days ago", self.render(SAMPLE_STATUS, d + dt.timedelta(days=3)))
        self.assertIn("today", self.render(SAMPLE_STATUS, d))
        self.assertIn("yesterday", self.render(SAMPLE_STATUS, d + dt.timedelta(days=1)))

    def test_cli_writes_file_without_browser(self):
        (self.repo / "Docs" / "STATUS.md").write_text(SAMPLE_STATUS, encoding="utf-8")
        with mock.patch.object(studio.webbrowser, "open") as op:
            code, out = run("board", str(self.repo), "--no-open")
        self.assertEqual(code, 0)
        self.assertTrue((self.repo / "Docs" / "STATUS.html").exists())
        self.assertIn("STATUS.html", out)
        op.assert_not_called()

    def test_cli_missing_status(self):
        code, out = run("board", str(self.repo), "--no-open")
        self.assertEqual(code, 1)
        self.assertIn("STATUS.md", out)

    # ---- fix wave
    def _main_cp1252(self, *argv):
        buf = io.TextIOWrapper(io.BytesIO(), encoding="cp1252")
        with mock.patch.object(studio.sys, "stdout", buf), mock.patch.object(studio.sys, "stderr", buf):
            return studio.main(list(argv))

    def test_cp1252_stdout_non_ascii_path(self):
        repo = self.repo / "Çalışma"
        (repo / "Docs").mkdir(parents=True)
        (repo / "Docs" / "STATUS.md").write_text(SAMPLE_STATUS, encoding="utf-8")
        self.assertEqual(self._main_cp1252("board", str(repo), "--no-open"), 0)
        self.assertTrue((repo / "Docs" / "STATUS.html").exists())

    def test_cp1252_stdout_missing_status(self):
        repo = self.repo / "Çalışma"
        repo.mkdir()
        self.assertEqual(self._main_cp1252("board", str(repo), "--no-open"), 1)

    def test_updated_attribute_and_script(self):
        html = self.render(SAMPLE_STATUS)
        self.assertIn('data-updated="2026-12-10"', html)
        script = html[html.index("<script>"):html.index("</script>")]
        self.assertNotIn("http", script)
        self.assertNotIn("//", script)

    def test_missing_updated_warns(self):
        html = self.render(SAMPLE_STATUS.replace("Updated: 2026-12-10 09:30\n", ""))
        self.assertIn("No update date — this page may be out of date", html)
        self.assertNotIn('data-updated="', html)

    def test_bom_crlf(self):
        (self.repo / "Docs" / "STATUS.md").write_bytes(b"\xef\xbb\xbf" + SAMPLE_STATUS.replace("\n", "\r\n").encode("utf-8"))
        with mock.patch.object(studio.webbrowser, "open"):
            run("board", str(self.repo), "--no-open")
        html = (self.repo / "Docs" / "STATUS.html").read_text(encoding="utf-8")
        self.assertIn('data-updated="2026-12-10"', html)
        self.assertIn(studio.parse_status(SAMPLE_STATUS)["title"], html)

    def test_preview_onerror_fallback(self):
        html = self.render("# Status — X\n## Previews\n- Docs/Previews/garden.png — a\n- Docs/Previews/clip.mp4 — b\n")
        self.assertEqual(html.count("onerror="), 2)
        self.assertIn('data-path="Docs/Previews/garden.png"', html)
        self.assertIn("not on this computer", html)
        (self.repo / "Docs" / "a'b&c.png").write_bytes(b"x")
        html = self.render("# Status — X\n## Previews\n- Docs/a'b&c.png — a\n")
        self.assertIn('data-path="Docs/a&#x27;b&amp;c.png"', html)

    def test_non_utf8_status_files(self):
        d = self.repo / "Docs"
        (d / "STATUS.md").write_bytes(SAMPLE_STATUS.encode("utf-16"))  # BOM, like PowerShell 5.1 Out-File
        self.assertEqual(run("board", str(self.repo), "--no-open")[0], 0)
        self.assertIn('data-updated="2026-12-10"', (d / "STATUS.html").read_text(encoding="utf-8"))
        (d / "STATUS.md").write_bytes(SAMPLE_STATUS.encode("cp1254"))
        self.assertEqual(run("board", str(self.repo), "--no-open")[0], 0)

    def test_preview_split_prefers_em_dash(self):
        st = studio.parse_status("# Status — X\n## Previews\n- Shots/Shot 1 - final.png — Last frame\n")
        self.assertEqual(st["previews"][0], ("Shots/Shot 1 - final.png", "Last frame"))

    def test_percent_forms(self):
        for form in ("%60", "60%", "%60 (estimate)", "% 60"):
            st = studio.parse_status(f"# Status — X\nMilestone: v0.1 — {form}\n")
            self.assertEqual((st["milestone"], st["percent"]), ("v0.1", 60), form)


class ScanMergeTest(unittest.TestCase):
    def test_scan_keeps_entries_outside_scanned_roots(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            reg, root = d / "reg", d / "root"
            (root / "alive").mkdir(parents=True)
            reg.mkdir()
            studio.write_json(reg / "projects.json", {"projects": {
                "other-machine": {"path": str(d / "elsewhere" / "other-machine")},
                "gone": {"path": str(root / "gone")}}})
            with mock.patch.object(studio, "REGISTRY", reg), redirect_stdout(io.StringIO()):
                studio.cmd_scan(mock.Mock(roots=[str(root)], limit=5))
            self.assertEqual(sorted(studio.read_json(reg / "projects.json")["projects"]),
                             ["alive", "other-machine"])

    def _scan(self, reg, root):
        with mock.patch.object(studio, "REGISTRY", reg), redirect_stdout(io.StringIO()):
            studio.cmd_scan(mock.Mock(roots=[str(root)], limit=5))
        return studio.read_json(reg / "projects.json")["projects"]

    def test_scan_keeps_entries_under_missing_root(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            reg, root = d / "reg", d / "missing"
            reg.mkdir()
            studio.write_json(reg / "projects.json", {"projects": {
                "a": {"path": str(root / "a")}, "nopath": {"x": 1}}})
            self.assertEqual(sorted(self._scan(reg, root)), ["a", "nopath"])

    def test_scan_survives_malformed_registry(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            reg, root = d / "reg", d / "root"
            (root / "alive").mkdir(parents=True)
            reg.mkdir()
            studio.write_json(reg / "projects.json", {"projects": ["x"]})
            self.assertEqual(list(self._scan(reg, root)), ["alive"])

    def test_scan_drops_non_dict_entries(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            reg, root = d / "reg", d / "root"
            (root / "alive").mkdir(parents=True)
            reg.mkdir()
            studio.write_json(reg / "projects.json", {"projects": {"junk": "str"}})
            self.assertEqual(list(self._scan(reg, root)), ["alive"])

    def test_scan_refuses_unparseable_registry(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            reg, root = d / "reg", d / "root"
            (root / "alive").mkdir(parents=True)
            reg.mkdir()
            bad = "<<<<<<< HEAD\n{}\n=======\n{}\n>>>>>>> x\n"
            (reg / "projects.json").write_text(bad, encoding="utf-8")
            with mock.patch.object(studio, "REGISTRY", reg), redirect_stdout(io.StringIO()):
                rc = studio.cmd_scan(mock.Mock(roots=[str(root)], limit=5))
            self.assertEqual(rc, 1)
            self.assertEqual((reg / "projects.json").read_text(encoding="utf-8"), bad)


if __name__ == "__main__":
    unittest.main()
