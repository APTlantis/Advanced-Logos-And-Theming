"""Write four isolated SiYuan variants per palette and a published-package control.

Run from the repository root with the project Python. No network or installation.
"""
import argparse
import copy
import hashlib
import html
import json
import re
import shutil
import sys
import zipfile
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from apt_theme.colors import contrast, derive, from_rgb
from apt_theme.extraction import digest, load_palette
from apt_theme.identity import resolve_identity
from apt_theme.output_names import artifact_file
from apt_theme.pipeline import build, write_json
from apt_theme.siyuan import specimen
from apt_theme.surface_chroma import VARIANTS, measurements, conditioned_chroma
from apt_theme.transactions import staged_directory

CONTROL_SHA256 = 'e5e2c6c897322cecbeed09c06f3ab33708c2e6f8e935eaaefbc16633913404c2'
CONTROL_URL = 'https://github.com/APTlantis/Aptlantis-BlueSlate/releases/download/1.0.0/package.zip'
# Existing published semantic layer, not its reference palette variables.
CONTROL_ROLES = {'application_canvas': 'editor', 'workspace': 'chassis',
                 'sidebar': 'panel', 'base_panel': 'panel',
                 'raised_panel': 'panel-raised', 'overlay': 'popover'}


def tree_hashes(root):
    return {p.relative_to(root).as_posix(): digest(p) for p in root.rglob('*') if p.is_file()}


def control_variants(package, destination, *, variants=None, threshold=None):
    if digest(package) != CONTROL_SHA256:
        raise ValueError('Control must match the published BlueSlate 1.0.0 release asset SHA-256')
    with zipfile.ZipFile(package) as archive:
        files = {info.filename: archive.read(info) for info in archive.infolist() if not info.is_dir()}
    if set(files) != {'theme.css', 'theme.json', 'License', 'README.md', 'icon.png', 'preview.png'}:
        raise ValueError('Unexpected published control package members')
    css = files['theme.css'].decode('utf-8-sig')
    # Read only simple published reference/semantic declarations; no CSS evaluator.
    declarations = dict(re.findall(r'--apt-([\w-]+):\s*(#[0-9A-Fa-f]{6}|var\(--apt-[\w-]+\))\s*;', css))
    def color(key):
        seen = set()
        while declarations[key].startswith('var('):
            if key in seen:
                raise ValueError('Cyclic published alias')
            seen.add(key)
            key = declarations[key][10:-1]
        value = declarations[key]
        return from_rgb([int(value[i:i+2], 16) for i in (1, 3, 5)])
    baseline = {'tokens': {key: color(key) for key in set(CONTROL_ROLES.values())
                           | {'text', 'text-soft', 'text-muted', 'cyan-bright', 'border'}}, 'checks': []}
    def checks(tokens):
        return [{'foreground': fg, 'background': bg, 'required': 4.5,
                 'ratio': contrast(tokens[fg], tokens[bg]),
                 'pass': contrast(tokens[fg], tokens[bg]) + 1e-9 >= 4.5}
                for bg in dict.fromkeys(CONTROL_ROLES.values())
                for fg in ('text', 'text-soft', 'text-muted', 'cyan-bright')]
    baseline['checks'] = checks(baseline['tokens'])
    records = []
    for variant, k in (VARIANTS if variants is None else variants).items():
        folder = destination / variant
        folder.mkdir(parents=True)
        result = copy.deepcopy(baseline)
        output_css = css
        if k != 1:
            for key in set(CONTROL_ROLES.values()):
                original = baseline['tokens'][key]
                chroma = original['oklch'][1]
                if threshold is not None and chroma <= threshold:
                    continue
                scale = k if threshold is None else conditioned_chroma(chroma, k, threshold) / chroma
                result['tokens'][key] = derive(original, chroma_scale=scale)
            # Override semantic roles at their declarations; reference palette,
            # alpha overlays, gradients, hover fills and all other bytes stay fixed.
            for key in set(CONTROL_ROLES.values()):
                output_css, count = re.subn(r'(--apt-' + re.escape(key) + r':\s*)[^;]+;',
                    lambda m: m[1] + result['tokens'][key]['hex'] + ';', output_css)
                if count != 1:
                    raise ValueError('Expected one published semantic surface declaration')
            # The published raised panel is reused by the focused tab state.
            # Freeze that state usage while conditioning the panel semantic role.
            output_css = output_css.replace('background: var(--apt-panel-raised);',
                'background: ' + baseline['tokens']['panel-raised']['hex'] + ';')
        result['checks'] = checks(result['tokens'])
        for name, content in files.items():
            if k != 1 and name == 'theme.css':
                content = output_css.encode('utf-8')
            if k != 1 and name == 'theme.json':
                metadata = json.loads(content)
                metadata['name'] += '-' + variant
                metadata['displayName']['default'] += ' / ' + variant
                content = (json.dumps(metadata, indent=2) + '\n').encode('utf-8')
            (folder / name).write_bytes(content)
        with zipfile.ZipFile(folder / 'package.zip', 'w', zipfile.ZIP_DEFLATED) as archive:
            for name in sorted(files):
                info = zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                archive.writestr(info, (folder / name).read_bytes())
        control_specimen = specimen(output_css, 'Marketplace BlueSlate / ' + variant)
        control_specimen = control_specimen.replace('<main class="layout__wnd--active">', '<main class="layout__wnd--active protyle">')
        # Native file-tree content is inside the dock, not the dock element itself.
        control_specimen = control_specimen.replace('<aside class="layout__dockl file-tree sy__file">',
            '<aside class="layout__dockl"><div class="file-tree sy__file">').replace('</aside>', '</div></aside>')
        (folder / 'examples.html').write_text(control_specimen, encoding='utf-8')
        report = measurements(baseline, result, k, CONTROL_ROLES, threshold=threshold)
        report['coverage_limit'] = ('Published opaque semantic surfaces with body/soft/muted/link text only. '
            'Native alpha compositing, hardcoded gradients, translucent toolbar/header fills, syntax, '
            'and arbitrary content need native review. Those styles remain byte-identical.')
        report['shared_token_limit'] = 'Published semantic surface aliases only; fixed gradients and translucent surfaces are unconditioned'
        report['original_package_members_equal'] = all((folder / name).read_bytes() == content for name, content in files.items()) if k == 1 else None
        write_json(folder / 'comparison.json', report)
        records.append({'variant': variant, 'path': folder.relative_to(destination.parent).as_posix(),
                        'preview': 'examples.html', 'report': report})
    return {'theme': 'marketplace-BlueSlate-1.0.0', 'kind': 'published control', 'variants': records,
            'provenance': {'url': CONTROL_URL, 'sha256': digest(package), 'version': '1.0.0'},
            'disabled_reproduces_existing_output': records[0]['report']['original_package_members_equal']}


