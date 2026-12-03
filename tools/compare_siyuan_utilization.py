"""Compare the selected Gen-One/Gen-Two SiYuan catalog without changing themes."""
from collections import Counter, defaultdict
import argparse
import csv
import gzip
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from apt_theme.utilization import analyze, __version__ as ANALYZER_VERSION
from apt_theme.utilization.inputs import canonical, digest, from_document
from apt_theme.utilization.mongo import CatalogError, connect

COMPARISON_VERSION = '1.0.0'
GENERATIONS = ('gen-one', 'gen-two')
QUERY = {'theme.target': 'siyuan', 'theme.generation': {'$in': list(GENERATIONS)}}
ROLE_GROUPS = {
    'surface': ('background', 'panel', 'elevated', 'border'),
    'text': ('foreground', 'muted'),
    'accent': ('primary', 'secondary'),
    'selection': ('selection', 'selection_text'),
    'status': ('warning', 'error', 'success', 'info'),
    'syntax': ('keyword', 'string', 'number', 'function', 'type', 'operator', 'constant', 'comment'),
}
METRICS = ('local_candidates', 'external_mappings', 'orphan_candidates', 'tokens_with_limitations',
           'tokens_with_static_graph_gaps', 'tokens_with_native_profile_gaps', 'limited_orphan_candidates')


def classify(name):
    base, variant = name, 'base'
    for suffix in ('on_elevated', 'on_panel', 'hover', 'pressed', 'subdued'):
        if name.endswith('_' + suffix):
            base, variant = name[:-len(suffix)-1], suffix
            break
    family = next((family for family, names in ROLE_GROUPS.items() if base in names), 'other')
    return family, base, variant


def ratio(numerator, denominator):
    return numerator / denominator if denominator else None


def summarize(result):
    """Recompute counts from token evidence, never from direct references alone."""
    tokens = result['tokens']
    total = len(tokens)
    if not total or result['summary']['semantic_tokens'] != total:
        raise ValueError('Invalid semantic-token denominator')
    counters = Counter()
    orphan_names, orphan_rows, family_counts = [], [], defaultdict(Counter)
    for token in tokens:
        orphan = next((f for f in token['findings'] if f['kind'] == 'orphan_candidate'), None)
        counts = {
            'local_candidates': any(p['kind'] == 'local' for p in token['consumer_paths']),
            'external_mappings': any(p['kind'] == 'native' for p in token['consumer_paths']),
            'orphan_candidates': orphan is not None,
            'tokens_with_limitations': bool(token['limitations']),
            'tokens_with_static_graph_gaps': not token['completeness']['static_graph_complete'],
            'tokens_with_native_profile_gaps': not token['completeness']['native_profile_complete'],
            'limited_orphan_candidates': orphan is not None and orphan['confidence'] == 'limited_static_evidence',
        }
        counters.update({key: int(value) for key, value in counts.items()})
        family, base, variant = classify(token['name'])
        for dimension, name in [('semantic_family', family), ('base_role', base), ('variant', variant)]:
            group = family_counts[(dimension, name)]
            group['defined'] += 1
            group['orphans'] += int(orphan is not None)
            group['limited_orphans'] += int(counts['limited_orphan_candidates'])
        if orphan:
            orphan_names.append(token['name'])
            orphan_rows.append({'token': token['name'], 'semantic_family': family, 'base_role': base,
                                'variant': variant, 'confidence': orphan['confidence'],
                                'limitation_ids': orphan['limitation_ids']})
    for metric, source_key in [('local_candidates', 'local_consumer_candidate_tokens'),
                               ('external_mappings', 'external_mapping_tokens'),
                               ('orphan_candidates', 'orphan_candidate_tokens')]:
        if counters[metric] != result['summary'][source_key]:
            raise ValueError('Summary differs from token evidence: ' + metric)
    artifact = result['artifact']
    identity = artifact.get('theme_identity') or {}
    row = {'artifact_id': artifact['id'], 'generation': artifact['generation'], 'theme': artifact['name'],
           'artwork_version': identity.get('version'), 'artwork_slug': identity.get('slug'),
           'semantic_tokens': total, 'analysis_id': result['_id'],
           'analysis_status': result['completeness']['status'],
           'static_graph_complete': result['completeness']['static_graph_complete'],
           'native_profile_complete': result['completeness']['native_profile_complete'],
           'runtime_status': result['runtime']['status'],
           'document_limitation_kinds': sorted({l['kind'] for l in result['limitations']}),
           'orphan_tokens': sorted(orphan_names)}
    for key in METRICS:
        row[key + '_count'] = counters[key]
        row[key + '_fraction'] = ratio(counters[key], total)
    return row, family_counts, orphan_rows


