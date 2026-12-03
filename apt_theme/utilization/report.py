"""Portable reports with concrete, auditable token paths."""
import json
from pathlib import Path


def select_token(result, name):
    for token in result['tokens']:
        if name in (token['name'], token['variable']):
            return token
    raise ValueError('Selected token was not found')


def readable(result, token_name=None):
    tokens = [select_token(result, token_name)] if token_name else result['tokens']
    declarations = {d['id']: d for d in result['declarations']}
    lines = ['# SiYuan token utilization', '',
             f"Artifact: {result['artifact']['id'] or 'local files (unidentified)'}",
             f"Revision: {result['_id']}",
             f"Analysis: {result['completeness']['status']}; runtime: not tested",
             f"Static graph complete: {result['completeness']['static_graph_complete']}; "
             f"native profile complete for encountered variables: {result['completeness']['native_profile_complete']}", '',
             'Reference paths show static candidates. Selector matches, effective cascade,',
             'fallback activation and native application consumption remain unverified.', '',
             '## Inventory', '']
    lines.extend(f'- {key}: {value if value is not None else "unmeasured"}'
                 for key, value in result['summary'].items())
    for token in tokens:
        lines.extend(['', f"## {token['name']} ({token['variable']})", '',
                      f"Color: {token['value']['hex']}; declarations: {len(token['definitions'])}; "
                      f"direct var() occurrences: {len(token['direct_references'])}"])
        lines.append(f"Completeness: {token['completeness']['status']}; "
                     f"static graph: {token['completeness']['static_graph_complete']}; "
                     f"native profile: {token['completeness']['native_profile_complete']}")
        for finding in token['findings']:
            lines.append(f"- {finding['kind']} [{finding['confidence']}]: {finding['message']} "
                         f"[evidence: {', '.join(finding['evidence']) or 'none'}; "
                         f"limitations: {', '.join(finding['limitation_ids']) or 'none'}]")
        lines.append('Token limitations: ' + ('none' if not token['limitations'] else ''))
        for limitation in token['limitations']:
            lines.append(f"- {limitation['id']} {limitation['kind']}: {limitation['message']}")
        for path in token['consumer_paths']:
            chain = []
            for key in path['declarations']:
                d = declarations[key]
                loc = d['location']
                chain.append(f"{key} {d['property']} ({loc['file']}:{loc['line']}:{loc['column']})")
            suffix = ' [includes fallback branch]' if path['uses_fallback'] else ''
            lines.append(f"- {path['kind']} candidate{suffix} [{path['confidence']}]: " + ' -> '.join(chain))
    if result['limitations']:
        lines.extend(['', '## Analysis limitations', ''])
        for limitation in result['limitations']:
            lines.append(f"- {limitation['id']} {limitation['kind']}: {limitation['message']}")
    if result['diagnostics']:
        lines.extend(['', '## Parser and mapping diagnostics', ''])
        for diagnostic in result['diagnostics']:
            loc = diagnostic['location']
            address = f"{loc['file']}:{loc['line']}:{loc['column']}" if loc else diagnostic['file'] + diagnostic['json_pointer']
            lines.append(f"- {diagnostic['id']} {diagnostic['kind']}: {diagnostic['message']} "
                         f"({address})")
    return '\n'.join(lines) + '\n'


def write_reports(result, directory, token_name=None, protected_paths=()):
    directory = Path(directory).resolve()
    # A fresh destination must also stay outside the selected artifact/run.
    if any(directory == Path(p).resolve() or directory.is_relative_to(Path(p).resolve())
           for p in protected_paths):
        raise ValueError('Reports must be outside the selected artifact/run')
    directory.mkdir(parents=True, exist_ok=False)
    (directory / 'analysis.json').write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    (directory / 'report.md').write_text(readable(result, token_name), encoding='utf-8')

