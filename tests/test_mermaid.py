"""Mermaid config contracts, source preservation and CLI artifact discovery."""
import copy
import hashlib
import io
import json
import re
import tempfile
import tomllib
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path

from apt_theme.cli import main
from apt_theme.colors import contrast, from_rgb
from apt_theme.extraction import palette_toml, load_palette
from apt_theme.mermaid import DELEGATED_VARIABLES, FIXTURES, VARIABLE_TOKENS, binding_token, configuration, frontmatter
from apt_theme.output_names import artifact_file
from apt_theme.semantics import assign
from apt_theme.targets import DEFAULTS, adapt, export


class MermaidTests(unittest.TestCase):
    def setUp(self):
        self.colors = {f"color_{i:02}": from_rgb([i * 7, i * 6, i * 4]) for i in range(1, 33)}
        self.roles, _ = assign(self.colors)

    def test_native_mapping_contrast_and_canonical_preservation(self):
        before = copy.deepcopy(self.colors)
        result = adapt(self.colors, self.roles, "mermaid", DEFAULTS["mermaid"])
        config = configuration(result["tokens"])
        self.assertEqual(config["theme"], "base")
        self.assertEqual(config["fontFamily"], "system-ui, sans-serif")
        self.assertNotIn("look", config)
        variables = config["themeVariables"]
        self.assertTrue(variables["darkMode"])
        self.assertEqual(variables["fontFamily"], "system-ui, sans-serif")
        self.assertEqual(variables["fontSize"], "16px")
        for key in VARIABLE_TOKENS:
            self.assertRegex(variables[key], r"^#[0-9A-Fa-f]{6}$")
        self.assertTrue(set(variables).isdisjoint(DELEGATED_VARIABLES))
        self.assertEqual(set(result['tokens']), set(VARIABLE_TOKENS.values()))
        for foreground, background in (("primaryTextColor", "primaryColor"), ("secondaryTextColor", "secondaryColor"),
                                       ("tertiaryTextColor", "tertiaryColor"), ("noteTextColor", "noteBkgColor"),
                                       ("actorTextColor", "actorBkg"), ("textColor", "background")):
            self.assertGreaterEqual(contrast(result["tokens"][binding_token(foreground)],
                                             result["tokens"][binding_token(background)]), 4.5)
        self.assertEqual(result["contrast_failures"], 0)
        for token in result["tokens"].values():
            source = self.colors[token["origin"]["source"]]
            self.assertAlmostEqual(token["origin"]["requested_oklch"][2], source["oklch"][2])
        with self.assertRaisesRegex(ValueError, "mandatory"):
            adapt(self.colors, self.roles, "mermaid", len(set(VARIABLE_TOKENS.values())) - 1)
        self.assertEqual(before, self.colors)

    def test_fragments_examples_inventories_and_determinism(self):
        with tempfile.TemporaryDirectory() as temp:
            hashes = []
            for folder in ("first", "second"):
                result = adapt(self.colors, self.roles, "mermaid", DEFAULTS["mermaid"])
                directory = Path(temp) / folder
                export(result, directory, 'dnf-Test <script>alert(1)</script>', self.colors, "a" * 64)
                paths = result["artifact_paths"]
                config = json.loads((directory / paths["config.json"]).read_text(encoding="utf-8"))
                init = (directory / paths["init.mmd"]).read_text(encoding="utf-8")
                self.assertEqual(json.loads(init.removeprefix("%%{init: ").removesuffix("}%%\n")), config)
                header = (directory / paths["frontmatter.mmd"]).read_text(encoding="utf-8")
                self.assertEqual(header, frontmatter(config))
                # Independently decode the constrained YAML scalars without a runtime YAML dependency.
                decoded = {line.strip().split(": ", 1)[0]: json.loads(line.strip().split(": ", 1)[1])
                           for line in header.splitlines() if line.startswith("    ")}
                self.assertEqual(decoded, config["themeVariables"])
                registry = (directory / paths["DIAGRAMS.md"]).read_text(encoding="utf-8")
                for family, source in FIXTURES.items():
                    self.assertEqual((directory / paths[family + ".mmd"]).read_text(encoding="utf-8"), header + source)
                    self.assertIn(paths[family + ".mmd"], registry)
                page = (directory / paths["examples.html"]).read_text(encoding="utf-8")
                self.assertNotIn("<script>", page)
                self.assertIn("&lt;script&gt;", page)
                self.assertIn("performs no Mermaid rendering", page)
                for link in re.findall(r'href="([^"]+)"', page):
                    self.assertTrue((directory / link).is_file(), link)
                manifest = result["artifact_manifest"]
                self.assertEqual({p.name for p in directory.iterdir()}, {r["file"] for r in manifest["files"]} | {manifest["manifest"]})
                hashes.append({p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in directory.iterdir()})
            self.assertEqual(*hashes)

    def test_cli_import_strict_manifest_and_source_preservation(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "palette.toml"
            source.write_text(palette_toml(self.colors, "dnf-Test", "a" * 64), encoding="utf-8")
            before = source.read_bytes()
            output = root / "new-run"
            stdout, stderr = io.StringIO(), io.StringIO()
            with redirect_stdout(stdout), redirect_stderr(stderr):
                status = main(["import", str(source), "--output", str(output), "--targets", "mermaid", "--strict", "--json"])
            self.assertEqual(status, 0, stderr.getvalue() + stdout.getvalue())
            run = json.loads((output / "run.json").read_text(encoding="utf-8"))
            self.assertEqual(run["targets"], ["mermaid"])
            config_file = artifact_file(output, "mermaid", "config.json", verify=True)
            self.assertEqual(config_file.name, "dnf-test-mermaid.json")
            self.assertEqual(source.read_bytes(), before)
            self.assertEqual((output / "source" / source.name).read_bytes(), before)
            imported, _ = load_palette(output / "palette.toml")
            self.assertEqual({k: c["rgb"] for k, c in imported.items()}, {k: c["rgb"] for k, c in self.colors.items()})
            palette = tomllib.loads(artifact_file(output, "mermaid", "palette.toml").read_text(encoding="utf-8"))
            self.assertEqual(palette["source_palette"]["canonical"], imported)
            review = (output / "review.html").read_text(encoding="utf-8")
            self.assertIn("Mermaid configuration and example source", review)
            self.assertIn("does not render Mermaid", review)