def aggregate(rows):
    groups = []
    for generation in ('all', *GENERATIONS):
        selected = [row for row in rows if generation == 'all' or row['generation'] == generation]
        denominator = sum(row['semantic_tokens'] for row in selected)
        group = {'generation': generation, 'artifacts': len(selected), 'semantic_tokens': denominator,
                 'token_count_distribution': dict(sorted(Counter(row['semantic_tokens'] for row in selected).items())),
                 'static_graph_complete_artifacts': sum(row['static_graph_complete'] for row in selected),
                 'native_profile_complete_artifacts': sum(row['native_profile_complete'] for row in selected)}
        for metric in METRICS:
            counts = [row[metric + '_count'] for row in selected]
            rates = [row[metric + '_fraction'] for row in selected]
            group[metric] = {'count': sum(counts), 'pooled_fraction': ratio(sum(counts), denominator),
                             'mean_theme_fraction': sum(rates)/len(rates) if rates else None,
                             'min_theme_fraction': min(rates) if rates else None,
                             'max_theme_fraction': max(rates) if rates else None}
        groups.append(group)
    return groups


def family_summary(entries):
    result = []
    for generation in ('all', *GENERATIONS):
        selected = [e for e in entries if generation == 'all' or e[0]['generation'] == generation]
        total_tokens = sum(row['semantic_tokens'] for row, _ in selected)
        total_orphans = sum(row['orphan_candidates_count'] for row, _ in selected)
        summed, affected = defaultdict(Counter), Counter()
        for row, families in selected:
            for key, counts in families.items():
                summed[key].update(counts)
                affected[key] += bool(counts['orphans'])
        for (dimension, name), counts in sorted(summed.items()):
            result.append({'generation': generation, 'dimension': dimension, 'family': name,
                           'family_tokens': counts['defined'], 'orphan_tokens': counts['orphans'],
                           'limited_orphan_tokens': counts['limited_orphans'], 'affected_artifacts': affected[(dimension, name)],
                           'orphan_fraction_within_family': ratio(counts['orphans'], counts['defined']),
                           'orphan_fraction_of_semantic_tokens': ratio(counts['orphans'], total_tokens),
                           'share_of_all_orphans': ratio(counts['orphans'], total_orphans)})
    return result


def verify_local(document, output_root):
    """Compare exact input files, bounded to the selected output root."""
    source = from_document(document)
    output_root = Path(output_root).resolve()
    directory = (output_root / document['source']['relative_directory']).resolve()
    if not directory.is_relative_to(output_root.resolve()):
        raise ValueError('Local artifact directory escapes output root')
    checks = []
    for name, content in source.stylesheets:
        file = directory / name
        if not file.is_file() or file.read_bytes() != content:
            raise ValueError('Catalog stylesheet differs from local output')
        checks.append({'file': str(file.relative_to(output_root)), 'sha256': digest(content)})
    filename = source.tokens_filename
    if Path(filename).name != filename or '/' in filename or '\\' in filename:
        raise ValueError('Unsafe token filename')
    token_file = directory / filename
    raw = token_file.read_bytes()
    if json.loads(raw.decode('utf-8-sig')) != source.tokens:
        raise ValueError('Catalog tokens differ from local output')
    if source.original_tokens_sha256 and digest(raw) != source.original_tokens_sha256:
        raise ValueError('Catalog raw token-file hash differs from local output')
    checks.append({'file': str(token_file.relative_to(output_root)), 'sha256': digest(raw)})
    return checks


def write_csv(path, rows):
    if not rows:
        path.write_text('', encoding='utf-8')
        return
    with path.open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        for row in rows:
            writer.writerow({key: json.dumps(value, ensure_ascii=False) if isinstance(value, (list, dict)) else value
                             for key, value in row.items()})


def write_jsonl_gz(path, values):
    with path.open('wb') as file:
        with gzip.GzipFile(filename='', mode='wb', fileobj=file, mtime=0) as stream:
            for value in values:
                stream.write(canonical(value) + b'\n')

