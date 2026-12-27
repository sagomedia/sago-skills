#!/usr/bin/env python3
"""Package Muse, Google Flow, AI Studio TTS, Lyria 4 music, or dry SFX briefs offline. Never invokes a generator."""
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

IMAGE_EXTS = ('.jpeg', '.jpg', '.png', '.webp')
VIDEO_EXTS = ('.mp4', '.mov', '.mkv', '.webm')
AUDIO_EXTS = ('.wav', '.mp3', '.m4a', '.flac', '.aac', '.ogg', '.opus')


def req_str(value, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f'Expected non-empty {field}.')
    return value


def valid_id(value) -> str:
    name = req_str(value, 'ID')
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,63}', name):
        raise ValueError(f'Invalid ID {name!r}. Use letters, digits, dash, or underscore.')
    return name


def req_list(data: dict, key: str) -> list[dict]:
    items = data.get(key)
    if not isinstance(items, list) or not items or not all(isinstance(x, dict) for x in items):
        raise ValueError(f'Provide a non-empty list of objects named {key}.')
    return items


def local_file(root: Path, rel_name, suffixes: tuple[str, ...], key: str) -> Path:
    src = Path(req_str(rel_name, f'file for {key}'))
    if src.is_absolute() or '..' in src.parts or not src.parts:
        raise ValueError(f'Choose a relative file inside the plan directory for {key}.')
    path = (root / src).resolve()
    if not path.is_file() or not path.is_relative_to(root) or path.stat().st_size == 0:
        raise ValueError(f'Missing, empty, or external file for {key}: {rel_name}')
    if path.suffix.lower() not in suffixes:
        raise ValueError(f'Unexpected file type for {key}: {path.suffix}')
    return path


def validate_dialogue(data: dict, item: dict) -> str:
    tags = data.get('approved_tags', [])
    if not isinstance(tags, list) or not all(
            isinstance(t, str) and re.fullmatch(r'<[a-z]+(?: [a-z]+)*>', t) for t in tags):
        raise ValueError('approved_tags must be literal verified inline tags such as <short pause>.')
    role = req_str(item.get('role'), 'role').strip()
    clean = req_str(item.get('text'), 'text')
    for tag in tags:
        clean = clean.replace(tag, '')
    if re.search(r'^\s*(?:Speaker\s*\d+|' + re.escape(role) + r')\s*[:–-]', clean, re.I | re.M):
        raise ValueError('Keep speaker/role labels outside dialogue text.')
    if not clean.strip() or re.search(r'[<>\[\]]', clean):
        raise ValueError('Empty dialogue, unapproved tag, or bracketed direction inside speech text.')
    return clean.strip()


def parse_lines(data: dict) -> list[dict]:
    if 'lines' not in data:
        return []
    if 'turns' in data:
        raise ValueError('Use lines[] for a linked plan, or turns[] for a standalone voice packet.')
    out, seen = [], set()
    for item in req_list(data, 'lines'):
        cid = valid_id(item.get('id'))
        sid = valid_id(item.get('shot'))
        if cid.casefold() in seen:
            raise ValueError(f'Duplicate line ID {cid}.')
        seen.add(cid.casefold())
        mode = item.get('mode')
        if mode not in ('native', 'sync', 'offscreen', 'narration'):
            raise ValueError(f'Invalid speech mode for {cid}.')
        for f in ('role', 'text', 'timing', 'delivery'):
            req_str(item.get(f), f)
        if mode == 'native' and item.get('audio'):
            raise ValueError(f'{cid} uses native speech; do not attach a duplicate audio file.')
        out.append({**item, 'id': cid, 'shot': sid, 'words': validate_dialogue(data, item)})
    return out


def cue_summary(cue: dict) -> str:
    labels = {'sync': 'On camera, audio-driven lip sync', 'native': 'On camera, native speech',
              'offscreen': 'Off screen', 'narration': 'Narration'}
    return f"{cue['shot']} / {cue['id']} • {labels[cue['mode']]} • {cue['timing']} • {cue['delivery']}"


