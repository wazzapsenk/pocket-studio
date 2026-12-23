import importlib.util
import os
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("guard", ROOT / "plugins/pocket-studio/scripts/guard.py")
guard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guard)


def bash(cmd, agent=""):
    return guard.decide({"tool_name": "Bash", "tool_input": {"command": cmd}, "agent_type": agent})


def ps(cmd, agent=""):
    return guard.decide({"tool_name": "PowerShell", "tool_input": {"command": cmd}, "agent_type": agent})


def tool(name):
    return guard.decide({"tool_name": name, "tool_input": {}})


class GuardTest(unittest.TestCase):
    def setUp(self):
        # a real approvals file on this machine must never change test results
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        old, guard.APPROVALS = guard.APPROVALS, Path(tmp.name) / "none.json"
        self.addCleanup(setattr, guard, "APPROVALS", old)

    def test_subagent_git_commit_denied(self):
        self.assertEqual(bash("git commit -m x", "pocket-studio:unity-developer")[0], "deny")

    def test_main_session_commit_allowed(self):
        self.assertIsNone(bash("git commit -m x"))

    def test_push_asks_everywhere(self):
        self.assertEqual(bash("git push origin main")[0], "ask")

    def test_read_only_git_untouched(self):
        self.assertIsNone(bash("git status && git log -1", "pocket-studio:qa-tester"))

    def test_other_agents_not_denied(self):
        self.assertIsNone(bash("git commit -m x", "notion-sync"))

    def test_steam_set_live_asks(self):
        self.assertEqual(guard.decide({"tool_name": "mcp__steamworks__set_build_live", "tool_input": {}})[0], "ask")

    def test_steam_apply_dry_run_passes(self):
        self.assertIsNone(guard.decide({"tool_name": "mcp__steamworks__apply", "tool_input": {"user_confirmed": False}}))
        self.assertEqual(guard.decide({"tool_name": "mcp__steamworks__apply",
                                       "tool_input": {"user_confirmed": True}})[0], "ask")

    def test_metricool_review_draft_allowed_live_schedule_asks(self):
        self.assertIsNone(guard.decide({"tool_name": "mcp__metricool__createScheduledPostForReview", "tool_input": {}}))
        self.assertEqual(guard.decide({"tool_name": "mcp__metricool__createScheduledPost", "tool_input": {}})[0], "ask")

    def test_tripo_and_elevenlabs_generation_asks(self):
        creators = ["text_to_model", "image_to_model", "multiview_to_model", "generate_multiview_images",
                    "rig_model", "retarget_model", "text_to_motion", "texture_model", "generate_pbr",
                    "remesh_model", "smart_low_poly_model", "segment_model", "complete_model",
                    "texture_upscale", "upscale_image", "split_image", "uv_unwrap"]
        for name in creators:
            with self.subTest(tripo=name):
                tool = f"mcp__tripo__tripo_{name}"
                self.assertEqual(guard.decide({"tool_name": tool, "tool_input": {}})[0], "ask", tool)
        for tool in ["mcp__claude_ai_Tripo__tripo_text_to_model", "mcp__0000aaaa-1111__tripo_rig_model",
                     "mcp__0000bbbb-2222__creative_generate_speech",
                     "mcp__0000aaaa-1111__creative_generate_image", "mcp__x__creative_design_voice",
                     "mcp__x__creative_edit_image",
                     "mcp__claude_ai_ElevenLabs__creative_generate_speech",
                     "mcp__plugin_elevenlabs_elevenlabs__creative_generate_speech",
                     "mcp__x__creative_transcribe_audio", "mcp__x__creative_run_app",
                     "mcp__x__creative_run_flow_nodes"]:
            self.assertEqual(guard.decide({"tool_name": tool, "tool_input": {}})[0], "ask", tool)
        for tool in ["mcp__tripo__tripo_get_model_task", "mcp__tripo__tripo_list_model_assets",
                     "mcp__tripo__tripo_export_model", "mcp__tripo__tripo_create_image_upload_grant",
                     "mcp__claude_ai_Tripo__tripo_get_model_task",
                     "mcp__x__creative_list_voices", "mcp__x__creative_get_flow",
                     "mcp__x__creative_get_generations"]:
            self.assertIsNone(guard.decide({"tool_name": tool, "tool_input": {}}), tool)

    def test_clean_commit_passes(self):
        self.assertIsNone(bash('git commit -m "fix(security): stop serving legacy files"'))

    def test_only_game_projects_and_studio_roles_are_guarded(self):
        push = {"tool_name": "Bash", "tool_input": {"command": "git push"}}
        with tempfile.TemporaryDirectory() as d:
            web, game = Path(d) / "a" / "web", Path(d) / "b" / "game"
            (web / "src").mkdir(parents=True)
            (game / "Unity" / "ProjectSettings").mkdir(parents=True)
            (game / "Unity" / "ProjectSettings" / "ProjectVersion.txt").write_text("x")
            (game / "Unity" / "Assets").mkdir()
            self.assertIsNone(guard.decide({**push, "cwd": str(web)}))
            for cwd in (game, game / "Unity", game / "Unity" / "Assets", Path(d) / "gone"):  # unknown folder: still ask
                self.assertEqual(guard.decide({**push, "cwd": str(cwd)})[0], "ask", cwd)
            self.assertEqual(guard.decide({**push, "cwd": str(web), "agent_type": "pocket-studio:qa-tester"})[0], "deny")

    def test_wiping_work_asks(self):
        for cmd in ("rm -rf Assets", "rm -fr ./Assets/", "cd x && rm -r ProjectSettings", "rm -rf .", "rm -rf *", "rm -rf .git",
                    'rm -rf "D:/games/My Game/Assets"', "git reset --hard HEAD~1", "git clean -fd", "git checkout -- .", "git restore ."):
            self.assertEqual((bash(cmd) or [None])[0], "ask", cmd)
        for cmd in ("Remove-Item -Recurse -Force Assets", "Remove-Item .\\Packages -Recurse", "rmdir /s /q ProjectSettings"):
            self.assertEqual((ps(cmd) or [None])[0], "ask", cmd)
        for cmd in ("rm -rf Library Temp", "rm -rf Assets/_Game/Old", "rm Assets/a.png", "rm -rf /tmp/build", "git checkout main",
                    "git restore a.cs", "git reset HEAD a.cs", "git clean -n", "grep -r Assets ."):
            self.assertIsNone(bash(cmd), cmd)

    def test_command_position_only(self):
        self.assertIsNone(bash("echo 'git push origin main' > notes.txt"))
        self.assertIsNone(bash('grep -n "git commit" README.md'))
        self.assertEqual(bash("cd repo && GIT_TERMINAL_PROMPT=0 timeout 90 git push origin main")[0], "ask")
        self.assertEqual(bash('git -C "D:/x y" push')[0], "ask")
        self.assertEqual(bash("git -C repo commit -m x", "pocket-studio:qa-tester")[0], "deny")

    def test_auto_mode_still_only_asks(self):
        # owner's choice: gates ask, they never block, whatever the permission mode
        push = {"tool_name": "Bash", "tool_input": {"command": "git push origin main"}, "permission_mode": "auto"}
        self.assertEqual(guard.decide(push)[0], "ask")

    def test_subagent_deny_holds_in_auto_mode(self):
        e = {"tool_name": "Bash", "tool_input": {"command": "git commit -m x"},
             "agent_type": "pocket-studio:qa-tester", "permission_mode": "auto"}
        self.assertEqual(guard.decide(e)[0], "deny")

    def test_paid_generation_asks(self):
        self.assertEqual(guard.decide({"tool_name": "mcp__blender__generate_3d", "tool_input": {}})[0], "ask")

    def test_powershell_is_checked_like_bash(self):
        sub = "pocket-studio:technical-artist"
        for cmd in ("studio batch approve tripo 3", "git commit -m x", "Set-Location repo; git commit -m x",
                    '& "C:\\a\\studio.cmd" batch approve tripo 3'):
            with self.subTest(cmd=cmd):
                self.assertEqual(ps(cmd, sub)[0], "deny")
        self.assertEqual(ps("git push")[0], "ask")
        self.assertEqual(ps("$env:GIT_TERMINAL_PROMPT=0; git push origin main")[0], "ask")
        self.assertEqual(ps("Set-Location repo; & git push")[0], "ask")
        self.assertIsNone(ps("git status"))
        self.assertIsNone(ps("Write-Output 'git push origin main'"))


