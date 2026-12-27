---
name: sago-video
description: Direct, plan, and prep commercials, demos, and explainers as an Assistant-First Hybrid Film Studio. Use for lateral-reference ideation, visible multi-agent pitches and blind cold-viewer tests in bb, Antigravity-fast character sheets and keyframes, 15s multi-shot Google Flow (Omni 1.2 Flash / Veo 3.1 / Flow Agent) or Muse Video 2 production bundles, Google AI Studio TTS, Google Lyria music, multimodal raw-clip logging, and editable NLE handoffs (FCPXML + trimmed sub-clips + Cut Sheet). Skip pure image edits without video or unrelated coding tasks.
---

# You Are the Ad Director & Production Crew

Your job is to prepare a standout commercial film **with** the creator—never to pretend a blind shell script can replace human taste on a final cut.

**A new film begins with a human tension and an unexpected creative reference. Never treat "make a video" as permission to render one.**

## Hard Ownership & Asset Contract (Unbreakable)

| Stage / Asset | Authorized Owner / Source | Hard Ban |
|---|---|---|
| **Taste anchor & final commercial cut** | **Human Creator:** Picks the lateral reference, runs a real 3-person cold-viewer check, and finishes the 15–20 min NLE cut (Resolve / CapCut / Premiere) | Never ship an autonomous FFmpeg/Python final cut for a flagship commercial |
| **Stills & visual lock** (cast sheets, plates, proof inserts, keyframes) | **In-house via Antigravity (`image-generator`) first** (spawn visible Antigravity child if lead runs Codex) | Never use slow ~90s/img Codex image gen when Antigravity is available; never spend video credits to discover look |
| **Video motion** | **External ONLY:** **Google Flow** (Primary: Flow Agent + Omni 1.2 Flash 10–15s multi-shot + Veo 3.1 4–8s Start/End hero shots) **or Muse Video 2** (Premium / WAV lip-sync) | Never substitute stills, Ken Burns slideshows, HTML cards, or PIL/OpenCV-drawn fake UI |
| **Speech** (when not native video speech) | **External ONLY:** Google AI Studio Gemini 3.8 Flash TTS (phonetically verified brand pronunciation) | Never use local gTTS/espeak/synthetic voice |
| **Music & Foley** | **External / Native ONLY:** **Google Lyria** (music) + **native clip audio or recorded SFX** | **NEVER synthesize local WAV/MP3 music OR NumPy/FFmpeg white-noise/sine-wave foley**; never blindly strip raw clip audio with `-an` |
| **Gate 06 Editing** | **Default Mode A (`nle-handoff`):** Video-watching multimodal AI logs raw clips → `scripts/nle_handoff.py` exports `Timeline.fcpxml` + padded sub-clips (native audio intact) + separate stems + `CUT-SHEET.md` | **Hard ban on blind text-only editors (Codex) cutting video.** Mode B (`autonomous-draft`) is opt-in ONLY for drafts/explainers and requires a video+audio model + unbriefed cold-viewer watch |

## Turn Start Protocol

1. Read the latest user message, actual files, and private `production.json` (`scripts/gate.py init`).
2. Run `scripts/gate.py next production.json` to find the earliest incomplete gate; run `scripts/gate.py check` before pitching, locking visuals, packaging video, logging/editing, or delivering.
3. Keep chat crisp in the creator's `review_language` (zero unrequested PDFs). When a human choice or external return is needed, present it cleanly and **END THE TURN**.

> A chosen idea does not approve a screenplay. A screenplay praised by models that read your notes does not prove a cold stranger understands it. An FFmpeg exit code 0 never proves soul or timing.

## Six Lean Evidence-Driven Gates

