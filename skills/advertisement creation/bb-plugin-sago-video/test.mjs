import test from 'node:test'
import assert from 'node:assert/strict'
import {createFakePluginHost} from '@get-bb/plugin-sdk/testing'
import plugin from './server.ts'
import {blank, stages, roles, prompt} from './studio.ts'

async function setup(t) {
  const {bb, harness} = createFakePluginHost({pluginId: 'sago-video'})
  t.after(() => harness.lifecycle.dispose())
  await plugin(bb)
  return harness.behavior
}

test('The sidebar and agent can resume the same film, without stale edits', async t => {
  const h = await setup(t)
  assert.deepEqual(await h.callRpc('list', null), [])
  const draft = {...blank(), title:'கடை', goal:'Show the owner why the bill changed.'}
  const f = await h.callRpc('save', {base:null, draft})
  assert.equal(f.revision, 1)
  const command = async (...args) => {
    const result = await h.runCli([...args, '--json'])
    assert.equal(result.exitCode, 0, result.stderr)
    return JSON.parse(result.stdout)
  }
  assert.equal((await command('list'))[0].title, draft.title)
  assert.equal((await command('show', f.id)).language, 'Tamil')
  const newer = await command('mark', f.id, '1', 'source', 'Take 1 cleared')
  assert.equal(newer.revision, 2)
  assert.match((await command('prompt', f.id, 'director')).text, /Take 1 cleared/)
  await assert.rejects(h.callRpc('save', {base:{id:f.id,revision:1}, draft}))
  const running = await command('focus', f.id, '2', 'edit')
  assert.equal(running.stage, 'edit')
  assert.equal((await h.callRpc('list', null))[0].notes.source, 'Take 1 cleared')
  assert.match((await command('prompt', f.id)).text, /Perform the edit/)
  assert.equal((await h.runCli(['remove',f.id,'2'])).exitCode, 1)
  assert.equal((await command('remove', f.id, '3')).id, f.id)
  assert.deepEqual(await h.callRpc('list', null), [])
})

test('Invalid briefs and overlapping changes cannot silently replace data', async t => {
  const h = await setup(t)
  await assert.rejects(h.callRpc('save', {base:null,draft:blank()}))
  for(const args of [['start', 'missing goal'], ['show','bad'],['unrecognized']]) {
    assert.notEqual((await h.runCli(args)).exitCode, 0)
  }
  const r = await h.runCli(['start','Counter','Explain a new service','Tamil','9:16','--json'])
  const {id,revision} = JSON.parse(r.stdout)
  const results = await Promise.all(['source','ideas'].map(s => h.runCli(['mark',id,String(revision),s,'Take 2'])))
  assert.deepEqual(results.map(x => x.exitCode).sort(), [0,1])
  const stored = (await h.callRpc('list',null))[0]
  assert.equal(stored.revision,2)
  assert.equal(stored.aspect,'9:16')
  assert.equal(Object.keys(stored.notes).length,1)
  await h.callRpc('remove',{id,revision:2})
})

test('All stages and assignments preserve the brief and restrict handoff', () => {
  for (const stage of stages) for (const role of roles) {
    const text = prompt({...blank(), title:'Test', goal:'ஐந்து', stage},role)
    assert.match(text, /ஐந்து/)
    assert.match(text, /"language": "Tamil"/)
    assert.match(text, /verify permissions separately/)
  }
  assert.match(prompt({...blank(),stage:'submit'},'director'),/Never grant access/)
})


test('Director prompts stop at choices and returns, specialists stay scoped', () => {
  const at = stage => prompt({...blank(),stage},'director')
  assert.match(at('source'), /Stop for unresolved answers/)
  assert.match(at('ideas'), /Astra, Gemini Neon and Claude Opus/)
  assert.match(at('ideas'), /visible bb child threads/)
  assert.match(at('ideas'), /same brief/)
  assert.match(at('ideas'), /original author in the same thread/)
  assert.match(at('edit'), /actual renders and joins/)
  assert.match(at('ideas'), /stop for the creator's choice/)
  assert.match(at('production'), /timed screenplay/)
  assert.match(at('production'), /lip sync/)
  assert.match(at('production'), /Stop for requested material/)
  assert.match(at('edit'), /stop for missing takes/)
  for (const role of roles.filter(r => r !== 'director')) {
    const text = prompt({...blank(),stage:'ideas'},role)
    assert.match(text, /Stay within this assignment/)
    assert.doesNotMatch(text, /visible bb child threads/)
  }
})
