"""Selected-artifact CLI. Sources stay read-only; Mongo writes are explicit."""
import argparse
import json
from pathlib import Path
import sys

from . import __version__, analyze
from .inputs import load_files, load_run
from .report import readable, select_token, write_reports


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--version', action='version', version=f'apt-token-utilization {__version__}')
    sources = parser.add_mutually_exclusive_group(required=True)
    sources.add_argument('--css', type=Path, help='CSS file, paired with --tokens')
    sources.add_argument('--run', type=Path, help='Existing pipeline run; resolve files through its inventory')
    sources.add_argument('--mongo-artifact', metavar='ID', help='Read one embedded catalog artifact')
    parser.add_argument('--tokens', type=Path)
    parser.add_argument('--artifact-id', help='GENERATION:THEME:siyuan identity for local inputs')
    parser.add_argument('--token', help='Semantic name or CSS variable to inspect')
    parser.add_argument('--output', type=Path, help='Fresh report directory outside the source run')
    parser.add_argument('--write-mongo', action='store_true', help='Persist and read back a derived theme_utilization revision')
    parser.add_argument('--check-freshness', type=Path, help='Compare an earlier analysis.json with the selected current input')
    parser.add_argument('--json', action='store_true', help='CTS result envelope on stdout')
    args = parser.parse_args(argv)
    if bool(args.css) != bool(args.tokens):
        parser.error('--css and --tokens must be supplied together')
    if args.mongo_artifact and args.artifact_id:
        parser.error('--artifact-id applies only to local inputs')
    if args.write_mongo and args.css and not args.artifact_id:
        parser.error('--write-mongo with files requires --artifact-id')
    client, result, report_written = None, None, False
    try:
        if args.mongo_artifact:
            from .mongo import connect, read_source
            client = connect()
            source = read_source(client, args.mongo_artifact)
        elif args.run:
            source = load_run(args.run, args.artifact_id)
        else:
            source = load_files(args.css, args.tokens, args.artifact_id)
        result = analyze(source)
        detail = select_token(result, args.token) if args.token else None
        fresh = None
        if args.check_freshness:
            from .mongo import freshness
            fresh = freshness(json.loads(args.check_freshness.read_text(encoding='utf-8-sig')), source)
        if args.output:
            protected = [args.run] if args.run else [args.css.parent, args.tokens.parent] if args.css else []
            write_reports(result, args.output, args.token, protected)
            report_written = True
        persistence = None
        if args.write_mongo:
            from .mongo import connect, write_result
            if client is None:
                client = connect()
            persistence = write_result(client, result)
        if args.json:
            print(json.dumps({'status': 'warning' if result['diagnostics'] else 'ok',
                              'tool': 'apt-token-utilization', 'version': __version__,
                              'data': {'analysis': result, 'selected_token': detail,
                                       'freshness': fresh, 'persistence': persistence},
                              'warnings': result['diagnostics'], 'errors': []}, ensure_ascii=False))
        else:
            print(readable(result, args.token), end='')
            if fresh:
                print(f'Input freshness: {fresh}')
            if persistence:
                print('MongoDB revision persisted and read-back verified.')
        return 0
    except (ValueError, OSError, KeyError, TypeError, OverflowError) as exc:
        # Exceptions from the optional Mongo boundary have deliberately sanitized messages.
        message = str(exc)
        print('Error: ' + message, file=sys.stderr)
        if args.json:
            print(json.dumps({'status': 'error', 'tool': 'apt-token-utilization', 'version': __version__,
                              'data': {'analysis': result, 'local_reports_written': report_written},
                              'warnings': [], 'errors': [{'code': 'processing_failed', 'category': 'runtime',
                                                         'message': message}]}))
        return 1
    finally:
        if client is not None:
            client.close()


if __name__ == '__main__':
    raise SystemExit(main())
