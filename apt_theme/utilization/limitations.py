"""Separate evidence gaps from findings and apply them only where relevant."""


def variables_in(nodes):
    """Conservatively inventory custom-property identifiers in an unsupported AST."""
    pending = list(nodes)
    variables = set()
    while pending:
        node = pending.pop()
        if node.type == 'ident' and node.value.startswith('--'):
            variables.add(node.value)
        if node.type == 'declaration' and node.name.startswith('--'):
            variables.add(node.name)
        for field in ('prelude', 'content', 'arguments', 'value'):
            children = getattr(node, field, None)
            if isinstance(children, list):
                pending.extend(children)
    return sorted(variables)


def scope(declarations=(), variables=(), artifact_wide=False):
    return {'declarations': sorted(set(declarations)), 'variables': sorted(set(variables)),
            'artifact_wide': artifact_wide}


def completeness(limitations):
    return {'status': 'completed_with_limitations' if limitations else 'completed',
            'static_graph_complete': not any('static_graph' in item['affects'] for item in limitations),
            'native_profile_complete': not any('native_profile' in item['affects'] for item in limitations),
            'runtime_status': 'not_tested'}


def document_limitations(diagnostics, declarations, references, edges, native):
    limitations = [{'id': 'l-runtime', 'kind': 'runtime_not_tested',
                    'message': 'DOM matches and applied styles have not been verified in SiYuan',
                    'affects': ['runtime_verification'], 'scope': scope(artifact_wide=True), 'evidence': []}]
    if any(edge['scope'] == 'unverified' for edge in edges):
        limitations.append({'id': 'l-cascade', 'kind': 'cascade_unverified',
                            'message': 'Cross-context inheritance, selector overlap and fallback activation are unverified',
                            'affects': ['runtime_verification', 'cycle_scope'],
                            'scope': scope(artifact_wide=True), 'evidence': []})
    if any(d['property'] in native for d in declarations) or any(r['resolution'] == 'external_definition_unverified' for r in references):
        limitations.append({'id': 'l-native-runtime', 'kind': 'native_application_evidence_missing',
                            'message': 'The native variable profile identifies slots; external application consumption is unverified',
                            'affects': ['runtime_verification'], 'scope': scope(artifact_wide=True), 'evidence': []})
    for diagnostic in diagnostics:
        kind = diagnostic['kind']
        affects = []
        if diagnostic['affects_static_graph']:
            affects.extend(['static_graph', 'absence_claims', 'reference_resolution'])
        if kind in ('unsupported_nesting', 'invalid_var', 'parse_error'):
            affects.append('consumer_paths')
        if kind == 'unresolved_mapping':
            affects.append('declared_mapping')
        limitations.append({'id': 'l-' + diagnostic['id'], 'kind': kind,
                            'message': diagnostic['message'], 'scope': diagnostic['scope'],
                            'affects': affects, 'evidence': [diagnostic['id']]})
    encountered = {d['property'] for d in declarations} | {r['variable'] for r in references}
    for diagnostic in diagnostics:
        encountered.update(diagnostic['scope']['variables'])
    unknown = sorted(name for name in encountered if name.startswith('--b3-') and name not in native)
    if unknown:
        limitations.append({'id': 'l-native-profile', 'kind': 'native_profile_incomplete',
                            'message': 'Encountered native-like variables are outside the versioned profile',
                            'affects': ['native_profile', 'absence_claims'], 'scope': scope(variables=unknown),
                            'evidence': [d['id'] for d in declarations if d['property'] in unknown]
                                        + [r['id'] for r in references if r['variable'] in unknown]})
    return limitations


def applies(item, declarations, variables):
    where = item['scope']
    return (where['artifact_wide'] or bool(set(where['declarations']).intersection(declarations))
            or bool(set(where['variables']).intersection(variables)))


def for_token(limitations, reached, relevant_variables, paths, external_references, unverified_cycle):
    selected = []
    for item in limitations:
        if item['id'] == 'l-runtime':
            affected = bool(paths)
        elif item['id'] == 'l-native-runtime':
            affected = any(p['kind'] == 'native' for p in paths) or external_references
        elif item['id'] == 'l-cascade':
            affected = bool(paths) or unverified_cycle
        else:
            affected = applies(item, reached, relevant_variables)
        if affected:
            selected.append(item)
    return selected


def finding_limits(kind, limitations):
    dimension = {'missing_definition': 'absence_claims', 'no_direct_reference': 'absence_claims',
                 'orphan_candidate': 'absence_claims', 'unresolved_reference': 'reference_resolution',
                 'local_consumer_path': 'consumer_paths', 'cycle': 'static_graph',
                 'potential_shadowing': 'consumer_paths'}.get(kind)
    return [item['id'] for item in limitations if dimension in item['affects']] if dimension else []


def annotate_paths(paths, limitations):
    for path in paths:
        ids = [item['id'] for item in limitations if 'consumer_paths' in item['affects']
               and applies(item, set(path['declarations']), set())]
        path['limitation_ids'] = ids
        path['confidence'] = 'limited_static_evidence' if ids else 'static_evidence'
