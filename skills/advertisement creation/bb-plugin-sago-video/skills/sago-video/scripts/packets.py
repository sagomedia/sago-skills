#!/usr/bin/env python3
"""Prepare Muse, speech, music or effects packets entirely offline. Never invoke a generator."""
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


def dialogue(data, item):
    """Validate speech once for TTS and native dialogue. Only strip known tags for picture."""
    tags = data.get('approved_tags', [])
    if not isinstance(tags, list) or not all(
            isinstance(tag, str) and re.fullmatch(r'<[a-z]+(?: [a-z]+)*>', tag) for tag in tags):
        raise ValueError('Use literal verified expression tags.')
    role = string(item.get('role'), 'role').strip()
    clean = string(item.get('text'), 'text')
    for tag in tags:
        clean = clean.replace(tag, '')
    if re.search(r'^\s*(?:Speaker\s*\d+|'+re.escape(role)+r')\s*[:–-]', clean, re.I | re.M):
        raise ValueError('Keep role labels outside speech blocks.')
    if not clean.strip() or re.search(r'[<>\[\]]', clean):
        raise ValueError('Empty dialogue, unapproved tag or bracket direction.')
    return clean.strip()


def speech_cues(data):
    """Optional single source for the voice assignment and the shot prompts."""
    if 'lines' not in data:
        return []
    if 'turns' in data:
        raise ValueError('Use lines for a linked plan, or turns for a standalone voice packet.')
    result, seen = [], set()
    for item in rows(data, 'lines'):
        cue = filename(item.get('id'))
        shot = filename(item.get('shot'))
        if cue.casefold() in seen:
            raise ValueError(f'Duplicate line ID {cue}.')
        seen.add(cue.casefold())
        mode = item.get('mode')
        if mode not in ('native', 'sync', 'offscreen', 'narration'):
            raise ValueError(f'Choose a speech mode for {cue}. Omit the cue if there is no speech.')
        for field in ('role', 'text', 'timing', 'delivery'):
            string(item.get(field), field)
        if mode == 'native' and item.get('audio'):
            raise ValueError(f'{cue} already uses the native performance. Do not add a second voice.')
        result.append({**item, 'shot': shot, 'id': cue, 'words': dialogue(data, item)})
    return result


def cue_note(cue):
    label = {'sync':'On camera, lip sync to approved audio', 'native':'On camera, native speech',
             'offscreen':'Off screen', 'narration':'Narration'}[cue['mode']]
    return f"{cue['shot']} / {cue['id']} • {label} • {cue['timing']} • {cue['delivery']}"


def local_file(root, name, suffixes, key):
    src = Path(string(name, f'file for {key}'))
    if src.is_absolute() or '..' in src.parts or not src.parts:
        raise ValueError('Choose a relative source inside the packet plan folder.')
    source = root / src
    if not source.is_file() or not source.resolve().is_relative_to(root) or source.stat().st_size == 0:
        raise ValueError(f'Missing or external source for {key}.')
    if source.suffix.lower() not in suffixes:
        raise ValueError(f'Unexpected file type for {key}.')
    return source


def motion_prompt(key, prompt, cues, folder, root):
    if not cues:
        return prompt
    visible = [c for c in cues if c['mode'] in ('sync', 'native')]
    if visible and re.search(r'\b(silent|no (?:speech|dialogue|talking|lip movement)|'
                             r'mouth (?:closed|quiet|still)|lips? (?:closed|still))\b', prompt, re.I):
        raise ValueError(f'Conflicting silent direction on a speaking shot {key}.')
    if len({c['mode'] for c in visible}) > 1:
        raise ValueError(f'Use one speech source per shot {key}. Split native and audio-driven takes.')
    notes = [prompt]
    for cue in cues:
        mode, role, line = cue['mode'], cue['role'], cue['id']
        if mode in ('offscreen', 'narration'):
            notes.append(f"{line} • {cue['timing']} • {role} is heard separately. "
                         "Do not animate the listener speaking that line or generate this voice.")
            continue
        words = cue['words']
        notes.extend([cue_note(cue), f'Only {role} speaks this line. Keep the mouth visible. Exact words “{words}”'])
        if mode == 'sync':
            if not cue.get('audio'):
                raise ValueError(f'Wait for approved audio {line} before requesting {key}.')
            src = local_file(root, cue['audio'], ('.wav','.mp3','.m4a','.flac','.aac','.ogg','.opus'), line)
            target = f'{key}-{line}{src.suffix.lower()}'
            shutil.copyfile(src, folder / target)
            notes.append(f'Lip sync to {target} at its recorded pace. Use only that performance. '
                         'Match first and last syllables. No new voice.')
        else:
            notes.append('Perform the exact line with natural synchronized lips. '
                         'Return the original video with clean speech audio. No second recording.')
    return '\n\n'.join(notes)


