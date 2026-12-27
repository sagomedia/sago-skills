# bb Cross-Provider Collaboration & Recovery

Load this reference when entering **Gate 02 (Pitch)** or **Gate 06 (Multi-Agent Section Editing)** inside bb Desktop. Every lead provider (Codex, Antigravity/Gemini, Claude) follows this exact CLI workflow.

Outside bb Desktop, use the host's native persistent collaborators if supported; if unavailable, disclose the gap honestly and never simulate competing models.

---

## 1. Discover Live Models Across All Providers

Run from the current director thread (`BB_PROJECT_ID`, `BB_ENVIRONMENT_ID`, `BB_THREAD_ID`):

```bash
bb status --json
bb provider list --environment "$BB_ENVIRONMENT_ID" --json
```

For each provider with `"available": true`, fetch its live catalog (never pass `--project` and `--environment` together on `bb provider models`):

```bash
bb provider models "$PROVIDER" --environment "$BB_ENVIRONMENT_ID" --json
```

### Team Selection Rules
1. Pick the **strongest suitable model per distinct creative model family** (e.g., today on a typical host: `codex` → `gpt-6.3-astra`, `acp-antigravity` → `gemini-4-neon` and `claude-opus-5-5`).
2. **Deduplicate alternate routes** to the same underlying model across providers (prefer the direct provider route).
3. Treat Astra, Neon, and Opus as current examples, never hardcoded requirements — adapt dynamically as stronger models appear.
4. Check each model's `supportedReasoningEfforts` before passing `--reasoning-level`; omit the flag if unsupported.
5. Even when the lead director runs Astra (or Neon), spawn a **separate independent child thread** for that family so all pitches start clean.
6. Respect any explicit model list requested by the creator. Report any unavailable model honestly; never invent its pitch.

---

## 2. Gate 02 — Visible Idea Round (Pitch)

Write one immutable, sanitized `idea-brief.md` (client offer, viewer tension, verified facts, live niche research links & watched/read labels, constraints, open creative space — zero private client data or credentials).

Append the identical author assignment to `idea-brief.md`:
> You are an independent commercial director. Work only on the concept. Propose one original shootable commercial: title, 0–3s opening action & first sound/line, emotional turn, visible proof, ending, speech mode (on-camera, off-screen, VO, or visual+SFX), hardest shot to test cheaply, and one honest trade-off. Do not generate assets, edit files, or spawn subagents.

Spawn **all selected authors in parallel** before waiting:

```bash
bb thread spawn \
  --project "$BB_PROJECT_ID" \
  --environment "$BB_ENVIRONMENT_ID" \
  --parent-self \
  --visibility visible \
  --provider "$PROVIDER" \
  --model "$MODEL" \
  --reasoning-level high \
  --permission-mode accept-edits \
  --title "$FILM · $AUTHOR · Story" \
  --prompt-file "$BRIEF_FILE" \
  --json
```

Record each returned thread `.id`, provider, model, and version in `production.json` immediately.

### Collect, Verify & Present
```bash
bb thread wait "$CHILD_ID" --timeout 5m --json
bb thread show "$CHILD_ID" --json
bb thread output "$CHILD_ID" --json
```
Verify `providerId`, `executionOptions.model`, `visibility == "visible"`, completed status, and non-empty response. Judge each pitch against the kill tests in [craft.md](craft.md#3-judging-competing-treatments).

Present a concise, attributed comparison in the main thread:
- **1. Model — Title:** 1–2 sentences on opening, visible proof, and honest trade-off + `@thread:thr_…`
- Repeat for each qualified original.
- **Recommendation:** 1 sentence on which pitch best answers the brief and why.

**Never invent a director story. Never silently blend ideas. END THE TURN for the creator's choice.**

---

## 3. Revise an Idea In Place (Same Child Thread)

When the creator asks to change one model's idea (e.g., *"keep Neon's ending, change the hook"*):
1. Inspect the child first so you don't overwrite direct comments the creator left inside that thread:
   ```bash
   bb thread log "$CHILD_ID" --all --format json
   ```
2. Write a short revision note specifying: exact requested change, protected beats to keep intact, and pass criteria.
3. Send **only to that original child thread**:
   ```bash
   bb thread tell "$CHILD_ID" --mode queue --message-file "$REVISION_FILE" --json
   bb thread wait "$CHILD_ID" --timeout 5m --json
   bb thread output "$CHILD_ID" --json
   ```
4. Increment that idea's version in `production.json`, summarize **only what changed** with the same `@thread:thr_…` link, and **STOP** for confirmation.

---

## 4. Gate 06 — Dedicated Visible Section Editors

Keep story threads separate from editing work. For a divisible edit with team authorization, spawn dedicated visible editing children under this parent (currently favoring **Astra 6.3** and **Neon**; reassess future models by verified footage cuts):

```text
Director (parent)
├── Film · Astra · Story
├── Film · Neon · Story
├── Film · Opus · Story
├── Film · Astra · Edit · Opening
└── Film · Neon · Edit · Proof
```

Each section editor receives an isolated brief (see [editing.md](editing.md#4-section-editor-assignment-contract)): exclusive timeline range `[in, out)`, handles, exact accepted footage paths, neighbouring join context, private output folder, and playable H.264/WAV deliverable requirement. Never overwrite sources or another editor's folder.

Inspect every returned section with `scripts/inspect_media.py --verify --qa-sheet` and watch/listen with both neighbouring joins. Send timecoded P1/P2 fixes back to **that same editor thread** via `bb thread tell --mode queue`. **Never show unjudged cuts to the creator.**

---

## 5. Recovery Without Duplicating Threads

Before retrying after an interruption or timeout, reconcile live children against `production.json`:

```bash
bb thread list \
  --project "$BB_PROJECT_ID" \
  --environment "$BB_ENVIRONMENT_ID" \
  --parent-thread "$BB_THREAD_ID" \
  --include-hidden --json
```

Inspect `bb thread show` and `bb thread log` on any existing child before spawning or resending. Re-attach existing verified children to `production.json` instead of duplicating threads.
