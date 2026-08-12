import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scripts.render_profile import render_site


ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "approved-profile.json"


class PublicSiteContractTest(unittest.TestCase):
    def test_approved_snapshot_renders_bilingual_machine_readable_site(self):
        snapshot = json.loads(FIXTURE.read_text(encoding="utf-8"))

        with tempfile.TemporaryDirectory() as output_dir:
            render_site(snapshot, Path(output_dir), "https://bagorrr.github.io")
            english = (Path(output_dir) / "index.html").read_text(encoding="utf-8")
            russian = (Path(output_dir) / "ru" / "index.html").read_text(encoding="utf-8")

        self.assertIn("Example Candidate", english)
        self.assertIn("Пример Кандидата", russian)
        self.assertIn('"@type": "ProfilePage"', english)
        self.assertIn('"@type": "Person"', english)
        self.assertIn('rel="alternate" hreflang="ru"', english)

    def test_snapshot_with_internal_airtable_reference_is_rejected(self):
        snapshot = json.loads(FIXTURE.read_text(encoding="utf-8"))
        snapshot["profile"]["airtable_record_id"] = "recInternalOnly"

        with tempfile.TemporaryDirectory() as output_dir:
            with self.assertRaisesRegex(ValueError, "unexpected field"):
                render_site(snapshot, Path(output_dir), "https://bagorrr.github.io")

    def test_snapshot_with_internal_top_level_data_is_rejected(self):
        snapshot = json.loads(FIXTURE.read_text(encoding="utf-8"))
        snapshot["vacancy_keys"] = ["ats:example:internal"]

        with tempfile.TemporaryDirectory() as output_dir:
            with self.assertRaisesRegex(ValueError, "unexpected field"):
                render_site(snapshot, Path(output_dir), "https://bagorrr.github.io")

    def test_non_https_professional_link_is_rejected(self):
        snapshot = json.loads(FIXTURE.read_text(encoding="utf-8"))
        snapshot["profile"]["links"][0]["url"] = "javascript:alert(1)"

        with tempfile.TemporaryDirectory() as output_dir:
            with self.assertRaisesRegex(ValueError, "HTTPS"):
                render_site(snapshot, Path(output_dir), "https://bagorrr.github.io")

    def test_structured_data_cannot_break_out_of_its_script_element(self):
        snapshot = json.loads(FIXTURE.read_text(encoding="utf-8"))
        snapshot["profile"]["name"]["en"] = "</script><script>alert(1)</script>"

        with tempfile.TemporaryDirectory() as output_dir:
            render_site(snapshot, Path(output_dir), "https://bagorrr.github.io")
            english = (Path(output_dir) / "index.html").read_text(encoding="utf-8")

        self.assertNotIn("</script><script>", english)

    def test_site_publishes_approved_crawler_policy_and_bilingual_sitemap(self):
        snapshot = json.loads(FIXTURE.read_text(encoding="utf-8"))

        with tempfile.TemporaryDirectory() as output_dir:
            render_site(snapshot, Path(output_dir), "https://bagorrr.github.io")
            robots = (Path(output_dir) / "robots.txt").read_text(encoding="utf-8")
            sitemap = (Path(output_dir) / "sitemap.xml").read_text(encoding="utf-8")

        self.assertEqual(
            robots,
            "User-agent: OAI-SearchBot\nAllow: /\n\n"
            "User-agent: GPTBot\nDisallow: /\n\n"
            "User-agent: *\nAllow: /\n\n"
            "Sitemap: https://bagorrr.github.io/sitemap.xml\n",
        )
        self.assertIn("<loc>https://bagorrr.github.io/</loc>", sitemap)
        self.assertIn("<loc>https://bagorrr.github.io/ru/</loc>", sitemap)

    def test_command_builds_site_from_approved_snapshot(self):
        with tempfile.TemporaryDirectory() as output_dir:
            result = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "scripts" / "render_profile.py"),
                    str(FIXTURE),
                    "--output",
                    output_dir,
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue((Path(output_dir) / "index.html").is_file())


if __name__ == "__main__":
    unittest.main()
