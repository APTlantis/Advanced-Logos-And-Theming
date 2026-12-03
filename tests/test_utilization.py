"""Static evidence, reproducibility, source preservation and adapter contracts."""
import copy
from contextlib import redirect_stdout, redirect_stderr
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from jsonschema import Draft202012Validator

from apt_theme.utilization import analyze
from apt_theme.utilization.cli import main
from apt_theme.utilization.core import resource
from apt_theme.utilization.inputs import AnalysisInput, canonical, digest, from_document, load_files, load_run
from apt_theme.utilization.mongo import CatalogError, connect, freshness, read_source, write_result
from apt_theme.utilization.report import readable, write_reports

FIXTURE = Path(__file__).parent / 'fixtures/utilization/clojure'
ARTIFACT = 'gen-two:apt-Clojure:siyuan'


def source(css, names=('a',), aliases=None):
    data = {'target': 'siyuan', 'tokens': {n: {'hex': '#FFFFFF'} for n in names}}
    if aliases is not None:
        data['siyuan'] = {'aliases': aliases}
    return AnalysisInput('test:Example:siyuan', {'generation': 'test', 'name': 'Example', 'target': 'siyuan'},
                         data, (('theme.css', css.encode('utf-8')),))


def token(result, name='a'):
    return next(t for t in result['tokens'] if t['name'] == name)


def kinds(result, name='a'):
    return {f['kind'] for f in token(result, name)['findings']}


def fixture():
    return load_files(FIXTURE / 'theme.css', FIXTURE / 'apt-clojure-siyuan-tokens.json', ARTIFACT)


def document(s):
    return {'_id': s.artifact_id, 'theme': s.theme, 'tokens': copy.deepcopy(s.tokens),
            'stylesheets': [{'filename': name, 'encoding': 'utf-8', 'content': raw.decode('utf-8'), 'sha256': digest(raw)}
                            for name, raw in s.stylesheets],
            'source': {'tokens_filename': s.tokens_filename, 'tokens_sha256': s.original_tokens_sha256}}


class Collection:
    def __init__(self):
        self.records = {}
        self.writes = 0

    def update_one(self, query, update, upsert=False):
        self.writes += 1
        self.records.setdefault(query['_id'], copy.deepcopy(update['$setOnInsert']))

    def find_one(self, query):
        return copy.deepcopy(self.records.get(query['_id']))