def experiment(palettes, control_package, output):
    output = output.resolve()
    if output.exists():
        raise ValueError('Experiment requires a fresh output directory')
    sources = [p.resolve(strict=True) for p in [*palettes, control_package]]
    if any(output == p or output in p.parents for p in sources):
        raise ValueError('Experiment output must not contain any source')
    names = [resolve_identity(load_palette(p)[1]['theme']['name'], source=p, imported=load_palette(p)[1]).key for p in palettes]
    if len(set(names)) != len(names):
        raise ValueError('Duplicate source theme identities')
    hashes = {str(p): digest(p) for p in sources}
    with staged_directory(output, prefix='surface-experiment-') as stage:
        stage.mkdir()
        report = {'schema': 'aptlantis.surface-chroma-comparison.v1',
                  'purpose': 'Manual comparison, no ranking or automatic rejection', 'sources': hashes, 'themes': [],
                  'native_application_acceptance': 'pending', 'installation': 'not performed'}
        for palette, key in zip(palettes, names):
            metadata = load_palette(palette)[1]
            identity = resolve_identity(metadata['theme']['name'], source=palette, imported=metadata)
            records = []
            baseline = None
            for variant, k in VARIANTS.items():
                folder = stage / key / variant
                name = identity.key if k == 1 else identity.key + '-' + variant
                args = SimpleNamespace(command='import', input=palette, output=folder, overwrite=False,
                    config=None, targets='siyuan', name=name, theme_version=identity.version,
                    compare=None, surface_chroma=k)
                build(args)
                result = json.loads(artifact_file(folder, 'siyuan', 'tokens.json').read_text(encoding='utf-8'))
                if k == 1:
                    baseline = result
                comparison = measurements(baseline, result, k)
                write_json(folder / 'comparison.json', comparison)
                records.append({'variant': variant, 'path': folder.relative_to(stage).as_posix(),
                    'preview': artifact_file(folder, 'siyuan', 'examples.html').relative_to(folder).as_posix(),
                    'report': comparison})
            # Compare every current output byte with a separate default invocation.
            reference = stage / (key + '-disabled-check')
            args.output, args.name = reference, identity.key
            del args.surface_chroma
            build(args)
            equal = tree_hashes(reference) == {p: h for p, h in tree_hashes(stage / key / 'original').items() if p != 'comparison.json'}
            if not equal:
                raise ValueError('Disabled output differs from unconditioned pipeline output')
            # Keep the evidence tree; no deletion of generated or source records.
            report['themes'].append({'theme': key, 'kind': 'pipeline palette', 'variants': records,
                'disabled_reproduces_existing_output': equal,
                'disabled_reference': reference.relative_to(stage).as_posix()})
        control_dest = stage / 'marketplace-BlueSlate-1.0.0'
        report['themes'].append(control_variants(control_package, control_dest))
        shutil.copy2(control_package, stage / 'marketplace-BlueSlate-1.0.0-source.zip')
        if any(digest(Path(p)) != h for p, h in hashes.items()):
            raise ValueError('Experiment source changed during generation')
        report['source_bytes_unchanged'] = True
        write_json(stage / 'comparison.json', report)
        cards = []
        for theme in report['themes']:
            cells = []
            for entry in theme['variants']:
                r = entry['report']
                link = entry['path'] + '/' + entry['preview']
                swatches = ''.join('<span style="background:' + s['output_hex'] + '">' + html.escape(s['token']) + '<br>' + s['output_hex'] + '</span>' for s in r['surfaces'])
                cells.append('<section><h3>' + entry['variant'] + '</h3><p>k=' + str(r['multiplier']) +
                    ' · new contrast failures: ' + str(len(r['new_contrast_failures'])) + '</p><div class="swatches">' + swatches +
                    '</div><p><a target="_blank" href="' + html.escape(link, quote=True) + '">Open full specimen</a> · <a href="' + entry['path'] + '/comparison.json">Measurements</a></p>' +
                    '<iframe loading="lazy" title="' + html.escape(theme['theme'] + ' ' + entry['variant'], quote=True) + '" src="' + html.escape(link, quote=True) + '"></iframe></section>')
            cards.append('<h2>' + html.escape(theme['theme']) + '</h2><div class="variants">' + ''.join(cells) + '</div>')
        (stage / 'index.html').write_text('<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Surface chroma experiment</title><style>'
            'body{margin:24px;background:#10151c;color:#eef0f4;font:14px system-ui}a{color:#9dc8ff}.variants{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:16px}section{min-width:0}iframe{width:100%;height:680px;border:1px solid #69727c;background:#10151c}.swatches{display:flex;flex-wrap:wrap;gap:4px}.swatches span{padding:16px 8px;flex:1;color:white;font:12px monospace;text-shadow:0 1px 3px black}@media(max-width:1000px){.variants{grid-template-columns:repeat(2,minmax(0,1fr))}}@media(max-width:600px){.variants{grid-template-columns:1fr}}'
            '</style><h1>Surface chroma experiment</h1><p>Original · subtle · matte · near-neutral. Compare manually; lower chroma is not assumed better.</p><p>Same source palette and fixed text/accent colors per row. Browser specimens are authored approximations; native SiYuan review is pending.</p><p>The control uses the SHA-256 verified published BlueSlate 1.0.0 package, preserving its own CSS. Its fixed gradients and translucent fills remain unchanged.</p><p><a href="comparison.json">Machine-readable comparison report</a></p>' + ''.join(cards), encoding='utf-8')
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('palettes', type=Path, nargs='+')
    parser.add_argument('--control-package', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = experiment(args.palettes, args.control_package, args.output)
    print(json.dumps({'output': str(args.output), 'themes': len(result['themes']),
        'new_contrast_failures': {t['theme']: {v['variant']: len(v['report']['new_contrast_failures']) for v in t['variants']} for t in result['themes']}}))