def voice(data, folder):
    styles = data.get('available_styles', ['Friendly', 'Professional', 'Energetic', 'Calm', 'Dramatic'])
    if not isinstance(styles, list):
        raise ValueError('Expected a list of displayed styles.')
    plan, roles = [], {}
    linked = speech_cues(data)
    turns = [x for x in linked if x['mode'] != 'native'] if linked else rows(data, 'turns')
    if not turns:
        raise ValueError('No TTS needed. Use the speech in the native video.')
    for item in turns:
        role = string(item.get('role'), 'role').strip()
        number = roles.setdefault(role, len(roles) + 1)
        if number > 2:
            raise ValueError('More than two roles. Split the recording plan or confirm another interface.')
        style = string(item.get('style'), 'style')
        if style not in styles:
            raise ValueError(f'{style!r} is not a listed style preset.')
        if not linked:
            dialogue(data, item)
        body = item['text']
        if plan and plan[-1]['role'] == role:
            if plan[-1]['style'] != style:
                raise ValueError('One continuous speaker block needs one matching style.')
            plan[-1]['text'] += '\n' + body
        else:
            plan.append(dict(speaker=number, role=role, style=style, text=body))
        if linked:
            plan[-1].setdefault('cues', []).append({k:item[k] for k in ('shot','id','mode','timing','delivery','text')})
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
        outline.append(f'{j:02d} • Speaker {block["speaker"]} • {block["role"]} • {profile} • {block["style"]}')
        if linked:
            outline.append('Direction only. Keep these notes out of the speech box.')
            for n, cue in enumerate(block['cues'], 1):
                outline.append(f"Cue {n} • {cue_note(cue)}")
            outline.append('Paste only the following dialogue')
        outline.extend([block['text'], ''])
    (folder / 'Assignment.txt').write_text('\n'.join(outline), encoding='utf8')
    (folder / 'Blocks.json').write_text(json.dumps(dict(voices=profiles, blocks=plan), ensure_ascii=False, indent=2), encoding='utf8')
    return len(plan)


def visual_inputs(item, key, folder, root, cues):
    images = ('.jpeg', '.jpg', '.png', '.webp')
    clips = ('.mp4', '.mov', '.mkv', '.webm')
    if sum(k in item for k in ('source', 'text_only', 'inputs')) != 1:
        raise ValueError(f'Choose one of source, inputs or text_only for {key}.')
    if 'text_only' in item:
        if item['text_only'] is not True:
            raise ValueError('Text-only generation must be explicit.')
        return
    if 'source' in item:
        src = local_file(root, item['source'], images + clips, key)
        shutil.copyfile(src, folder / (key + src.suffix.lower()))
        return
    target = folder / 'inputs' / key
    target.mkdir(parents=True)
    notes = [f'{key} • Input map. Confirm these slots on the chosen tool before use.']
    slots = set()
    for n, spec in enumerate(rows(item, 'inputs'), 1):
        slot = spec.get('slot')
        if slot not in ('subject', 'object', 'setting', 'first', 'last', 'clip'):
            raise ValueError(f'Unknown visual input slot for {key}.')
        if slot in ('first', 'last', 'clip') and slot in slots:
            raise ValueError(f'Duplicate {slot} for {key}.')
        slots.add(slot)
        use = string(spec.get('use'), 'reference purpose')
        source = local_file(root, spec.get('file'), clips if slot == 'clip' else images, key)
        dest = target / f'{n:02d}-{slot}{source.suffix.lower()}'
        shutil.copyfile(source, dest)
        notes.append(f'{slot} • {dest.relative_to(folder).as_posix()} • {use}')
    for cue in cues:
        if cue['mode'] == 'sync':
            ext = Path(cue['audio']).suffix.lower()
            notes.append(f"Driving audio • {key}-{cue['id']}{ext} • {cue['role']} • {cue['timing']}")
    (folder / f'{key}-inputs.txt').write_text('\n'.join(notes) + '\n', encoding='utf8')

def assets(data, folder, root, kind):
    video = kind == 'muse'
    items = rows(data, 'shots' if video else 'cues')
    speech = speech_cues(data) if video else []
    if video:
        known = {filename(x.get('id')) for x in items}
        missing = {x['shot'] for x in speech} - known
        if missing:
            raise ValueError(f'No matching shot for {sorted(missing)}. Supply only lines for this batch.')
    ids = set()
    with (folder / 'Expected.csv').open('w', encoding='utf-8-sig', newline='') as f:
        out = csv.writer(f)
        out.writerow(['id', 'kind', 'target_seconds', 'required', 'return_file', 'priority', 'aspect', 'acceptance', 'native_audio'])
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
            native = False
            if video:
                aspect = string(item.get('aspect'), 'aspect')
                if not re.fullmatch(r'[1-9][0-9]*:[1-9][0-9]*', aspect):
                    raise ValueError('Use an aspect like 16:9.')
                cues = [x for x in speech if x['shot'] == key]
                native = any(x['mode'] == 'native' for x in cues)
                prompt = motion_prompt(key, prompt, cues, folder, root)
                visual_inputs(item, key, folder, root, cues)
            else:
                placement = string(item.get('placement'), 'placement')
                note = ('Leave the lyrics field empty.' if kind == 'music' else
                        'Keep the effect isolated with its full decay. No score or speech.')
                (folder / (key+'-placement.txt')).write_text(
                    placement+'\n'+note+' Return the native download.', encoding='utf8')
            (folder / (key + ('-motion.txt' if video else '-prompt.txt'))).write_text(prompt, encoding='utf8')
            out.writerow([key, {'muse':'video', 'music':'music', 'sfx':'audio'}[kind], sec, 'yes' if required else 'no',
                          key + ('.mp4' if video else '.wav'), j, aspect, check, 'yes' if native else 'no'])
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
            for p in sorted(folder.rglob('*')):
                if p.is_file():
                    z.write(p, p.relative_to(folder).as_posix())
        with ZipFile(staged) as z:
            if z.testzip() is not None:
                raise ValueError('Archive readback failed.')
        with staged.open('rb') as src, target.open('xb') as dst:
            shutil.copyfileobj(src, dst)
    print(f'{count} {kind} item(s) • {target}')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('kind', choices=('muse', 'voice', 'music', 'sfx'))
    ap.add_argument('plan', type=Path)
    ap.add_argument('output', type=Path)
    args = ap.parse_args()
    try:
        pack(args.kind, args.plan, args.output)
    except (OSError, TypeError, ValueError) as exc:
        ap.error(str(exc))