def compare_documents(documents, *, expected_count, local_root=None):
    ids = [d.get('_id') for d in documents]
    if len(ids) != expected_count:
        raise ValueError(f'Expected {expected_count} SiYuan artifacts; found {len(ids)}')
    if len(set(ids)) != len(ids):
        raise ValueError('Duplicate artifact IDs in comparison input')
    if any(d.get('theme', {}).get('generation') not in GENERATIONS for d in documents):
        raise ValueError('Comparison accepts only the two declared catalog generations')
    analyses, rows, errors, orphans, entries, sources = [], [], [], [], [], []
    for document in sorted(documents, key=lambda d: d['_id']):
        evidence = {'artifact_id': document['_id'], 'document_sha256': digest(canonical(document))}
        sources.append(evidence)
        try:
            selected = from_document(document)
            evidence['input_fingerprint'] = selected.fingerprint()
            evidence['local_files'] = verify_local(document, local_root) if local_root else []
            analysis = analyze(selected)
            row, families, orphan_rows = summarize(analysis)
            row['declared_token_budget'] = document['tokens'].get('budget')
            row['local_source_status'] = 'verified' if local_root else 'not_checked'
            analyses.append(analysis)
            rows.append(row)
            entries.append((row, families))
            orphans.extend({'artifact_id': row['artifact_id'], 'generation': row['generation'],
                            'semantic_tokens': row['semantic_tokens'], **item} for item in orphan_rows)
        except (ValueError, OSError, KeyError, TypeError, OverflowError) as exc:
            errors.append({'artifact_id': document['_id'], 'status': 'error', 'message': str(exc)})
    profiles = Counter((row['semantic_tokens'], *(row[k + '_count'] for k in METRICS),
                        tuple(row['orphan_tokens']), tuple(row['document_limitation_kinds'])) for row in rows)
    prevalence = defaultdict(lambda: {'defined_artifacts': 0, 'orphan_artifacts': 0, 'generations': Counter()})
    for analysis in analyses:
        for token in analysis['tokens']:
            item = prevalence[token['name']]
            item['defined_artifacts'] += 1
            if any(f['kind'] == 'orphan_candidate' for f in token['findings']):
                item['orphan_artifacts'] += 1
                item['generations'][analysis['artifact']['generation']] += 1
    vocabulary = [{'token': name, **classify_dict(name), **value,
                   'orphan_fraction_of_defined_artifacts': ratio(value['orphan_artifacts'], value['defined_artifacts'])}
                  for name, value in sorted(prevalence.items()) if value['orphan_artifacts']]
    return {'comparison_version': COMPARISON_VERSION, 'analyzer_version': ANALYZER_VERSION,
            'status': 'completed_with_errors' if errors else 'completed',
            'eligible_artifacts': len(documents), 'analyzed_artifacts': len(rows), 'errors': errors,
            'distinct_utilization_profiles': len(profiles), 'cohorts': aggregate(rows),
            'families': family_summary(entries), 'orphan_prevalence': vocabulary,
            'rows': rows, 'orphans': orphans, 'analyses': analyses, 'sources': sources,
            'source_query': QUERY,
            'definitions': {'denominator': 'Actual semantic token count per artifact, not its configured budget',
                            'limitations_metric': 'Unique semantic tokens with at least one scoped limitation',
                            'aggregation': 'Pooled rates sum counts and semantic-token denominators; theme means/ranges retained',
                            'overlap': 'Local consumer and external mapping categories overlap',
                            'family_rules_version': 'siyuan-semantic-families-1', 'role_groups': ROLE_GROUPS,
                            'unknown_roles': 'other', 'runtime': 'not_tested for every artifact; no runtime assertions'}}


def classify_dict(name):
    family, base, variant = classify(name)
    return {'semantic_family': family, 'base_role': base, 'variant': variant}


def pct(value):
    return 'unmeasured' if value is None else f'{100 * value:.1f}%'


