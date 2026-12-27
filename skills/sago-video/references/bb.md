# bb Cross-Provider Collaboration, Fast Visual Delegation & Recovery

Load this reference when entering **Gate 02 (Pitch)**, **Gate 03 (Table-Read)**, **Gate 04 (Antigravity Fast Visuals)**, or **Gate 06 (Section Editing)** inside bb Desktop. Every lead provider (Codex, Antigravity/Gemini, Claude) uses these exact CLI commands.

Outside bb Desktop, use persistent native collaborators where supported and disclose gaps honestly; never simulate competing models.

---

## 1. Discover Live Models Across All Providers

Run from the director thread (`BB_PROJECT_ID`, `BB_ENVIRONMENT_ID`, `BB_THREAD_ID`):

```bash
bb status --json
bb provider list --environment "$BB_ENVIRONMENT_ID" --json
```

For each `"available": true` provider, query its catalog (never combine `--project` and `--environment` on `bb provider models`):

```bash
bb provider models "$PROVIDER" --environment "$BB_ENVIRONMENT_ID" --json
```

### Selection Rules
1. Pick one strongest suitable model per **distinct creative model family** (e.g., `codex` → `gpt-6.3-astra`, `acp-antigravity` → `gemini-4-neon` and `claude-opus-5-5`).
2. **Deduplicate alternate routes** to the same underlying model; prefer direct routes.
3. Treat current model names as examples—adapt dynamically as stronger models appear.
4. Check `supportedReasoningEfforts` before passing `--reasoning-level`; omit if unsupported.
5. Spawn an independent child even for the lead's own family so every pitch starts clean.
6. Respect explicit creator model choices; report unavailable models honestly.

---

## 2. Gate 02 — Visible Idea Round (Pitch)

Write one immutable, sanitized `idea-brief.md` (verified brand identity, viewer tension, live research with watched/read labels, constraints, open creative space). Include the author assignment:
> Work independently on the concept only. Propose one original shootable commercial: title, 0–3s hook & first sound/line, emotional turn, visible proof, ending, speech mode, hardest shot to test cheaply, and one honest trade-off. Do not generate assets, edit files, or spawn subagents.

Spawn all selected authors **in parallel**:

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

Record each thread `.id`, provider, model, and version in `production.json` immediately. Wait (`bb thread wait "$CHILD" --timeout 5m --json`), verify (`bb thread show`, `bb thread output`), and check for **convergence**: if two pitches share the same premise/hook, send the weaker duplicate back *in place* (`bb thread tell --mode queue`) for a genuinely distinct concept before presenting.

Present concise attributed summaries in the creator's `review_language` with `@thread:thr_…` links + 1-sentence recommendation. **No extra director story. No silent blend. END THE TURN.**

### In-Place Revisions
Before revising any child thread, read `bb thread log "$CHILD_ID" --all --format json` (preserving any direct creator comments), then send the targeted revision **only to that child** via `bb thread tell "$CHILD_ID" --mode queue --message-file "$REV_FILE" --json`.

---

## 3. Gate 03 — Mandatory Writers' Room Table-Read

For any **dialogue-led** film, never present a solo first-draft screenplay directly to the creator. After drafting v1:
1. Send the draft scenes + lines to **2 existing visible story threads** (preferring the winning concept's author + 1 independent critic) via `bb thread tell --mode queue` with one focused brief:
   > Table-read only (no file edits). Flag (1) any "demo-speak" where characters explain a product to people who already know it, (2) stiff/textbook regional dialogue (e.g., unnatural Tamil/Tanglish), (3) lines the picture can carry silently, and (4) missing required spoken brand name. Return sharp replacement lines.
2. Rewrite weak beats, record the reviewer thread IDs & revision in `production.json` (`screenplay.table_read_reviewers`), compute the screenplay SHA-256 hash, and present the polished script in the creator's `review_language` directly in chat.

---

## 4. Gate 04 — Fast Antigravity Visuals Delegation (When Lead ≠ Antigravity)

Codex image generation takes ~90 seconds per image; **Antigravity (`acp-antigravity` / Nano Banana `image-generator`) runs 4–6× faster** with strong multi-reference consistency.

- **If this lead runs on Antigravity:** Generate Gate 04 images directly in parallel batches.
- **If this lead runs on Codex (or Claude) inside bb Desktop and `acp-antigravity` is available:** Spawn ONE dedicated visible child thread (`"$FILM · Antigravity · Visuals"`) on `--provider acp-antigravity` (e.g., `gemini-4-neon` or fastest available Antigravity model) with `--permission-mode accept-edits` (or `auto`), passing:
  - Visual Bible + exact cast/set/prop/insert/keyframe specs for the current pass (**4A Look** first, then **4B/4C** after check-in via `bb thread tell`)
  - Exact target folder inside the shared workspace and exact filenames
  - Strict rule: **max 1 roll per rough blocking board**, zero PDFs, return exact saved paths + any visual issues spotted.
- Only fall back to Codex image generation if `acp-antigravity` is unavailable or explicitly requested.

---

## 5. Gate 06 — Dedicated Visible Section Editors

Keep story and visuals threads separate from editing. For a divisible edit with team authorization, spawn dedicated visible section-editor children under this parent (favoring **Astra 6.3** and **Neon** today; reassess future models by verified cuts):

```text
Director (parent)
├── Film · Astra · Story
├── Film · Neon · Story
├── Film · Opus · Story
├── Film · Antigravity · Visuals      (when lead is non-Antigravity)
├── Film · Astra · Edit · Opening
└── Film · Neon · Edit · Proof
```

Inspect every returned render via `inspect_media.py --verify --levels --qa-sheet` + watch/listen with neighbouring joins. Send timecoded P1/P2 notes back to that same editor via `bb thread tell --mode queue`. **Never show unjudged cuts.**

---

## 6. Recovery Without Duplicating Threads

Before retrying after any restart or timeout, reconcile live children with `production.json`:

```bash
bb thread list \
  --project "$BB_PROJECT_ID" \
  --environment "$BB_ENVIRONMENT_ID" \
  --parent-thread "$BB_THREAD_ID" \
  --include-hidden --json
```

Inspect `bb thread show` and `bb thread log` before spawning or resending; re-attach verified children instead of creating duplicates.
