import { randomUUID } from "node:crypto"
import { defineRpcContract, type BbPluginApi } from "@get-bb/plugin-sdk"
import { z } from "zod"
import { blank, flow, prompt, roles, stages, type Brief, type Film } from "./studio.ts"

const code = z.string().regex(/^[0-9a-f]{12}$/)
const version = z.number().int().positive()
const stage = z.enum(stages)
const role = z.enum(roles)
const brief = z.strictObject({
  title: z.string().trim().min(1).max(120), goal: z.string().trim().min(1).max(2000),
  viewer: z.string().trim().max(400), sources: z.string().trim().max(3000),
  language: z.string().trim().min(1).max(100), aspect: z.string().trim().min(1).max(60),
  length: z.string().trim().max(100), stage,
  notes: z.partialRecord(stage, z.string().trim().min(1).max(1600)),
})
const identity = z.strictObject({ id: code, revision: version })
const film = brief.extend({ ...identity.shape, updated: z.string() })
const save = z.strictObject({ draft: brief, base: identity.nullable() })

export const rpcContract = defineRpcContract({
  list: {input: z.null(), output: z.array(film)},
  save: {input: save, output: film},
  remove: {input: identity, output: z.object({id: code})},
})

const commands = [
  ["list", "List saved production briefs", ""],
  ["start", "Save a new brief", " \"title\" \"goal\" [language] [aspect]"],
  ["show", "Read a brief, stage notes and revision", " <id>"],
  ["prompt", "Prepare an assignment without starting work", " <id> [director|story|proof|picture|sound|review]"],
  ["focus", "Choose the active stage", " <id> <revision> <source|ideas|production|edit|submit>"],
  ["mark", "Record evidence for one stage", " <id> <revision> <stage> \"note\""],
  ["remove", "Delete only a saved brief", " <id> <revision>"],
].map(([name, summary, args]) => ({name, summary, usage: "bb sago-video " + name + args + " [--json]"}))

export default async function plugin(bb: BbPluginApi) {
  const kv = bb.storage.kv
  const prefix = "film/"
  // Serialize the read/compare/write cycle for clients of this plugin instance.
  let tail: Promise<void> = Promise.resolve()
  function serial<T>(fn: () => Promise<T>): Promise<T> {
    const result = tail.then(fn)
    tail = result.then(() => {}, () => {})
    return result
  }
  async function read(id: string): Promise<Film> {
    const item = await kv.get(prefix + code.parse(id))
    if (!item) throw new Error("Brief no longer exists. Refresh the list.")
    return film.parse(item)
  }
  async function list() {
    const keys = await kv.list(prefix)
    const items = await Promise.all(keys.map(key => read(key.slice(prefix.length))))
    return items.sort((a, b) => b.updated.localeCompare(a.updated))
  }
  async function current(base: z.infer<typeof identity>) {
    const item = await read(base.id)
    if (base.revision !== item.revision) throw new Error("A newer revision exists. Reload and compare before saving.")
    return item
  }
  function changed() {
    bb.realtime.publish("film-changed", {refresh: true})
  }
  async function write(draft: Brief, previous?: Film) {
    const id = previous?.id ?? randomUUID().replaceAll("-", "").slice(0, 12)
    if (!previous && await kv.get(prefix + id)) throw new Error("ID collision. Save again.")
    const item = film.parse({...draft, id, revision: (previous?.revision ?? 0) + 1, updated: new Date().toISOString()})
    await kv.set(prefix + id, item)
    changed()
    return item
  }
  const store = (value: z.infer<typeof save>) => serial(async () => {
    const {draft, base} = save.parse(value)
    return write(draft, base ? await current(base) : undefined)
  })
  const remove = (base: z.infer<typeof identity>) => serial(async () => {
    const {id} = await current(identity.parse(base))
    await kv.delete(prefix + id)
    changed()
    return {id}
  })
  bb.rpc.register(rpcContract, {list: () => serial(list), save: store, remove})

  const usage = commands.map(c => c.usage).join("\n")
  const summary = (f: Film) => [f.id, "r" + f.revision, flow[f.stage].label, f.language, f.aspect, f.title].join("  ")
  bb.cli.register({
    name: "sago-video", summary: "Prepare a SAGO film brief, direct the edit and checkpoint each stage.", commands,
    async run(argv) {
      const json = argv.at(-1) === "--json"
      const [cmd, ...args] = json ? argv.slice(0, -1) : argv
      const [id, rev, focus, note] = args
      function reply(value: unknown, text?: string) {
        return {exitCode: 0, stdout: json ? JSON.stringify(value) : (text ?? JSON.stringify(value, null, 2))}
      }
      try {
        if (!cmd || ["help", "--help", "-h"].includes(cmd)) return reply(commands, usage)
        if (cmd === "list" && !args.length) {
          const rows = await serial(list)
          return reply(rows.map(({id, revision, stage, language, aspect, title, updated}) =>
            ({id, revision, stage, language, aspect, title, updated})), rows.map(summary).join("\n") || "No saved briefs.")
        }
        if (cmd === "start" && args.length >= 2 && args.length <= 4) {
          const [title, goal, language = "Tamil", aspect = "16:9"] = args
          const row = await store({base: null, draft: {...blank(), title, goal, language, aspect}})
          return reply(row, summary(row))
        }
        if (cmd === "show" && args.length === 1) return reply(await serial(() => read(id)))
        if (cmd === "prompt" && args.length >= 1 && args.length <= 2) {
          const row = await serial(() => read(id))
          const text = prompt(row, role.parse(args[1] ?? "director"), row)
          return reply({text}, text)
        }
        if ((cmd === "mark" && args.length === 4) || (cmd === "focus" && args.length === 3)) {
          const row = await serial(async () => {
            const old = await current(identity.parse({id, revision: Number(rev)}))
            const key = stage.parse(focus)
            const update = cmd === "mark" ? {notes: {...old.notes, [key]: note}} : {stage: key}
            return write({...old, ...update}, old)
          })
          return reply(row, summary(row))
        }
        if (cmd === "remove" && args.length === 2) {
          return reply(await remove({id, revision: Number(rev)}), "Removed saved brief " + id + ".")
        }
        return {exitCode: 2, stderr: usage}
      } catch (e) {
        const message = e instanceof z.ZodError ? e.issues.map(x => x.path.join(".") + " " + x.message).join("\n")
          : e instanceof Error ? e.message : "Could not update this production."
        return {exitCode: 1, stderr: message}
      }
    },
  })
}