def report(comparison):
    rows, groups = comparison['rows'], comparison['cohorts']
    lines = ['# SiYuan Utilization Comparison — Gen-One versus Gen-Two', '']
    if comparison['distinct_utilization_profiles'] == 1:
        lines.append(f"All {len(rows)} successfully analyzed artifacts share the same utilization counts, orphan identities, and document limitation kinds.")
        row = rows[0]
        lines.append('Per artifact: ' + '; '.join(
            f"{metric.replace('_', ' ')} {row[metric + '_count']}/{row['semantic_tokens']} ({pct(row[metric + '_fraction'])})"
            for metric in METRICS[:4]) + '.')
    else:
        lines.append(f"{len(rows)} artifacts form {comparison['distinct_utilization_profiles']} distinct utilization profiles.")
    lines += ['', '| Catalog generation | Artifacts | Semantic tokens | Local candidates | External mappings | Orphan candidates | Tokens with limitations |',
              '|---|---:|---:|---:|---:|---:|---:|']
    for group in groups:
        if group['generation'] == 'all':
            continue
        lines.append(f"| {group['generation']} | {group['artifacts']} | {group['semantic_tokens']} | "
                     + ' | '.join(pct(group[m]['pooled_fraction']) for m in METRICS[:4]) + ' |')
    lines += ['', 'Percentages use actual emitted semantic tokens. Local and external categories overlap. '
              'The limitations column counts affected tokens, not document limitation categories. '
              'These are catalog cohorts with different theme mixes; artwork prefix/version is retained separately.',
              '', '## Orphan candidates by semantic family', '',
              '| Family | Orphan token instances | Defined family token instances | Orphan rate within family | Orphans / all semantic tokens | Share of orphans |',
              '|---|---:|---:|---:|---:|---:|']
    for item in comparison['families']:
        if item['generation'] == 'all' and item['dimension'] == 'semantic_family':
            lines.append(f"| {item['family']} | {item['orphan_tokens']} | {item['family_tokens']} | "
                         f"{pct(item['orphan_fraction_within_family'])} | {pct(item['orphan_fraction_of_semantic_tokens'])} | {pct(item['share_of_all_orphans'])} |")
    lines += ['', '## Orphan candidates by token variant', '',
              '| Variant | Orphan token instances | Defined variant token instances | Orphan rate within variant |',
              '|---|---:|---:|---:|']
    for item in comparison['families']:
        if item['generation'] == 'all' and item['dimension'] == 'variant':
            lines.append(f"| {item['family']} | {item['orphan_tokens']} | {item['family_tokens']} | {pct(item['orphan_fraction_within_family'])} |")
    all_group = groups[0]
    limitation_counts = Counter(kind for row in rows for kind in row['document_limitation_kinds'])
    lines += ['', '## Analysis limitations', '',
              f"Static graph complete: {all_group['static_graph_complete_artifacts']}/{len(rows)} analyzed artifacts. "
              f"Native profile complete for encountered variables: {all_group['native_profile_complete_artifacts']}/{len(rows)}.", '',
              'Runtime utilization is not tested in any artifact. Full native application consumption and effective CSS cascade remain unverified.', '']
    lines.extend(f'- {kind}: {count}/{len(rows)} artifacts' for kind, count in sorted(limitation_counts.items()))
    lines += ['', f"Tokens with static graph gaps: {all_group['tokens_with_static_graph_gaps']['count']}; "
              f"tokens with native-profile gaps: {all_group['tokens_with_native_profile_gaps']['count']}; "
              f"orphan findings with limited static evidence: {all_group['limited_orphan_candidates']['count']}.",
              '', '## Interpretation', '',
              'Matching counts and orphan identities across both cohorts support a collection-wide SiYuan mapping/vocabulary pattern. '
              'They do not establish a Clojure-specific styling defect or an improvement/regression in native appearance. '
              'Named orphan tokens are not equivalent to unused palette colors: other semantic tokens may carry the same value.', '',
              'The generator emits a shared vocabulary of status/accent state variants and text-on-surface variants. '
              'The static mappings consume selected members of that vocabulary. This is consistent with the common generator/template '
              'producing the repeated pattern. Intentional reservation has not been established: no reserved-token policy was used '
              'to relabel these findings. External application evidence is still needed to establish runtime non-use.', '',
              'No generated CSS, tokens, palettes, or source MongoDB records were changed. This comparison writes local evidence only.',
              '', '## Per-theme comparison', '',
              '<details><summary>All analyzed artifacts; each cell retains its own token denominator</summary>', '',
              '| Generation | Theme | Tokens | Local candidates | External mappings | Orphan candidates | Tokens with limitations |',
              '|---|---|---:|---:|---:|---:|---:|']
    for row in rows:
        cells = [f"{row[m + '_count']}/{row['semantic_tokens']} ({pct(row[m + '_fraction'])})" for m in METRICS[:4]]
        lines.append(f"| {row['generation']} | {row['theme']} | {row['semantic_tokens']} | " + ' | '.join(cells) + ' |')
    lines += ['', '</details>', '', '## Inspectable evidence', '',
              '- [Per-theme rows](comparison.csv), [family totals](families.csv), [orphan token instances](orphans.csv).',
              '- [Comparison and calculation definitions](comparison.json), [source hashes and local file checks](sources.json).',
              '- Full schema-2 analyses: `analyses.jsonl.gz`; exact source catalog snapshot: `artifacts.jsonl.gz`.',
              '- Base-role grouping and token recurrence across generations are retained in `families.csv` and `comparison.json`.',
              '- Reproduce with `python tools/compare_siyuan_utilization.py --output FRESH_DIRECTORY`.']
    if comparison['errors']:
        lines += ['', '## Errors — excluded from metric denominators', '']
        lines.extend(f"- {item['artifact_id']}: {item['message']}" for item in comparison['errors'])
    return '\n'.join(lines) + '\n'


