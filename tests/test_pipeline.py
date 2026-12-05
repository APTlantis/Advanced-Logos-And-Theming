import copy
import io
import hashlib
import json
import re
import subprocess
import tempfile
import tomllib
import unittest
import xml.etree.ElementTree as ET
import zipfile
from unittest.mock import patch
from contextlib import redirect_stdout
from pathlib import Path

import numpy as np

from apt_theme.cli import main
from apt_theme.colors import contrast, derive, distance, from_rgb, lab, readable
from apt_theme.extraction import extract, load_palette, rgb_labs, select
from apt_theme.semantics import assign, hue_distance
from apt_theme.targets import DEFAULTS, adapt, export
from apt_theme.powerpoint import normalize_core_properties, validate_core_properties

ROOT = Path(__file__).resolve().parents[1]


def hashes(path):
    return {p.relative_to(path).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in path.rglob("*") if p.is_file()}


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        # A deliberately gold/cyan fixture with exactly 32 observed colors.
        values = []
        for i in range(16):
            values.append(from_rgb([10 + i * 15, 7 + i * 11, 2 + i * 4], weight=10 + i))
            values.append(from_rgb([3 + i * 5, 8 + i * 14, 12 + i * 15], weight=8 + i))
        self.colors = {f"color_{i:02}": c for i, c in enumerate(sorted(values, key=lambda c: c["oklch"][0]), 1)}

    def test_math_and_vector_conversion(self):
        samples = [[255, 0, 0], [0, 255, 0], [0, 0, 255], [255, 255, 255], [3, 11, 20]]
        np.testing.assert_allclose(rgb_labs(samples), [lab(from_rgb(rgb)) for rgb in samples], atol=1e-7)

    def test_extraction_reports_imagemagick_failure_without_stderr(self):
        source = self.root / "source.png"
        source.write_bytes(b"preserved source")
        for stderr, stdout, detail in (
                (b"", b"", "No diagnostic output"),
                (b"decoder failed", b"other output", "decoder failed"),
                (b"", b"error on stdout", "error on stdout")):
            with self.subTest(stderr=stderr, stdout=stdout):
                result = subprocess.CompletedProcess(["magick"], 3221226505, stdout, stderr)
                with patch("apt_theme.extraction.subprocess.run", return_value=result), \
                        patch("apt_theme.extraction.shutil.which", return_value="C:/ImageMagick/magick.exe"):
                    with self.assertRaises(ValueError) as caught:
                        extract(source, {})
                message = str(caught.exception)
                self.assertIn("ImageMagick identify failed", message)
                self.assertIn("C:/ImageMagick/magick.exe", message)
                self.assertIn("3221226505 (0xC0000409)", message)
                self.assertIn(detail, message)
                self.assertEqual(source.read_bytes(), b"preserved source")

    def test_selection_observed_exact32_and_determinism(self):
        values = list(self.colors.values())
        first = select(values)
        self.assertEqual(first, select(values))
        self.assertEqual(len(first), 32)
        self.assertEqual({c["hex"] for c in first.values()}, {c["hex"] for c in values})

    def test_semantics_hue_suitability_overrides_and_findings(self):
        roles, notices = assign(self.colors)
        warning = self.colors[roles["warning"]]
        self.assertLess(hue_distance(warning["oklch"][2], 85), 45)
        self.assertTrue(any(n["kind"] == "unavailable_conventional_hue" for n in notices))
        overrides, _ = assign(self.colors, {"warning": "color_01"})
        self.assertEqual(overrides["warning"], "color_01")
        with self.assertRaises(ValueError):
            assign(self.colors, {"warning": "missing"})

    def test_near_black_noise_does_not_consume_visible_color_slots(self):
        noise = [from_rgb(rgb, weight=100) for rgb in
                 ([0, 0, 0], [0, 0, 2], [0, 2, 6], [1, 1, 1], [4, 4, 4], [10, 10, 10])]
        candidates = noise + [c for c in self.colors.values() if max(c["rgb"]) > 12]
        candidates += [from_rgb(rgb, weight=20) for rgb in ([26, 55, 73], [52, 85, 119], [179, 116, 51])]
        palette = select(candidates)
        self.assertEqual(len(palette), 32)
        self.assertEqual(sum(max(c["rgb"]) <= 12 for c in palette.values()), 1)
        self.assertEqual(palette, select(candidates))
        self.assertTrue({c["hex"] for c in palette.values()} <= {c["hex"] for c in candidates})
        self.assertEqual(sum(c["weight"] for c in noise), next(c["weight"] for c in palette.values() if max(c["rgb"]) <= 12))
        # Exact/sparse palettes are preserved rather than padded with invented colors.
        sparse = [from_rgb([i * 8] * 3) for i in range(32)]
        self.assertEqual({c["hex"] for c in select(sparse).values()}, {c["hex"] for c in sparse})

    def test_surface_identity_is_separate_from_black_anchor(self):
        colors = {**self.colors, "absolute_black": from_rgb([0, 0, 0], weight=10000),
                  "blue_surface": from_rgb([12, 25, 38], weight=5000)}
        roles, _ = assign(colors)
        self.assertNotEqual(roles["background"], "absolute_black")
        self.assertEqual(roles["black"], "absolute_black")
        self.assertGreaterEqual(colors[roles["background"]]["oklch"][0], .12)
        self.assertGreaterEqual(colors[roles["background"]]["oklch"][1], .015)
        darkest, _ = assign(colors, settings={"background_mode": "darkest"})
        self.assertEqual(darkest["background"], "absolute_black")
        explicit, _ = assign(colors, {"background": "absolute_black"})
        self.assertEqual(explicit["background"], "absolute_black")
        # A grayscale image retains its neutral identity; a sparse bright palette
        # falls back visibly rather than silently inventing a dark hue.
        gray = {str(i): from_rgb([i * 8] * 3) for i in range(32)}
        gray_roles, _ = assign(gray)
        self.assertGreater(gray[gray_roles["background"]]["oklch"][0], 0)
        bright = {str(i): from_rgb([180 + i, 180 + i, 180 + i]) for i in range(32)}
        _, notices = assign(bright)
        self.assertTrue(any(n["kind"] == "background_fallback" for n in notices))
        with self.assertRaises(ValueError):
            assign(colors, settings={"background_mode": "unknown"})

    def test_gamut_and_hue_derivation(self):
        source = from_rgb([255, 0, 0])
        changed = derive(source, .85)
        self.assertTrue(changed["gamut_mapped"])
        self.assertEqual(changed["requested_oklch"][2], source["oklch"][2])
        self.assertLess(hue_distance(changed["oklch"][2], source["oklch"][2]), 1.5)

    def test_exported_text_lightness_floor_and_contrast_across_hues(self):
        background = derive(from_rgb([25, 31, 40]), .28)
        for rgb in ([255, 0, 0], [0, 255, 0], [0, 0, 255], [128, 128, 128]):
            source = from_rgb(rgb)
            token = readable(source, background, min_lightness_delta=.385)
            self.assertGreaterEqual(token["oklch"][0] - background["oklch"][0], .385)
            self.assertGreaterEqual(contrast(token, background), 4.5)
        roles, _ = assign(self.colors)
        for target, budget in DEFAULTS.items():
            result = adapt(self.colors, roles, target, budget)
            if target in ("windows_terminal", "alacritty"):
                continue
            tokens = result["tokens"]
            for check in result["checks"]:
                if check["required"] == 4.5:
                    fg, bg = tokens[check["foreground"]], tokens[check["background"]]
                    if bg["oklch"][0] <= .40:
                        self.assertGreaterEqual(fg["oklch"][0] - bg["oklch"][0], .385,
                                                (target, check))
                    self.assertGreaterEqual(contrast(fg, bg), 4.5)

    def test_high_lightness_hover_chroma_attenuation(self):
        roles, _ = assign(self.colors)
        for rgb in ([255, 200, 0], [255, 80, 80], [80, 200, 255]):
            colors = copy.deepcopy(self.colors)
            # Force a bright semantic source whose hover crosses L=.85.
            source = derive(from_rgb(rgb), .86)
            colors[roles["primary"]] = source
            before = copy.deepcopy(colors)
            for target in ("siyuan", "typora"):
                token = adapt(colors, roles, target, DEFAULTS[target])["tokens"]["primary_hover"]
                self.assertGreater(token["oklch"][0], .85)
                self.assertAlmostEqual(token["origin"]["requested_oklch"][1],
                                       source["oklch"][1] * .70)
                self.assertEqual(token["origin"]["requested_oklch"][2], source["oklch"][2])
            self.assertEqual(colors, before)

    def test_windows_terminal_resolves_ansi_collisions_and_bright_order(self):
        from apt_theme.windows_terminal import ANSI_PAIRS, SLOTS

        colors = copy.deepcopy(self.colors)
        colors['color_32'] = from_rgb([254, 254, 254])
        roles, _ = assign(colors, {'red': 'color_20', 'magenta': 'color_20'})
        before = copy.deepcopy(colors)
        terminal = adapt(colors, roles, 'windows_terminal', 20)
        alacritty = adapt(colors, roles, 'alacritty', 20)
        tokens = terminal['tokens']
        self.assertEqual(terminal['native_slots'], SLOTS)
        self.assertEqual(colors, before)
        self.assertEqual(alacritty['tokens']['red']['hex'], alacritty['tokens']['magenta']['hex'])
        for normal, bright in ANSI_PAIRS:
            self.assertGreater(tokens[bright]['oklch'][0], tokens[normal]['oklch'][0])
            self.assertEqual(tokens[normal]['origin']['source'], roles[normal])
            self.assertEqual(tokens[bright]['origin']['source'], roles[normal])
        self.assertNotEqual(tokens['red']['hex'], tokens['magenta']['hex'])
        self.assertNotEqual(tokens['brightRed']['hex'], tokens['brightMagenta']['hex'])
        for check in terminal['checks'] + terminal['diagnostic_contrast']:
            self.assertAlmostEqual(check['ratio'], contrast(tokens[check['foreground']], tokens[check['background']]))

    def test_powerpoint_uses_own_accents_and_addressable_links(self):
        from apt_theme.powerpoint import SLOTS

        roles, _ = assign(self.colors)
        original = adapt(self.colors, roles, 'powerpoint', 24)
        for role in ('keyword', 'string', 'number', 'type'):
            roles[role] = roles['background']
        self.assertEqual(original, adapt(self.colors, roles, 'powerpoint', 24))
        tokens = original['tokens']
        self.assertEqual(set(tokens), set(SLOTS.values()))
        self.assertEqual(len({tokens[SLOTS[f'accent{i}']]['hex'] for i in range(1, 7)}), 6)
        for link, accent in (('hyperlink', 'primary'), ('followed_hyperlink', 'secondary')):
            self.assertEqual(tokens[link]['hex'], tokens[accent]['hex'])
            for background in ('background', 'panel'):
                self.assertGreaterEqual(contrast(tokens[link], tokens[background]), 4.5)

    def test_native_exports_and_canonical_immutability(self):
        before = copy.deepcopy(self.colors)
        roles, _ = assign(self.colors)
        for target, budget in DEFAULTS.items():
            result = adapt(self.colors, roles, target, budget)
            self.assertLessEqual(result["named_count"], budget)
            self.assertEqual(result["contrast_failures"], 0)
            destination = self.root / target
            export(result, destination, "Test Dark", self.colors, "a" * 64, theme_version=1)
            stem = "apt-test-dark-" + target.replace("_", "-")
            self.assertEqual(result["palette_artifacts"], {
                "palette": stem + "-palette.toml", "swatch": stem + "-swatch.png"})
            palette = tomllib.loads((destination / (stem + "-palette.toml")).read_text())
            self.assertEqual(palette["theme"]["source_sha256"], "a" * 64)
            self.assertEqual(palette["transformation"]["actual_count"], len(result["tokens"]))
            self.assertEqual(palette["transformation"]["unique_hex_count"], result["unique_count"])
            self.assertEqual(palette["source_palette"]["canonical"], self.colors)
            flattened = {k: v for group in palette["palette"].values() for k, v in group.items()}
            self.assertEqual(set(flattened), set(result["tokens"]))
            for key, token in result["tokens"].items():
                self.assertEqual(flattened[key]["hex"], token["hex"])
                self.assertEqual(flattened[key]["rgb"], token["rgb"])
                self.assertEqual(flattened[key]["origin"], token["origin"])
                group = "derived" if token["origin"]["derived"] else "canonical"
                self.assertIn(key, palette["palette"][group])
            from PIL import Image
            with Image.open(destination / (stem + "-swatch.png")) as swatch:
                self.assertEqual(swatch.size, (1200, 70 + ((len(result["tokens"]) + 3) // 4) * 100))
                for i, token in enumerate(result["tokens"].values()):
                    self.assertEqual(swatch.getpixel(((i % 4) * 300 + 20, 90 + (i // 4) * 100)), tuple(token["rgb"]))
            if target == "windows_terminal":
                scheme = json.loads((destination / result["artifact_paths"]["windows-terminal.json"]).read_text())
                from apt_theme.windows_terminal import SLOTS
                self.assertEqual(scheme, {'name': 'Test Dark', **{field: result['tokens'][key]['hex']
                                                                for field, key in SLOTS.items()}})
                self.assertTrue(all(re.fullmatch(r"#[0-9A-F]{6}", v) for k, v in scheme.items() if k != "name"))
                self.assertLess(hue_distance(result["tokens"]["yellow"]["oklch"][2], 85), 45)
                self.assertLess(hue_distance(result["tokens"]["cyan"]["oklch"][2], 205), 45)
            elif target == "alacritty":
                native = tomllib.loads((destination / result["artifact_paths"]["test-dark.toml"]).read_text())['colors']
                self.assertEqual(set(native), {"primary", "cursor", "selection", "normal", "bright"})
                self.assertEqual(len(native["normal"]), 8)
                self.assertEqual(len(native["bright"]), 8)
                self.assertEqual(native["selection"]["text"], result["tokens"]["foreground"]["hex"])
                self.assertEqual(native["normal"]["yellow"], result["tokens"]["yellow"]["hex"])
            elif target == "notepad_plus_plus":
                native = ET.parse(next(destination.glob("*.xml"))).getroot()
                self.assertEqual(native.tag, "NotepadPlus")
                lexers = native.findall("LexerStyles/LexerType")
                self.assertEqual({l.get("name") for l in lexers}, {"python", "cpp", "json"})
                for lexer in lexers:
                    ids = [s.get("styleID") for s in lexer]
                    self.assertEqual(len(ids), len(set(ids)))
                self.assertTrue(all(re.fullmatch(r"[0-9A-F]{6}", s.get("fgColor"))
                                    for s in native.findall(".//WordsStyle")))
                selection = next(s for s in native.findall("GlobalStyles/WidgetStyle")
                                 if s.get("name") == "Selected text colour")
                self.assertEqual(selection.get("bgColor"), result["tokens"]["selection"]["hex"][1:])
                keyword = native.find("LexerStyles/LexerType[@name='python']/WordsStyle[@styleID='5']")
                self.assertEqual(keyword.get("keywordClass"), "instre1")
            elif target == "sublime_text":
                native = json.loads(next(destination.glob("*.sublime-color-scheme")).read_text())
                self.assertEqual(native["globals"]["selection_foreground"], result["tokens"]["selection_text"]["hex"])
                self.assertEqual(len(native["rules"]), 16)
                self.assertTrue(all(re.fullmatch(r"#[0-9A-F]{6}", r["foreground"]) for r in native["rules"]))
            elif target == "powerpoint":
                from apt_theme.powerpoint import A, SLOTS
                root = ET.parse(next(destination.glob("*.xml"))).getroot()
                self.assertEqual([slot.tag for slot in root], [f'{{{A}}}{key}' for key in SLOTS])
                ns = {"a": "http://schemas.openxmlformats.org/drawingml/2006/main",
                      "c": "http://schemas.openxmlformats.org/drawingml/2006/chart"}
                with zipfile.ZipFile(next(destination.glob("*.pptx"))) as deck:
                    validate_core_properties(deck.read("docProps/core.xml"))
                    slides = [n for n in deck.namelist() if re.fullmatch(r"ppt/slides/slide\d+.xml", n)]
                    self.assertEqual(len(slides), 23)
                    theme = ET.fromstring(deck.read("ppt/theme/theme1.xml")).find("a:themeElements/a:clrScheme", ns)
                    self.assertEqual({s.tag: s[0].attrib for s in theme}, {s.tag: s[0].attrib for s in root})
                    from apt_theme.powerpoint import TEMPLATE, TEMPLATE_SHA256, PRESENTATION_TYPE, TEMPLATE_TYPE
                    self.assertEqual(hashlib.sha256(TEMPLATE.read_bytes()).hexdigest(), TEMPLATE_SHA256)
                    with zipfile.ZipFile(TEMPLATE) as original:
                        self.assertEqual(set(deck.namelist()), set(original.namelist()))
                        # All slide content, relationships and embedded chart
                        # workbooks survive exactly; no reconstruction of objects.
                        for n in original.namelist():
                            if n in slides or n.endswith('.rels') or n.startswith('ppt/embeddings/'):
                                self.assertEqual(deck.read(n), original.read(n), n)
                        for n in ('ppt/charts/chart1.xml', 'ppt/charts/chart2.xml', 'ppt/charts/chart3.xml', 'ppt/charts/chart4.xml'):
                            expected = original.read(n).replace(b'<a:srgbClr val="000000"/>', b'<a:schemeClr val="dk1"/>').replace(b'<a:srgbClr val="F9F9F9"/>', b'<a:schemeClr val="lt1"/>')
                            self.assertEqual(deck.read(n), expected)
                        self.assertTrue(any(ET.fromstring(deck.read(n)).find(".//a:tbl", ns) is not None for n in slides))
                    with zipfile.ZipFile(next(destination.glob('*.potx'))) as template:
                        for n in deck.namelist():
                            expected = deck.read(n)
                            if n == '[Content_Types].xml':
                                expected = expected.replace(PRESENTATION_TYPE, TEMPLATE_TYPE)
                            self.assertEqual(template.read(n), expected, n)
                    self.assertEqual(result['sample_deck']['layouts'], 14)
            elif target in ("svg", "syntax_highlighting", "data_visualization"):
                self.assertEqual(len(result["examples"]), {"syntax_highlighting":12,"svg":6,"data_visualization":3}[target])
                for file in destination.glob("*.svg"):
                    root = ET.parse(file).getroot()
                    self.assertEqual(root.tag, "{http://www.w3.org/2000/svg}svg")
                    self.assertIsNotNone(root.find("{*}title"))
                    paints = {node.get(key) for node in root.iter() for key in ("fill", "stroke")
                              if node.get(key, "").startswith("#")}
                    self.assertLessEqual(paints, {c["hex"] for c in result["tokens"].values()})
                if target == "syntax_highlighting":
                    css = (destination / result["artifact_paths"]["prism.css"]).read_text()
                    self.assertIn(".token.class-name", css)
                    self.assertIn(".token.boolean", css)
                    self.assertIn("var(--apt-diff-added)", css)
                    self.assertIn('vendor/prism/prism-core.js', (destination / result["artifact_paths"]["syntax-javascript.html"]).read_text())
                    self.assertNotIn('<span class="token', (destination / result["artifact_paths"]["syntax-javascript.html"]).read_text())
                if target == "data_visualization":
                    scale = json.loads((destination / result["artifact_paths"]["scales.json"]).read_text())["sequential"]
                    self.assertEqual(len(scale), 9)
                    lightness = [result["tokens"][f"sequential_{i}"]["oklch"][0] for i in range(9)]
                    self.assertEqual(lightness, sorted(lightness))
                    self.assertTrue(all(result["tokens"][f"sequential_{i}"]["origin"]["source"] == roles["primary"] for i in range(9)))
                    self.assertIn("axes.prop_cycle: cycler(", next(destination.glob("*.mplstyle")).read_text())
            elif target in ("markdown", "codemirror5", "codemirror6"):
                self.assertTrue((destination / result["artifact_paths"]["examples.html"]).is_file())
                self.assertTrue((destination / result["artifact_paths"]["dependencies.json"]).is_file())
                if target == "codemirror6":
                    self.assertIn("export const extension=", (destination / result["artifact_paths"]["theme.mjs"]).read_text())
            elif target == "mermaid":
                native = json.loads((destination / result["artifact_paths"]["config.json"]).read_text())
                self.assertEqual(native["theme"], "base")
                self.assertEqual(native["themeVariables"]["primaryColor"], result["tokens"]["panel"]["hex"])
                self.assertEqual(len(list(destination.glob("*.mmd"))), 7)
            elif target == "kmindz":
                native = json.loads((destination / result["artifact_paths"]["KMINDS.json"]).read_text())
                self.assertEqual(native["kind"], "kmind.theme-package")
                self.assertEqual(set(native["theme"]["variants"]), {"light", "dark"})
                self.assertEqual(native["theme"]["variants"]["dark"]["tokens"]["paint"]["bg"], result["tokens"]["background"]["hex"])
                self.assertTrue((destination / result["artifact_paths"]["preview.svg"]).is_file())
            else:
                css = next(destination.glob("*.css")).read_text()
                declared = set(re.findall(r"(--[\w-]+)\s*:", css))
                refs = set(re.findall(r"var\((--[\w-]+)\)", css))
                self.assertFalse(refs - declared)
                self.assertEqual(css.count("{"), css.count("}"))
                if target == "siyuan":
                    with zipfile.ZipFile(destination / result["artifact_paths"]["package.zip"]) as bundle:
                        self.assertEqual(set(bundle.namelist()), {"theme.css", "theme.json", "README.md", "icon.png", "preview.png"})
                    self.assertEqual(json.loads((destination / result["artifact_paths"]["theme.json"]).read_text())["modes"], ["dark"])
        self.assertEqual(self.colors, before)
        for target, minimum in (("svg", 28), ("data_visualization", 37), ("syntax_highlighting", 22)):
            with self.assertRaisesRegex(ValueError, "mandatory"):
                adapt(self.colors, roles, target, minimum - 1)
            self.assertEqual(adapt(self.colors, roles, target, minimum)["named_count"], minimum)
        with self.assertRaises(ValueError):
            adapt(self.colors, roles, "windows_terminal", 19)

    def fixture_palette(self):
        from apt_theme.extraction import palette_toml
        path = self.root / "palette.toml"
        path.write_text(palette_toml(self.colors, "Test Dark", "a" * 64), encoding="utf-8-sig")
        return path

    def test_generated_target_palette_names_and_review_links(self):
        from PIL import Image
        from apt_theme.target_palette import artifact_stem
        self.assertEqual(artifact_stem("Aptlantis-Clogure", "notepad_plus_plus", 1), "apt-clogure-notepad-plus-plus")
        self.assertEqual(artifact_stem("apt-Scratch", "windows_terminal"), "apt-scratch-windows-terminal")
        self.assertEqual(artifact_stem("../Scratch / Dark", "svg", 1), "apt-scratch-dark-svg")
        image = Image.new("RGB", (32, 1))
        for i, color in enumerate(self.colors.values()):
            image.putpixel((i, 0), tuple(color["rgb"]))
        source = self.root / "source.png"
        image.save(source)
        before = source.read_bytes()
        output = self.root / "generated"
        self.assertEqual(main(["generate", "--theme-version", "1", str(source), "--output", str(output),
                               "--name", "Aptlantis-Scratch", "--targets", "windows_terminal,notepad_plus_plus,website"]), 0)
        for target in ("windows_terminal", "notepad_plus_plus", "website"):
            stem = artifact_stem("Aptlantis-Scratch", target, 1)
            for suffix in ("palette.toml", "swatch.png"):
                relative = f"{target}/{stem}-{suffix}"
                self.assertTrue((output / relative).is_file())
                self.assertIn(relative, (output / "review.html").read_text())
            palette = tomllib.loads((output / target / (stem + "-palette.toml")).read_text())
            self.assertEqual(palette["theme"]["source_sha256"], hashlib.sha256(before).hexdigest())
        self.assertEqual(source.read_bytes(), before)
        self.assertEqual((output / "source/source.png").read_bytes(), before)
        self.assertEqual(len(load_palette(output / "palette.toml")[0]), 32)

    def test_import_roundtrip_determinism_and_overwrite(self):
        path = self.fixture_palette()
        output = self.root / "output"
        args = ["import", "--theme-version", "1", str(path), "--output", str(output)]
        self.assertEqual(main(args), 0)
        loaded, _ = load_palette(output / "palette.toml")
        self.assertEqual({k: c["hex"] for k, c in loaded.items()}, {k: c["hex"] for k, c in self.colors.items()})
        first = hashes(output)
        self.assertEqual(main(args), 1)
        self.assertEqual(main(args + ["--overwrite"]), 0)
        self.assertEqual(first, hashes(output))
        self.assertNotIn("https://", (output / "review.html").read_text())

    def test_strict_mode_still_writes_failed_results(self):
        path = self.fixture_palette()
        config = self.root / "bad-background.toml"
        config.write_text('[overrides]\nbackground = "color_32"\n')
        output = self.root / "strict"
        self.assertEqual(main(["import", "--theme-version", "1", str(path), "--config", str(config), "--output", str(output), "--strict"]), 2)
        self.assertTrue((output / "windows_terminal" / "apt-test-dark-windows-terminal.json").exists())
        self.assertGreater(json.loads((output / "run.json").read_text())["contrast_failures"], 0)

    def test_powerpoint_template_failure_preserves_previous_output(self):
        output = self.root / "previous"
        output.mkdir()
        (output / "run.json").write_text('{"preserved": true}')
        (output / "operator-note.txt").write_text("Previous generated output")
        before = hashes(output)
        with patch("apt_theme.powerpoint.template_parts", side_effect=ValueError("PowerPoint template unavailable")):
            self.assertEqual(main(["import", "--theme-version", "1", str(self.fixture_palette()), "--output", str(output),
                                   "--targets", "powerpoint", "--overwrite"]), 1)
        self.assertEqual(hashes(output), before)

    def test_powerpoint_reference_hash_guard(self):
        from apt_theme.powerpoint import template_parts
        damaged = self.root / 'template.pptx'
        damaged.write_bytes(b'Unexpected replacement')
        with patch('apt_theme.powerpoint.TEMPLATE', damaged):
            with self.assertRaisesRegex(ValueError, 'hash mismatch'):
                template_parts()
        with patch('apt_theme.powerpoint.TEMPLATE', self.root / 'missing.pptx'):
            with self.assertRaisesRegex(ValueError, 'missing'):
                template_parts()

    def test_powerpoint_timestamp_type_namespace_is_preserved(self):
        # Reproduces the undeclared QName produced by the original serializer.
        damaged = b'<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:ns2="http://purl.org/dc/terms/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"><ns2:created xsi:type="dcterms:W3CDTF">2026-01-01T00:00:00Z</ns2:created><ns2:modified xsi:type="dcterms:W3CDTF">2026-01-01T00:00:00Z</ns2:modified></cp:coreProperties>'
        with self.assertRaisesRegex(ValueError, 'namespace'):
            validate_core_properties(damaged)
        repaired = normalize_core_properties(damaged)
        validate_core_properties(repaired)
        self.assertEqual(normalize_core_properties(repaired), repaired)
        self.assertIn(b'xmlns:dcterms="http://purl.org/dc/terms/"', repaired)

    def test_powerpoint_metadata_repair_preserves_other_package_bytes(self):
        from tools.repair_powerpoint_metadata import repair
        source, destination = self.root / 'before.pptx', self.root / 'after.pptx'
        core = b'<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dcterms="http://purl.org/dc/terms/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"><dcterms:created xsi:type="dcterms:W3CDTF">2026-01-01T00:00:00Z</dcterms:created></cp:coreProperties>'
        with zipfile.ZipFile(source, 'w') as package:
            package.writestr('docProps/core.xml', core)
            package.writestr('ppt/slides/slide1.xml', b'<preserve>slides and colors</preserve>')
            package.writestr('ppt/embeddings/data.xlsx', b'embedded workbook bytes')
        before = source.read_bytes()
        repair(source, destination)
        self.assertEqual(source.read_bytes(), before)
        with zipfile.ZipFile(destination) as package:
            validate_core_properties(package.read('docProps/core.xml'))
            self.assertEqual(package.read('ppt/slides/slide1.xml'), b'<preserve>slides and colors</preserve>')
            self.assertEqual(package.read('ppt/embeddings/data.xlsx'), b'embedded workbook bytes')
        with self.assertRaises(ValueError):
            repair(source, destination)

    def test_transparency_monochrome_and_insufficient_colors(self):
        from PIL import Image
        image = Image.new("RGBA", (32, 2), (255, 0, 255, 0))
        for i, c in enumerate(self.colors.values()):
            image.putpixel((i, 0), tuple(c["rgb"]) + (128 if i % 2 else 255,))
        path = self.root / "transparent.png"
        image.save(path)
        candidates, provenance, _, weights = extract(path, {"sample_limit": 100})
        self.assertEqual(len(candidates), 32)
        self.assertEqual(provenance["visible_pixels"], 32)
        self.assertNotIn("#FF00FF", {c["hex"] for c in candidates})
        self.assertAlmostEqual(weights.sum(), 16 + 16 * 128 / 255)
        mono = Image.new("RGB", (32, 1))
        for i in range(32):
            mono.putpixel((i, 0), (i * 8,) * 3)
        mono.save(path)
        values, _, _, _ = extract(path, {})
        roles, notices = assign(select(values))
        self.assertTrue(notices)
        Image.new("RGB", (10, 10), "black").save(path)
        with self.assertRaisesRegex(ValueError, "requires 32"):
            extract(path, {})

    def test_invalid_input_config_and_nonpipeline_overwrite(self):
        path = self.root / "bad.toml"
        path.write_text("invalid syntax")
        self.assertEqual(main(["import", "--theme-version", "1", str(path), "--output", str(self.root / "bad")]), 1)
        valid = self.fixture_palette()
        config = self.root / "config.toml"
        config.write_text("[unknown]\nvalue = 1\n")
        self.assertEqual(main(["import", "--theme-version", "1", str(valid), "--config", str(config), "--output", str(self.root / "bad")]), 1)
        protected = self.root / "protected"
        protected.mkdir()
        (protected / "important.txt").write_text("keep")
        self.assertEqual(main(["import", "--theme-version", "1", str(valid), "--output", str(protected), "--overwrite"]), 1)
        self.assertTrue((protected / "important.txt").exists())

    def test_json_envelope_and_bom_configuration(self):
        palette = self.fixture_palette()
        config = self.root / "config.toml"
        config.write_text('[profiles.windows_terminal]\nbudget = 20\n', encoding="utf-8-sig")
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            code = main(["import", "--theme-version", "1", str(palette), "--config", str(config), "--targets", "windows_terminal", "--output", str(self.root / "json"), "--json"])
        self.assertEqual(code, 0)
        envelope = json.loads(stdout.getvalue())
        self.assertEqual(envelope["tool"], "apt-theme")
        self.assertEqual(envelope["data"]["targets"], ["windows_terminal"])
        self.assertEqual(envelope["errors"], [])


if __name__ == "__main__":
    unittest.main()
