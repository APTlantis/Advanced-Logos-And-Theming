"""Structural palette bindings from the generated component stylesheets."""

from collections import defaultdict

from .utilization.core import Inventory


def css_bindings(sheets, tokens, *, host_prefixes=(), host_properties=()):
    inventory = Inventory()
    for name, css in sheets.items():
        inventory.parse(name, css.encode('utf-8'))

    endpoints = {'--apt-' + key.replace('_', '-'): key for key in tokens}
    references = defaultdict(list)
    for reference in inventory.references:
        references[reference['declaration']].append(reference['variable'])
    definitions = defaultdict(set)
    for declaration in inventory.declarations:
        if declaration['property'].startswith('--'):
            definitions[declaration['property']].update(references[declaration['id']])

    def reach(names):
        pending, visited, found = list(names), set(), set()
        while pending:
            name = pending.pop()
            if name in visited:
                continue
            visited.add(name)
            if name in endpoints:
                found.add(endpoints[name])
            pending.extend(definitions.get(name, ()))
        return sorted(found)

    used, exported = set(), set()
    bindings, aliases = [], []
    for declaration in inventory.declarations:
        prop = declaration['property']
        names = list(dict.fromkeys(references[declaration['id']]))
        host = prop.startswith(host_prefixes) or prop in host_properties
        custom = prop.startswith('--')
        if not names and not host and (custom or prop not in ('color', 'background', 'background-color',
                                                               'fill', 'stroke', 'accent-color', 'caret-color')):
            continue
        candidates = reach(names)
        record = {'file': declaration['location']['file'], 'selector': declaration['selector'],
                  'property': prop, 'value': declaration['value'].strip(), 'variables': names,
                  'candidate_tokens': candidates}
        if declaration['conditions']:
            record['conditions'] = declaration['conditions']
        if declaration['layers']:
            record['layers'] = declaration['layers']
        if custom:
            aliases.append(record)
            if host:
                record['host_property'] = True
                exported.update(candidates)
        else:
            bindings.append(record)
            used.update(candidates)

    return {'schema': 'aptlantis.css-component-bindings.v1', 'bindings': bindings, 'aliases': aliases,
            'not_referenced_by_stylesheet': sorted(tokens.keys() - used - exported),
            'host_properties_only': sorted(exported - used),
            'unresolved_variables': sorted({entry['variable'] for entry in inventory.references} - definitions.keys()),
            'diagnostics': inventory.diagnostics,
            'scope': 'Static declaration candidates. Browser cascade, host consumption and inherited values require runtime evidence.'}