def apply_speech(key: str, prompt: str, cues: list[dict], folder: Path, root: Path, allow_audio_sync: bool) -> str:
    if not cues:
        return prompt
    visible = [c for c in cues if c['mode'] in ('sync', 'native')]
    if visible and re.search(r'\b(silent|no (?:speech|dialogue|talking|lip movement)|mouth (?:closed|quiet|still))\b',
                             prompt, re.I):
        raise ValueError(f'Conflicting silent direction on speaking shot {key}.')
    if len({c['mode'] for c in visible}) > 1:
        raise ValueError(f'Use one speech source per shot {key}.')
    notes = [prompt]
    for c in cues:
        if c['mode'] in ('offscreen', 'narration'):
            notes.append(f"{c['id']} • {c['timing']} • {c['role']} speaks separately. Keep listener silent; no voice.")
            continue
        notes.extend([cue_summary(c), f"Only {c['role']} speaks. Keep mouth visible. Exact words: \"{c['words']}\""])
        if c['mode'] == 'sync':
            if not allow_audio_sync:
                raise ValueError(f'{key}: audio-driven WAV lip-sync requires Muse (or switch {c["id"]} to native/offscreen for Flow).')
            if not c.get('audio'):
                raise ValueError(f'Wait for approved audio {c["id"]} before packing {key}.')
            src = local_file(root, c['audio'], AUDIO_EXTS, c['id'])
            aud_dir = folder / 'audio'
            aud_dir.mkdir(exist_ok=True)
            dest = aud_dir / f'{key}-{c["id"]}{src.suffix.lower()}'
            shutil.copyfile(src, dest)
            notes.append(f'Lip sync to {dest.relative_to(folder).as_posix()} at recorded pace. No new voice.')
        else:
            notes.append('Perform exact line with synchronized lips. Return original video with clean speech audio.')
    return '\n\n'.join(notes)


def pack_voice(data: dict, folder: Path) -> int:
    styles = data.get('available_styles', ['Friendly', 'Professional', 'Energetic', 'Calm', 'Dramatic'])
    if not isinstance(styles, list):
        raise ValueError('available_styles must be a list.')
    linked = parse_lines(data)
    turns = [x for x in linked if x['mode'] != 'native'] if linked else req_list(data, 'turns')
    if not turns:
        raise ValueError('No TTS turns needed (all lines are native speech).')
    plan, roles = [], {}
    for item in turns:
        role = req_str(item.get('role'), 'role').strip()
        num = roles.setdefault(role, len(roles) + 1)
        if num > 2:
            raise ValueError('AI Studio supports max 2 alternating speakers per run. Split into separate runs.')
        style = req_str(item.get('style'), 'style')
        if style not in styles:
            raise ValueError(f'Style {style!r} is not in available_styles.')
        if not linked:
            validate_dialogue(data, item)
        if plan and plan[-1]['role'] == role:
            if plan[-1]['style'] != style:
                raise ValueError('Consecutive lines for one speaker require one matching style preset.')
            plan[-1]['text'] += '\n' + item['text']
        else:
            plan.append({'speaker': num, 'role': role, 'style': style, 'text': item['text']})
        if linked:
            plan[-1].setdefault('cues', []).append({k: item[k] for k in ('shot', 'id', 'mode', 'timing', 'delivery', 'text')})
    profiles = data.get('voices', {})
    if not isinstance(profiles, dict) or set(profiles) != set(roles):
        raise ValueError('Provide a voice requirement in voices{} for every speaking role.')

    outline = [
        'Google AI Studio (Gemini 3.8 Flash TTS) • Recording Assignment',
        '1. Inspect the shared tab read-only first. Keep model and temperature unchanged. Keep Filler words OFF.',
        '2. Select distinct voices using picker FILTERS (never search by name). Relax optional filters one at a time.',
        '3. Set a displayed Style preset on EVERY block (never type custom style text). Paste ONLY dialogue into speech boxes.',
        '4. Verify every block, then wait for approval before clicking Run ONCE.',
        '',
    ]
    if 'available_styles' not in data:
        outline.insert(1, 'NOTE: Default style presets are provisional — verify live presets on the page.')
    for idx, blk in enumerate(plan, 1):
        fname = f'{idx:02d}-speaker-{blk["speaker"]}.txt'
        (folder / fname).write_text(blk['text'], encoding='utf8')
        prof = req_str(profiles[blk['role']], 'voice profile')
        outline.append(f'=== Block {idx:02d} • Speaker {blk["speaker"]} • {blk["role"]} • Preset: {blk["style"]} ===')
        outline.append(f'Voice filter target: {prof}')
        if linked:
            outline.append('Direction (DO NOT paste into speech box):')
            for c in blk['cues']:
                outline.append('  - ' + cue_summary(c))
        outline.extend(['Exact text for speech box:', blk['text'], ''])
    (folder / 'Assignment.txt').write_text('\n'.join(outline), encoding='utf8')
    (folder / 'Blocks.json').write_text(json.dumps({'voices': profiles, 'blocks': plan}, ensure_ascii=False, indent=2), encoding='utf8')

    with (folder / 'Expected.csv').open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(['id', 'kind', 'target_seconds', 'required', 'return_file', 'audio_expected'])
        dur = float(data.get('target_seconds', 30))
        vid = valid_id(data.get('id', 'V01'))
        w.writerow([vid, 'voice', dur, 'yes', f'{vid}.wav', 'tts_master'])
    return len(plan)


