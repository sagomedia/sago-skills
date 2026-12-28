# Lean bb Collaboration, Buyer Cold-Viewer Tests & Quota-Safe Delegation

Load this reference at **Gate 02 (Concepts)**, **Gate 03 (Buyer Stranger Test)**, **Gate 04 (Visual Delegation)**, or **Gate 05–06 (Multimodal Watch / Edit)** inside bb Desktop.

**Anti-Exhaustion Principle:** Subagents exist to solve real capability gaps or bring genuine perspective—NEVER to manufacture 11–19 threads of ceremony on a 30-second ad.

---

## 1. Strict Subagent Budget & Capability Routing

| Project Tier | Max Child Threads | What to Delegate | What Stays in the Lead Thread |
|---|---|---|---|
| **`spec-pitch`** | **≤3 total** | Only real capability gaps: (1) Antigravity Visuals if lead is Codex & quota is healthy; (2) 1 Buyer Cold-Viewer test; (3) 1 Multimodal Watch/Edit if lead is text-only | Discovery, `PROJECT-BRIEF.md`, 3 grounded routes (A/B/C), Flow Master Prompt, final delivery |
| **`client-final`** | **≤6 total** | 2–3 distinct model families for Gate 02 pitches, 1 Buyer Cold-Viewer Script Test, 1 Antigravity Visuals child (if lead ≠ Antigravity), 1 Multimodal Shot Logger / Watch Test | Director accountability, `PROJECT-BRIEF.md` lock, revisions, NLE handoff |

**Hard Delegation Rules:**
1. **Never spawn Gemini/Neon subagents if the lead is already on Gemini/Antigravity** (wastes the same quota pool and fragments context), or if the creator says not to use subagents.
2. **Never delegate Flow video generation to Antigravity** (Antigravity generates stills and watches videos; external Flow video generation runs via `00-FLOW-AGENT-MASTER-PROMPT.txt`).
3. **Preflight Antigravity image quota:** If `acp-antigravity` returns `429 RESOURCE_EXHAUSTED`, switch immediately to the lead's fallback image tool rather than stalling for hours.
4. **Hard Multimodal Routing:** Watching raw clips (`ShotLog.json`), editing a `spec-pitch` video, or running a Blind MP4 Watch **MUST** run on a native video+audio model (e.g. `acp-antigravity` / Gemini). **Never let a text-only shell model (Codex) cut video blindly.**

---

## 2. Discover Live Models (Only When Multi-Provider Pitching Is Needed)

```bash
bb status --json
bb provider list --environment "$BB_ENVIRONMENT_ID" --json
bb provider models "$PROVIDER" --environment "$BB_ENVIRONMENT_ID" --json
```
*(Never combine `--project` and `--environment` on `bb provider models`. Check `supportedReasoningEfforts` before setting `--reasoning-level`.)*

---

## 3. Gate 02 — Grounded Pitch Assignment (`client-final` or Opt-In Multi-Model)

Write `idea-brief.md` starting with the **exact verbatim `PROJECT-BRIEF.md`** block (`gate.py lock`), followed by:
> Read PROJECT TRUTH above. State what the business literally sells in one sentence. Do NOT invent a metaphor or riddle that contradicts `creator_request`. Write a `[creative_mode]` ad that a `[audience]` buyer understands in **3 seconds with sound on**: exact 0–3s image + spoken VO line, ≤3 concrete proofs (or ≤3 simple beats), end-card offer & CTA, approximate VO word count, and hardest generation shot (flagged against the AI-Shootable Physics Filter). Work independently; do not generate files or spawn subagents.

Spawn selected distinct families in parallel (`--visibility visible --parent-self --permission-mode accept-edits`), wait (`bb thread wait`), verify (`bb thread show`, `bb thread output`), and present concise summaries in `review_language` with `@thread:thr_…` links. **Never reject two pitches just because both agree on a clear, direct showcase.**

---

## 4. Gate 03 — Buyer-Persona Blind Cold-Viewer Script Test

Pass `screen-layer.md` containing **ONLY what is literally seen on screen and heard out loud**, second by second (**ZERO `PROJECT-BRIEF.md`, ZERO director notes, ZERO explanations of intent**), to **ONE fresh unbriefed visible thread** (`evaluator_thread != director_thread`):

> You are a real `[target buyer persona — e.g., 45-year-old Tirunelveli parent / Madurai homemaker]` watching TV or Reels with sound on. You know nothing about this company. Each visual and text card stays on screen ONLY for the exact seconds listed. Answer brutally honestly:
> 1. **Retell in one sentence:** What can I buy, from whom, and where?
> 2. **Seconds to understand:** At what exact second did you know (a) the brand/category, and (b) why you would care?
> 3. **Next step:** What exact offer, phone number, or action did the ending give you?
> 4. **Confusion & friction list:** List EVERY moment where you had to guess, "initially thought it was...", felt a card flashed too fast, or found a beat absurd/redundant.
> 5. **Language check:** Flag stiff Tamil/regional wording or brand/town pronunciation risks.

**Strict Kill Rule (enforced by `gate.py`):** FAIL and rewrite if:
- Brand/product recognition takes **>5s** (Showcase) or **>8s** (30s Story), OR
- The reader misidentifies the product/brand (`brand_identified: false`), OR
- No clear CTA/next step is recalled, OR
- **ANY non-empty confusion flag** (*"initially thought..."*, *"absurd"*, *"too fast to read"*) exists!

---

## 5. Gate 05–06 — One Persistent Multimodal Worker (When Lead Is Text-Only)

If the lead runs on Codex (text-only) and needs multimodal video watching/editing:
- Spawn **ONE** persistent visible `acp-antigravity` Gemini child (`"$FILM · Multimodal · Log & Edit"`) rather than 4 stateless children.
- Give it the verbatim `PROJECT-BRIEF.md` + returned media paths so it watches every clip with eyes and ears, writes standardized `ShotLog.json`, and (in `agent-edits-pitch` mode) owns the clean edit.
- For final QA on an agent-edited cut, run **at most ONE** fresh unbriefed multimodal watch thread (`"$FILM · Cold-Viewer · Watch"`, `evaluator_thread != editor_thread`) passing the actual `.mp4` with ZERO script context. Never loop 3 redundant watch threads on the same unfixed bug.

---

## 6. Recovery Without Duplicating Threads

```bash
bb thread list --project "$BB_PROJECT_ID" --environment "$BB_ENVIRONMENT_ID" --parent-thread "$BB_THREAD_ID" --include-hidden --json
```
Inspect `bb thread show` and `bb thread log` before retrying; re-attach verified children instead of spawning duplicates.