class BatchTest(unittest.TestCase):
    TRIPO = "mcp__tripo__tripo_text_to_model"

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        old, guard.APPROVALS = guard.APPROVALS, Path(tmp.name) / "approvals.json"
        self.addCleanup(setattr, guard, "APPROVALS", old)

    def test_batch_lets_listed_calls_through(self):
        guard.approve_batch("tripo", 2)
        self.assertIsNone(tool(self.TRIPO))
        self.assertIsNone(tool(self.TRIPO))
        self.assertEqual(tool(self.TRIPO)[0], "ask")

    def test_expired_batch_asks(self):
        guard.approve_batch("tripo", 1, hours=1, now=time.time() - 7200)
        self.assertEqual(tool(self.TRIPO)[0], "ask")

    def test_gate_mismatch_does_not_decrement(self):
        guard.approve_batch("tripo", 1)
        self.assertEqual(tool("mcp__x__creative_generate_speech")[0], "ask")
        self.assertIsNone(tool(self.TRIPO))

    def test_batch_errors_fail_closed(self):
        with mock.patch.object(guard, "take_batch", side_effect=RuntimeError("boom")):
            self.assertEqual(tool(self.TRIPO)[0], "ask")

    def test_subagents_cannot_approve_batches(self):
        sub = "pocket-studio:technical-artist"
        for cmd in ("studio batch approve tripo 3", "studio batch clear", "studio.cmd batch approve picsart 2",
                    "python plugins/pocket-studio/scripts/studio.py batch approve tripo 3",
                    "cd x && python C:\\a\\studio.py batch clear",
                    'python "C:\\a\\studio.py" batch approve tripo 3',
                    "python 'C:/a/studio.py' batch approve tripo 3",
                    "python -u studio.py batch approve tripo 3",
                    "py -3 studio.py batch approve tripo 3",
                    'py -3 -u "C:\\a\\studio.py" batch clear'):
            with self.subTest(cmd=cmd):
                self.assertEqual(bash(cmd, sub)[0], "deny")
                self.assertIsNone(bash(cmd))
        self.assertIsNone(bash("studio batch list", sub))

    def test_gates_do_not_leak(self):
        guard.approve_batch("tripo", 5)
        self.assertEqual(tool("mcp__x__creative_generate_speech")[0], "ask")

    def test_corrupt_or_missing_file_asks(self):
        self.assertEqual(tool(self.TRIPO)[0], "ask")
        guard.APPROVALS.write_text("{not json", encoding="utf-8")
        self.assertEqual(tool(self.TRIPO)[0], "ask")

    def test_unkeyed_gates_never_batch(self):
        with self.assertRaises(ValueError):
            guard.approve_batch("steam", 1)
        self.assertEqual(tool("mcp__steamworks__set_build_live")[0], "ask")

    def test_bad_counts_rejected(self):
        for kw in ({"count": 0}, {"count": 501}, {"count": 1, "hours": 0}, {"count": 1, "hours": 73},
                   {"count": "3"}, {"count": 2.5}, {"count": True}, {"count": 1, "hours": "1"}, {"count": 1, "hours": True}):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                guard.approve_batch("tripo", **kw)

    def test_list_and_clear(self):
        guard.approve_batch("picsart", 3, note="n")
        self.assertEqual(guard.list_batches()[0]["remaining"], 3)
        self.assertEqual(guard.clear_batches(), 1)
        self.assertEqual(guard.list_batches(), [])

    def test_concurrent_takes_use_one_call_once(self):
        guard.approve_batch("tripo", 1)
        results, start = [], threading.Barrier(8)

        def take():
            start.wait()
            results.append(guard.take_batch("tripo"))

        threads = [threading.Thread(target=take) for _ in range(8)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(results.count(True), 1)
        self.assertEqual(guard.list_batches(), [])

    def test_stale_lock_is_broken(self):
        guard.approve_batch("tripo", 1)
        lock = guard.APPROVALS.with_name(guard.APPROVALS.name + ".lock")
        lock.write_text("", encoding="utf-8")
        old = time.time() - 10
        os.utime(lock, (old, old))
        self.assertTrue(guard.take_batch("tripo"))
        self.assertFalse(lock.exists())

    def test_held_lock_asks_and_refuses_writes(self):
        guard.approve_batch("tripo", 1)
        lock = guard.APPROVALS.with_name(guard.APPROVALS.name + ".lock")
        lock.write_text("", encoding="utf-8")
        with mock.patch.object(guard, "LOCK_WAIT", 0.2):
            self.assertFalse(guard.take_batch("tripo"))
            self.assertEqual(tool(self.TRIPO)[0], "ask")
            with self.assertRaises(TimeoutError):
                guard.approve_batch("tripo", 1)
            with self.assertRaises(TimeoutError):
                guard.clear_batches()
        self.assertTrue(lock.exists())  # someone else's lock is left alone
        lock.unlink()
        self.assertTrue(guard.take_batch("tripo"))


if __name__ == "__main__":
    unittest.main()
