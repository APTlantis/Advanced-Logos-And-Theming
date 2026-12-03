"""Optional MongoDB boundary. Writes are limited to derived utilization records."""
import os
from .inputs import from_document


class CatalogError(ValueError):
    pass


def connect():
    try:
        from pymongo import MongoClient
    except ImportError:
        raise CatalogError('MongoDB support requires the package mongo extra') from None
    try:
        return MongoClient(os.environ.get('MONGODB_URI', 'mongodb://127.0.0.1:27018'),
                           serverSelectionTimeoutMS=5000, connectTimeoutMS=5000)
    except Exception:
        raise CatalogError('MongoDB configuration could not be loaded; check MONGODB_URI') from None


def read_source(client, artifact_id):
    try:
        document = client['chromatic_atlas']['theme_artifacts'].find_one({'_id': artifact_id})
    except Exception:
        raise CatalogError('MongoDB artifact read failed; check connection and permissions') from None
    if document is None:
        raise CatalogError('Selected MongoDB artifact was not found')
    return from_document(document)


def freshness(result, source):
    """Compare input bytes/normalized tokens and the current analysis configuration."""
    import tinycss2
    from .core import __version__, resource
    from .inputs import canonical, digest
    analyzer = result.get('analyzer', {})
    current = (result.get('artifact', {}).get('id') == source.artifact_id
               and result['input_fingerprint'] == source.fingerprint()
               and analyzer.get('version') == __version__
               and analyzer.get('parser_version') == tinycss2.__version__
               and analyzer.get('profile_sha256') == digest(canonical(resource('siyuan-profile.json'))))
    return 'current' if current else 'stale'


def write_result(client, result):
    if not result['artifact']['id']:
        raise CatalogError('MongoDB persistence requires an explicit artifact ID')
    try:
        collection = client['chromatic_atlas']['theme_utilization']
        # _id is the unique revision key; the server already indexes it uniquely.
        collection.update_one({'_id': result['_id']}, {'$setOnInsert': result}, upsert=True)
        stored = collection.find_one({'_id': result['_id']})
        # Original raw token formatting is provenance, not the normalized analysis identity.
        if {k: v for k, v in stored.items() if k != 'source_evidence'} != {k: v for k, v in result.items() if k != 'source_evidence'}:
            raise CatalogError('Stored analysis differs from its deterministic revision')
    except CatalogError:
        raise
    except Exception:
        raise CatalogError('MongoDB utilization write/read-back failed; local reports are preserved') from None
    return {'collection': 'theme_utilization', 'revision': result['_id'], 'verified': True}
