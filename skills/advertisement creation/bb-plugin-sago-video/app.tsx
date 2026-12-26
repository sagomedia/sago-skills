import { useCallback, useEffect, useRef, useState } from "react"
import { definePluginApp, useBbContext, useBbNavigate, useRealtime, useRpc } from "@get-bb/plugin-sdk/app"
import type { rpcContract } from "./server"
import { stages, roles, assignments, flow, blank, prompt, type Brief, type Film, type Role } from "./studio.ts"
import "./studio.css"

function draftOf(film: Film): Brief {
  const { id, revision, updated, ...draft } = film
  return draft
}
const errorText = (e: unknown) => e instanceof Error ? e.message : String(e)
const pad = (x: number) => String(x).padStart(2, "0")

function Studio() {
  const rpc = useRpc<typeof rpcContract>()
  const navigate = useBbNavigate()
  const {projectId} = useBbContext()
  const [films, setFilms] = useState<Film[]>([])
  const [loaded, setLoaded] = useState(false)
  const [base, setBase] = useState<Film | null>(null)
  const [draft, setDraft] = useState<Brief>(blank)
  const [role, setRole] = useState<Role>("director")
  const [range, setRange] = useState("")
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState("")
  const [error, setError] = useState("")
  const [pending, setPending] = useState<Film | "new" | "remove" | null>(null)
  const [manualCopy, setManualCopy] = useState(false)
  const generation = useRef(0)
  const refresh = useCallback(() => {
    const seq = ++generation.current
    rpc.call("list").then(rows => {
      if (seq === generation.current) { setFilms(rows); setLoaded(true) }
    }, e => { if (seq === generation.current) setError(errorText(e)) })
  }, [rpc])
  useEffect(() => { refresh() }, [refresh])
  useRealtime("film-changed", refresh)
  const selected = films.find(item => item.id === base?.id)
  const stale = Boolean(base && loaded && selected?.revision !== base.revision)
  const dirty = JSON.stringify(draft) !== JSON.stringify(base ? draftOf(base) : blank())
  const {stage, notes} = draft
  const current = flow[stage]
  const valid = [draft.title, draft.goal, draft.language, draft.aspect].every(x => x.trim())
  const ready = valid && !busy && !pending
  const text = prompt(draft, role, base && !dirty && !stale ? base : undefined)
    + (role !== "director" && range.trim() ? "\n\nAssignment and boundaries\n" + range.trim() : "")

  function resetStatus() {
    setMessage(""); setError(""); setPending(null); setManualCopy(false)
  }
  function patch(values: Partial<Brief>) {
    resetStatus()
    setDraft({...draft, ...values})
  }
  function open(item: Film | null) {
    resetStatus()
    setDraft(item ? draftOf(item) : blank())
    setBase(item)
    setRole("director")
    setRange("")
  }
  function switchFilm(item: Film | "new") {
    if (dirty || range.trim()) setPending(item)
    else open(item === "new" ? null : item)
  }
  async function save(asNew = false) {
    if (!ready || (stale && !asNew)) return
    setBusy(true)
    resetStatus()
    try {
      const saved = await rpc.call("save", {draft, base: base && !asNew ? {id:base.id, revision:base.revision} : null})
      setFilms(old => [saved, ...old.filter(item => item.id !== saved.id)])
      setBase(saved)
      setDraft(draftOf(saved))
      setMessage("Saved revision " + saved.revision + ".")
      refresh()
    } catch(e) { setError(errorText(e)); refresh() }
    finally { setBusy(false) }
  }
  async function confirm() {
    if (!pending) return
    if (pending !== "remove") { open(pending === "new" ? null : pending); return }
    if (!base) return
    setBusy(true)
    try {
      await rpc.call("remove", {id:base.id, revision:base.revision})
      open(null)
      setFilms(old => old.filter(item => item.id !== base.id))
      setMessage("Brief removed. Media is unchanged.")
      refresh()
    } catch(e) { setError(errorText(e)); setPending(null); refresh() }
    finally { setBusy(false) }
  }
  async function copy() {
    resetStatus()
    try {
      await navigator.clipboard.writeText(text)
      setMessage("Assignment copied.")
    } catch { setManualCopy(true) }
  }
  function record(value: string) {
    const next = {...notes}
    if (!value.trim()) delete next[stage]
    else next[stage] = value
    patch({notes:next})
  }
  function compose() {
    if (!ready) return
    navigate.toCompose({...(projectId ? {projectId} : {}), initialPrompt:text, focusPrompt:true})
  }
  return <div className="sgv-root">
    <div className="sgv-page">
      <header>
        <h1><svg aria-hidden="true" width="30" height="30" viewBox="0 0 120 120" fill="currentColor">
          <path d="M0 0H112L78 43H43L8 77H0ZM0 120L43 77H78L112 43H120V80L80 120Z"/>
        </svg>SAGO <span>Video</span></h1>
        <div className="sgv-actions">
          <select aria-label="Saved productions" value={base?.id ?? ""} disabled={busy}
            onChange={e => {
              const film = films.find(f => f.id === e.target.value)
              if (film) switchFilm(film)
              else switchFilm("new")
            }}>
            <option value="">{loaded ? (films.length ? "Open a saved brief" : "No saved briefs") : "Loading…"}</option>
            {films.map(f => <option key={f.id} value={f.id}>{f.title} · {flow[f.stage].label} · r{f.revision}</option>)}
          </select>
          <button className="sgv-quiet" disabled={busy} onClick={() => switchFilm("new")}>＋ New</button>
        </div>
      </header>
      {pending && <aside role="alert">
        <span>{pending === "remove" ? "Delete this brief and its notes? Your media will stay in place." : "Discard unsaved changes and switch briefs?"}</span>
        <button disabled={busy} onClick={confirm}>{pending === "remove" ? "Delete brief" : "Switch"}</button>
        <button disabled={busy} onClick={() => setPending(null)}>Cancel</button>
      </aside>}
      {stale && !pending && <aside role="alert"><span>{selected ? "A newer revision is available. Keep a copy or reload the saved brief." : "This brief has been removed. Save a new copy to keep your changes."}</span>
        {selected && <button disabled={busy} onClick={() => switchFilm(selected)}>Reload</button>}
        <button disabled={!ready} onClick={() => save(true)}>Save a copy</button>
      </aside>}
      {error && <aside role="alert"><span>{error}</span><button onClick={() => {setError(""); refresh()}}>Refresh</button></aside>}
      <nav aria-label="Production stages">
        {stages.map((s,i) => <button key={s} aria-current={s === stage ? "step" : undefined}
          disabled={busy || !!pending} onClick={() => patch({stage:s})}>
          <small>{pad(i+1)}{notes[s] && <span aria-label="Has notes"> ●</span>}</small>{flow[s].label}
        </button>)}
      </nav>
      <div className="sgv-grid">
        <fieldset disabled={busy || !!pending}>
          <div className="sgv-row"><h2>Production brief</h2>
            <span className="sgv-status">{dirty ? "Unsaved" : base ? "Saved · r" + base.revision : "New brief"}</span>
          </div>
          <label>Film title<input autoComplete="off" value={draft.title} maxLength={120} placeholder="The pickup message" onChange={e => patch({title:e.target.value})}/></label>
          <label>Viewer <span>optional</span><input value={draft.viewer} maxLength={400} placeholder="Who needs to see this?" onChange={e => patch({viewer:e.target.value})}/></label>
          <label>What should they understand or do?
            <textarea rows={3} value={draft.goal} maxLength={2000} placeholder="Show a shop owner how to tell an order is ready, even if the customer still owes money." onChange={e => patch({goal:e.target.value})}/>
          </label>
          <div className="sgv-spec">
            <label>Language<input value={draft.language} maxLength={100} onChange={e => patch({language:e.target.value})}/></label>
            <label>Frame<input value={draft.aspect} maxLength={60} onChange={e => patch({aspect:e.target.value})}/></label>
            <label>Length<input value={draft.length} maxLength={100} placeholder="Flexible" onChange={e => patch({length:e.target.value})}/></label>
          </div>
          <label>Material &amp; constraints <span>optional</span>
            <textarea value={draft.sources} rows={3} maxLength={3000} placeholder="File names, approved script, links or edits to preserve" onChange={e => patch({sources:e.target.value})}/>
          </label>
          <p>Saved briefs are visible across this bb installation. Use non-sensitive references. Keep private footage and access keys out.</p>
          <div className="sgv-row">
            <button className="sgv-save" disabled={!ready || !dirty || stale} onClick={() => save()}>{busy ? "Saving…" : base ? "Save changes" : "Save brief"}</button>
            {base && <button className="sgv-remove" disabled={busy || stale} onClick={() => setPending("remove")}>Delete brief</button>}
          </div>
        </fieldset>
        <fieldset className="sgv-stage" disabled={busy || !!pending}>
          <div className="sgv-row"><div className="sgv-kicker">STAGE {pad(stages.indexOf(stage)+1)} / 05</div><span className="sgv-status">{Object.keys(notes).length} of 5 stages with notes</span></div>
          <h2>{current.title}</h2>
          <ul>{current.checks.map(line => <li key={line}>{line}</li>)}</ul>
          <label>{current.label} notes
            <textarea rows={3} value={notes[stage] ?? ""} maxLength={1600} placeholder={current.evidence} onChange={e => record(e.target.value)}/>
          </label>
          <div className="sgv-divider"/>
          <label>Prepare an assignment for
            <select value={role} onChange={e => {resetStatus();setRole(e.target.value as Role);setRange("")}}>
              {roles.map(k => <option key={k} value={k}>{assignments[k][0]}</option>)}
            </select>
          </label>
          {role !== "director" && <label>Scope for this pass <span>included in the prompt only</span>
            <textarea rows={2} value={range} maxLength={1400} onChange={e => {resetStatus();setRange(e.target.value)}} placeholder="Time range, input, boundaries and output folder"/>
          </label>}
          <details><summary>Preview assignment</summary><pre>{text}</pre></details>
          <div className="sgv-actions">
            <button className="sgv-main" disabled={!ready || stale} onClick={compose}>Open in composer ↗</button>
            <button className="sgv-quiet" disabled={!ready || stale} onClick={copy}>Copy prompt</button>
          </div>
          <p>{valid ? "Opens an empty draft for review. Existing text stays in place. Nothing is sent automatically." : "Enter a title, goal, language and frame to prepare your assignment."}</p>
          {manualCopy && <label>Select and copy the prompt<textarea readOnly rows={7} onFocus={e => e.currentTarget.select()} value={text}/></label>}
          <div role="status" aria-live="polite">{message}</div>
        </fieldset>
      </div>
    </div>
  </div>
}

export default definePluginApp(app => {
  app.slots.navPanel({ id:"studio", title:"SAGO Video", icon:"Clapperboard", path:"studio", component:Studio })
})
