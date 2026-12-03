"""Occurrence-level CSS evidence. Reachability is never runtime/cascade proof."""
from collections import defaultdict, deque
from importlib.resources import files
import json

import tinycss2

from . import __version__
from .inputs import canonical, digest, validate
from .limitations import (annotate_paths, completeness, document_limitations, finding_limits,
                          for_token, scope, variables_in)


def resource(name):
    return json.loads(files(__package__).joinpath('data', name).read_text(encoding='utf-8'))


def context(declaration):
    return (declaration['selector'], tuple(declaration['conditions']), tuple(declaration['layers']))


class Inventory:
    def __init__(self):
        self.declarations, self.references, self.diagnostics = [], [], []

    def location(self, node, filename):
        return {'file': filename, 'line': node.source_line, 'column': node.source_column}

    def issue(self, code, node, filename, message, *, declarations=(), variables=(),
              artifact_wide=False, affects_graph=True):
        self.diagnostics.append({'id': f'i{len(self.diagnostics)}', 'kind': code,
                                 'location': self.location(node, filename), 'message': message,
                                 'scope': scope(declarations, variables, artifact_wide),
                                 'affects_static_graph': affects_graph})

    def values(self, values, declaration, filename, fallback=False, parent=None):
        for node in values:
            if node.type == 'error':
                self.issue('parse_error', node, filename, node.message,
                           declarations=[declaration['id']], variables=variables_in(values))
            elif node.type == 'function' and node.lower_name == 'var':
                arguments = node.arguments
                comma = next((i for i, t in enumerate(arguments)
                              if t.type == 'literal' and t.value == ','), None)
                head = arguments if comma is None else arguments[:comma]
                head = [t for t in head if t.type not in ('whitespace', 'comment')]
                if len(head) != 1 or head[0].type != 'ident' or not head[0].value.startswith('--') or head[0].value == '--':
                    self.issue('invalid_var', node, filename, 'var() needs one custom-property name before its fallback',
                               declarations=[declaration['id']], variables=variables_in(arguments))
                    continue
                reference = {'id': f'r{len(self.references)}', 'declaration': declaration['id'],
                             'variable': head[0].value, 'branch': 'fallback' if fallback else 'primary',
                             'parent_reference': parent, 'has_fallback': comma is not None,
                             'fallback_text': tinycss2.serialize(arguments[comma+1:]) if comma is not None else None,
                             'location': self.location(node, filename)}
                self.references.append(reference)
                if comma is not None:
                    self.values(arguments[comma+1:], declaration, filename, True, reference['id'])
            elif node.type == 'function':
                self.values(node.arguments, declaration, filename, fallback, parent)
            elif hasattr(node, 'content'):
                self.values(node.content, declaration, filename, fallback, parent)

    def walk(self, nodes, filename, selector=None, conditions=(), layers=()):
        for node in nodes:
            if node.type in ('comment', 'whitespace'):
                continue
            if node.type == 'error':
                self.issue('parse_error', node, filename, node.message, artifact_wide=True)
            elif node.type == 'qualified-rule':
                own_selector = tinycss2.serialize(node.prelude).strip()
                start = len(self.declarations)
                if selector is not None:
                    own_selector = selector + ' >> ' + own_selector
                self.walk(tinycss2.parse_blocks_contents(node.content), filename,
                          own_selector, conditions, layers)
                if selector is not None:
                    self.issue('unsupported_nesting', node, filename,
                               'Nested selector retained; selector expansion and scope are unverified',
                               declarations=[d['id'] for d in self.declarations[start:]], affects_graph=False)
            elif node.type == 'declaration':
                if selector is None:
                    self.issue('unscoped_declaration', node, filename, 'Declaration outside a style rule', variables=variables_in([node]))
                    continue
                declaration = {'id': f'd{len(self.declarations)}',
                               'property': node.name if node.name.startswith('--') else node.lower_name,
                               'value': tinycss2.serialize(node.value), 'selector': selector,
                               'conditions': list(conditions), 'layers': list(layers),
                               'important': node.important, 'order': len(self.declarations),
                               'location': self.location(node, filename), 'shadowed_by': None}
                self.declarations.append(declaration)
                self.values(node.value, declaration, filename)
            elif node.type == 'at-rule':
                name = node.lower_at_keyword
                header = '@' + name + ' ' + tinycss2.serialize(node.prelude).strip()
                if name == 'import':
                    self.issue('unresolved_import', node, filename, 'External/imported CSS was not loaded', artifact_wide=True)
                elif name in ('charset', 'layer') and node.content is None:
                    continue
                elif name in ('media', 'supports', 'container', 'layer') and node.content is not None:
                    # Anonymous layers must not collapse into the same cascade context.
                    layer = header if tinycss2.serialize(node.prelude).strip() else f'{header}at {filename}:{node.source_line}:{node.source_column}'
                    self.walk(tinycss2.parse_blocks_contents(node.content), filename, selector,
                              conditions if name == 'layer' else (*conditions, header),
                              (*layers, layer) if name == 'layer' else layers)
                else:
                    self.issue('unsupported_at_rule', node, filename,
                               f'{header}: contents excluded from utilization claims', variables=variables_in([node]))

    def parse(self, name, content):
        nodes, _ = tinycss2.parse_stylesheet_bytes(content)
        self.walk(nodes, name)


