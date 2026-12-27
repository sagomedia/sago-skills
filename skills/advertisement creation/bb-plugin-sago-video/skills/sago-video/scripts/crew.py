#!/usr/bin/env python3
"""Run visible, reusable bb children from a director thread. No sends without --send."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess as sp
import tempfile


def bb(*args, log=False):
    tail = ('--format', 'json') if log else ('--json',)
    result = sp.run(['bb', *args, *tail], capture_output=True, text=True, timeout=90)
    if result.returncode:
        raise ValueError(f"bb {args[0]} {args[1]} failed. Inspect bb before retrying. "
                         + (result.stderr or result.stdout)[:300])
    data = json.loads(result.stdout)
    if isinstance(data, dict) and data.get('ok') is False:
        raise ValueError(str(data.get('error', 'bb error'))[:300])
    return data


def context():
    keys = ('BB_PROJECT_ID', 'BB_ENVIRONMENT_ID', 'BB_THREAD_ID')
    if not all(os.getenv(k) for k in keys):
        raise ValueError('Run from a bb parent thread attached to a project environment.')
    return dict(zip(('projectId', 'environmentId', 'parentThreadId'), (os.environ[k] for k in keys)))


def catalog(provider=None, selected=None):
    env = ['--environment', context()['environmentId']]
    providers = bb('provider', 'list', *env)
    result = []
    for entry in providers:
        name = entry['id']
        if provider and name != provider:
            continue
        if not entry.get('available'):
            result.append(dict(provider=name, unavailable=True))
            continue
        try:
            args = ['--selected-model', selected] if selected else []
            models = bb('provider', 'models', name, *env, *args)
            for m in models:
                if selected and m['id'] != selected:
                    continue
                result.append(dict(provider=name, model=m['id'], name=m.get('displayName'),
                                   description=m.get('description'), default=m.get('defaultReasoningEffort'),
                                   efforts=[v['reasoningEffort'] for v in m.get('supportedReasoningEfforts') or []]))
        except (ValueError, sp.TimeoutExpired, KeyError) as exc:
            result.append(dict(provider=name, error=str(exc)[:240]))
    return result


def token(s):
    if not re.fullmatch('[A-Za-z0-9][A-Za-z0-9_-]{0,63}', s):
        raise ValueError('Use a short stable key of letters, digits, dash or underscore.')
    return s


def require_selection(provider, model, effort):
    options = catalog(provider, model)
    if not any(x.get('model') == model and (not effort or effort in x['efforts']) for x in options):
        raise ValueError('Selected provider, model or effort unavailable. Inspect catalog and resolve explicitly.')


def save(path, row):
    with tempfile.NamedTemporaryFile('w', dir=path.parent, delete=False) as f:
        json.dump(row, f, ensure_ascii=False, indent=2)
    os.replace(f.name, path)


def inspect(row, idle=False):
    info = bb('thread', 'show', row['id'])
    thread, settings = info['thread'], info['executionOptions']
    identity = {**context(), 'id': row['id'], 'providerId': row['providerId'], 'visibility': 'visible'}
    if (any(thread.get(k) != v for k, v in identity.items())
            or any(row.get(k) != v for k, v in context().items())
            or settings.get('model') != row['model']
            or thread.get('archivedAt') or thread.get('deletedAt')):
        raise ValueError('Thread identity, model or scope changed. Inspect the original child first.')
    if idle and (thread['status'] != 'idle' or thread.get('queuedMessageCount')
                 or thread.get('failedTurn') or (thread.get('runtime') or {}).get('failure')):
        raise ValueError('Child is busy, queued or failed. Inspect the thread before continuing.')
    return thread, settings


def result(row, latest=False):
    thread, settings = inspect(row, idle=True)
    cursor = max(0, row.get('sequence', 1) - 1)
    events = bb('thread', 'log', row['id'], '--after-seq', str(cursor), '--all', log=True)
    requests = [e for e in events if e['type'] == 'client/turn/requested']
    if not requests or (not latest and row.get('sequence') and requests[-1]['seq'] != row['sequence']):
        raise ValueError('No matching turn or newer feedback in the thread. Inspect the latest conversation first.')
    end = [e for e in events if e['seq'] > requests[-1]['seq'] and e['type'] == 'turn/completed']
    if not end or end[-1]['data'].get('status') != 'completed':
        raise ValueError('Latest turn has no verified completion.')
    output = bb('thread', 'output', row['id']).get('output')
    if not isinstance(output, str) or not output.strip():
        raise ValueError('No usable final response.')
    again, _ = inspect(row, idle=True)
    if again.get('updatedAt') != thread.get('updatedAt'):
        raise ValueError('Thread changed during review. Read the return again.')
    return dict(thread=row['id'], model=settings['model'], turn=requests[-1]['seq'], output=output)


def dispatch(args):
    if args.action == 'catalog':
        return catalog()
    folder = args.job / token(args.key)
    path = folder / 'child.json'
    pending = folder / 'sending.json'
    if pending.exists() and args.action != 'read':
        raise ValueError('Previous send uncertain. Reconcile the bb thread list and log before retrying.')
    if args.action in ('start', 'attach'):
        if folder.exists():
            raise ValueError('This key already exists. Read it or send a revision to that child.')
        row = dict(context(), providerId=args.provider, model=args.model, history=[])
        if args.action == 'attach':
            row.update(id=args.id)
            inspect(row)
            folder.mkdir(mode=0o700, parents=True)
            save(path, row)
            return row
        require_selection(args.provider, args.model, args.effort)
        if not args.title.strip():
            raise ValueError('Give this contributor a visible title.')
        cmd = ['thread', 'spawn', '--parent-self', '--project', row['projectId'], '--environment',
               row['environmentId'], '--visibility', 'visible', '--title', args.title,
               '--provider', args.provider, '--model', args.model]
        if args.effort:
            cmd += ['--reasoning-level', args.effort]
    else:
        row = json.loads(path.read_text(encoding='utf8'))
        if args.action == 'read':
            if pending.exists():
                raise ValueError('Pending send. Inspect the thread log instead of accepting a stale answer.')
            return result(row, args.latest)
        inspect(row, idle=True)
        require_selection(row['providerId'], row['model'], None)
        cmd = ['thread', 'tell', row['id']]
    payload = args.prompt.read_bytes()
    if not payload.decode('utf8').strip():
        raise ValueError('Empty assignment.')
    digest = hashlib.sha256(payload).hexdigest()
    if any(h['sha256'] == digest for h in row['history']):
        raise ValueError('This assignment was already sent. Review its result.')
    if not args.send:
        return dict(preview=cmd, bytes=len(payload), sha256=digest, sent=False)
    if args.action == 'start':
        folder.mkdir(mode=0o700, parents=True)
    receipt = dict(action=args.action, sha256=digest)
    with pending.open('x', encoding='utf8') as f:
        json.dump(receipt, f)
    # Send exactly the bytes reviewed. Never build a shell command from a creative brief.
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        draft = Path(tmp) / 'assignment.txt'
        draft.write_bytes(payload)
        if args.action == 'start':
            response = bb(*cmd, '--prompt-file', str(draft))
            row.update(id=response['id'], sequence=1)
        else:
            response = bb(*cmd, '--message-file', str(draft))
            if response.get('threadId') != row['id'] or not response.get('messageSequence'):
                raise ValueError('Uncertain revision. Check delivery in bb.')
            row['sequence'] = response['messageSequence']
    row['history'].append(dict(receipt, sequence=row['sequence']))
    save(path, row)
    pending.unlink()
    thread, settings = inspect(row)
    return dict(thread=row['id'], provider=row['providerId'], model=settings['model'],
                effort=settings.get('reasoningLevel'), status=thread['status'], sequence=row['sequence'])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='action', required=True)
    sub.add_parser('catalog')
    for op in ['start', 'attach', 'read', 'revise']:
        c = sub.add_parser(op)
        c.add_argument('job', type=Path, help='Private directory for this film only')
        c.add_argument('key', help='Stable contributor key')
        if op in ('start', 'attach'):
            c.add_argument('--provider', required=True)
            c.add_argument('--model', required=True)
        if op == 'read':
            c.add_argument('--latest', action='store_true', help='Inspect newer feedback in this child')
        if op == 'attach':
            c.add_argument('--id', required=True)
        if op == 'start':
            c.add_argument('--effort')
            c.add_argument('--title', required=True)
        if op in ('start', 'revise'):
            c.add_argument('--prompt', type=Path, required=True)
            c.add_argument('--send', action='store_true', help='Actually send the approved assignment')
    try:
        print(json.dumps(dispatch(p.parse_args()), ensure_ascii=False, indent=2))
    except (KeyError, ValueError, TypeError, OSError, sp.SubprocessError) as e:
        p.error(str(e))


if __name__ == '__main__':
    main()
