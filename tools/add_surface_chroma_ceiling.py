"""Add a fifth, illustrative soft-ceiling output to each comparison theme."""
import argparse
import copy
import html
import json
import shutil
import sys
import tomllib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from apt_theme.exporters import export
from apt_theme.extraction import digest
from apt_theme.identity import resolve_identity
from apt_theme.output_names import artifact_file
from apt_theme.pipeline import write_json
from apt_theme.surface_chroma import condition, measurements, validate_multiplier, validate_threshold
from apt_theme.transactions import staged_directory
from tools.surface_chroma_experiment import tree_hashes, control_variants


def add_ceiling(collection, output, threshold=.035, multiplier=.25):
    threshold, multiplier = validate_threshold(threshold), validate_multiplier(multiplier)
    if threshold is None:
        raise ValueError('A soft-ceiling threshold is required')
    collection, output = collection.resolve(strict=True), output.resolve()
    if output.exists():
        raise ValueError('A fresh output directory is required')
    if output == collection or output in collection.parents or collection in output.parents:
        raise ValueError('Input and output trees must not overlap')
    previous = tree_hashes(collection)
    report = json.loads((collection / 'comparison.json').read_text(encoding='utf-8'))
    if report['schema'] != 'aptlantis.surface-chroma-comparison.v1':
        raise ValueError('Unexpected comparison schema')
    variant = 'surface-soft-t' + str(threshold).replace('.', '') + '-k' + str(multiplier).replace('.', '')
    policy = {'mode':'illustrative_soft_ceiling', 'threshold':threshold, 'multiplier':multiplier,
              'formula':'C if C <= T else T + k * (C - T)'}
    with staged_directory(output, prefix='surface-soft-ceiling-') as stage:
        shutil.copytree(collection, stage)
        for theme in report['themes']:
            if len(theme['variants']) != 4 or [v['variant'] for v in theme['variants']].count('original') != 1:
                raise ValueError('Expected exactly four existing levels including original per theme')
            original = next(v for v in theme['variants'] if v['variant'] == 'original')
            baseline_folder = stage / original['path']
            destination = baseline_folder.parent / variant
            if theme['kind'] == 'published control':
                package = stage / 'marketplace-BlueSlate-1.0.0-source.zip'
                control = control_variants(package, baseline_folder.parent, variants={variant:multiplier}, threshold=threshold)
                entry = control['variants'][0]
                entry['path'] = destination.relative_to(stage).as_posix()
            else:
                baseline = json.loads(artifact_file(baseline_folder, 'siyuan', 'tokens.json', verify=True).read_text(encoding='utf-8'))
                canonical = tomllib.loads(artifact_file(baseline_folder, 'siyuan', 'palette.toml', verify=True).read_text(encoding='utf-8'))['source_palette']['canonical']
                if len(canonical) != 32 or baseline.get('surface_conditioning'):
                    raise ValueError('Expected an unconditioned original with 32 canonical colors')
                run = json.loads((baseline_folder / 'run.json').read_text(encoding='utf-8'))
                result = condition(baseline, multiplier, threshold=threshold)
                name = theme['theme'] + '-' + variant
                identity = resolve_identity(name, run['theme_identity']['version'])
                destination.mkdir(parents=True)
                for name_root in ('palette.toml', 'semantics.json', 'provenance.json'):
                    shutil.copy2(baseline_folder / name_root, destination / name_root)
                export(result, destination / 'siyuan', name, canonical, run['source_sha256'], identity=identity)
                run.update(name=name, theme_identity=identity.record(), targets=['siyuan'],
                    contrast_failures=result['contrast_failures'], native_application_acceptance='pending',
                    installation='not performed', artifact_manifests={'siyuan':'siyuan/' + result['artifact_manifest']['manifest']},
                    surface_conditioning=policy)
                write_json(destination / 'run.json', run)
                comparison = measurements(baseline, result, multiplier, threshold=threshold)
                write_json(destination / 'comparison.json', comparison)
                entry = {'variant':variant, 'path':destination.relative_to(stage).as_posix(),
                    'preview':artifact_file(destination, 'siyuan', 'examples.html').relative_to(destination).as_posix(),
                    'report':comparison}
            theme['variants'].append(entry)
        report['soft_ceiling_extension'] = {'policy':policy, 'source_collection':str(collection),
            'source_collection_sha256':previous, 'previous_collection_unchanged':True,
            'previous_variant_artifacts_equal':True}
        write_json(stage / 'comparison.json', report)
        # A five-column review retains exactly the same specimen contents/layouts.
        cards = []
        for theme in report['themes']:
            cells = []
            for entry in theme['variants']:
                r = entry['report']
                label = entry['variant'] if entry['variant'] != variant else 'soft ceiling · T=' + str(threshold) + ' · k=' + str(multiplier)
                swatches = ''.join('<span style="background:' + s['output_hex'] + '">' + html.escape(s['token']) + '<br>' + s['output_hex'] + '</span>' for s in r['surfaces'])
                link = entry['path'] + '/' + entry['preview']
                cells.append('<section><h3>' + html.escape(label) + '</h3><p>New contrast failures: ' + str(len(r['new_contrast_failures'])) + '</p><div class="swatches">' + swatches +
                    '</div><p><a target="_blank" href="' + html.escape(link, quote=True) + '">Open full specimen</a> · <a href="' + entry['path'] + '/comparison.json">Measurements</a></p>' +
                    '<iframe loading="lazy" title="' + html.escape(theme['theme'] + ' ' + entry['variant'], quote=True) + '" src="' + html.escape(link, quote=True) + '"></iframe></section>')
            cards.append('<h2>' + html.escape(theme['theme']) + '</h2><div class="variants">' + ''.join(cells) + '</div>')
        (stage / 'index.html').write_text('<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Surface chroma · soft ceiling comparison</title><style>'
            'body{margin:24px;background:#10151c;color:#eef0f4;font:14px system-ui}a{color:#9dc8ff}.variants{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:16px}section{min-width:0}h3{min-height:42px}iframe{width:100%;height:680px;border:1px solid #69727c;background:#10151c}.swatches{display:flex;flex-wrap:wrap;gap:4px}.swatches span{padding:16px 8px;flex:1;color:white;font:12px monospace;text-shadow:0 1px 3px black}@media(max-width:1000px){.variants{grid-template-columns:repeat(2,minmax(0,1fr))}}@media(max-width:600px){.variants{grid-template-columns:1fr}}'
            '</style><h1>Illustrative surface chroma soft ceiling</h1><p>T=' + str(threshold) + ', k=' + str(multiplier) + ': C stays unchanged at/below T; above T, C_new = T + k × (C − T). Requested L/H stay fixed. This is a soft compression, not a hard cap.</p><p>The original four outputs per theme remain byte-identical. The fifth is derived from the original, never from an already reduced variant. Lower chroma is not assumed preferable.</p><p>Marketplace BlueSlate uses the preserved published 1.0.0 package; fixed gradients and translucent fills stay unchanged. Browser specimens are approximations; native SiYuan judgement remains pending.</p><p><a href="comparison.json">Machine-readable comparison report</a></p>' + ''.join(cards), encoding='utf-8')
        if any(digest(stage / p) != h for p, h in previous.items() if p not in ('index.html', 'comparison.json')):
            raise ValueError('Existing variant artifacts changed')
        if tree_hashes(collection) != previous:
            raise ValueError('Input collection changed during generation')
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('collection', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--threshold', type=float, default=.035)
    parser.add_argument('--k', type=float, default=.25)
    args = parser.parse_args()
    result = add_ceiling(args.collection, args.output, args.threshold, args.k)
    print(json.dumps({'output':str(args.output), 'themes':len(result['themes']),
        'new_failures':{t['theme']:len(t['variants'][-1]['report']['new_contrast_failures']) for t in result['themes']}}))
