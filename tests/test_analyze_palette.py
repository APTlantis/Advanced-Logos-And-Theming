"""Palette report CLI coverage for variable token counts and batch naming."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "tools" / "analyze_palette.py"


class PaletteAnalyzerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.reports = self.root / "reports"

    def palette(self, relative, count):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        text = '[theme]\nname = "Fixture"\nvariant = "dark"\n'
        for index in range(count):
            # Distinct token IDs may alias the same hex, as native palettes do.
            text += (f'[palette.canonical.token_{index}]\nhex = "#888888"\n'
                     f'[palette.canonical.token_{index}.oklch]\nl = 0.6\nc = 0.0\nh = 0.0\n')
        path.write_text(text, encoding="utf-8")
        return path

    def run_cli(self, manifest, *args):
        return subprocess.run([sys.executable, "-X", "utf8", str(SCRIPT), str(manifest), *map(str, args)],
                              capture_output=True, text=True, encoding="utf-8")

    def test_variable_counts_and_aliases(self):
        for count in (1, 2, 16, 62):
            with self.subTest(count=count):
                source = self.palette(f"run-{count}/palette.toml", count)
                result = self.run_cli(source, "--json")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(json.loads(result.stdout)["total_colors"], count)

    def test_target_glob_writes_distinct_reports(self):
        sources = [self.palette(f"{name}/siyuan/{name.lower()}-siyuan-palette.toml", count)
                   for name, count in (("apt-Ada", 62), ("dnf-Zig", 16))]
        before = [path.read_bytes() for path in sources]
        result = self.run_cli(self.root / "*" / "siyuan" / "*siyuan-palette.toml", "--json",
                              "--output-json", self.reports / "audit.json",
                              "--output-markdown", self.reports / "audit.md")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(json.loads(result.stdout)), 2)
        for name, count in (("apt-ada", 62), ("dnf-zig", 16)):
            report = json.loads((self.reports / f"{name}-siyuan-audit.json").read_text(encoding="utf-8"))
            self.assertEqual(report["total_colors"], count)
            self.assertIn(f"Palette tokens: {count}", (self.reports / f"{name}-siyuan-audit.md").read_text(encoding="utf-8"))
        self.assertEqual([path.read_bytes() for path in sources], before)

    def test_recursive_glob_and_root_naming(self):
        self.palette("Run With Spaces/palette.toml", 2)
        result = self.run_cli(self.root / "**" / "palette.toml", "--output-json", self.reports / "audit.json")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((self.reports / "Run With Spaces-audit.json").is_file())

    def test_collision_fails_before_writing(self):
        for folder in ("one", "two"):
            self.palette(f"{folder}/siyuan/duplicate-palette.toml", 2)
        result = self.run_cli(self.root / "**" / "*palette.toml", "--output-json", self.reports / "audit.json")
        self.assertEqual(result.returncode, 2)
        self.assertIn("collide", result.stderr)
        self.assertFalse(self.reports.exists())

    def test_no_matches_or_empty_palette_fails(self):
        for source in (self.root / "**" / "missing.toml", self.palette("empty/palette.toml", 0)):
            result = self.run_cli(source, "--output-json", self.reports / "audit.json")
            self.assertEqual(result.returncode, 2)
            self.assertFalse(self.reports.exists())

    def test_declared_count_mismatch_is_reported(self):
        source = self.palette("partial/palette.toml", 27)
        with source.open("a", encoding="utf-8") as stream:
            stream.write("[transformation]\nactual_count = 62\n")
        result = self.run_cli(source, "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["total_colors"], 27)
        self.assertTrue(any("token_count_mismatch:" in item for item in report["edge_cases"]))

    def target_palette(self, relative):
        """Target-style manifest: canonical + derived groups, declared roles, recorded checks."""
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        tokens = {"canonical": {"background": ("#101010", [0.18, 0.0, 0.0]), "foreground": ("#F0F0F0", [0.96, 0.0, 0.0])},
                  "derived": {"panel": ("#202020", [0.25, 0.0, 0.0]), "muted": ("#505050", None)}}
        text = ('[theme]\nname = "Target"\nvariant = "dark"\nfinal_colors = 4\n'
                '[transformation]\nprofile = "typora"\nactual_count = 4\nunique_hex_count = 4\n')
        for group, entries in tokens.items():
            for name, (hex_code, oklch) in entries.items():
                text += f'[palette.{group}.{name}]\nhex = "{hex_code}"\n'
                if oklch:
                    text += f'[palette.{group}.{name}.oklch]\nl = {oklch[0]}\nc = {oklch[1]}\nh = {oklch[2]}\n'
        text += ('[roles.tokens]\nbackground = "background"\nforeground = "foreground"\npanel = "panel"\nmuted = "muted"\n'
                 '[validation]\nchecks = [{ foreground = "foreground", background = "background", ratio = 16.0, required = 4.5, pass = true },'
                 ' { foreground = "muted", background = "panel", ratio = 1.9, required = 4.5, pass = false }]\n')
        path.write_text(text, encoding="utf-8")
        return path

    def test_target_palette_reads_all_groups_and_declared_roles(self):
        source = self.target_palette("apt-Ada/typora/apt-ada-typora-palette.toml")
        report = json.loads(self.run_cli(source, "--json").stdout)
        self.assertEqual(report["mode"], "declared")
        self.assertEqual(report["total_colors"], 4)
        self.assertEqual(report["token_groups"], {"canonical": 2, "derived": 2})
        self.assertFalse(any("token_count_mismatch" in item for item in report["edge_cases"]))
        self.assertEqual(report["declared_roles"]["panel"]["group"], "derived")
        pairs = {(c["text_role"], c["surface_role"]): c for c in report["contrast_checks"]}
        self.assertEqual(set(pairs), {("foreground", "background"), ("muted", "panel")})
        self.assertFalse(pairs[("muted", "panel")]["passes"])
        self.assertTrue(any("contrast_failures: 1 of 2" in item for item in report["edge_cases"]))
        self.assertTrue(any("recorded_contrast_mismatch" in item for item in report["edge_cases"]))
        recommended = json.loads(self.run_cli(source, "--json", "--mode", "recommend").stdout)
        self.assertEqual(recommended["mode"], "recommend")
        self.assertIn("recommended_roles", recommended)

    def test_contrast_rows_use_tested_role_labels(self):
        source = self.palette("aliased/palette.toml", 3)
        report = json.loads(self.run_cli(source, "--json").stdout)
        roles = {(c["text_role"], c["surface_role"]) for c in report["contrast_checks"]}
        self.assertIn(("text-muted", "surface-base"), roles)

    def test_batch_skips_unusable_and_writes_summary(self):
        self.target_palette("apt-Ada/typora/apt-ada-typora-palette.toml")
        self.target_palette("dnf-Zig/typora/dnf-zig-typora-palette.toml")
        illustrative = self.root / "apt-Ada" / "typora" / "notes-palette.toml"
        illustrative.write_text('title = "illustrative"\n', encoding="utf-8")
        result = self.run_cli(self.root / "*" / "typora" / "*palette.toml", "--summary-only",
                              "--output-json", self.reports / "audit.json", "--output-markdown", self.reports / "audit.md")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Skipped", result.stderr)
        self.assertIn("BATCH SUMMARY: 2 palette(s) analyzed, 1 skipped", result.stdout)
        summary = json.loads((self.reports / "audit-summary.json").read_text(encoding="utf-8"))
        self.assertEqual([row["report"] for row in summary["palettes"]], ["apt-ada-typora", "dnf-zig-typora"])
        self.assertEqual(len(summary["skipped"]), 1)
        self.assertTrue((self.reports / "audit-summary.md").is_file())
        self.assertFalse((self.reports / "notes-audit.json").exists())

    def test_hue_spread_wraps_around(self):
        sys.path.insert(0, str(SCRIPT.parent))
        self.addCleanup(sys.path.remove, str(SCRIPT.parent))
        import analyze_palette
        self.assertAlmostEqual(analyze_palette.hue_spread([350.0, 10.0]), 20.0)


if __name__ == "__main__":
    unittest.main()
