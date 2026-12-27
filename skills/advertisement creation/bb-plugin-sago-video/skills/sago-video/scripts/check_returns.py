#!/usr/bin/env python3
"""Compare expected voice, video, audio and music file stems with a local return folder."""
import argparse
import csv
import math
from pathlib import Path
import sys

from inspect_media import candidates, inspect, protect_cell


def read_plan(path):
    plan = {}
    with path.open(encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f)
        required = {'id', 'kind', 'target_seconds', 'required'}
        if not required <= set(reader.fieldnames or []):
            raise ValueError('Expected headers id,kind,target_seconds,required.')
        for n, row in enumerate(reader, 2):
            values = {k: (row.get(k) or '').strip() for k in required}
            name = values['id']
            kind = values['kind'].lower()
            mandatory = values['required'].lower()
            seconds = float(values['target_seconds'])
            if not name or '/' in name or '\\' in name or name.casefold() in plan:
                raise ValueError(f'Invalid or duplicate ID on line {n}.')
            if kind not in ('voice','video','audio','music') or mandatory not in ('yes','no'):
                raise ValueError(f'Invalid kind or required value on line {n}.')
            if not math.isfinite(seconds) or seconds<=0:
                raise ValueError(f'Invalid target duration on line {n}.')
            native = (row.get('native_audio') or 'no').strip().lower()
            if native not in ('yes', 'no') or (native == 'yes' and kind != 'video'):
                raise ValueError(f'Invalid native_audio on line {n}.')
            plan[name.casefold()] = (name,kind,seconds,mandatory=='yes',native=='yes')
    if not plan:
        raise ValueError('Plan contains no takes.')
    return plan


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('plan', type=Path)
    parser.add_argument('folder', type=Path)
    args = parser.parse_args()
    if not args.folder.is_dir():
        parser.error('Choose the extracted return folder.')
    try:
        expected=read_plan(args.plan)
        files=candidates(args.folder)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    groups={}
    for f in files:
        groups.setdefault(f.stem.casefold(), []).append(f)
    writer=csv.writer(sys.stdout)
    writer.writerow(['id','kind','target_s','actual_s','delta_s','status','file'])
    error=False
    for key,(name,kind,duration,required,native) in expected.items():
        hits=groups.pop(key,[])
        short=[protect_cell(name),kind,duration]
        if not hits:
            writer.writerow(short+['','', 'missing' if required else 'optional', ''])
            error |= required
            continue
        if len(hits)>1:
            writer.writerow(short+['','','choose version',protect_cell(' | '.join(str(f.relative_to(args.folder)) for f in hits))])
            error=True
            continue
        f=hits[0]
        relative=protect_cell(f.relative_to(args.folder).as_posix())
        try:
            info=inspect(f, verify=True)
            if not info['video' if kind=='video' else 'audio']:
                raise ValueError('Expected media stream missing.')
            if native and not info['audio']:
                raise ValueError('Native dialogue requested but the video has no audio track.')
            actual=info['seconds']
            delta=round(actual-duration,3)
            status='on length' if abs(delta)<.1 else ('longer' if delta>0 else 'shorter')
            writer.writerow(short+[actual,delta,status,relative])
        except (OSError, ValueError) as exc:
            writer.writerow(short+['','','inspect manually',relative])
            print(f'{name} • {exc}',file=sys.stderr)
            error=True
    for paths in groups.values():
        for f in paths:
            writer.writerow([protect_cell(f.stem),'','','','','unmapped',protect_cell(f.relative_to(args.folder).as_posix())])
    return int(error)


if __name__=='__main__':
    raise SystemExit(main())
