import base64
import importlib.util
import json
import subprocess
import sys
import unittest
import urllib.error
import urllib.request
import uuid
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("spritecast_adapter", ROOT / "plugins/pocket-studio/scripts/spritecast_adapter.py")
wz = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wz)


def spritecast_request(prompt="draw it", size="1024x1536", images=((b"one", "input.png"), (b"two", "style.png"))):
    """built byte for byte the way SpriteCast's charpipe.gpt / isoprop.draw_one build theirs"""
    fields = {"model": "gpt-image", "prompt": prompt, "size": size, "quality": "high", "background": "opaque", "output_format": "png", "n": "1"}
    b = uuid.uuid4().hex; body = b""
    for k, v in fields.items(): body += f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
    for data, name in images:
        body += (f'--{b}\r\nContent-Disposition: form-data; name="image[]"; filename="{name}"\r\nContent-Type: image/png\r\n\r\n'.encode()
                 + data + b"\r\n")
    body += f"--{b}--\r\n".encode()
    return urllib.request.Request(wz.EDITS, data=body, method="POST",
                                  headers={"Authorization": "Bearer x", "Content-Type": f"multipart/form-data; boundary={b}"})


class SpritecastWz(unittest.TestCase):
    def test_parse_keeps_prompt_size_and_images_in_order(self):
        req = spritecast_request(prompt="line 1\r\nline 2")
        fields, files = wz.parse_multipart(req.data, req.get_header("Content-type"))
        self.assertEqual(fields["prompt"], "line 1\r\nline 2")
        self.assertEqual(fields["size"], "1024x1536")
        self.assertEqual(files, [("input.png", b"one"), ("style.png", b"two")])

    def test_edits_call_is_answered_by_codex(self):
        with mock.patch.object(wz, "codex_draw", return_value=b"PNG") as draw:
            j = json.load(wz.urlopen(spritecast_request(), timeout=600))
        self.assertEqual(base64.b64decode(j["data"][0]["b64_json"]), b"PNG")
        self.assertEqual(draw.call_args.args[2], "1024x1536")

    def test_no_image_looks_like_a_safety_refusal(self):
        with mock.patch.object(wz, "codex_draw", return_value=None), self.assertRaises(urllib.error.HTTPError) as e:
            wz.urlopen(spritecast_request())
        self.assertEqual(e.exception.code, 400)
        self.assertIn("safety", e.exception.read().decode())

    def test_other_openai_calls_never_reach_the_paid_api(self):
        with mock.patch.object(wz, "_urlopen") as real, self.assertRaises(SystemExit):
            wz.urlopen(urllib.request.Request("https://api.openai.com/v1/images/generations"))
        real.assert_not_called()

    def test_draw_writes_codex_image_with_reference_files(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            ref = Path(tmp) / "style.png"; ref.write_bytes(b"REF")
            out = Path(tmp) / "icons" / "coin.png"
            with mock.patch.object(wz, "codex_draw", return_value=b"PNG") as draw:
                wz.draw(str(out), "a coin icon", [str(ref)], "512x512")
            self.assertEqual(out.read_bytes(), b"PNG")
            self.assertEqual(draw.call_args.args, ("a coin icon", [("style.png", b"REF")], "512x512"))
            with mock.patch.object(wz, "codex_draw", return_value=None), self.assertRaises(SystemExit):
                wz.draw(str(out), "a coin icon", [], "512x512")

    def test_draw_exits_with_a_reason_when_codex_or_a_reference_is_missing(self):
        with mock.patch.object(wz, "codex_draw", side_effect=FileNotFoundError("codex")), self.assertRaises(SystemExit) as e:
            wz.draw("out.png", "x", [], "512x512")
        self.assertIn("codex command is missing", str(e.exception.code))
        with mock.patch.object(wz, "codex_draw") as draw, self.assertRaises(SystemExit) as e:
            wz.draw("out.png", "x", ["no-such-ref.png"], "512x512")
        self.assertIn("no-such-ref.png", str(e.exception.code))
        draw.assert_not_called()
        # a trailing `--size` with no value prints the usage, not an IndexError
        r = subprocess.run([sys.executable, str(ROOT / "plugins/pocket-studio/scripts/spritecast_adapter.py"),
                            "draw", "out.png", "x", "--size"], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 1)
        self.assertIn("--size", r.stderr)
        self.assertNotIn("Traceback", r.stderr)


if __name__ == "__main__":
    unittest.main()
