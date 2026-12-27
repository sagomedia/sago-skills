# Fast Antigravity Visuals, 15s Multi-Shot Engines (Muse & Flow) & Unified Production Bundles

Load this reference at **Gate 03 (Sound/Shot Budgeting)**, **Gate 04 (Visual Lock)**, and **Gate 05 (Production Handoff)**.

---

## 1. Fast, Budgeted Gate 04 Visual Pipeline (Antigravity First — 0 Video Credits)

**Image Engine Rule:** Generate all Gate 04 stills via **Antigravity (`image-generator` / Nano Banana)** (~10–20s/image). If the lead runs on Codex (~90s/image) inside bb Desktop, delegate Gate 04 to a visible Antigravity Visuals child thread ([bb.md](bb.md#4-gate-04--fast-antigravity-visuals-delegation-when-lead--antigravity)).

### Three Lean Passes (Target ~10–18 Images Total — Zero Unrequested PDFs)

| Pass | Output | Stop & Cap Rule |
|---|---|---|
| **4A — Look Lock** | Hero cast sheet(s) (1–2 leads only; 3-panel neutral grey) + main set + hero prop + **1 sample diegetic UI/proof insert** (if UI meets live-action) | **STOP for quick look check** before generating remaining cast/inserts/boards |
| **4B — Rough Blocking** | Remaining supporting single plates (`ing_char_*`) + **1 rough 2×2 or 3×3 storyboard grid per sequence** in **primary aspect only** | **MAX 1 generation per blocking grid** (re-roll ONLY if staging is unreadable; never do v2/v3 cosmetic surgery on watches/hands in a disposable grid—never crop grid cells into video!) |
| **4C — Mode-Specific Anchors** | Clean single-subject `ing_*` plates + dedicated full-res (`16:9`/`9:16`) Start/End keyframes **only where the shot needs them** | Confirm visual lock + execution mode (`delegated-queue` vs `manual-pilot`) + engine |

**Anchor Selection by Shot Type (don't over-generate keyframes):**
- Ordinary environment/reaction/multi-shot block → Clean isolated `ing_char_*` / `ing_prop_*` / `ing_set_*` plates (`1:1` or `4:3`).
- Precise hand-to-prop physics or hero opening/climax → Dedicated full-res Start frame (`S##_start.png`).
- Exact match cut or reveal transition → Dedicated full-res Start + End bookends (`S##_start.png`, `S##_end.png`).

### Prompt Templates (6-Part Image + 3-Panel Hero Cast Sheet)
- **6-Part Still Prompt:** `(1) Subject & pose` → `(2) Set & spatial anchors` → `(3) Camera/lens/exact aspect/DoF` → `(4) Motivated light & color temp` → `(5) Real skin/fabric material fidelity` → `(6) Clean-plate rule: "Single full-bleed photograph. No text, titles, borders, watermarks, or split panels."`
- **3-Panel Hero Sheet (1 actor per sheet):** *"Clean 3-panel photographic character sheet on flat `#E6E6E6` studio backdrop, even diffused 5000K softbox light. Same person across all 3 panels: `[exact age, regional features, natural skin tone, hair, build]`. Locked wardrobe: `[garment, color, fabric]`. Left: full-body front standing. Center: MCU 3/4 view, calm expression. Right: strict side profile. Natural skin texture, zero beauty filter, no text/labels/borders."*

---

## 2. 15-Second Multi-Shot Packing & Dual-Engine Matrix (Muse vs. Google Flow)

**Quota-Smart Clip Budget:** Individual generations take ~2 minutes and hit hourly/weekly limits around ~10–15 clips. **Stop generating 16 separate 2–3s micro-clips!** Pack **3–4 related beats of a scene into ONE 10–15s multi-shot generation** (Muse Video 2 or Flow Omni 1.2 Flash), then **cut, trim, and pace cleanly in Gate 06**. Target **4–8 total video generations per 45–60s commercial**, and sequence **Primary Film first** on dual-format campaigns.

| Production Need | Best Engine & Model | Capabilities & Limits | Key Guardrails |
|---|---|---|---|
| **10–15s multi-shot scene block (3–4 beats in 1 render)** | **Muse Video 2** (with Muse credits) **OR** **Google Flow → Gemini Omni 1.2 Flash** (when out of Muse credits) | **Muse:** 4–30s, up to 20 images (`@Image1`), 5 video refs, 5 audio clips, native timecoded cuts & audio.<br>**Flow Omni 1.2 Flash:** **3–15s** (1s steps; 10s free, 15s Plus/Pro/Ultra), up to **6–10 image refs** + 3 motion refs, native audio, conversational tweaks, 360p/720p/1080p/4K. | Use explicit timecodes (`0–4s: ... 4–9s: Hard cut to ...`). Repeat `@` tag + hair/wardrobe in **every** block. Max **1 speaker per 15s clip**. Avoid complex fast physics in Omni's 7–10s middle zone. **Watch Omni's credit cliff past 10s** (check live UI counter!). Draft 360p/720p before upscaling. |
| **Tightly locked 4–8s hero shot, Start→End match cut, or tricky hand physics** | **Google Flow → Veo 3.1** (`Frames to Video` or `Ingredients to Video`) | **4, 6, or 8s** single unbroken shot (won't auto-cut); **Frames to Video** Start+End bookends (Omni caps Start+End at 10s); **Ingredients** max **3 `@` refs**; Veo 3.1 Lite for cheap blockout drafts. | Best when Omni would auto-cut or drift. Non-editable via chat—use Scenebuilder `Extend`/`Jump To` or tighten in-house keyframes. |
| **Audio-driven lip-sync to verified Gemini TTS WAV** | **Muse Video 2** (image + verified WAV ref) | Drives lip motion directly from approved WAV. | Strict 2-step: verify TTS WAV duration first, then pack Muse shot. |
| **Conversational multi-shot Flow workspace (closest Flow alternative to Muse Agent)** | **Google Flow → Flow Agent (Agent Mode)** | Plans & manages up to **60s** timelines, pinned **Agent Instructions**, targeted single-shot edits (*"swap shot 3 to wider angle"*), collections, Lyria integration (Deep Thinking / 60s on higher tiers). | **Cannot read local ZIPs directly** — extract & upload clean plates + paste `00-FLOW-AGENT-BRIEF.md` as pinned Agent Instructions. Re-pin rules if long chats dilute style. Watch live credit burn. |

### Multi-Shot Timecode Prompt Template (Muse Video 2 & Flow Omni 1.2 Flash)
```text
GLOBAL LOOK: [Lighting direction/temp, lens feel, natural grain, zero text overlays, no background music].
CAST/PROP LOCK: [@Image1 / @char = exact hair + wardrobe; @Image2 / @prop = exact object].

00:00–00:05 | [Shot size, camera move]: [@char with locked wardrobe] performs ONE clear physical action...
00:05–00:10 | Hard cut to [different shot size/angle]: [@char with locked wardrobe] performs ONE reaction/action...
00:10–00:15 | Hard cut to [tight/wide payoff]: [@char with locked wardrobe] completes beat and holds 1.5s clean tail.
AUDIO: [Dry room tone + specific contact foley, or single-block quoted dialogue; NO background music].
```
*(If you want an unbroken single take on Omni 1.2 Flash, explicitly add: `"Single continuous unbroken shot, zero scene cuts."`)*

---

## 3. Critical-Path Queue Ordering & One Canonical Bundle (`packets.py bundle`)

**Always schedule by narrative criticality—NEVER put the climax last:**
1. **Priority 1:** Opening Hook / Pilot block (`S01`)
2. **Priority 2:** Closing Climax / Payoff block (so a quota wall never leaves an ending-less cut!)
3. **Priority 3:** Core visual proof & hero interactions
4. **Priority 4:** Supporting reactions / transitions
5. **Priority 5:** Secondary format/language variant (only after Primary Film is complete!)

### Execution Modes (Ask or Confirm Once)
- **`delegated-queue` (Default when creator uses an external autonomous video agent):** Package **ONE canonical ZIP** with `00-ASSIGNMENT.txt` + `Queue.json` + resume ledger. The external agent generates Priority #1, self-inspects against pass criteria, logs fixes, and continues autonomously in **quota-safe batches of 4–6** (stopping cleanly on quota limits with `STATUS.md`).
- **`manual-pilot` (Opt-in when creator clicks manually in the UI):** Ship Priority #1 first, wait for MP4 inspection, then release the rest.

### Packaging Commands (Zero 19-ZIP Sprawl!)
Use **`packets.py bundle --replace`** as the default Gate 05 handoff—it packs **Video (Muse and/or Flow) + shared References + Voice (AI Studio TTS) + Music (Google Lyria prompts ONLY) + optional hero SFX + `Queue.json` + `Expected.csv`** into **ONE canonical ZIP** and moves any superseded ZIPs into `_superseded/`:

```bash
python3 "$SKILL_DIR/scripts/packets.py" bundle plan.json Production-Kit.zip --replace
```

Individual modality packers remain available for standalone requests (`muse`, `flow`, `voice`, `music`, `sfx`). Flow modes supported in `packets.py`: `omni_multishot` (3–15s, up to 10 image refs, `resolution: 360p|720p|1080p|4k`), `flow_agent`, `ingredients` (Veo 3.1, enforced max 3 refs), `frames` (Start/End bookends, max 10s), `scenebuilder`, `text`.

---

## 4. Speech, Google AI Studio TTS, Google Lyria & SFX

Assign **one audio master per shot** at Gate 03. Never generate duplicate speech.

| Speech Mode | Order & Prompt Rule |
|---|---|
| **Native synced speech** | Put exact quoted line in 1 designated timestamp block + *"clean dry voice, subtle room tone, no music"*. Skip TTS. (Pilot Tamil pronunciation first!) |
| **Audio-driven lip-sync** | **Strict 2-step:** Verified Gemini TTS WAV first → attach WAV to Muse packet. |
| **Off-screen / Narration** | Generate Gemini TTS first so edit timings fit real speech. Video prompt: *"mouth closed / listening / no speech"*. |
| **Visual-only + Foley + Music** | Omit Voice packet. Video prompt: *"no speech, no music"*. Layer dry foley + optional Lyria in edit. |

### Google AI Studio Gemini 3.8 Flash TTS (Verified Browser Rules)
1. Inspect the shared tab read-only first; keep model & Temperature (1) unchanged; keep **Filler words OFF**.
2. Strict **Speaker 1 / Speaker 2** alternation (first speaker = Speaker 1; merge consecutive same-speaker paragraphs; zero empty blocks; max 2 speakers per session).
3. Put **only verbatim dialogue + verified inline `<tag>` expressions** (`<short pause>`, `<long pause>`, `<emphasis>`) inside speech boxes—zero speaker labels or stage directions.
4. **Filter by requirement, never search by voice name** (drop Language filter when Tamil/English-IN isn't listed—preset voices still read Tamil; never trigger paid Voice Design/Remix).
5. Set a live displayed **Style preset** (`Friendly`, `Professional`, `Energetic`, `Calm`, `Dramatic`) on **every block**; never type custom style text. Verify every block, then click **Run ONCE**.

### Google Lyria Music (EXTERNAL ONLY) & Hero SFX
- **Google Lyria ONLY:** Every music prompt specifies: (1) duration + **instrumental only (lyrics blank)**, (2) mood & instruments, (3) midrange speech pocket under dialogue, (4) lift/pause timestamps, (5) 3–4s natural resolution & decay. Retain native `.mp3`/`.wav` download and cut by musical phrases in edit. **NEVER compose or synthesize local audio files in Python/FFmpeg.**
- **Hero SFX only:** Do not block Gate 06 on 15 micro-SFX files. Request external dry SFX only for signature hits (e.g., pen click, shop bell) that native clip audio or clean edit foley cannot provide.
