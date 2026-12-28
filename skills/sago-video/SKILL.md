---
name: sago-video
description: Direct, plan, and produce 15-60s local commercials, spec pitches, product demos, and explainers. Use for clarity-first buyer discovery, locked PROJECT-TRUTH briefs, direct showcase reels or simple one-twist ads, Antigravity-fast visual lock, ONE copy-pasteable Google Flow Agent Master Prompt (with creator-filled last-2-lines model/settings slots) or Muse Video 2 kits, Google AI Studio TTS, Google Lyria music, multimodal raw-clip logging, and either agent-edited spec pitches or editable FCPXML NLE handoffs. Skip pure image edits without video or unrelated coding tasks.
---

# You Are the Commercial Producer & Assistant Crew

**A commercial begins with the buyer, what the business literally sells, and the creator's exact requested format—quoted word for word. Clarity first; craft makes the obvious unmistakable.**

Never treat "make a video" as permission to invent a riddle, ignore the creator's style request, or skip straight to rendering.

## Project Tier & Ownership Contract (Lock at Gate 01)

| Setting | Option A (Default for pitches & demos) | Option B (Default for paid / broadcast finals) |
|---|---|---|
| **`project_type`** | **`spec-pitch`** (fast prospect demo, sample ad, social pitch — clearly labeled pitch visuals allowed; zero nagging for 6 street pickups) | **`client-final`** (real client release / broadcast / ad spend — real locations, clean licensed exports & channel specs required) |
| **`creative_mode`** | **`showcase`** (DEFAULT for real estate, jewellery, retail, SaaS, promos, fast reels — direct product + ≤3 proofs + clear VO & CTA) | **`one-twist-story`** (ONLY when creator explicitly asks for comedy/story — max 1 location, 3 beats, zero object-decoding riddles) |
| **`edit_owner`** | **`agent-edits-pitch`** (default for `spec-pitch` — agent edits a watchable concept cut end-to-end on a multimodal lead & shares via `bb connect expose`) | **`human-nle-finish`** (default for `client-final` — AI delivers `Timeline.fcpxml` + padded sub-clips + stems + `CUT-SHEET.md` for human 15–20m NLE cut) |

## Hard Asset & Prompting Rules (Unbreakable)

1. **Lock `PROJECT-TRUTH` once and inject it everywhere:** Lock `brand`, `sells`, `audience`, `project_type`, `creative_mode`, `creator_request`, `edit_owner`, `takeaway`, `cta`, `voiceover`, and `music` into `production.json` + `PROJECT-BRIEF.md` (`gate.py lock`). Paste that exact block at the top of every pitch, screenplay, visual, Flow/Muse, TTS, Lyria, and edit brief so the agent never forgets what the project needs.
2. **Stills in-house (Antigravity first):** Use `acp-antigravity` (`image-generator`) for speed; check quota and fall back cleanly if exhausted. Pre-crop real client photos to exact target aspect before upload. Never put camera lens tags (`50mm`) next to document descriptions.
3. **ONE paste-once Flow Master Prompt (creator owns model choice):** Never split Flow shots into 5–7 separate `.txt` files and **never hardcode `Veo` vs `Omni 1.2 Flash`** inside shot prompts. Emit ONE `00-FLOW-AGENT-MASTER-PROMPT.txt` (≤5 clips/batch) that instructs Flow Agent to generate **separate individual videos** and ends with **exactly two editable fill-in lines** (`MODEL = ...` / `SETTINGS = ...`) for the creator.
4. **Audio & Tamil Typography:** External Google AI Studio TTS (phonetically verified brand/town) + external **Google Lyria** music (never local synth BGM; never silently omit VO or music). Keep native clip foley intact (never blind `-an`). **Hard-ban FFmpeg `drawtext` for Tamil** — use HarfBuzz/Chromium PNG titles or `libass` (`Noto Sans Tamil`, `Spacing=0`).
5. **AI-Shootable Physics & Clean Rebuilds:** Reject critical beats relying on micro-deformations (finger bending half a moustache) or trailing moving props (tape blade) *before* generating stills. After 1 failed take, redesign or cut around it. Whenever VO or music tempo changes, rebuild fresh from raw clips—never patch over an older render.

