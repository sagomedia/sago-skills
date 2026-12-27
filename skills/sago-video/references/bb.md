# bb Cross-Provider Collaboration, Blind Cold-Viewer Tests & Multimodal Delegation

Load this reference when entering **Gate 02 (Pitch)**, **Gate 03 (Blind Cold-Viewer Test)**, **Gate 04 (Antigravity Fast Visuals)**, or **Gate 05–06 (Multimodal Shot-Logging / Draft QA)** inside bb Desktop. Every lead provider (Codex, Antigravity/Gemini, Claude) uses these exact CLI commands.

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

### Selection & Capability Rules
1. Pick one strongest suitable model per **distinct creative model family** (e.g., `codex` → `gpt-6.3-astra`, `acp-antigravity` → `gemini-4-neon` and `claude-opus-5-5`).
2. **Deduplicate alternate routes** to the same underlying model; prefer direct routes.
3. Check `supportedReasoningEfforts` before passing `--reasoning-level`; omit if unsupported.
4. **Hard Multimodal Routing Rule:** Any task requiring **watching video + listening to synced audio** (Gate 05 raw-clip shot-logging, Mode B rough-cut editing, or Gate 06 blind MP4 watch) **MUST** run on a native video+audio multimodal model (e.g., `acp-antigravity` / Gemini). **Never assign video watching or editing to a text-only shell model (Codex).**
5. Respect explicit creator model choices; report unavailable models honestly.

---

## 2. Gate 02 — Visible Idea Round (Borrowed Spine Pitch)

Write one immutable, sanitized `idea-brief.md` containing: verified brand identity, human tension, the chosen **Lateral `SpineCard`** (borrowed rhythm/silence/psychology mechanics + safe cliché to kill), One-Problem/One-Business constraint, and this assignment:
> Work independently on the concept only. Map the Borrowed Spine's psychological rhythm onto this product truth. Propose one original shootable commercial: title, 0–3s face/stakes hook, visible causal bridge (`Action → Mechanism → Outcome`) by ≤15s, tension & silence beats, ending, speech mode, hardest shot, and the 3 exact mechanics stolen from the reference. Do not generate assets, edit files, or spawn subagents.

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

Record `.id`, provider, model, and version in `production.json`. Wait (`bb thread wait "$CHILD" --timeout 5m --json`), verify (`bb thread show`, `bb thread output`), and push back *in place* (`bb thread tell --mode queue`) if pitches converge on the same premise. Present concise summaries in `review_language` with `@thread:thr_…` links + 1-sentence recommendation. **No extra director story. END THE TURN.**

### In-Place Revisions
Always inspect `bb thread log "$CHILD_ID" --all --format json` first (preserving any direct creator notes), then send the targeted revision to that same child via `bb thread tell "$CHILD_ID" --mode queue --message-file "$REV_FILE" --json`.

---

## 3. Gate 03 — Blind Cold-Viewer Script Test & Dialect Check

Never validate a screenplay only with agents that already read the brief and director notes. Run two fast checks before presenting to the creator:

### A. Blind Cold-Viewer Stranger Test (Mandatory — Fresh Unbriefed Thread)
Prepare `screen-layer.md` containing **ONLY what is literally seen on screen and heard out loud**, second by second — **ZERO brand brief, ZERO portfolio links, ZERO intent explanations**. Spawn ONE fresh visible thread (`"$FILM · Cold-Viewer · Script Test"`):
> You have zero context about this company. Read ONLY the literal visuals and audio below as a distracted viewer scrolling on a phone. Answer honestly: (1) What product or company is this ad for? (2) Exactly HOW did the problem turn into the solution on screen (only what you literally saw)? (3) At what exact second did you stop guessing and understand the ad? (4) Where did you get bored or confused? (5) Flag any unnatural regional/Tamil lines or brand mispronunciation risks.

**Kill rule:** If the blind reader guesses wrong, takes **>15s** (or >35% of runtime) to understand the premise, or invents a causal link not literally shown, rewrite the screenplay before asking the creator for approval. Record the blind thread ID and pass result in `production.json` (`screenplay.cold_viewer_test`).

### B. Dialect Table-Read (Dialogue-Led Films)
For spoken regional dialogue (e.g., Tamil/Tanglish), also send the draft lines to **1 existing story thread** (`bb thread tell --mode queue`) to kill stiff textbook phrasing and demo-speak while preserving the one clear benefit line.

---

## 4. Gate 04 — Fast Antigravity Visuals Delegation (When Lead ≠ Antigravity)

Codex image generation takes ~90s/image; **Antigravity (`acp-antigravity` / `image-generator`) runs 4–6× faster**.
- **If lead runs on Antigravity:** Generate Gate 04 images directly in parallel batches.
- **If lead runs on Codex/Claude and `acp-antigravity` is available:** Spawn ONE visible child (`"$FILM · Antigravity · Visuals"`) on `--provider acp-antigravity` with `--permission-mode accept-edits`, passing Visual Bible, pass scope (**4A Look** → check-in → **4B/4C** via `bb thread tell`), exact workspace folder/filenames, **max 1 roll per rough blocking board**, and zero PDFs.

---

## 5. Gate 05–06 — Multimodal Shot-Logger & Unbriefed MP4 Cold-Viewer

### A. Multimodal Raw-Clip Shot-Logger (Gate 05)
If the lead thread cannot natively watch moving video + hear synced audio, **delegate Gate 05 inspection** to a visible Gemini/Antigravity child (`"$FILM · Multimodal · Shot Logger"`). Require it to watch EVERY returned MP4 + WAV/MP3 directly (never 5-frame strips alone!) and write `ShotLog.json` logging:
- Exact internal hard cuts and usable `[in_s, out_s)` sub-shots
- **Native foley & ambient audio to KEEP** (pen scratches, clicks, latches, street tone)
- Glitches, unintended voices, or hallucinated text (e.g. `"50MM REPORT"`) to trim or crop
- TTS pronunciation/cadence errors (e.g. mispronounced brand name)

### B. Blind Multimodal MP4 Cold-Viewer (Mode B `autonomous-draft` ONLY)
If the creator explicitly opted into Mode B (`autonomous-draft`), **NEVER ship the rendered MP4 until a FRESH unbriefed multimodal Gemini thread** (`"$FILM · Cold-Viewer · Watch Test"`, `evaluator_thread != director_thread`) watches the actual rendered `.mp4` (video + audio together, zero script/brief attached!) and confirms comprehension ≤15s, correct brand name heard, zero synthetic foley/sync glitches, and zero HTML/slideshow feel. Record its thread ID + master SHA-256 in `production.json` (`cold_viewer_review`).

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