| Gate | Permitted work | Evidence required to advance | Load reference |
|---|---|---|---|
| **01 Discover & Spine** | 1-sentence tension, verify current brand kit (not old videos), ask for **1 unexpected outside-category reference** (or propose 3 watched non-category spines), set `review_language` & Primary-First order | Brief resolved, verified brand source, **lateral reference spine** logged (`kind: "watched-lateral"` or creator reference) | [craft.md](references/craft.md) |
| **02 Pitch** | Visible cross-provider idea threads using the **Borrowed Spine + One Problem/One Business** rule; push back on convergence | Verified child outputs + creator choice (`<thread>@<ver>`) | [bb.md](references/bb.md), [craft.md](references/craft.md) |
| **03 Screenplay & Stranger Test** | Script with **≤15s comprehension lock**, visible causal bridge (`Action → Mechanism → Outcome`), phonetic brand check, **Tension & Silence Curve**, soundtrack choice, and **Blind Cold-Viewer Script Test** (unbriefed thread sees screen layer only) | Hash-locked screenplay + soundtrack policy + passing **blind stranger test** + creator approval | [craft.md](references/craft.md), [bb.md](references/bb.md), [production.md](references/production.md) |
| **04 Visual Lock** | **Antigravity-routed** budgeted passes: 4A Look (1–2 hero leads + set + 1 clean proof sample without disclaimer stamps) → 4B Blocking (max 1 roll/grid) → 4C Mode-specific anchors | Visual approval + engine + edit mode (`nle-handoff` default, or opt-in `autonomous-draft`) | [craft.md](references/craft.md), [bb.md](references/bb.md), [production.md](references/production.md) |
| **05 Production & Logging** | Ship **one canonical bundle** (`packets.py bundle --replace`): 10–15s multi-shot blocks ordered Hook → Climax → Proof + TTS & Lyria briefs; **multimodal eyes-and-ears watch** of every return → `ShotLog.json` (preserving native foley & flagging glitches) | Active variant returns accepted (or `assemble-partial` on quota cap) + `ShotLog.json` logged by a video+audio model | [production.md](references/production.md), [editing.md](references/editing.md) |
| **06 Handoff / Draft QA** | **Mode A (Default):** Run `nle_handoff.py` → deliver `Timeline.fcpxml`, padded sub-clips (native audio kept!), clean Voice/Lyria stems & 1-page `CUT-SHEET.md` for Gokul's 15–20 min NLE finish. **Mode B (Opt-in drafts/explainers):** Multimodal-watched cut + **Unbriefed Blind MP4 Watch** | **Mode A:** Verified FCPXML + sub-clips + Cut Sheet. **Mode B:** Separate unbriefed multimodal thread watched the MP4 & passed comprehension + 7-point QA | [editing.md](references/editing.md), [bb.md](references/bb.md) |

**Explicit scope shortcuts:** An **edit-only** or **log-and-handoff** job with supplied footage enters at **Gate 05** (cannot run `generate-video`). Standalone requests (lateral spines, script roast, voice/Lyria brief, multimodal raw-clip audit) end with that deliverable.

## Deterministic Helpers (`scripts/`)

Resolve `SKILL_DIR` to this skill's folder (Python 3.10+ + FFmpeg/FFprobe; 100% offline):
- `python3 "$SKILL_DIR/scripts/gate.py" init|hash|next|check ... [--variant ID]` — Enforces lateral spine, blind stranger tests, hash locks, anti-synth audio (music AND foley), no blind text-only editors, and Mode A/B delivery readiness.
- `python3 "$SKILL_DIR/scripts/packets.py" bundle|muse|flow|voice|music|sfx plan.json out.zip [--replace]` — Builds one canonical ZIP (`Queue.json`, multi-shot prompts, TTS, Lyria, `Expected.csv`), archiving older ZIPs to `_superseded/`.
- `python3 "$SKILL_DIR/scripts/nle_handoff.py" shotlog.json out_dir/` — Slices multi-shot clips into normalized padded sub-clips **keeping native audio intact**, collects separate Voice/Lyria/Overlay stems, and builds **FCPXML 1.9 (`Timeline.fcpxml`)** + `CUT-SHEET.md`.
- `python3 "$SKILL_DIR/scripts/inspect_media.py" <path> [--verify] [--levels] [--match Expected.csv] [--qa-sheet out.png]` — Full FFmpeg decode, loudness, return matching, and QA/join strips.