def pack_muse(data: dict, folder: Path, root: Path) -> int:
    shots = req_list(data, 'shots')
    speech = parse_lines(data)
    known = {valid_id(s.get('id')) for s in shots}
    orphan = {c['shot'] for c in speech} - known
    if orphan:
        raise ValueError(f'Speech lines reference shots outside this batch: {sorted(orphan)}')

    (folder / 'prompts').mkdir()
    order_lines = ['# Muse Video 2 — Run Order', 'Run priority #1 (hardest-shot pilot) first and inspect before running the rest.', '']
    seen = set()
    with (folder / 'Expected.csv').open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(['id', 'kind', 'target_seconds', 'required', 'return_file', 'priority', 'aspect', 'acceptance', 'native_audio'])
        for idx, item in enumerate(shots, 1):
            key = valid_id(item.get('id'))
            if key.casefold() in seen:
                raise ValueError(f'Duplicate shot ID {key}.')
            seen.add(key.casefold())
            sec = float(item['seconds'])
            if not math.isfinite(sec) or sec <= 0:
                raise ValueError(f'Invalid seconds for {key}.')
            aspect = req_str(item.get('aspect'), 'aspect')
            if not re.fullmatch(r'[1-9][0-9]*:[1-9][0-9]*', aspect):
                raise ValueError(f'Invalid aspect {aspect!r} for {key}.')
            required = item.get('required', True)
            if not isinstance(required, bool):
                raise ValueError('required must be true or false.')
            prompt = req_str(item.get('prompt'), 'prompt')
            accept = req_str(item.get('accept'), 'accept')
            cues = [c for c in speech if c['shot'] == key]
            native = any(c['mode'] == 'native' for c in cues)
            body = apply_speech(key, prompt, cues, folder, root, allow_audio_sync=True)

            if sum(k in item for k in ('source', 'text_only', 'inputs')) != 1:
                raise ValueError(f'{key}: specify exactly one of source, inputs, or text_only: true.')
            attach_notes = [f'ID: {key} | TARGET: {sec:g}s | ASPECT: {aspect} | AUDIO: {"Native" if native else "Silent/Audio-Driven"}']
            if 'source' in item:
                src = local_file(root, item['source'], IMAGE_EXTS + VIDEO_EXTS, key)
                ing_dir = folder / 'ingredients'
                ing_dir.mkdir(exist_ok=True)
                dest = ing_dir / f'{key}{src.suffix.lower()}'
                shutil.copyfile(src, dest)
                attach_notes.append(f'- @Image1 = {dest.relative_to(folder).as_posix()}')
            elif 'inputs' in item:
                ing_dir = folder / 'ingredients' / key
                ing_dir.mkdir(parents=True)
                slots = set()
                for n, spec in enumerate(req_list(item, 'inputs'), 1):
                    slot = spec.get('slot')
                    if slot not in ('subject', 'object', 'setting', 'first', 'last', 'clip'):
                        raise ValueError(f'Unknown slot {slot!r} for {key}.')
                    if slot in ('first', 'last', 'clip') and slot in slots:
                        raise ValueError(f'Duplicate {slot} slot for {key}.')
                    slots.add(slot)
                    use = req_str(spec.get('use'), 'use')
                    src = local_file(root, spec.get('file'), VIDEO_EXTS if slot == 'clip' else IMAGE_EXTS, key)
                    dest = ing_dir / f'{n:02d}-{slot}{src.suffix.lower()}'
                    shutil.copyfile(src, dest)
                    tag = spec.get('tag') or f'@Image{n}'
                    attach_notes.append(f'- {tag} ({slot}) = {dest.relative_to(folder).as_posix()} — {use}')
            elif item['text_only'] is not True:
                raise ValueError('text_only must be boolean true.')

            txt = '\n'.join(attach_notes) + '\n\nPROMPT:\n---\n' + body + '\n---\n\nPASS TEST: ' + accept + '\n'
            (folder / 'prompts' / f'{key}-prompt.txt').write_text(txt, encoding='utf8')
            order_lines.append(f'{idx}. {key} ({sec:g}s, {aspect}) -> return `{key}.mp4`')
            w.writerow([key, 'video', sec, 'yes' if required else 'no', f'{key}.mp4', idx, aspect, accept, 'yes' if native else 'no'])
    (folder / '00-RUN-ORDER.md').write_text('\n'.join(order_lines) + '\n', encoding='utf8')
    return len(shots)