class UtilizationTests(unittest.TestCase):
    def assertSchema(self, result):
        Draft202012Validator(resource('analysis.schema.json')).validate(result)

    def test_clojure_fixture_hashes_baseline_and_determinism(self):
        metadata = json.loads((FIXTURE / 'fixture.json').read_text())
        for filename, expected in metadata['sha256'].items():
            self.assertEqual(digest((FIXTURE / filename).read_bytes()), expected)
        before = {p.name: p.read_bytes() for p in FIXTURE.iterdir()}
        result = analyze(fixture())
        self.assertSchema(result)
        for key, expected in metadata['expected'].items():
            self.assertEqual(result['summary'][key], expected, key)
        self.assertEqual(result, analyze(fixture()))
        self.assertEqual(before, {p.name: p.read_bytes() for p in FIXTURE.iterdir()})
        self.assertEqual(result['artifact']['generation'], 'gen-two')
        self.assertEqual(result['artifact']['theme_identity']['prefix'], 'apt')
        self.assertIsNone(result['summary']['runtime_verified_tokens'])
        self.assertTrue(all(t['findings'] for t in result['tokens']))
        self.assertEqual(result['diagnostics'], [])
        self.assertEqual(result['completeness'], {'status': 'completed_with_limitations',
            'static_graph_complete': True, 'native_profile_complete': True, 'runtime_status': 'not_tested'})
        orphan = token(result, 'primary_subdued')
        self.assertEqual(orphan['limitations'], [])
        self.assertEqual(orphan['completeness']['status'], 'completed')
        self.assertTrue(all(f['confidence'] == 'static_evidence' for f in orphan['findings']))

    def test_clojure_alias_native_and_local_evidence(self):
        result = analyze(fixture())
        by_id = {d['id']: d for d in result['declarations']}
        primary = token(result, 'primary')
        self.assertTrue({'external_mapping', 'local_consumer_path'} <= kinds(result, 'primary'))
        chains = [[by_id[key]['property'] for key in p['declarations']] for p in primary['consumer_paths']]
        self.assertIn(['--apt-primary', '--apt-siyuan-link', '--b3-theme-primary'], chains)
        self.assertTrue(all(a['status'] == 'reference_found' for a in result['aliases']))
        for path in primary['consumer_paths']:
            self.assertEqual(len(path['declarations']), len(path['references']) + 1)
            for key in path['declarations']:
                self.assertGreaterEqual(by_id[key]['location']['line'], 1)
        self.assertIn('primary_subdued', readable(result, 'primary_subdued'))
        self.assertIn('does not establish unused status', readable(result, 'primary_subdued'))

    def test_direct_and_multilevel_aliases(self):
        result = analyze(source(':root{--apt-a:red;--alias:var(--apt-a);--chain:var(--alias)}.x{color:var(--chain)}'))
        self.assertSchema(result)
        self.assertEqual(len(token(result)['direct_references']), 1)
        self.assertEqual(len(token(result)['consumer_paths'][0]['declarations']), 4)
        self.assertNotIn('orphan_candidate', kinds(result))

    def test_one_semantic_value_preserves_two_alias_consumer_chains(self):
        css = """
:root {
  --apt-primary: #92DA8E;
  --apt-link: var(--apt-primary);
  --apt-focus: var(--apt-primary);
}
.editor a { color: var(--apt-link); }
.editor button:focus-visible { outline-color: var(--apt-focus); }
"""
        selected = source(css, ('primary',))
        selected.tokens['tokens']['primary']['hex'] = '#92DA8E'
        result = analyze(selected)
        self.assertSchema(result)
        self.assertEqual(len(result['tokens']), 1)
        primary = token(result, 'primary')
        self.assertEqual(len(primary['definitions']), 1)
        self.assertEqual(len(primary['direct_references']), 2)
        self.assertEqual(len(primary['consumer_paths']), 2)
        by_id = {d['id']: d for d in result['declarations']}
        chains = [[by_id[k]['property'] for k in p['declarations']] for p in primary['consumer_paths']]
        self.assertCountEqual(chains, [['--apt-primary', '--apt-link', 'color'],
                                      ['--apt-primary', '--apt-focus', 'outline-color']])
        self.assertEqual({p['declarations'][0] for p in primary['consumer_paths']}, set(primary['definitions']))
        self.assertEqual({by_id[p['declarations'][-1]]['selector'] for p in primary['consumer_paths']},
                         {'.editor a', '.editor button:focus-visible'})
        self.assertTrue(all(len(p['references']) == 2 for p in primary['consumer_paths']))
        self.assertNotEqual(*[p['references'] for p in primary['consumer_paths']])
        report = readable(result, 'primary')
        self.assertEqual(report.count('- local candidate ['), 2)

    def test_unsupported_subtree_only_limits_related_negative_findings(self):
        result = analyze(source(':root{--apt-a:red;--apt-b:blue}.clean{color:var(--apt-a)}'
                                '@future{.hidden{color:var(--apt-b)}}', ('a', 'b')))
        self.assertSchema(result)
        self.assertFalse(result['completeness']['static_graph_complete'])
        self.assertTrue(token(result, 'a')['completeness']['static_graph_complete'])
        self.assertFalse(token(result, 'b')['completeness']['static_graph_complete'])
        self.assertNotIn('unsupported_at_rule', {i['kind'] for i in token(result, 'a')['limitations']})
        self.assertIn('unsupported_at_rule', {i['kind'] for i in token(result, 'b')['limitations']})
        active = next(f for f in token(result, 'a')['findings'] if f['kind'] == 'local_consumer_path')
        orphan = next(f for f in token(result, 'b')['findings'] if f['kind'] == 'orphan_candidate')
        self.assertEqual(active['confidence'], 'static_evidence')
        self.assertEqual(active['limitation_ids'], [])
        self.assertEqual(orphan['confidence'], 'limited_static_evidence')
        self.assertTrue(orphan['limitation_ids'])
        self.assertNotIn('incomplete_analysis', kinds(result, 'a') | kinds(result, 'b'))

    def test_import_gap_limits_absence_claims_but_preserves_observed_paths(self):
        result = analyze(source('@import "missing.css";:root{--apt-a:red;--apt-b:blue}'
                                '.editor{color:var(--apt-a)}', ('a', 'b')))
        self.assertSchema(result)
        active = next(f for f in token(result, 'a')['findings'] if f['kind'] == 'local_consumer_path')
        orphan = next(f for f in token(result, 'b')['findings'] if f['kind'] == 'orphan_candidate')
        self.assertEqual(result['completeness']['status'], 'completed_with_limitations')
        self.assertEqual(active['confidence'], 'static_evidence')
        self.assertEqual(orphan['confidence'], 'limited_static_evidence')
        self.assertFalse(token(result, 'a')['completeness']['static_graph_complete'])
        self.assertTrue(result['limitations'][-1]['scope']['artifact_wide'])

    def test_nested_selector_limit_is_attached_to_its_consumer_path(self):
        result = analyze(source(':root{--apt-a:red;--apt-b:blue}.clean{color:var(--apt-a)}'
                                '.outer{& .inner{color:var(--apt-b)}}', ('a', 'b')))
        self.assertSchema(result)
        self.assertTrue(result['completeness']['static_graph_complete'])
        self.assertEqual(token(result, 'a')['consumer_paths'][0]['confidence'], 'static_evidence')
        self.assertEqual(token(result, 'b')['consumer_paths'][0]['confidence'], 'limited_static_evidence')
        self.assertNotIn('unsupported_nesting', {i['kind'] for i in token(result, 'a')['limitations']})
        self.assertIn('unsupported_nesting', {i['kind'] for i in token(result, 'b')['limitations']})
        mixed = analyze(source(':root{--apt-a:red}.clean{color:var(--apt-a)}'
                               '.outer{& .inner{outline-color:var(--apt-a)}}'))
        self.assertEqual({p['confidence'] for p in token(mixed)['consumer_paths']},
                         {'static_evidence', 'limited_static_evidence'})


    def test_hidden_upstream_definition_limits_resolution_finding(self):
        result = analyze(source(':root{--apt-a:var(--hidden)}.editor{color:var(--apt-a)}'
                                '@future{:root{--hidden:red}}'))
        self.assertSchema(result)
        unresolved = next(f for f in token(result)['findings'] if f['kind'] == 'unresolved_reference')
        self.assertEqual(unresolved['confidence'], 'limited_static_evidence')
        self.assertFalse(token(result)['completeness']['static_graph_complete'])

    def test_cli_succeeds_with_limitations_and_keeps_findings_separate(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'theme.css').write_text('@import "missing.css";:root{--apt-a:red}')
            (root / 'tokens.json').write_text(json.dumps(source('').tokens))
            stdout, stderr = io.StringIO(), io.StringIO()
            with redirect_stdout(stdout), redirect_stderr(stderr):
                code = main(['--css', str(root / 'theme.css'), '--tokens', str(root / 'tokens.json'), '--json'])
            self.assertEqual(code, 0)
            envelope = json.loads(stdout.getvalue())
            self.assertEqual(envelope['errors'], [])
            result = envelope['data']['analysis']
            self.assertEqual(result['completeness']['status'], 'completed_with_limitations')
            self.assertTrue(token(result)['limitations'])
            self.assertNotIn('incomplete_analysis', kinds(result))
            self.assertEqual(stderr.getvalue(), '')

    def test_orphan_chain_is_distinct_from_no_direct_reference(self):
        result = analyze(source(':root{--apt-a:red;--alias:var(--apt-a)}'))
        self.assertIn('orphan_candidate', kinds(result))
        self.assertNotIn('no_direct_reference', kinds(result))

    def test_same_color_does_not_merge_semantic_tokens(self):
        result = analyze(source(':root{--apt-a:red;--apt-b:red}.x{color:var(--apt-a)}', ('a', 'b')))
        self.assertEqual(result['summary']['semantic_tokens'], 2)
        self.assertEqual(result['summary']['unique_colors'], 1)
        self.assertNotEqual(token(result, 'a')['findings'], token(result, 'b')['findings'])

    def test_cycles_terminate_with_scope_evidence(self):
        result = analyze(source(':root{--apt-a:var(--b);--b:var(--apt-a)}.x{color:var(--apt-a)}'))
        self.assertIn('cycle', kinds(result))
        self.assertEqual(result['cycles'][0]['scope'], 'same_context')
        self.assertLess(len(token(result)['consumer_paths']), 5)

    def test_disjoint_scope_cycle_is_only_a_candidate(self):
        result = analyze(source('.x{--apt-a:var(--b)}.y{--b:var(--apt-a)}'))
        self.assertEqual(result['cycles'][0]['scope'], 'unverified')
        self.assertIn('unverified', next(f['message'] for f in token(result)['findings'] if f['kind'] == 'cycle'))

    def test_missing_variables_and_nested_fallbacks(self):
        result = analyze(source(':root{--apt-a:red}.x{color:var(--missing,var(--other,var(--apt-a)))}'))
        self.assertEqual(result['summary']['unresolved_references'], 2)
        self.assertTrue(token(result)['consumer_paths'][0]['uses_fallback'])
        refs = result['references']
        self.assertEqual([r['branch'] for r in refs], ['primary', 'fallback', 'fallback'])
        self.assertEqual(refs[2]['parent_reference'], refs[1]['id'])
        self.assertIn('unresolved_reference', kinds(result))

    def test_empty_fallback_and_nested_non_var_functions(self):
        result = analyze(source(':root{--apt-a:red}.x{color:var(--missing,);border:color-mix(in srgb,var(--apt-a),white)}'))
        self.assertEqual(result['references'][0]['fallback_text'], '')
        self.assertTrue(result['references'][0]['has_fallback'])
        self.assertIn('local_consumer_path', kinds(result))

    def test_primary_and_fallback_witnesses_are_retained(self):
        result = analyze(source(':root{--apt-a:red}.x{color:var(--apt-a,var(--apt-a))}'))
        self.assertEqual({p['uses_fallback'] for p in token(result)['consumer_paths']}, {False, True})

    def test_custom_property_names_are_case_sensitive(self):
        result = analyze(source(':root{--APT-a:red}.x{color:var(--apt-a)}'))
        self.assertEqual(result['summary']['defined_tokens'], 0)
        self.assertEqual(result['summary']['unresolved_references'], 1)
        self.assertIn('missing_definition', kinds(result))

    def test_shadowing_same_context_and_important(self):
        result = analyze(source(':root{--apt-a:red!important;--apt-a:blue}.x{color:var(--apt-a)}'))
        definitions = [d for d in result['declarations'] if d['property'] == '--apt-a']
        self.assertIsNone(definitions[0]['shadowed_by'])
        self.assertEqual(definitions[1]['shadowed_by'], definitions[0]['id'])
        self.assertEqual(token(result)['consumer_paths'][0]['declarations'][0], definitions[0]['id'])
        self.assertIn('potential_shadowing', kinds(result))

    def test_later_definition_and_potential_property_consumer_override(self):
        result = analyze(source(':root{--apt-a:red;--apt-a:blue}.x{color:var(--apt-a);color:white}'))
        self.assertIsNotNone(result['declarations'][0]['shadowed_by'])
        self.assertIn('local_consumer_path', kinds(result))
        self.assertTrue(token(result)['direct_references'])
        self.assertIsNotNone(result['declarations'][2]['shadowed_by'])
        # A low-level parser cannot prove that an overriding property's value is valid.
        invalid_override = analyze(source(':root{--apt-a:red}.x{color:var(--apt-a);color:nonsense}'))
        self.assertIn('local_consumer_path', kinds(invalid_override))

    def test_conditions_layers_and_selector_overlap_are_not_collapsed(self):
        result = analyze(source(':root{--apt-a:red}@media screen{:root{--apt-a:blue}}'
                                '@supports (color:red){.x{color:var(--apt-a)}}'
                                '@layer alpha{.x{color:var(--apt-a)}}'
                                '.x:hover{--apt-a:green}'))
        own = [d for d in result['declarations'] if d['property'] == '--apt-a']
        self.assertTrue(all(d['shadowed_by'] is None for d in own))
        self.assertIn('potential_shadowing', kinds(result))
        self.assertTrue(any(d['layers'] == ['@layer alpha'] for d in result['declarations']))
        self.assertTrue(any(d['conditions'] == ['@media screen'] for d in own))

    def test_anonymous_layers_are_distinct(self):
        result = analyze(source('@layer{:root{--apt-a:red}}@layer{:root{--apt-a:blue}}.x{color:var(--apt-a)}'))
        self.assertTrue(all(d['shadowed_by'] is None for d in result['declarations']))

    def test_native_sink_without_local_consumer(self):
        result = analyze(source(':root{--apt-a:red;--b3-theme-primary:var(--apt-a)}'))
        self.assertIn('external_mapping', kinds(result))
        self.assertNotIn('orphan_candidate', kinds(result))
        self.assertNotIn('local_consumer_path', kinds(result))

    def test_unknown_native_prefix_does_not_become_a_known_sink(self):
        result = analyze(source(':root{--apt-a:red;--b3-made-up:var(--apt-a)}'))
        self.assertNotIn('external_mapping', kinds(result))
        self.assertIn('orphan_candidate', kinds(result))
        self.assertFalse(result['completeness']['native_profile_complete'])
        self.assertFalse(token(result)['completeness']['native_profile_complete'])
        orphan = next(f for f in token(result)['findings'] if f['kind'] == 'orphan_candidate')
        self.assertEqual(orphan['confidence'], 'limited_static_evidence')

    def test_host_variable_reference_has_explicit_external_uncertainty(self):
        result = analyze(source(':root{--apt-a:var(--b3-theme-primary)}.x{color:var(--apt-a)}'))
        self.assertEqual(result['references'][0]['resolution'], 'external_definition_unverified')

    def test_unsupported_constructs_complete_with_limitations(self):
        for css in ['@import "https://example.invalid/theme.css";:root{--apt-a:red}',
                    '@property --apt-a {syntax:"<color>";initial-value:red}',
                    ':root{--apt-a:red}.x{color:var()}',
                    ':root{--apt-a:red}.x{color:var(',
                    ':root{--apt-a:red}.x{& .y{color:var(--apt-a)}}']:
            with self.subTest(css=css):
                result = analyze(source(css))
                self.assertSchema(result)
                self.assertEqual(result['completeness']['status'], 'completed_with_limitations')
                self.assertTrue(result['diagnostics'])
                self.assertNotIn('incomplete_analysis', kinds(result))

    def test_comments_and_strings_are_not_references(self):
        result = analyze(source(':root{--apt-a:red}/*var(--apt-a)*/.x{content:"var(--apt-a)"}'))
        self.assertEqual(result['summary']['var_occurrences'], 0)

    def test_declared_alias_mismatch_is_visible(self):
        result = analyze(source(':root{--apt-a:red;--apt-siyuan-link:blue}', aliases={'link': 'a'}))
        self.assertEqual(result['aliases'][0]['status'], 'mapping_unverified')
        self.assertEqual(result['diagnostics'][0]['kind'], 'unresolved_mapping')

    def test_local_and_catalog_analysis_agree_except_raw_provenance(self):
        original = fixture()
        local, embedded = analyze(original), analyze(from_document(document(original)))
        self.assertEqual(local['_id'], embedded['_id'])
        self.assertEqual({k: v for k, v in local.items() if k != 'source_evidence'},
                         {k: v for k, v in embedded.items() if k != 'source_evidence'})
        self.assertTrue(local['source_evidence']['original_tokens_hash_verified'])
        self.assertFalse(embedded['source_evidence']['original_tokens_hash_verified'])
        reordered = document(original)
        reordered['tokens'] = json.loads(canonical(reordered['tokens']))
        self.assertEqual(embedded, analyze(from_document(reordered)))

    def test_catalog_rejects_identity_and_embedded_hash_drift(self):
        original = document(fixture())
        bad = copy.deepcopy(original)
        bad['theme']['generation'] = 'gen-one'
        with self.assertRaisesRegex(ValueError, 'identity'):
            from_document(bad)
        bad = copy.deepcopy(original)
        bad['stylesheets'][0]['content'] += '\n'
        with self.assertRaisesRegex(ValueError, 'hash mismatch'):
            from_document(bad)

    def test_revisions_preserve_history_and_normalize_token_formatting(self):
        original = source(':root{--apt-a:red}.x{color:var(--apt-a)}')
        changed = source(':root{--apt-a:blue}.x{color:var(--apt-a)}')
        self.assertNotEqual(analyze(original)['_id'], analyze(changed)['_id'])
        self.assertEqual(freshness(analyze(original), original), 'current')
        self.assertEqual(freshness(analyze(original), changed), 'stale')
        other = AnalysisInput('other:Example:siyuan', {'generation': 'other', 'name': 'Example', 'target': 'siyuan'},
                              original.tokens, original.stylesheets)
        self.assertEqual(freshness(analyze(original), other), 'stale')
        baseline = analyze(original)
        with patch('apt_theme.utilization.core.__version__', 'test-analyzer-version'):
            self.assertNotEqual(baseline['_id'], analyze(original)['_id'])
            self.assertEqual(freshness(baseline, original), 'stale')
        profile = resource('siyuan-profile.json')
        profile['version'] = 'modified-profile'
        with patch('apt_theme.utilization.core.resource', return_value=profile):
            self.assertNotEqual(baseline['_id'], analyze(original)['_id'])
            self.assertEqual(freshness(baseline, original), 'stale')
        with tempfile.TemporaryDirectory() as directory:
            css, tokens = Path(directory) / 'theme.css', Path(directory) / 'tokens.json'
            css.write_bytes(original.stylesheets[0][1])
            tokens.write_text(json.dumps(original.tokens))
            first = analyze(load_files(css, tokens, original.artifact_id))
            tokens.write_text(json.dumps(original.tokens, indent=4))
            second = analyze(load_files(css, tokens, original.artifact_id))
            self.assertEqual(first['_id'], second['_id'])
            self.assertNotEqual(first['source_evidence'], second['source_evidence'])

    def test_mongo_adapter_is_idempotent_and_writes_only_derived_collection(self):
        collection = Collection()
        client = {'chromatic_atlas': {'theme_utilization': collection}}
        result = analyze(fixture())
        self.assertTrue(write_result(client, result)['verified'])
        write_result(client, analyze(from_document(document(fixture()))))
        self.assertEqual(len(collection.records), 1)
        changed = copy.deepcopy(result)
        changed['_id'] = 'f' * 64
        write_result(client, changed)
        self.assertEqual(len(collection.records), 2)

    def test_database_errors_never_expose_connection_details(self):
        class Broken:
            def __getitem__(self, key):
                raise RuntimeError('mongodb://username:secret@example.invalid')
        for call in (lambda: read_source(Broken(), ARTIFACT), lambda: write_result(Broken(), analyze(fixture()))):
            with self.assertRaises(CatalogError) as error:
                call()
            self.assertNotIn('secret', str(error.exception))

    def test_fresh_report_destination_and_source_guards(self):
        result = analyze(fixture())
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(ValueError, 'outside'):
                write_reports(result, root / 'source/reports', protected_paths=[root / 'source'])
            destination = root / 'reports'
            write_reports(result, destination, 'primary')
            self.assertSchema(json.loads((destination / 'analysis.json').read_text()))
            with self.assertRaises(FileExistsError):
                write_reports(result, destination)

    def test_cli_json_drilldown_and_no_database_import_for_files(self):
        stdout, stderr = io.StringIO(), io.StringIO()
        with patch('apt_theme.utilization.mongo.connect', side_effect=AssertionError('database touched')):
            with redirect_stdout(stdout), redirect_stderr(stderr):
                code = main(['--css', str(FIXTURE / 'theme.css'), '--tokens', str(FIXTURE / 'apt-clojure-siyuan-tokens.json'),
                             '--artifact-id', ARTIFACT, '--token', 'primary', '--json'])
        self.assertEqual(code, 0)
        envelope = json.loads(stdout.getvalue())
        self.assertEqual(envelope['data']['selected_token']['name'], 'primary')
        self.assertEqual(stderr.getvalue(), '')

    def test_cli_database_failure_preserves_local_reports(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'reports'
            stdout, stderr = io.StringIO(), io.StringIO()
            with patch('apt_theme.utilization.mongo.connect', side_effect=CatalogError('Connection failed')):
                with redirect_stdout(stdout), redirect_stderr(stderr):
                    code = main(['--css', str(FIXTURE / 'theme.css'), '--tokens', str(FIXTURE / 'apt-clojure-siyuan-tokens.json'),
                                 '--artifact-id', ARTIFACT, '--output', str(output), '--write-mongo', '--json'])
            self.assertEqual(code, 1)
            self.assertTrue(json.loads(stdout.getvalue())['data']['local_reports_written'])
            self.assertTrue((output / 'analysis.json').exists())

    def test_cli_invalid_token_is_processing_failure_and_bad_args_are_two(self):
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(main(['--css', str(FIXTURE / 'theme.css'), '--tokens', str(FIXTURE / 'apt-clojure-siyuan-tokens.json'),
                                   '--token', 'missing', '--json']), 1)
            with self.assertRaises(SystemExit) as error:
                main(['--css', str(FIXTURE / 'theme.css')])
        self.assertEqual(error.exception.code, 2)

    def test_run_uses_authoritative_versioned_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            run = Path(directory) / 'gen-two/apt-Clojure'
            target = run / 'siyuan'
            target.mkdir(parents=True)
            raw = fixture()
            (target / 'actual.css').write_bytes(raw.stylesheets[0][1])
            (target / 'actual.json').write_bytes(canonical(raw.tokens))
            manifest = {'schema': 'aptlantis.artifact-manifest.v2', 'target': 'siyuan', 'theme_identity': {'version': 1},
                        'files': [{'file': filename, 'logical_name': logical, 'sha256': digest((target / filename).read_bytes())}
                                  for filename, logical in [('actual.css', 'theme.css'), ('actual.json', 'tokens.json')]]}
            (target / 'inventory.json').write_text(json.dumps(manifest))
            (run / 'run.json').write_text(json.dumps({'theme_identity': {'version': 1},
                                                     'artifact_manifests': {'siyuan': 'siyuan/inventory.json'}}))
            result = analyze(load_run(run))
            self.assertEqual(result['summary']['semantic_tokens'], 62)
            (target / 'actual.css').write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError, 'hash mismatch'):
                load_run(run)


if __name__ == '__main__':
    unittest.main()
