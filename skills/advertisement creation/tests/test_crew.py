"""Exercise the real dispatch logic with an in-memory bb host. No workers or quota."""
from argparse import Namespace
from importlib.util import module_from_spec, spec_from_file_location
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch


root = Path(__file__).resolve().parents[1]
spec = spec_from_file_location('crew', root / 'bb-plugin-sago-video/skills/sago-video/scripts/crew.py')
crew = module_from_spec(spec)
spec.loader.exec_module(crew)


class Crew(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.job = Path(tmp.name)
        env = patch.dict(os.environ, BB_THREAD_ID='parent', BB_PROJECT_ID='project', BB_ENVIRONMENT_ID='env')
        host = patch.object(crew, 'bb', self.host)
        for ctx in (host, env):
            ctx.start()
            self.addCleanup(ctx.stop)
        self.models = {'one': ['writer-a'], 'two': ['writer-b','writer-c'], 'offline': []}
        self.children = {}
        self.turns = []
        self.prompt = self.job / 'brief.txt'
        self.prompt.write_text('Show a repaired cuff in a six-second Tamil spot.', encoding='utf8')

    def host(self, group, action, *args, **kwargs):
        if group == 'provider':
            if action == 'list':
                return [dict(id=k, available=bool(v)) for k,v in self.models.items()]
            return [dict(id=m, supportedReasoningEfforts=[dict(reasoningEffort='high')])
                    for m in self.models[args[0]]]
        self.assertEqual(group, 'thread')
        value = lambda key: args[args.index(key)+1]
        if action == 'spawn':
            self.assertIn('--parent-self', args)
            self.assertEqual(value('--visibility'), 'visible')
            self.assertEqual(value('--environment'), 'env')
            self.assertEqual(value('--project'), 'project')
            tid = 'child-' + str(len(self.children))
            self.children[tid] = dict(thread=dict(crew.context(), id=tid, status='idle',
                providerId=value('--provider'),visibility='visible'),
                executionOptions=dict(model=value('--model'),reasoningLevel='high'), seq=1)
            self.turns.append((tid, Path(value('--prompt-file')).read_text()))
            return self.children[tid]['thread']
        tid = args[0]
        ref = self.children[tid]
        if action == 'tell':
            self.turns.append((tid, Path(value('--message-file')).read_text()))
            ref['seq'] += 12
            return dict(threadId=tid, messageSequence=ref['seq'])
        if action == 'show':
            return ref
        if action == 'output':
            return dict(output=ref.get('answer','One original treatment'))
        if action == 'log':
            return [dict(seq=ref['seq'],type='client/turn/requested'),
                    dict(seq=ref['seq']+1,type='turn/completed', data=dict(status='completed'))]
        self.fail(action)

    def run_action(self, action, **changes):
        options = dict(job=self.job, key='a', provider='one', model='writer-a', effort='high',
                       title='Cuff · Author', prompt=self.prompt, send=True, latest=False)
        return crew.dispatch(Namespace(action=action, **{**options, **changes}))

    def test_same_brief_independent_children_and_single_revision(self):
        self.assertFalse(self.run_action('start',send=False)['sent'])
        self.assertFalse(self.turns)
        for key, provider in [('a','one'),('b','two'),('c','two')]:
            self.run_action('start',key=key,provider=provider,model='writer-'+key)
        self.assertEqual(len(self.children),3)
        self.assertEqual({msg for _,msg in self.turns},{self.prompt.read_text()})
        with self.assertRaises(ValueError):
            self.run_action('start')
        self.prompt.write_text('Change only the opening for B.')
        self.run_action('revise',key='b')
        self.assertEqual(self.turns[-1], ('child-1', self.prompt.read_text()))
        self.assertEqual(self.run_action('read',key='b')['turn'], 13)
        self.assertEqual(self.run_action('read')['turn'], 1)
        with self.assertRaises(ValueError):
            self.run_action('revise',key='b')
        self.assertEqual(len(self.turns),4)
        self.assertNotIn('opening', (self.job/'b/child.json').read_text())

    def test_wrong_parent_busy_and_changed_model_cannot_receive_notes(self):
        self.run_action('start')
        self.prompt.write_text('Keep the old closing frame.')
        ref = self.children['child-0']
        for change in [dict(parentThreadId='foreign'), dict(visibility='hidden'), dict(status='active'),
                       dict(archivedAt=8), dict(queuedMessageCount=2), dict(environmentId='other')]:
            with patch.dict(ref['thread'],change), self.assertRaises(ValueError):
                self.run_action('revise')
        with patch.dict(ref['executionOptions'],model='unrelated'), self.assertRaises(ValueError):
            self.run_action('revise')
        self.assertEqual(len(self.turns),1)

    def test_no_substitution_or_blind_retry(self):
        for change in [dict(effort='unknown'),dict(model='invented'),dict(provider='offline')]:
            with self.assertRaises(ValueError):
                self.run_action('start',**change)
        self.assertFalse(self.turns)
        self.run_action('start')
        self.prompt.write_text('New note.')
        (self.job/'a/sending.json').write_text('{}')
        for op in ['read','revise']:
            with self.assertRaises(ValueError):
                self.run_action(op)
        self.assertEqual(len(self.turns),1)

    def test_direct_creator_feedback_and_empty_return(self):
        self.run_action('start')
        self.children['child-0']['seq'] = 35
        with self.assertRaises(ValueError):
            self.run_action('read')
        self.assertEqual(self.run_action('read', latest=True)['turn'],35)
        self.children['child-0']['answer'] = ''
        with self.assertRaises(ValueError):
            self.run_action('read', latest=True)
        self.run_action('attach', key='restored', id='child-0')
        self.assertEqual(len(self.turns),1)
        entry=json.loads((self.job/'restored/child.json').read_text())
        self.assertEqual(entry['id'],'child-0')


if __name__ == '__main__':
    unittest.main()