def pack_flow(data: dict, folder: Path, root: Path) -> int:
    shots = req_list(data, 'shots')
    speech = parse_lines(data)
    known = {valid_id(s.get('id')) for s in shots}
    orphan = {c['shot'] for c in speech} - known
    if orphan:
        raise ValueError(f'Speech lines reference shots outside this batch: {sorted(orphan)}')

    (folder / 'prompts').mkdir()
    rules = data.get('project_style_rules', '')
    if isinstance(rules, list):
        rules = '\n'.join(f'- {r}' for r in rules)
    brief_lines = [
        '# Google Flow (Veo 3.1 / Flow Agent) — Execution Brief',
        '',
        '## Pinned Project Style Rules (paste into Flow Agent setup)',
        rules.strip() or '- Lock aspect ratio, lighting direction, cast wardrobe, and zero on-screen text across all shots.',
        '',
        '## Credit-Saving Run Order',
        '1. Run Shot #1 on **Veo 3.1 Fast** first (Wave 1 Pilot) and send back the MP4 for review.',
        '2. Switch to **Veo 3.1 Quality** only after the pilot prompt and motion pass.',
        '',
        '## Shots in This Packet',
    ]

    seen = set()
    with (folder / 'Expected.csv').open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(['id', 'kind', 'target_seconds', 'required', 'return_file', 'priority', 'aspect', 'acceptance', 'native_audio'])
        for idx, item in enumerate(shots, 1):
            key = valid_id(item.get('id'))
            if key.casefold() in seen:
                raise ValueError(f'Duplicate shot ID {key}.')
            seen.add(key.casefold())
            mode = item.get('mode')
            if mode not in ('ingredients', 'frames', 'scenebuilder', 'text'):
                raise ValueError(f'{key}: Flow mode must be ingredients, frames, scenebuilder, or text.')
            tier = item.get('tier', 'fast')
            if tier not in ('fast', 'quality'):
                raise ValueError(f'{key}: tier must be fast or quality.')
            sec = float(item['seconds'])
            if not math.isfinite(sec) or sec <= 0:
                raise ValueError(f'Invalid seconds for {key}.')
            aspect = req_str(item.get('aspect'), 'aspect')
            if not re.fullmatch(r'[1-9][0-9]*:[1-9][0-9]*', aspect):
                raise ValueError(f'Invalid aspect {aspect!r} for {key}.')
            required = item.get('required', True)
            if not isinstance(required, bool):
                raise ValueError('required must be true or false.')
            prompt = req_str(item.get('prompt'), 'prompt')
            accept = req_str(item.get('accept'), 'accept')
            cues = [c for c in speech if c['shot'] == key]
            native = any(c['mode'] == 'native' for c in cues)
            body = apply_speech(key, prompt, cues, folder, root, allow_audio_sync=False)

            header = [f'ID: {key} | MODE: {mode} | MODEL: Veo 3.1 {tier.title()} | TARGET: {sec:g}s | ASPECT: {aspect}']
            if mode == 'ingredients':
                ing_list = req_list(item, 'inputs')
                if len(ing_list) > 3:
                    raise ValueError(f'{key}: Google Flow Ingredients to Video supports at most 3 reference images (got {len(ing_list)}).')
                ing_dir = folder / 'ingredients' / key
                ing_dir.mkdir(parents=True)
                for n, spec in enumerate(ing_list, 1):
                    tag = req_str(spec.get('tag', f'@ref{n}'), 'tag')
                    use = req_str(spec.get('use'), 'use')
                    src = local_file(root, spec.get('file'), IMAGE_EXTS, key)
                    clean_tag = re.sub(r'[^A-Za-z0-9_-]', '', tag.lstrip('@')) or f'ref{n}'
                    dest = ing_dir / f'{n}_{clean_tag}{src.suffix.lower()}'
                    shutil.copyfile(src, dest)
                    header.append(f'- {tag} = {dest.relative_to(folder).as_posix()} — {use}')
            elif mode == 'frames':
                if not item.get('start_frame') and not item.get('end_frame'):
                    raise ValueError(f'{key}: frames mode requires start_frame and/or end_frame.')
                kf_dir = folder / 'keyframes'
                kf_dir.mkdir(exist_ok=True)
                if item.get('start_frame'):
                    src = local_file(root, item['start_frame'], IMAGE_EXTS, f'{key} start_frame')
                    dest = kf_dir / f'{key}_start{src.suffix.lower()}'
                    shutil.copyfile(src, dest)
                    header.append(f'START FRAME: {dest.relative_to(folder).as_posix()}')
                if item.get('end_frame'):
                    src = local_file(root, item['end_frame'], IMAGE_EXTS, f'{key} end_frame')
                    dest = kf_dir / f'{key}_end{src.suffix.lower()}'
                    shutil.copyfile(src, dest)
                    header.append(f'END FRAME:   {dest.relative_to(folder).as_posix()}')
            elif mode == 'scenebuilder':
                action = item.get('action')
                if action not in ('extend', 'jump_to'):
                    raise ValueError(f'{key}: scenebuilder mode requires action "extend" or "jump_to".')
                header.append(f'SCENEBUILDER ACTION: {action}')
                if item.get('source_clip'):
                    header.append(f'CONTINUES FROM: {item["source_clip"]}')
            elif item.get('text_only') is not True:
                raise ValueError(f'{key}: text mode requires explicit "text_only": true.')

            txt = '\n'.join(header) + '\n\nPROMPT:\n---\n' + body + '\n---\n\nPASS TEST: ' + accept + '\n'
            (folder / 'prompts' / f'{key}-{mode}.txt').write_text(txt, encoding='utf8')
            brief_lines.append(f'{idx}. `{key}` — {mode} (Veo 3.1 {tier.title()}, {sec:g}s, {aspect}) -> return `{key}.mp4`')
            w.writerow([key, 'video', sec, 'yes' if required else 'no', f'{key}.mp4', idx, aspect, accept, 'yes' if native else 'no'])

    (folder / '00-FLOW-AGENT-BRIEF.md').write_text('\n'.join(brief_lines) + '\n', encoding='utf8')
    return len(shots)


