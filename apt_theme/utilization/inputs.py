"""Normalize selected files/catalog records without changing their sources."""
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path


def canonical(value):
    """UTF-8, sorted keys, compact separators, Unicode retained, no NaN."""
    return json.dumps(value, sort_keys=True, separators=(',', ':'),
                      ensure_ascii=False, allow_nan=False).encode('utf-8')


def digest(value):
    return hashlib.sha256(value).hexdigest()


@dataclass(frozen=True)
class AnalysisInput:
    artifact_id: str | None
    theme: dict
    tokens: dict
    stylesheets: tuple  # (portable filename, exact bytes), in cascade order
    tokens_filename: str = 'tokens.json'
    original_tokens_sha256: str | None = None
    original_tokens_hash_verified: bool = False

    def fingerprint(self):
        return digest(canonical(self.hashes()))

    def hashes(self):
        return {'tokens_canonical_sha256': digest(canonical(self.tokens)),
                'tokens_filename': self.tokens_filename,
                'stylesheets': [{'filename': name, 'sha256': digest(content)}
                                for name, content in self.stylesheets]}


def validate(source):
    data = source.tokens
    if not isinstance(data, dict) or data.get('target') != 'siyuan':
        raise ValueError('Expected SiYuan token JSON')
    tokens = data.get('tokens')
    if not isinstance(tokens, dict) or not tokens:
        raise ValueError('Expected a nonempty semantic tokens object')
    variables = set()
    for name, token in tokens.items():
        if not isinstance(name, str) or not name or not isinstance(token, dict):
            raise ValueError('Invalid semantic token')
        if not isinstance(token.get('hex'), str):
            raise ValueError('Semantic token needs a hex value')
        variable = '--apt-' + name.replace('_', '-')
        if variable in variables:
            raise ValueError('Semantic token variable names collide')
        variables.add(variable)
    names = [name for name, _ in source.stylesheets]
    if not names or len(set(names)) != len(names):
        raise ValueError('Expected uniquely named stylesheets')
    for name in names:
        if not isinstance(name, str) or Path(name).name != name or '/' in name or '\\' in name:
            raise ValueError('Stylesheet names must be portable basenames')
    if source.theme.get('target') != 'siyuan':
        raise ValueError('Expected SiYuan artifact identity')
    if source.artifact_id is not None and source.theme != identity(source.artifact_id):
        raise ValueError('Artifact ID and theme identity fields disagree')
    mapping = data.get('siyuan', {})
    if not isinstance(mapping, dict) or not isinstance(mapping.get('aliases', {}), dict):
        raise ValueError('Expected an object for SiYuan alias metadata')
    if any(not isinstance(k, str) or not isinstance(v, str) for k, v in mapping.get('aliases', {}).items()):
        raise ValueError('SiYuan alias names and token names must be strings')
    return source


def identity(artifact_id):
    if artifact_id is None:
        return {'name': None, 'target': 'siyuan', 'generation': None}
    parts = artifact_id.split(':')
    if len(parts) != 3 or not all(parts) or parts[2] != 'siyuan':
        raise ValueError('Artifact ID must be GENERATION:THEME:siyuan')
    return dict(zip(('generation', 'name', 'target'), parts))


def load_files(css, tokens, artifact_id=None):
    css, tokens = Path(css), Path(tokens)
    raw = tokens.read_bytes()
    return validate(AnalysisInput(artifact_id, identity(artifact_id),
                    json.loads(raw.decode('utf-8-sig')), ((css.name, css.read_bytes()),),
                    tokens.name, digest(raw), True))


def load_run(run, artifact_id=None):
    """Use the authoritative existing inventory; never guess versioned filenames."""
    from ..output_names import artifact_file
    run = Path(run)
    if artifact_id is None:
        if run.parent.name not in ('gen-one', 'gen-two'):
            raise ValueError('Use --artifact-id for a run outside a catalog generation directory')
        artifact_id = f'{run.parent.name}:{run.name}:siyuan'
    css = artifact_file(run, 'siyuan', 'theme.css', verify=True)
    tokens = artifact_file(run, 'siyuan', 'tokens.json', verify=True)
    return load_files(css, tokens, artifact_id)


def from_document(document):
    """Read embedded bytes, not obsolete absolute paths from the original host."""
    artifact_id = document.get('_id')
    if not isinstance(artifact_id, str):
        raise ValueError('Catalog artifact needs a string ID')
    theme = document.get('theme')
    if theme != identity(artifact_id):
        raise ValueError('Catalog artifact identity fields disagree')
    stylesheets = []
    for sheet in document.get('stylesheets', []):
        if sheet.get('encoding', 'utf-8').lower().replace('_', '-') != 'utf-8':
            raise ValueError('Only UTF-8 embedded catalog stylesheets are supported')
        content = sheet['content'].encode('utf-8')
        if sheet.get('sha256') and digest(content) != sheet['sha256']:
            raise ValueError('Embedded stylesheet hash mismatch')
        stylesheets.append((sheet['filename'], content))
    metadata = document.get('source', {})
    return validate(AnalysisInput(artifact_id, theme, document['tokens'], tuple(stylesheets),
                    metadata.get('tokens_filename', 'tokens.json'), metadata.get('tokens_sha256')))
