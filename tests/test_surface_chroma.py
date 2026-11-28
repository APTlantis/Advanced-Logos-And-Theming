"""Surface experiment invariants, with independent RGB contrast checks."""
import copy
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
from unittest.mock import patch

from apt_theme.cli import main
from apt_theme.colors import from_rgb
from apt_theme.extraction import palette_toml
from apt_theme.semantics import assign
from apt_theme.siyuan import ROLES, theme_css, role_tokens
from apt_theme.surface_chroma import condition, eligible, measurements, conditioned_chroma
from apt_theme.targets import adapt
from apt_theme.output_names import artifact_file


def independent_ratio(a, b):
    def lum(h):
        rgb = [int(h[i:i+2], 16) / 255 for i in (1, 3, 5)]
        return sum((v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4) * w
                   for v, w in zip(rgb, (.2126, .7152, .0722)))
    lo, hi = sorted((lum(a), lum(b)))
    return (hi + .05) / (lo + .05)


class SurfaceChromaTests(unittest.TestCase):
    def setUp(self):
        self.colors = {f'color_{i:02}': from_rgb([i*7, i*6, i*4], weight=i)
                       for i in range(1, 33)}
        self.roles, _ = assign(self.colors)
        self.base = adapt(self.colors, self.roles, 'siyuan', 64)

    def test_transform_only_registry_surfaces_and_preserve_lineage(self):
        before = copy.deepcopy(self.base)
        for k in (.75, .5, .25):
            result = condition(self.base, k)
            keys = set(eligible(self.base['tokens']).values())
            for key, token in result['tokens'].items():
                original = self.base['tokens'][key]
                if key not in keys:
                    self.assertEqual(token, original)
                else:
                    l, c, h = original['oklch']
                    self.assertEqual(token['requested_oklch'], [l, c*k, h])
                    self.assertEqual(token['origin']['surface_conditioning']['original'], original)
                    self.assertEqual(token['origin']['source'], original['origin']['source'])
                    self.assertLess(abs(l - token['oklch'][0]), .003)
            for check in result['checks']:
                actual = independent_ratio(check.get('foreground_hex', result['tokens'][check['foreground']]['hex']),
                                           check.get('background_hex', result['tokens'][check['background']]['hex']))
                # ColorAide uses higher precision sRGB luminance coefficients.
                self.assertAlmostEqual(actual, check['ratio'], delta=.002)
                self.assertEqual(check['pass'], actual + 1e-9 >= check['required'])
        self.assertEqual(before, self.base)

    def test_eligibility_uses_semantic_registry(self):
        with patch.dict(ROLES, {'document': 'panel'}):
            self.assertEqual(eligible(self.base['tokens'])['application_canvas'], 'panel')

    def test_soft_ceiling_boundary_and_exact_below_threshold_preservation(self):
        for chroma in (0, .01, .035):
            self.assertEqual(conditioned_chroma(chroma, .25, .035), chroma)
        self.assertAlmostEqual(conditioned_chroma(.075, .25, .035), .045)
        self.assertAlmostEqual(conditioned_chroma(.035 + 1e-10, .25, .035), .035 + 2.5e-11)
        self.base['tokens']['background'].update(from_rgb([25, 8, 58]))
        self.assertGreater(self.base['tokens']['background']['oklch'][1], .035)
        changed = condition(self.base, .25, threshold=.035)
        for key, token in changed['tokens'].items():
            old = self.base['tokens'][key]
            if key not in eligible(self.base['tokens']).values() or old['oklch'][1] <= .035:
                self.assertEqual(token, old)
            else:
                self.assertAlmostEqual(token['requested_oklch'][1], .035 + .25 * (old['oklch'][1] - .035))
                self.assertEqual(token['requested_oklch'][::2], old['oklch'][::2])
        self.assertEqual(changed['surface_conditioning']['transformation']['threshold'], .035)
        self.assertIs(condition(self.base, 1, threshold=.035), self.base)
        for threshold in (-.1, float('nan'), float('inf')):
            with self.assertRaises(ValueError):
                condition(self.base, .25, threshold=threshold)

    def test_native_excluded_uses_of_shared_surfaces_keep_original(self):
        self.base['tokens']['primary'] = from_rgb([200, 180, 140])
        self.assertEqual(role_tokens(self.base['tokens'])['on_primary'], 'background')
        changed = condition(self.base, .25)
        css = theme_css(changed['tokens'])
        original_bg = self.base['tokens']['background']['hex']
        original_panel = self.base['tokens']['panel']['hex']
        original_raised = self.base['tokens']['elevated']['hex']
        self.assertIn('--b3-theme-on-primary:' + original_bg, css)
        self.assertIn('--b3-list-hover:' + original_raised, css)
        self.assertIn('--b3-protyle-code-background:' + original_panel, css)
        self.assertIn('--b3-card-info-background:' + original_panel, css)
        for check in changed['checks']:
            if check.get('selector') == '--b3-theme-on-primary':
                self.assertEqual(check['foreground_hex'], original_bg)
            if '.hljs' in check.get('selector', ''):
                self.assertEqual(check['background_hex'], original_panel)

    def test_bypass_validation_and_unrelated_targets(self):
        self.assertIs(condition(self.base, 1), self.base)
        for k in (-.1, 1.1, float('nan'), float('inf')):
            with self.assertRaises(ValueError):
                condition(self.base, k)
        with self.assertRaises(ValueError):
            condition(adapt(self.colors, self.roles, 'typora', 40), .5)

    def test_new_failure_and_hierarchy_collapse_are_visible(self):
        broken = copy.deepcopy(self.base)
        broken['tokens']['panel'] = copy.deepcopy(broken['tokens']['background'])
        broken['checks'][0]['pass'] = False
        report = measurements(self.base, broken, .5)
        self.assertTrue(report['new_contrast_failures'])
        self.assertTrue(any(c['collapsed_to_same_hex'] for c in report['hierarchy']))

    def test_cli_exact_disabled_bytes_and_target_isolation(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / 'apt-fixture.toml'
            source.write_text(palette_toml(self.colors, 'apt-Fixture', 'fixture'), encoding='utf-8')
            before = source.read_bytes()
            args = ['import', str(source), '--targets', 'siyuan,windows_terminal', '--json']
            for directory, flag in [('default', []), ('disabled', ['--surface-chroma', '1']),
                                    ('disabled-threshold', ['--surface-chroma', '1', '--surface-chroma-threshold', '.035']),
                                    ('matte', ['--surface-chroma', '.5'])]:
                with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                    self.assertEqual(main(args + ['--output', str(root / directory)] + flag), 0)
            def files(folder):
                return {p.relative_to(folder).as_posix(): p.read_bytes() for p in folder.rglob('*') if p.is_file()}
            self.assertEqual(files(root / 'default'), files(root / 'disabled'))
            self.assertEqual(files(root / 'default'), files(root / 'disabled-threshold'))
            self.assertEqual(files(root / 'default' / 'windows_terminal'), files(root / 'matte' / 'windows_terminal'))
            self.assertEqual((root / 'default' / 'palette.toml').read_bytes(), (root / 'matte' / 'palette.toml').read_bytes())
            self.assertEqual((root / 'matte' / 'source' / source.name).read_bytes(), before)
            self.assertEqual(source.read_bytes(), before)
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                self.assertEqual(main(['import', str(source), '--targets', 'windows_terminal',
                    '--surface-chroma', '.5', '--output', str(root / 'invalid')]), 1)
            self.assertFalse((root / 'invalid').exists())

    def test_cli_soft_ceiling_and_invalid_threshold_guards(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            colors = copy.deepcopy(self.colors)
            colors['color_01'] = from_rgb([25, 8, 58], weight=1)
            source = root / 'apt-fixture.toml'
            source.write_text(palette_toml(colors, 'apt-Fixture', 'fixture'), encoding='utf-8')
            config = root / 'config.toml'
            config.write_text('[overrides]\nbackground = "color_01"\n', encoding='utf-8')
            args = ['import', str(source), '--targets', 'siyuan,windows_terminal', '--config', str(config), '--json']
            for name, flags in [('default', []), ('soft', ['--surface-chroma', '.25', '--surface-chroma-threshold', '.035'])]:
                with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                    self.assertEqual(main(args + ['--output', str(root / name)] + flags), 0)
            baseline = json.loads(artifact_file(root / 'default', 'siyuan', 'tokens.json').read_text())
            result = json.loads(artifact_file(root / 'soft', 'siyuan', 'tokens.json').read_text())
            self.assertGreater(baseline['tokens']['background']['oklch'][1], .035)
            expected = condition(baseline, .25, threshold=.035)
            self.assertEqual(result['tokens'], expected['tokens'])
            self.assertEqual(result['surface_conditioning']['transformation']['threshold'], .035)
            run = json.loads((root / 'soft' / 'run.json').read_text())
            self.assertEqual(run['surface_conditioning']['mode'], 'illustrative_soft_ceiling')
            for p in (root / 'default' / 'windows_terminal').iterdir():
                self.assertEqual(p.read_bytes(), (root / 'soft' / 'windows_terminal' / p.name).read_bytes())
            for name in ('palette.toml', 'semantics.json'):
                self.assertEqual((root / 'default' / name).read_bytes(), (root / 'soft' / name).read_bytes())
            for i, (targets, threshold) in enumerate([('siyuan', '-.1'), ('siyuan', 'nan'), ('siyuan', 'inf'), ('windows_terminal', '.035')]):
                dest = root / ('invalid-' + str(i))
                with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                    self.assertEqual(main(['import', str(source), '--targets', targets, '--surface-chroma-threshold', threshold, '--output', str(dest)]), 1)
                self.assertFalse(dest.exists())