def pack_audio_cues(data: dict, folder: Path, kind: str) -> int:
    cues = req_list(data, 'cues')
    seen = set()
    with (folder / 'Expected.csv').open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(['id', 'kind', 'target_seconds', 'required', 'return_file', 'priority', 'acceptance'])
        for idx, item in enumerate(cues, 1):
            key = valid_id(item.get('id'))
            if key.casefold() in seen:
                raise ValueError(f'Duplicate cue ID {key}.')
            seen.add(key.casefold())
            sec = float(item['seconds'])
            if not math.isfinite(sec) or sec <= 0:
                raise ValueError(f'Invalid seconds for {key}.')
            required = item.get('required', True)
            if not isinstance(required, bool):
                raise ValueError('required must be true or false.')
            prompt = req_str(item.get('prompt'), 'prompt')
            placement = req_str(item.get('placement'), 'placement')
            accept = req_str(item.get('accept'), 'accept')
            extra = ('Leave lyrics empty. Keep native download.' if kind == 'music'
                     else 'Dry isolated single event with clean lead and full decay. No voices or music.')
            (folder / f'{key}-prompt.txt').write_text(
                f'ID: {key} | TARGET: {sec:g}s\nPLACEMENT: {placement}\nNOTE: {extra}\n\nPROMPT:\n---\n{prompt}\n---\n\nPASS TEST: {accept}\n',
                encoding='utf8')
            w.writerow([key, 'music' if kind == 'music' else 'audio', sec, 'yes' if required else 'no', f'{key}.wav', idx, accept])
    return len(cues)


