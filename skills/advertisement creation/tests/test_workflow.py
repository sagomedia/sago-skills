"""Offline end-to-end checks. All fixtures are generated in a temporary directory."""
import csv
import json
import os
from pathlib import Path
import re
import shutil
import subprocess as sp
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / 'muse-video-editor'
TOOLS = SKILL / 'scripts'
MEDIA = bool(shutil.which('ffmpeg') and shutil.which('ffprobe'))


class Workflow(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory(prefix='video test ')
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name)
        self.plan = self.path / 'input.json'

    def cmd(self, *args, good=True):
        result = sp.run(args, cwd=self.path, capture_output=True, text=True, encoding='utf8',
                        env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'})
        if good:
            self.assertEqual(result.returncode, 0, result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0)
        return result.stdout

    def packet(self, kind, data, good=True):
        self.plan.write_text(json.dumps(data, ensure_ascii=False), encoding='utf8')
        out = self.path / (kind + '.zip')
        self.cmd(sys.executable, TOOLS / 'packets.py', kind, self.plan, out, good=good)
        return out

    def test_bundles_and_links(self):
        self.cmd(sys.executable, ROOT / 'bundle.py', '--out', self.path)
        for archive in ('SAGO-Video-Portable.zip','SAGO-Video-bb.zip'):
            with ZipFile(self.path / archive) as z:
                self.assertIsNone(z.testzip())
                self.assertEqual(any(x.endswith('/scripts/crew.py') for x in z.namelist()),
                                 archive == 'SAGO-Video-bb.zip')
                self.assertEqual(sum(f.endswith('/SKILL.md') for f in z.namelist()), 1)
                self.assertFalse(any(re.search(r'node_modules|__pycache__|\.(?:wav|mp4|zip)$', p) for p in z.namelist()))
        for skill in [SKILL, ROOT / 'bb-plugin-sago-video' / 'skills' / 'sago-video']:
            for md in skill.rglob('*.md'):
                for link in re.findall(r'\]\(([^)]+)\)', md.read_text(encoding='utf8')):
                    if '://' not in link:
                        self.assertTrue((md.parent / link.split('#')[0]).is_file(), link)
        for p in SKILL.rglob('*'):
            if p.is_file() and p.suffix in ('.md','.py','.yaml'):
                self.assertIsNone(re.search(r'(?im)\bbb (?:provider|plugin|thread|skill|sago-video)|BB_THREAD_STORAGE|@get-bb', p.read_text(encoding='utf8')))

    def test_voice_order_exact_text_and_rejections(self):
        turns = [dict(role=r, style=s, text=t) for r,s,t in [
            ('A','Calm','தயாரா?'),('B','Friendly','தயார்.'),('B','Friendly','வாங்க!'),
            ('A','Calm','₹7 <short pause> சரியா?')]]
        plan = dict(voices={'A':'Lower pitch', 'B':'Warm medium pitch'},
                    approved_tags=['<short pause>'], turns=turns)
        for bad in [dict(role='C'), dict(style='Invented'), dict(text='A: test'),
                    dict(text='<unlisted>'), dict(text='[pause]'), dict(text='')]:
            self.assertFalse(self.packet('voice', {**plan,'turns':turns+[{**turns[0], **bad}]}, False).exists())
        out = self.packet('voice', plan)
        with ZipFile(out) as z:
            blocks = json.loads(z.read('Blocks.json'))['blocks']
            self.assertEqual([b['speaker'] for b in blocks], [1,2,1])
            self.assertEqual(z.read('02-speaker-2.txt').decode(), 'தயார்.\nவாங்க!')
            self.assertIn('Provisional', z.read('Assignment.txt').decode())
            self.assertEqual(blocks[-1]['text'], turns[-1]['text'])
        old = out.read_bytes()
        self.packet('voice', plan, False)
        self.assertEqual(out.read_bytes(), old)

    def test_shot_and_music_manifest(self):
        # Byte-preservation fixture. Content is reviewed separately by the editor.
        ref = self.path / 'source.png'
        ref.write_bytes(b'fixture')
        one = dict(id='M01', source=ref.name, seconds=8, aspect='16:9',
                   prompt='Hold on three chairs.', accept='Keep all three in place.')
        for values in [[one, {**one, 'id':'m01'}], [{**one,'source':'../source.png'}],
                       [{**one,'id':'../M02'}], [{**one,'seconds':True}]]:
            self.assertFalse(self.packet('muse', {'shots':values}, False).exists())
        with ZipFile(self.packet('muse', {'shots':[one]})) as z:
            self.assertEqual(z.read('M01.png'), ref.read_bytes())
            self.assertEqual(z.read('M01-motion.txt').decode(), one['prompt'])
            self.assertIn('M01.mp4', z.read('Expected.csv').decode('utf-8-sig'))
        cue = dict(id='B01', placement='Intro', seconds=15, prompt='Original instrumental. No voice.', accept='Clean tail.')
        with ZipFile(self.packet('music', {'cues':[cue,{**cue, 'id':'B02','placement':'Ending'}]})) as z:
            self.assertEqual(len([f for f in z.namelist() if f.endswith('-prompt.txt')]), 2)
            self.assertIn('lyrics field empty', z.read('B02-placement.txt').decode())

    def linked_plan(self, mode):
        (self.path / 'portrait.png').write_bytes(b'reference fixture')
        shot = dict(id='M02', aspect='16:9', seconds=4, source='portrait.png',
                    prompt='Hold on the tailor.', accept='Match the shirt and eyeline.')
        line = dict(id='V01', shot='M02', role='Tailor', mode=mode, style='Friendly',
                    text='தயார். வாங்கிக்கலாம்.', timing='Begin after the look up at 0.5 seconds.',
                    delivery='Warm conversational Tamil.')
        return dict(lines=[line], shots=[shot], voices={'Tailor':'Warm, medium pitch'})

    def test_linked_sync_voice_then_motion(self):
        plan = self.linked_plan('sync')
        cue, shot = plan['lines'][0], plan['shots'][0]
        self.assertFalse(self.packet('muse', plan, False).exists())
        with ZipFile(self.packet('voice', plan)) as z:
            assignment = z.read('Assignment.txt').decode()
            self.assertEqual(z.read('01-speaker-1.txt').decode(), cue['text'])
            self.assertIn('lip sync', assignment)
            self.assertEqual(assignment.count(cue['text']), 1)
            self.assertEqual(json.loads(z.read('Blocks.json'))['blocks'][0]['cues'][0]['shot'], shot['id'])
        cue['audio'] = 'voice.wav'
        self.assertFalse(self.packet('muse', plan, False).exists())
        (self.path / cue['audio']).write_bytes(b'approved audio fixture')
        conflict = dict(shot, prompt='Keep the mouth quiet for this reply.')
        self.assertFalse(self.packet('muse', dict(plan, shots=[conflict]), False).exists())
        with ZipFile(self.packet('muse', plan)) as z:
            motion = z.read('M02-motion.txt').decode()
            self.assertIn('Lip sync to M02-V01.wav', motion)
            self.assertEqual(z.read('M02-V01.wav'), b'approved audio fixture')
            for field in ('id','shot','role','timing','delivery','text'):
                self.assertIn(cue[field], motion)
                self.assertIn(cue[field], assignment)

    def test_native_one_master_and_rejections(self):
        plan = self.linked_plan('native')
        cue = plan['lines'][0]
        del plan['voices'], cue['style']
        self.assertFalse(self.packet('voice', plan, False).exists())
        for patch in [dict(audio='second.wav'),dict(mode='unknown'),dict(shot='M04'),
                      dict(text='Tailor: test'),dict(text='[angry] words'),dict(text='<unlisted>')]:
            self.assertFalse(self.packet('muse', dict(plan, lines=[dict(cue, **patch)]), False).exists())
        for extra in [dict(approved_tags=[cue['text']]),dict(turns=[cue]),
                      dict(lines=[cue,dict(cue,id='v01')]),dict(lines=[cue,dict(cue,id='V02',mode='sync')])]:
            self.assertFalse(self.packet('muse', dict(plan, **extra), False).exists())
        with ZipFile(self.packet('muse', plan)) as z:
            motion = z.read('M02-motion.txt').decode()
            self.assertIn('natural synchronized lips', motion)
            self.assertIn(cue['text'], motion)
            self.assertIn('clean speech audio', motion)
            row = next(csv.DictReader(z.read('Expected.csv').decode('utf-8-sig').splitlines()))
            self.assertEqual(row['native_audio'], 'yes')

    def test_offscreen_and_narration_keep_the_listener_quiet(self):
        plan = self.linked_plan('offscreen')
        first = plan['lines'][0]
        plan['lines'].append(dict(first, id='V02', role='Guide', mode='narration', text='A firm stitch.'))
        plan['voices']['Guide'] = 'Calm and clear'
        with ZipFile(self.packet('voice', plan)) as z:
            self.assertIn('Off screen', z.read('Assignment.txt').decode())
            self.assertIn('Narration', z.read('Assignment.txt').decode())
            self.assertEqual(z.read('02-speaker-2.txt').decode(), 'A firm stitch.')
        with ZipFile(self.packet('muse', plan)) as z:
            motion = z.read('M02-motion.txt').decode()
            self.assertEqual(motion.count('Do not animate the listener'), 2)
            self.assertNotIn(first['text'], motion)
            self.assertNotIn('A firm stitch.', motion)

    def test_visual_only_requires_explicit_text_only_or_reference(self):
        shot = dict(id='M03', seconds=3, aspect='9:16', prompt='A red button rolls to a stop.',
                    accept='The button settles. No speech.')
        self.assertFalse(self.packet('muse', dict(shots=[shot]), False).exists())
        shot['text_only'] = True
        self.assertFalse(self.packet('muse', dict(shots=[dict(shot,source='missing.png')]), False).exists())
        with ZipFile(self.packet('muse', dict(shots=[shot]))) as z:
            self.assertEqual(sorted(z.namelist()), ['Expected.csv','M03-motion.txt'])
            self.assertEqual(z.read('M03-motion.txt').decode(), shot['prompt'])

    def test_mapped_ingredients_and_audio(self):
        plan = self.linked_plan('sync')
        shot = plan['shots'][0]
        del shot['source']
        shot['inputs'] = [dict(slot='subject',file='portrait.png',use='Tailor'),
                          dict(slot='object',file='button.jpg',use='Blue button')]
        plan['lines'][0]['audio'] = 'line.wav'
        (self.path/'line.wav').write_bytes(b'clean recording')
        self.assertFalse(self.packet('muse',plan,False).exists())
        (self.path/'button.jpg').write_bytes(b'button')
        for change in [dict(source='portrait.png'),dict(text_only=True),
                       dict(inputs=[dict(slot='clip',file='portrait.png',use='wrong type')]),
                       dict(inputs=[dict(slot='first',file='portrait.png',use='start')]*2),
                       dict(inputs=[dict(slot='subject',file='../portrait.png',use='outside')])]:
            self.assertFalse(self.packet('muse',dict(plan,shots=[dict(shot,**change)]),False).exists())
        with ZipFile(self.packet('muse',plan)) as z:
            guide=z.read('M02-inputs.txt').decode()
            for name in ['inputs/M02/01-subject.png','inputs/M02/02-object.jpg','M02-V01.wav']:
                self.assertIn(name,guide)
                self.assertIn(name,z.namelist())
            self.assertIn('Blue button',guide)
            self.assertEqual(z.read('inputs/M02/02-object.jpg'),b'button')
            self.assertNotIn(str(self.path),guide)
            self.assertIn('தயார்',z.read('M02-motion.txt').decode())

    def test_effect_only(self):
        cue = dict(id='F01', seconds=2, prompt='One door bell.', placement='Door opens.', accept='Full decay.')
        plan = dict(cues=[cue])
        self.assertFalse(self.packet('voice', plan, False).exists())
        with ZipFile(self.packet('sfx', plan)) as z:
            placement = z.read('F01-placement.txt').decode()
            self.assertIn('Door opens.\nKeep the effect isolated', placement)
            self.assertNotIn('lyrics', placement)
            self.assertIn('F01,audio,', z.read('Expected.csv').decode('utf-8-sig'))

    @unittest.skipUnless(MEDIA, 'FFmpeg and FFprobe required')
    def test_native_return_requires_audio_stream(self):
        with ZipFile(self.packet('muse', self.linked_plan('native'))) as z:
            z.extract('Expected.csv', self.path)
        incoming = self.path / 'returns'
        incoming.mkdir()
        clip = incoming / 'M02.mp4'
        self.cmd('ffmpeg','-nostdin','-loglevel','error','-f','lavfi','-i','color=red:s=160x90:r=24',
                 '-t','4','-an','-c:v','libx264','-threads','1',clip)
        check = (sys.executable, TOOLS / 'check_returns.py', self.path / 'Expected.csv', incoming)
        self.assertIn('inspect manually', self.cmd(*check,good=False))
        silent = self.path / 'silent.mp4'
        clip.rename(silent)
        self.cmd('ffmpeg','-nostdin','-loglevel','error','-i',silent,'-f','lavfi','-i','sine=440',
                 '-t','4','-c:v','copy','-c:a','aac',clip)
        self.assertIn('on length', self.cmd(*check))

    @unittest.skipUnless(MEDIA, 'FFmpeg and FFprobe required')
    def test_odd_frame_join_and_refusals(self):
        parts = []
        for name, color, frames in [("one's take.mp4",'red',25), ('two.mp4','blue',23)]:
            self.cmd('ffmpeg','-nostdin','-loglevel','error','-f','lavfi','-i',f'color={color}:s=160x90:r=24',
                     '-frames:v', str(frames), '-an','-pix_fmt','yuv420p','-c:v','libx264','-threads','1', name)
            parts.append(dict(file=name, frames=frames))
        self.cmd('ffmpeg','-nostdin','-loglevel','error','-f','lavfi','-i','anullsrc=r=48000:cl=stereo',
                 '-t','2','-c:a','pcm_s24le','Mix.wav')
        plan = dict(parts=parts, mix='Mix.wav', language='tam', fps=24)
        cmd = (sys.executable, TOOLS / 'finish.py', 'assemble', self.plan, 'test.mp4')
        self.plan.write_text(json.dumps({**plan,'parts':parts[:1]}), encoding='utf8')
        self.cmd(*cmd,good=False)
        self.assertFalse((self.path/'test.mp4').exists())
        self.plan.write_text(json.dumps(plan), encoding='utf8')
        result=json.loads(self.cmd(*cmd))
        self.assertEqual((result['checked_frames'],result['language'],result['decode']), (48,'tam','ok'))
        self.cmd(*cmd,good=False)
        check=(sys.executable, TOOLS/'finish.py','check','test.mp4','--fps','24','--frames')
        self.assertEqual(json.loads(self.cmd(*check,'48'))['sha256'], result['sha256'])
        self.cmd(*check,'49',good=False)

    @unittest.skipUnless(MEDIA, 'FFmpeg and FFprobe required')
    def test_returns_detect_incomplete_downloads(self):
        incoming = self.path / 'returns'
        incoming.mkdir()
        p = incoming / 'M01.mp4'
        plan = self.path / 'Expected.csv'
        plan.write_text('id,kind,target_seconds,required\nM01,video,2,yes\nM02,video,1,no\n')
        cmd=(sys.executable, TOOLS / 'check_returns.py', plan, incoming)
        self.assertIn('missing', self.cmd(*cmd,good=False))
        self.cmd('ffmpeg','-nostdin','-loglevel','error','-f','lavfi','-i','testsrc2=s=160x90:r=24',
                 '-t','2','-an','-c:v','libx264','-threads','1','-movflags','+faststart',p)
        rows=list(csv.DictReader(self.cmd(*cmd).splitlines()))
        self.assertEqual([r['status'] for r in rows], ['on length','optional'])
        (incoming/'alt').mkdir()
        other=incoming/'alt'/'m01.mp4'
        shutil.copyfile(p,other)
        self.assertIn('choose version',self.cmd(*cmd,good=False))
        other.rename(incoming/'spare.mp4')
        p.write_bytes(p.read_bytes()[:p.stat().st_size//2])
        self.assertIn('inspect manually', self.cmd(*cmd,good=False))


if __name__ == '__main__':
    unittest.main()