def shadowing(declarations):
    groups = defaultdict(list)
    for declaration in declarations:
        groups[(*context(declaration), declaration['property'])].append(declaration)
    for group in groups.values():
        winner = max(group, key=lambda d: (d['important'], d['order']))
        for declaration in group:
            if declaration is not winner:
                declaration['shadowed_by'] = winner['id']


def components(nodes, adjacency):
    """Iterative strongly connected components; no recursion-depth limitation."""
    visited, order = set(), []
    for start in nodes:
        if start in visited:
            continue
        visited.add(start)
        stack = [(start, iter(adjacency.get(start, ())))]
        while stack:
            node, children = stack[-1]
            child = next(children, None)
            if child is None:
                order.append(node)
                stack.pop()
            elif child not in visited:
                visited.add(child)
                stack.append((child, iter(adjacency.get(child, ()))))
    reverse = defaultdict(list)
    for source, destinations in adjacency.items():
        for destination in destinations:
            reverse[destination].append(source)
    visited = set()
    result = []
    for start in reversed(order):
        if start in visited:
            continue
        visited.add(start)
        group, stack = [], [start]
        while stack:
            node = stack.pop()
            group.append(node)
            for child in reverse.get(node, ()):
                if child not in visited:
                    visited.add(child)
                    stack.append(child)
        if len(group) > 1 or start in adjacency.get(start, ()):
            result.append(sorted(group, key=lambda key: int(key[1:])))
    return result


