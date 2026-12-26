#!/usr/bin/env python3
"""Prepare Muse, voice or music packets entirely offline. Never invoke a generator."""
from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path
import re
import shutil
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile


def string(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f'Expected non-empty {field}.')
    return value


def filename(value):
    name = string(value, 'ID')
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,63}', name):
        raise ValueError(f'Invalid ID {name!r}. Use letters, digits, dash and underscore.')
    return name


def rows(data, key):
    items = data.get(key)
    if not isinstance(items, list) or not items or not all(isinstance(x, dict) for x in items):
        raise ValueError(f'Provide a nonempty list of objects named {key}.')
    return items


def voice(data, folder):
    styles = data.get('available_styles', ['Friendly', 'Professional', 'Energetic', 'Calm', 'Dramatic'])
    tags = data.get('approved_tags', [])
    if not isinstance(styles, list) or not isinstance(tags, list):
        raise ValueError('Expected lists of displayed styles and approved tags.')
    if not all(isinstance(q, str) and re.fullmatch(r'<[a-z ]+>', q) for q in tags):
        raise ValueError('Use literal verified expression tags.')
    plan, roles = [], {}
    for item in rows(data, 'turns'):
        role = string(item.get('role'), 'role').strip()
        number = roles.setdefault(role, len(roles) + 1)
        if number > 2:
            raise ValueError('More than two roles. Split the recording plan or confirm another interface.')
        style = string(item.get('style'), 'style')
        if style not in styles:
            raise ValueError(f'{style!r} is not a listed style preset.')
        body = string(item.get('text'), 'text')
        if re.search(r'^\s*(?:Speaker\s*\d+|'+re.escape(role)+r')\s*[:–-]', body, re.I | re.M):
            raise ValueError('Keep role labels outside speech blocks.')
        clean = body
        for tag in tags:
            clean = clean.replace(tag, '')
        if not clean.strip() or re.search(r'[<>]|\[[^\]]*\]', clean):
            raise ValueError('Empty dialogue, unapproved tag or bracket direction.')
        if plan and plan[-1]['role'] == role:
            if plan[-1]['style'] != style:
                raise ValueError('One continuous speaker block needs one matching style.')
            plan[-1]['text'] += '\n' + body
        else:
            plan.append(dict(speaker=number, role=role, style=style, text=body))
    profiles = data.get('voices', {})
    if not isinstance(profiles, dict) or set(profiles) != set(roles):
        raise ValueError('Supply a voice requirement per role. Confirm a selectable match in the picker.')
    outline = ['Google AI Studio • recording plan', 'Inspect the current shared tab first. Select distinct voices using filters.',
               'Verify each preset, inline tag and exact line. Keep fillers off. Preserve model and temperature.',
               'No Run is authorized by this file. After authorization, run once and check the player before any retry.', '']
    if 'available_styles' not in data:
        outline.insert(1, 'Provisional style presets from an earlier session. Confirm the current picker before use.')
    for j, block in enumerate(plan, 1):
        name = f'{j:02d}-speaker-{block["speaker"]}.txt'
        (folder / name).write_text(block['text'], encoding='utf8')
        profile = string(profiles[block['role']], 'voice profile')
        outline.extend([f'{j:02d} • Speaker {block["speaker"]} • {block["role"]} • {profile} • {block["style"]}', block['text'], ''])
    (folder / 'Assignment.txt').write_text('\n'.join(outline), encoding='utf8')
    (folder / 'Blocks.json').write_text(json.dumps(dict(voices=profiles, blocks=plan), ensure_ascii=False, indent=2), encoding='utf8')
    return len(plan)


def assets(data, folder, root, kind):
    video = kind == 'muse'
    items = rows(data, 'shots' if video else 'cues')
    ids = set()
    with (folder / 'Expected.csv').open('w', encoding='utf-8-sig', newline='') as f:
        out = csv.writer(f)
        out.writerow(['id', 'kind', 'target_seconds', 'required', 'return_file', 'priority', 'aspect', 'acceptance'])
        for j, item in enumerate(items, 1):
            key = filename(item.get('id'))
            if key.casefold() in ids:
                raise ValueError(f'Duplicate ID {key}.')
            ids.add(key.casefold())
            required = item.get('required', True)
            if not isinstance(required, bool):
                raise ValueError('required must be true or false.')
            duration = item.get('seconds')
            if type(duration) not in (int, float):
                raise ValueError(f'Use numeric seconds for {key}.')
            sec = float(duration)
            if not math.isfinite(sec) or sec <= 0:
                raise ValueError(f'Invalid seconds for {key}.')
            prompt = string(item.get('prompt'), 'prompt')
            check = string(item.get('accept'), 'acceptance check')
            if check.lstrip().startswith(('+', '-', '=', '@')):
                check = "'" + check
            aspect = ''
            if video:
                aspect = string(item.get('aspect'), 'aspect')
                if not re.fullmatch(r'[1-9][0-9]*:[1-9][0-9]*', aspect):
                    raise ValueError('Use an aspect like 16:9.')
                src = Path(string(item.get('source'), 'source'))
                if src.is_absolute() or '..' in src.parts or not src.parts:
                    raise ValueError('Choose a relative source inside the packet plan folder.')
                source = root / src
                if not source.is_file() or not source.resolve().is_relative_to(root) or source.stat().st_size == 0:
                    raise ValueError(f'Missing or external source for {key}.')
                if source.suffix.lower() not in ('.jpeg','.jpg','.png','.webp','.mp4','.mov','.mkv','.webm'):
                    raise ValueError('Provide an approved image or video.')
                shutil.copyfile(source, folder / (key + source.suffix.lower()))
            else:
                placement = string(item.get('placement'), 'placement')
                (folder / (key+'-placement.txt')).write_text(placement+'\nLeave the lyrics field empty. Return the native download.', encoding='utf8')
            (folder / (key + ('-motion.txt' if video else '-prompt.txt'))).write_text(prompt, encoding='utf8')
            out.writerow([key, 'video' if video else 'music', sec, 'yes' if required else 'no',
                          key + ('.mp4' if video else '.wav'), j, aspect, check])
    return len(items)


def pack(kind, plan, target):
    if target.suffix.lower() != '.zip' or target.exists():
        raise ValueError('Choose a new .zip path.')
    data = json.loads(plan.read_text(encoding='utf-8-sig'))
    if not isinstance(data, dict):
        raise ValueError('Expected a JSON object.')
    with tempfile.TemporaryDirectory() as work:
        folder = Path(work) / 'files'
        folder.mkdir()
        count = voice(data, folder) if kind == 'voice' else assets(data, folder, plan.resolve().parent, kind)
        staged = Path(work) / 'packet.zip'
        with ZipFile(staged, 'w', compression=ZIP_DEFLATED) as z:
            for p in sorted(folder.iterdir()):
                z.write(p, p.name)
        with ZipFile(staged) as z:
            if z.testzip() is not None:
                raise ValueError('Archive readback failed.')
        with staged.open('rb') as src, target.open('xb') as dst:
            shutil.copyfileobj(src, dst)
    print(f'{count} {kind} item(s) • {target}')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('kind', choices=('muse', 'voice', 'music'))
    ap.add_argument('plan', type=Path)
    ap.add_argument('output', type=Path)
    args = ap.parse_args()
    try:
        pack(args.kind, args.plan, args.output)
    except (OSError, TypeError, ValueError) as exc:
        ap.error(str(exc))