def pack(kind: str, plan_path: Path, target: Path) -> None:
    if target.suffix.lower() != '.zip' or target.exists():
        raise ValueError('Output must be a new .zip path that does not already exist.')
    data = json.loads(plan_path.read_text(encoding='utf-8-sig'))
    if not isinstance(data, dict):
        raise ValueError('Plan JSON must be an object.')
    root = plan_path.resolve().parent
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as work:
        folder = Path(work) / 'packet'
        folder.mkdir()
        if kind == 'voice':
            count = pack_voice(data, folder)
        elif kind == 'muse':
            count = pack_muse(data, folder, root)
        elif kind == 'flow':
            count = pack_flow(data, folder, root)
        else:
            count = pack_audio_cues(data, folder, kind)
        staged = Path(work) / 'out.zip'
        with ZipFile(staged, 'w', compression=ZIP_DEFLATED) as z:
            for p in sorted(folder.rglob('*')):
                if p.is_file():
                    z.write(p, p.relative_to(folder).as_posix())
        with ZipFile(staged) as z:
            if z.testzip() is not None:
                raise ValueError('ZIP readback verification failed.')
        with staged.open('rb') as src, target.open('xb') as dst:
            shutil.copyfileobj(src, dst)
    print(f'{count} {kind} item(s) -> {target}')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('kind', choices=('muse', 'flow', 'voice', 'music', 'sfx'))
    ap.add_argument('plan', type=Path)
    ap.add_argument('output', type=Path)
    args = ap.parse_args()
    try:
        pack(args.kind, args.plan, args.output)
    except (OSError, TypeError, ValueError, json.JSONDecodeError) as exc:
        ap.error(str(exc))