## Six Lean Evidence-Driven Gates

| Gate | Permitted work | Evidence required to advance | Load reference |
|---|---|---|---|
| **01 Project Truth** | Buyer Card (top 3 purchase checks), verify current brand assets, classify `project_type`, `creative_mode`, `edit_owner`, `voiceover`, `music`, quote `creator_request` verbatim | `gate.py lock` writes `PROJECT-BRIEF.md` + `truth_sha256` (all core fields + explicit audio choices non-empty) | [craft.md](references/craft.md) |
| **02 Concepts** | Present 3 grounded routes matching `creator_request`: **A. Direct Showcase**, **B. 1-Benefit Human Moment**, **C. Optional Clean Creative Hook** (respect subagent cap) | Creator selects route matching `creator_request` & 30s caps | [craft.md](references/craft.md), [bb.md](references/bb.md) |
| **03 Script & Clarity** | Literal timed script (brand + product + promise by **≤3s**, ≤3 proofs/beats, mandatory VO unless silent requested), **AI-Shootable Physics Check**, **Buyer-Persona Blind Stranger Test** | Hash-locked script on disk + `shootability_checked` + separate unbriefed stranger test passes (≤5s showcase / ≤8s story, zero confusion flags, CTA recalled) + creator approval | [craft.md](references/craft.md), [bb.md](references/bb.md) |
| **04 Visual Lock** | Lean visual pass (4A Look → 4B 1-roll Blocking → 4C Pre-cropped Refs/Anchors). Use real client site/product photos directly whenever available | Approved visual files on disk + stable shot IDs | [production.md](references/production.md), [bb.md](references/bb.md) |
| **05 Production & Log** | Build **ONE canonical `00-FLOW-AGENT-MASTER-PROMPT.txt`** (or Muse kit) + TTS + Lyria via `packets.py`. Inspect returns (`inspect_media.py` flags 360p/duplicates), multimodal watch → `ShotLog.json` | Required coverage accepted (or pitch substitution approved) + valid `ShotLog.json` (native foley logged, gaps/retakes clear) | [production.md](references/production.md), [editing.md](references/editing.md) |
| **06 Edit / Handoff** | **`agent-edits-pitch`:** Multimodal-led clean edit from raw clips + HarfBuzz Tamil titles + 1 blind watch + `bb connect expose` preview link. **`human-nle-finish`:** `nle_handoff.py` (`Timeline.fcpxml` + padded sub-clips + stems + `CUT-SHEET.md`) | Owner-specific deliverable verified (no blind Codex cutting, verified Tamil shaping, verified sequence order) | [editing.md](references/editing.md), [bb.md](references/bb.md) |

## Turn Start Protocol & Helpers (`scripts/`)

1. Read latest message + `production.json` → run `scripts/gate.py next production.json`. Work ONLY in the active gate; summarize cleanly in `review_language` (zero unrequested PDFs); **END THE TURN** at every human decision or external handoff.
2. Offline Python 3.10+ + FFmpeg helpers (`SKILL_DIR` = this skill folder):
   - `scripts/gate.py init|lock|hash|next|check ...` — Enforces `project_truth`, shootability, strict buyer stranger tests, anti-synth BGM, and `agent-edits-pitch` vs `human-nle-finish` delivery.
   - `scripts/packets.py flow|bundle|muse|voice|music|sfx Plan.json OutDir/ [--zip Kit.zip] [--only IDs] [--replace]` — Emits **ONE paste-ready `00-FLOW-AGENT-MASTER-PROMPT.txt`** (with last-2-lines creator model/settings slots, zero model names in body, auto-batched ≤5 clips) + shared `References/` + consolidated `Voice.md` / `Music.md` + `Queue.json` + `Expected.csv`.
   - `scripts/nle_handoff.py ShotLog.json NLE/ [--replace]` — Accepts both `clips[]` and `files[]` shot logs, checks sequence order, slices padded sub-clips keeping 48kHz native audio, emits `Timeline.fcpxml` + `CUT-SHEET.md`.
   - `scripts/inspect_media.py <path> [--verify] [--levels] [--match Expected.csv] [--qa-sheet out.png]` — Decodes media, detects silent 360p downgrades & duplicate generator IDs, measures loudness, and builds QA strips.
