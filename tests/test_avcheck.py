import importlib.util
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("avcheck", ROOT / "plugins/pocket-studio/scripts/avcheck.py")
av = importlib.util.module_from_spec(spec)
spec.loader.exec_module(av)

ANSWER = {"heard": [{"t": 2, "what": "a door"}], "issues": [], "answer": "fine"}


def events(content):
    return "\n".join(["not json",
        json.dumps({"type": "item.completed", "item": {"type": "mcp_tool_call", "result": {"content": content}}}),
        json.dumps({"type": "item.completed", "item": {"type": "agent_message", "text": json.dumps(ANSWER)}})])


class PureTest(unittest.TestCase):
    def test_segments_cover_the_range_and_stay_short(self):
        s = av.segments(5, 95)
        self.assertEqual((s[0][0], s[-1][1], len(s)), (5, 95, 3))
        self.assertTrue(all(b - a <= av.SEGMENT for a, b in s))
        self.assertEqual(av.segments(0, 8), [(0, 8)])

    def test_listened_only_when_the_model_got_audio(self):
        self.assertTrue(av.parse_events(events([{"type": "audio", "data": "x"}]))["listened"])
        # above ~1 MB Codex hands the sound over as text: the model did not hear it
        out = av.parse_events(events([{"type": "text", "text": '{"content":[{"type":"audio"'}]))
        self.assertFalse(out["listened"])
        self.assertEqual(out["answer"], ANSWER)

    def test_unheard_part_is_flagged_and_its_sounds_left_out(self):
        part = {"answer": ANSWER, "listened": False, "error": "", "range": (0, 8)}
        text = av.render(Path("x.mp4"), {"audio": True, "video": True}, None, [part])
        self.assertIn("NOT HEARD", text)
        self.assertNotIn("a door", text)
        self.assertIn("a door", av.render(Path("x.mp4"), {"audio": True, "video": True}, None, [{**part, "listened": True}]))


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "ffmpeg not installed")
class MediaTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.clip = Path(cls.tmp.name) / "c.mp4"   # blue, hard cut to white at 5 s; beep at 3 s
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=navy:s=320x180:r=30:d=5",
                        "-f", "lavfi", "-i", "color=c=white:s=320x180:r=30:d=5", "-f", "lavfi", "-i", "sine=f=800:d=0.3",
                        "-filter_complex", "[0][1]concat=n=2:v=1[v];[2]adelay=3000,apad=whole_dur=10[a]",
                        "-map", "[v]", "-map", "[a]", "-t", "10", "-pix_fmt", "yuv420p", str(cls.clip)], check=True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_measured_times(self):
        wav = Path(self.tmp.name) / "l.wav"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "1", "-i", str(self.clip), "-vn", "-ac", "1", "-ar", "16000", str(wav)], check=True)
        sounds = av.sharp_sounds(wav, 1)
        self.assertEqual(len(sounds), 1)
        self.assertAlmostEqual(sounds[0], 3, delta=0.1)
        cuts = av.picture_changes(self.clip, 1, 10)
        self.assertEqual(len(cuts), 1)
        self.assertAlmostEqual(cuts[0], 5, delta=0.1)

    def test_check_reports_and_exit_codes(self):
        def fake(listened):
            return lambda media, a, b, *r: {"answer": ANSWER, "listened": listened, "error": "", "range": (a, b)}
        with mock.patch.object(av, "review", fake(True)):
            text, code = av.check(self.clip)
        self.assertEqual(code, 0)
        self.assertIn("LUFS", text)
        with mock.patch.object(av, "review", fake(False)):
            self.assertEqual(av.check(self.clip)[1], 3)
        with self.assertRaises(av.AvError):
            av.check(self.clip, start=20)


if __name__ == "__main__":
    unittest.main()
