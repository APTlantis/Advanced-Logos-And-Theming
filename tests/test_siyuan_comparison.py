"""Normalization, family partitions, failure accounting and source protection."""
import copy
import csv
import gzip
import json
from pathlib import Path
import tempfile
import unittest

from jsonschema import Draft202012Validator
from apt_theme.utilization.core import resource
from apt_theme.utilization.inputs import digest
from tools.compare_siyuan_utilization import aggregate, classify, compare_documents, report, save, verify_local


def document(generation, name, names, used=(), external=None):
    declarations = ''.join('--apt-' + key.replace('_', '-') + ':#92DA8E;' for key in names)
    if external:
        declarations += '--b3-theme-primary:var(--apt-' + external.replace('_', '-') + ');'
    css = ':root{' + declarations + '}' + ''.join(
        '.c' + str(i) + '{color:var(--apt-' + key.replace('_', '-') + ')}' for i, key in enumerate(used))
    return {'_id': f'{generation}:{name}:siyuan',
            'theme': {'generation': generation, 'name': name, 'target': 'siyuan'},
            'tokens': {'target': 'siyuan', 'budget': 64, 'tokens': {key: {'hex': '#92DA8E'} for key in names},
                       'theme_identity': {'prefix': 'apt', 'version': 1, 'slug': name.lower()}},
            'stylesheets': [{'filename': 'theme.css', 'encoding': 'utf-8', 'content': css,
                             'sha256': digest(css.encode('utf-8'))}],
            'source': {'relative_directory': f'{generation}/{name}/siyuan', 'tokens_filename': 'tokens.json'}}


