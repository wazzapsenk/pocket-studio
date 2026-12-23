"""The examples must keep working with the code they document."""
import importlib.util
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("studio", ROOT / "plugins/pocket-studio/scripts/studio.py")
studio = importlib.util.module_from_spec(spec)
spec.loader.exec_module(studio)
EXAMPLES = ROOT / "examples"


class ExamplesTest(unittest.TestCase):
    def test_sample_report_is_valid_and_board_renders(self):
        project = EXAMPLES / "lantern-post"
        report = project / "Docs/Briefs/2026-01-10-lamp-relight-build_REPORT.md"
        self.assertEqual(studio.validate_report(report, project), [])
        status = studio.parse_status((project / "Docs/STATUS.md").read_text(encoding="utf-8"))
        self.assertEqual((status["title"], status["percent"], len(status["next"])), ("Lantern Post", 40, 3))

    def test_custom_pipeline_resolves(self):
        with tempfile.TemporaryDirectory() as d:
            for f in (studio.PIPELINES / "_stages.json", EXAMPLES / "custom-pipeline/puzzle-level.json"):
                shutil.copy(f, d)
            with mock.patch.object(studio, "PIPELINES", Path(d)):
                stages = studio.load_pipeline("puzzle-level")["stages"]
        self.assertTrue(all(s.get("role") for s in stages))

    def test_custom_role_follows_the_role_rules(self):
        text = (EXAMPLES / "custom-role/puzzle-designer.md").read_text(encoding="utf-8")
        fm = studio.frontmatter(text)
        self.assertEqual(fm["name"], "puzzle-designer")
        self.assertIn(fm["effort"], studio.VALID_EFFORTS)
        self.assertTrue(80 <= len(fm["description"]) <= 600)
        self.assertIn("pocket-studio:studio-protocol", text)


if __name__ == "__main__":
    unittest.main()
