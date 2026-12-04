"""Add one recorded SiYuan output to a fresh copy of a surface comparison."""
import argparse
import copy
import html
import json
import shutil
import sys
import tomllib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from apt_theme.exporters import editor_css, export
from apt_theme.extraction import digest
from apt_theme.identity import resolve_identity
from apt_theme.output_names import artifact_file
from apt_theme.pipeline import write_json
from apt_theme.siyuan import uses_desktop_polish
from apt_theme.surface_chroma import VARIANTS, condition, measurements
from apt_theme.transactions import staged_directory
from tools.surface_chroma_experiment import tree_hashes


def add_run(collection, siyuan, output):
    collection, siyuan = collection.resolve(strict=True), siyuan.resolve(strict=True)
    output = output.resolve()
    if siyuan.name != 'siyuan':
        raise ValueError('Select a recorded run\'s siyuan directory')
    source = siyuan.parent
    if output.exists():
        raise ValueError('A fresh output directory is required')
    if any(output == p or output in p.parents or p in output.parents for p in (collection, source)):
        raise ValueError('Output and input trees must not overlap')
    previous = tree_hashes(collection)
    source_hashes = tree_hashes(siyuan)
    report = json.loads((collection / 'comparison.json').read_text(encoding='utf-8'))
    if report['schema'] != 'aptlantis.surface-chroma-comparison.v1':
        raise ValueError('Unexpected comparison schema')
    run = json.loads((source / 'run.json').read_text(encoding='utf-8'))
    baseline = json.loads(artifact_file(source, 'siyuan', 'tokens.json', verify=True).read_text(encoding='utf-8'))
    palette_file = artifact_file(source, 'siyuan', 'palette.toml', verify=True)
    palette = tomllib.loads(palette_file.read_text(encoding='utf-8-sig'))
    canonical = palette['source_palette']['canonical']
    if len(canonical) != 32 or baseline.get('surface_conditioning'):
        raise ValueError('Expected 32 canonical colors and unconditioned recorded tokens')
    css_file = artifact_file(source, 'siyuan', 'theme.css', verify=True)
    if editor_css(baseline['tokens'], True, polished=uses_desktop_polish(baseline)) != css_file.read_text(encoding='utf-8'):
        raise ValueError('Recorded CSS differs from its styling revision serializer')
    # Verify every recorded target artifact, not only tokens/CSS.
    manifest_path = source / run['artifact_manifests']['siyuan']
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    for item in manifest['files']:
        artifact_file(source, 'siyuan', item['logical_name'], verify=True)
    identity = resolve_identity(run['name'], run['theme_identity']['version'])
    key = identity.key
    if any(t['theme'].lower() == key for t in report['themes']) or (collection / key).exists():
        raise ValueError('Theme already present in comparison')
    root_sources = {name: digest(source / name) for name in ('palette.toml', 'semantics.json', 'provenance.json', 'run.json')}
    with staged_directory(output, prefix='surface-add-run-') as stage:
        shutil.copytree(collection, stage)
        variants = []
        for variant, k in VARIANTS.items():
            folder = stage / key / variant
            folder.mkdir(parents=True)
            for name in ('palette.toml', 'semantics.json', 'provenance.json'):
                shutil.copy2(source / name, folder / name)
            result = condition(baseline, k)
            current_run = copy.deepcopy(run)
            current_run['targets'] = ['siyuan']
            current_run['contrast_failures'] = result['contrast_failures']
            current_run['native_application_acceptance'] = 'pending'
            current_run['installation'] = 'not performed'
            if k == 1:
                shutil.copytree(siyuan, folder / 'siyuan')
                current_run['artifact_manifests'] = {'siyuan': run['artifact_manifests']['siyuan']}
            else:
                name = key + '-' + variant
                variant_identity = resolve_identity(name, identity.version)
                export(result, folder / 'siyuan', name, canonical, run['source_sha256'], identity=variant_identity)
                current_run['name'] = name
                current_run['theme_identity'] = variant_identity.record()
                current_run['artifact_manifests'] = {'siyuan': 'siyuan/' + result['artifact_manifest']['manifest']}
            current_run['surface_experiment_source'] = {'path': str(siyuan), 'tokens_sha256': digest(artifact_file(source, 'siyuan', 'tokens.json'))}
            write_json(folder / 'run.json', current_run)
            comparison = measurements(baseline, result, k)
            write_json(folder / 'comparison.json', comparison)
            variants.append({'variant': variant, 'path': folder.relative_to(stage).as_posix(),
                'preview': artifact_file(folder, 'siyuan', 'examples.html').relative_to(folder).as_posix(), 'report': comparison})
        original_equal = tree_hashes(stage / key / 'original' / 'siyuan') == source_hashes
        if not original_equal:
            raise ValueError('Recorded original artifacts were not preserved exactly')
        theme = {'theme': key, 'kind': 'recorded pipeline output', 'variants': variants,
            'source': str(siyuan), 'disabled_reproduces_existing_output': original_equal,
            'source_target_sha256': source_hashes, 'source_root_sha256': root_sources,
            'baseline': 'Recorded audited tokens and byte-exact original SiYuan artifacts; no semantic reassignment'}
        report['themes'].append(theme)
        report['sources'].update({str(siyuan / name): value for name, value in source_hashes.items()})
        report['sources'].update({str(source / name): value for name, value in root_sources.items()})
        cells = []
        for entry in variants:
            r = entry['report']
            link = entry['path'] + '/' + entry['preview']
            swatches = ''.join('<span style="background:' + s['output_hex'] + '">' + html.escape(s['token']) + '<br>' + s['output_hex'] + '</span>' for s in r['surfaces'])
            cells.append('<section><h3>' + entry['variant'] + '</h3><p>k=' + str(r['multiplier']) +
                ' · new contrast failures: ' + str(len(r['new_contrast_failures'])) + '</p><div class="swatches">' + swatches +
                '</div><p><a target="_blank" href="' + html.escape(link, quote=True) + '">Open full specimen</a> · <a href="' + entry['path'] + '/comparison.json">Measurements</a></p>' +
                '<iframe loading="lazy" title="' + html.escape(key + ' ' + entry['variant'], quote=True) + '" src="' + html.escape(link, quote=True) + '"></iframe></section>')
        with (stage / 'index.html').open('a', encoding='utf-8') as index:
            index.write('<h2>' + html.escape(key) + '</h2><p>Recorded audited output: original SiYuan artifacts preserved byte-for-byte.</p><div class="variants">' + ''.join(cells) + '</div>')
        preserved = {name: value for name, value in previous.items() if name not in ('index.html', 'comparison.json')}
        if any(digest(stage / name) != value for name, value in preserved.items()):
            raise ValueError('Existing comparison artifacts changed while copying')
        if tree_hashes(collection) != previous or tree_hashes(siyuan) != source_hashes or any(digest(source / name) != value for name, value in root_sources.items()):
            raise ValueError('Source changed during the comparison extension')
        report['extension'] = {'source_collection': str(collection), 'source_collection_sha256': previous,
            'added_theme': key, 'existing_collection_unchanged': True, 'copied_existing_artifacts_equal': True,
            'source_siyuan_unchanged': True, 'original_siyuan_bytes_equal': original_equal}
        write_json(stage / 'comparison.json', report)
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('collection', type=Path)
    parser.add_argument('--siyuan', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = add_run(args.collection, args.siyuan, args.output)
    print(json.dumps({'themes': len(result['themes']), 'output': str(args.output),
        'added': {v['variant']: len(v['report']['new_contrast_failures']) for v in result['themes'][-1]['variants']}}))