def analyze(source):
    validate(source)
    # Canonical hashing must also imply stable output when JSON object keys move.
    data = json.loads(canonical(source.tokens))
    profile = resource('siyuan-profile.json')
    native = set(profile['native_variables'])
    inventory = Inventory()
    for name, content in source.stylesheets:
        inventory.parse(name, content)
    declarations, references = inventory.declarations, inventory.references
    shadowing(declarations)
    by_id = {d['id']: d for d in declarations}
    definitions, all_definitions, direct = defaultdict(list), defaultdict(list), defaultdict(list)
    for declaration in declarations:
        if declaration['property'].startswith('--'):
            all_definitions[declaration['property']].append(declaration)
            if declaration['shadowed_by'] is None:
                definitions[declaration['property']].append(declaration)
    edges, adjacency, outgoing = [], defaultdict(list), defaultdict(list)
    for reference in references:
        direct[reference['variable']].append(reference['id'])
        destination = by_id[reference['declaration']]
        candidates = definitions.get(reference['variable'], [])
        reference['resolution'] = ('defined_in_input' if candidates else
                                   'external_definition_unverified' if reference['variable'] in native else
                                   'not_defined_in_input')
        # Custom-property ordering is known without property-specific value validation.
        # Ordinary properties can have invalid later values, so retain their candidate consumers.
        if destination['shadowed_by'] is not None and destination['property'].startswith('--'):
            continue
        for candidate in candidates:
            edge = {'id': f'e{len(edges)}', 'source': candidate['id'], 'destination': destination['id'],
                    'reference': reference['id'], 'branch': reference['branch'],
                    'scope': 'same_context' if context(candidate) == context(destination) else 'unverified'}
            edges.append(edge)
            outgoing[candidate['id']].append(edge)
            adjacency[candidate['id']].append(destination['id'])
    cycles = [{'declarations': group,
               'scope': 'same_context' if len({context(by_id[key]) for key in group}) == 1 else 'unverified'}
              for group in components(by_id, adjacency)]
    aliases = []
    mapping = data.get('siyuan', {}).get('aliases', {})
    for alias, name in mapping.items():
        variable = '--apt-siyuan-' + alias.replace('_', '-')
        expected = '--apt-' + name.replace('_', '-')
        own = all_definitions.get(variable, [])
        own_ids = {d['id'] for d in own}
        matching = [r['id'] for r in references if r['declaration'] in own_ids and r['variable'] == expected]
        status = ('missing_token' if name not in data['tokens'] else
                  'missing_declaration' if not own else 'reference_found' if matching else 'mapping_unverified')
        pointer = '/siyuan/aliases/' + alias.replace('~', '~0').replace('/', '~1')
        aliases.append({'name': alias, 'token': name, 'variable': variable, 'expected_variable': expected,
                        'json_pointer': pointer, 'token_exists': name in data['tokens'],
                        'definitions': [d['id'] for d in own], 'matching_references': matching, 'status': status})
        if status != 'reference_found':
            inventory.diagnostics.append({'id': f'i{len(inventory.diagnostics)}', 'kind': 'unresolved_mapping',
                'location': None, 'file': source.tokens_filename, 'json_pointer': pointer,
                'message': f'{pointer}: {status}', 'scope': scope([d['id'] for d in own], [variable, expected]),
                'affects_static_graph': False})
    limitations = document_limitations(inventory.diagnostics, declarations, references, edges, native)
    tokens = []
    for name, value in data['tokens'].items():
        variable = '--apt-' + name.replace('_', '-')
        roots = definitions.get(variable, [])
        paths, seen, reached, queue = [], set(), set(), deque()
        for root in roots:
            state = (root['id'], False)
            seen.add(state)
            queue.append((root['id'], False, [root['id']], []))
        # One shortest witness per endpoint and fallback state, with full edges retained.
        while queue:
            current, fallback, path, reference_path = queue.popleft()
            reached.add(current)
            declaration = by_id[current]
            endpoint = ('native' if declaration['property'] in native else
                        'local' if not declaration['property'].startswith('--') else None)
            if endpoint:
                paths.append({'kind': endpoint, 'declarations': path, 'references': reference_path,
                              'uses_fallback': fallback, 'certainty': 'static_candidate'})
            for edge in outgoing.get(current, ()):
                uses_fallback = fallback or edge['branch'] == 'fallback'
                state = (edge['destination'], uses_fallback)
                if state not in seen:
                    seen.add(state)
                    queue.append((edge['destination'], uses_fallback,
                                  path + [edge['destination']], reference_path + [edge['reference']]))
        own = all_definitions.get(variable, [])
        relevant_variables = {by_id[key]['property'] for key in reached} | {variable}
        relevant_variables.update(r['variable'] for r in references if r['declaration'] in reached)
        unverified_cycle = any(c['scope'] == 'unverified' and reached.intersection(c['declarations']) for c in cycles)
        external_references = any(r['declaration'] in reached and r['resolution'] == 'external_definition_unverified'
                                  for r in references)
        token_limitations = for_token(limitations, reached | {d['id'] for d in own}, relevant_variables,
                                      paths, external_references, unverified_cycle)
        annotate_paths(paths, token_limitations)
        findings = []

        def finding(kind, message, evidence, extra_limitations=()):
            affected = ([item for path in paths if path['kind'] == 'local' for item in path['limitation_ids']]
                        if kind == 'local_consumer_path' else finding_limits(kind, token_limitations))
            ids = sorted(set(affected) | set(extra_limitations))
            findings.append({'kind': kind, 'message': message, 'evidence': evidence,
                             'confidence': 'limited_static_evidence' if ids else 'static_evidence',
                             'limitation_ids': ids})
        if not own:
            finding('missing_definition', 'Semantic variable is not declared in the supplied CSS',
                    ['/tokens/' + name.replace('~', '~0').replace('/', '~1')])
        if not direct.get(variable):
            finding('no_direct_reference', 'No syntactic var() reference; this alone does not establish unused status',
                    [d['id'] for d in own])
        for kind, label in [('local', 'local_consumer_path'), ('native', 'external_mapping')]:
            selected = [p['declarations'][-1] for p in paths if p['kind'] == kind]
            if selected:
                finding(label, 'Static candidate paths; selector matches, cascade and runtime consumption are unverified',
                        sorted(set(selected)))
        if own and not paths:
            finding('orphan_candidate', 'No known path to a supplied CSS property or recognized native variable',
                    [d['id'] for d in own])
        missing = [r['id'] for r in references if r['declaration'] in reached and r['resolution'] != 'defined_in_input']
        if missing:
            finding('unresolved_reference', 'A reachable declaration references a variable not defined in the input', missing)
        for cycle in cycles:
            if reached.intersection(cycle['declarations']):
                finding('cycle', 'Dependency cycle; ' + cycle['scope'] + ' scope, no computed-style assertion',
                        cycle['declarations'], ['l-cascade'] if cycle['scope'] == 'unverified' else [])
        conflicts = [d['id'] for key in sorted(relevant_variables) for d in all_definitions.get(key, [])
                     if d['shadowed_by'] or len({context(v) for v in definitions.get(key, [])}) > 1]
        conflicts.extend(key for key in reached if by_id[key]['shadowed_by'])
        if conflicts:
            finding('potential_shadowing', 'Inspect declaration shadowed_by links; different selectors/conditions have unverified overlap',
                    sorted(set(conflicts)))
        tokens.append({'name': name, 'variable': variable, 'value': value,
                       'json_pointer': '/tokens/' + name.replace('~', '~0').replace('/', '~1'),
                       'definitions': [d['id'] for d in own],
                       'direct_references': direct.get(variable, []), 'consumer_paths': paths,
                       'findings': findings, 'limitations': token_limitations,
                       'completeness': completeness(token_limitations), 'runtime_verified': None})
    profile_hash = digest(canonical(profile))
    fingerprint = source.fingerprint()
    revision = digest(canonical({'artifact_id': source.artifact_id, 'input': fingerprint,
                                'analyzer': __version__, 'parser': tinycss2.__version__, 'profile': profile_hash}))
    return {'_id': revision, 'schema_version': '2.0.0',
            'artifact': {'id': source.artifact_id, **source.theme,
                         'theme_identity': data.get('theme_identity')},
            'analyzer': {'version': __version__, 'parser': 'tinycss2', 'parser_version': tinycss2.__version__,
                         'profile_version': profile['version'], 'profile_sha256': profile_hash},
            'input_fingerprint': fingerprint, 'source_hashes': source.hashes(),
            'source_evidence': {'tokens_filename': source.tokens_filename,
                                'original_tokens_sha256': source.original_tokens_sha256,
                                'original_tokens_hash_verified': source.original_tokens_hash_verified},
            'completeness': completeness(limitations), 'limitations': limitations,
            'summary': {'semantic_tokens': len(tokens),
                        'unique_colors': len({t['value']['hex'].upper() for t in tokens}),
                        'defined_tokens': sum(bool(t['definitions']) for t in tokens),
                        'directly_referenced_tokens': sum(bool(t['direct_references']) for t in tokens),
                        'without_direct_reference': sum(not t['direct_references'] for t in tokens),
                        'local_consumer_candidate_tokens': sum(any(p['kind'] == 'local' for p in t['consumer_paths']) for t in tokens),
                        'external_mapping_tokens': sum(any(p['kind'] == 'native' for p in t['consumer_paths']) for t in tokens),
                        'orphan_candidate_tokens': sum(any(f['kind'] == 'orphan_candidate' for f in t['findings']) for t in tokens),
                        'declarations': len(declarations), 'var_occurrences': len(references),
                        'unresolved_references': sum(r['resolution'] != 'defined_in_input' for r in references),
                        'runtime_verified_tokens': None},
            'tokens': tokens, 'aliases': aliases, 'declarations': declarations,
            'references': references, 'edges': edges, 'cycles': cycles,
            'diagnostics': inventory.diagnostics, 'runtime': {'status': 'not_tested', 'verified_count': None}}