class SiYuanComparisonTests(unittest.TestCase):
    def test_different_token_budgets_use_actual_per_theme_denominators(self):
        docs = [document('gen-one', 'apt-A', ['primary', 'warning'], ['primary']),
                document('gen-two', 'apt-B', ['primary', 'warning', 'error', 'info'], ['primary'])]
        data = compare_documents(docs, expected_count=2)
        one, two = data['rows']
        self.assertEqual(one['local_candidates_count'], two['local_candidates_count'])
        self.assertEqual(one['local_candidates_fraction'], .5)
        self.assertEqual(two['local_candidates_fraction'], .25)
        self.assertEqual(two['declared_token_budget'], 64)
        overall = data['cohorts'][0]['local_candidates']
        self.assertAlmostEqual(overall['pooled_fraction'], 2/6)
        self.assertAlmostEqual(overall['mean_theme_fraction'], .375)
        self.assertEqual(overall['min_theme_fraction'], .25)
        self.assertEqual(overall['max_theme_fraction'], .5)

    def test_overlapping_local_and_native_categories_are_not_summed(self):
        data = compare_documents([document('gen-two', 'apt-A', ['primary'], ['primary'], 'primary')], expected_count=1)
        row = data['rows'][0]
        self.assertEqual(row['local_candidates_fraction'], 1)
        self.assertEqual(row['external_mappings_fraction'], 1)
        self.assertEqual(row['orphan_candidates_fraction'], 0)

    def test_families_partition_orphans_and_retain_both_denominators(self):
        names = ['primary', 'primary_hover', 'warning', 'warning_hover', 'warning_subdued', 'foreground_on_elevated']
        data = compare_documents([document('gen-one', 'apt-A', names, ['primary', 'warning'])], expected_count=1)
        self.assertEqual(data['rows'][0]['orphan_candidates_count'], 4)
        for dimension in ['semantic_family', 'base_role', 'variant']:
            rows = [r for r in data['families'] if r['generation'] == 'all' and r['dimension'] == dimension]
            self.assertEqual(sum(r['orphan_tokens'] for r in rows), 4)
            self.assertEqual(sum(r['family_tokens'] for r in rows), 6)
            self.assertAlmostEqual(sum(r['share_of_all_orphans'] for r in rows), 1)
        status = next(r for r in data['families'] if r['generation'] == 'all' and r['dimension'] == 'semantic_family' and r['family'] == 'status')
        self.assertAlmostEqual(status['orphan_fraction_within_family'], 2/3)
        self.assertAlmostEqual(status['orphan_fraction_of_semantic_tokens'], 2/6)
        self.assertAlmostEqual(status['share_of_all_orphans'], 2/4)
        self.assertEqual(classify('selection_text'), ('selection', 'selection_text', 'base'))
        self.assertEqual(classify('primary_on_panel'), ('accent', 'primary', 'on_panel'))
        self.assertEqual(classify('future_hover'), ('other', 'future', 'hover'))

    def test_failed_artifact_is_explicit_and_never_fabricated_as_zero(self):
        good = document('gen-one', 'apt-A', ['primary'], ['primary'])
        bad = document('gen-two', 'apt-B', ['primary'])
        bad['stylesheets'][0]['content'] += 'changed'
        data = compare_documents([good, bad], expected_count=2)
        self.assertEqual(data['status'], 'completed_with_errors')
        self.assertEqual(data['eligible_artifacts'], 2)
        self.assertEqual(data['analyzed_artifacts'], 1)
        self.assertEqual(data['errors'][0]['artifact_id'], bad['_id'])
        self.assertEqual(data['cohorts'][0]['local_candidates']['pooled_fraction'], 1)
        empty = next(r for r in data['cohorts'] if r['generation'] == 'gen-two')
        self.assertIsNone(empty['local_candidates']['pooled_fraction'])

    def test_generation_comes_from_catalog_not_artwork_prefix(self):
        data = compare_documents([document('gen-two', 'apt-Clojure', ['primary'])], expected_count=1)
        self.assertEqual(data['rows'][0]['generation'], 'gen-two')
        self.assertEqual(data['rows'][0]['artwork_version'], 1)
        self.assertEqual(data['cohorts'][1]['artifacts'], 0)
        self.assertEqual(data['cohorts'][2]['artifacts'], 1)

    def test_scope_guards_and_duplicate_ids_prevent_silent_cohort_drift(self):
        d = document('gen-one', 'apt-A', ['primary'])
        with self.assertRaisesRegex(ValueError, 'Expected 104'):
            compare_documents([d], expected_count=104)
        with self.assertRaisesRegex(ValueError, 'Duplicate'):
            compare_documents([d, d], expected_count=2)
        bad = copy.deepcopy(d)
        bad['theme']['generation'] = 'gen-three'
        with self.assertRaisesRegex(ValueError, 'declared catalog generations'):
            compare_documents([bad], expected_count=1)

    def test_round_trip_records_schema_csv_and_fresh_destination(self):
        docs = [document('gen-one', 'apt-A', ['primary', 'warning'], ['primary'])]
        data = compare_documents(docs, expected_count=1)
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / 'report'
            save(output, data, docs)
            with gzip.open(output / 'analyses.jsonl.gz', 'rt', encoding='utf-8') as stream:
                records = [json.loads(line) for line in stream]
            self.assertEqual(len(records), 1)
            Draft202012Validator(resource('analysis.schema.json')).validate(records[0])
            with (output / 'comparison.csv').open(encoding='utf-8-sig', newline='') as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(float(rows[0]['orphan_candidates_fraction']), .5)
            self.assertEqual(int(rows[0]['semantic_tokens']), 2)
            self.assertIn('1/2 (50.0%)', (output / 'report.md').read_text(encoding='utf-8'))
            with self.assertRaises(FileExistsError):
                save(output, data, docs)
            other = Path(temp) / 'other'
            save(other, data, docs)
            self.assertEqual((output / 'analyses.jsonl.gz').read_bytes(), (other / 'analyses.jsonl.gz').read_bytes())

    def test_local_verification_checks_exact_bytes_and_stays_in_root(self):
        d = document('gen-one', 'apt-A', ['primary'])
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            directory = root / d['source']['relative_directory']
            directory.mkdir(parents=True)
            (directory / 'theme.css').write_bytes(d['stylesheets'][0]['content'].encode('utf-8'))
            (directory / 'tokens.json').write_text(json.dumps(d['tokens']), encoding='utf-8')
            self.assertEqual(len(verify_local(d, root)), 2)
            (directory / 'theme.css').write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError, 'differs'):
                verify_local(d, root)
            d['source']['relative_directory'] = '../escape'
            with self.assertRaisesRegex(ValueError, 'escapes'):
                verify_local(d, root)

    def test_affected_token_limitations_are_normalized_not_diagnostic_count(self):
        d = document('gen-one', 'apt-A', ['primary', 'warning'], ['primary'])
        data = compare_documents([d], expected_count=1)
        row = data['rows'][0]
        self.assertEqual(row['tokens_with_limitations_count'], 1)
        self.assertEqual(row['tokens_with_limitations_fraction'], .5)
        self.assertGreater(len(row['document_limitation_kinds']), 1)
        self.assertEqual(row['tokens_with_static_graph_gaps_count'], 0)
        self.assertEqual(row['limited_orphan_candidates_count'], 0)


if __name__ == '__main__':
    unittest.main()