def save(output, comparison, documents):
    output.mkdir(parents=True, exist_ok=False)
    write_jsonl_gz(output / 'artifacts.jsonl.gz', sorted(documents, key=lambda d: d['_id']))
    write_jsonl_gz(output / 'analyses.jsonl.gz', comparison['analyses'])
    write_csv(output / 'comparison.csv', comparison['rows'])
    write_csv(output / 'families.csv', comparison['families'])
    write_csv(output / 'orphans.csv', comparison['orphans'])
    (output / 'sources.json').write_text(json.dumps(comparison['sources'], indent=2) + '\n', encoding='utf-8')
    summary = {k: v for k, v in comparison.items() if k not in ('analyses', 'orphans', 'sources')}
    (output / 'comparison.json').write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8')
    (output / 'report.md').write_text(report(comparison), encoding='utf-8')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True, help='Fresh local comparison directory')
    parser.add_argument('--expected-count', type=int, default=104)
    parser.add_argument('--local-output-root', type=Path, default=Path('E:/THEME-OUTPUTS'))
    args = parser.parse_args(argv)
    if args.output.resolve().is_relative_to(args.local_output_root.resolve()):
        parser.error('Comparison output must be outside generated theme outputs')
    client = None
    try:
        if args.output.exists():
            raise ValueError('Comparison destination already exists')
        client = connect()
        collection = client['chromatic_atlas']['theme_artifacts']
        try:
            documents = list(collection.find(QUERY).sort('_id', 1))
        except Exception:
            raise CatalogError('Could not read the SiYuan catalog') from None
        result = compare_documents(documents, expected_count=args.expected_count, local_root=args.local_output_root)
        try:
            current = list(collection.find(QUERY).sort('_id', 1))
        except Exception:
            raise CatalogError('Could not verify catalog preservation') from None
        result['source_catalog_unchanged'] = {d['_id']: digest(canonical(d)) for d in documents} == {d['_id']: digest(canonical(d)) for d in current}
        result['local_inputs_unchanged'] = all(
            digest((args.local_output_root / item['file']).read_bytes()) == item['sha256']
            for source in result['sources'] for item in source.get('local_files', []))
        if not result['local_inputs_unchanged']:
            result['errors'].append({'artifact_id': None, 'status': 'error', 'message': 'Local source files changed during analysis'})
            result['status'] = 'completed_with_errors'
        if not result['source_catalog_unchanged']:
            result['status'] = 'completed_with_errors'
            result['errors'].append({'artifact_id': None, 'status': 'error', 'message': 'Source catalog changed during analysis'})
        result['generator_source_hashes'] = {name: digest((ROOT / name).read_bytes()) for name in ('apt_theme/targets.py', 'apt_theme/siyuan.py')}
        save(args.output, result, documents)
        print(json.dumps({'status': result['status'], 'analyzed': result['analyzed_artifacts'],
                          'eligible': result['eligible_artifacts'], 'errors': len(result['errors']),
                          'distinct_profiles': result['distinct_utilization_profiles'], 'output': str(args.output)}))
        return 1 if result['errors'] else 0
    except (ValueError, OSError, KeyError, TypeError, OverflowError) as exc:
        print('Comparison failed: ' + str(exc), file=sys.stderr)
        return 1
    finally:
        if client is not None:
            client.close()


if __name__ == '__main__':
    raise SystemExit(main())
