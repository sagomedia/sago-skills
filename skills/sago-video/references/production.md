# Fast Antigravity Visuals, 15s Multi-Shot Engines (Flow & Muse) & Unified Production Bundles

Load this reference at **Gate 03 (Sound/Shot Budgeting)**, **Gate 04 (Visual Lock)**, and **Gate 05 (Production Handoff)**.

---

## 1. Fast, Budgeted Gate 04 Visual Pipeline (Antigravity First — 0 Video Credits)

**Image Engine Rule:** Generate all Gate 04 stills via **Antigravity (`image-generator` / Nano Banana)** (~10–20s/image). If the lead runs on Codex (~90s/image) inside bb Desktop, delegate Gate 04 to a visible Antigravity Visuals child thread ([bb.md](bb.md#4-gate-04--fast-antigravity-visuals-delegation-when-lead--antigravity)).

### Three Lean Passes (Target ~8–16 Images Total — Zero Unrequested PDFs)

| Pass | Output | Stop & Cap Rule |
|---|---|---|
| **4A — Look Lock** | 1–2 hero lead cast sheet(s) (3-panel neutral grey) + main set + hero prop + **1 clean proof visual sample** (no `"For illustration only"` disclaimer across hero proof!) | **STOP for quick look check** before generating remaining plates/boards |
| **4B — Rough Blocking** | Brief supporting single plates (`ing_char_*`) + **1 rough 2×2 or 3×3 storyboard grid per sequence** in **primary aspect only** | **MAX 1 generation per blocking grid** (re-roll ONLY if staging is unreadable; never do cosmetic v2/v3 surgery on a disposable grid; never crop grid cells into video) |
| **4C — Mode-Specific Anchors** | Clean single-subject `ing_*` plates + dedicated full-res (`16:9`/`9:16`) Start/End keyframes **only where precise hand/match geometry demands them** | Confirm visual lock + engine + Gate 06 mode (**Mode A `nle-handoff` default** vs opt-in Mode B `autonomous-draft`) |

### Prompt Hygiene & Templates
- **Keep lens/camera tokens out of physical document descriptions:** Put lens focal length strictly in the `[CAMERA]` section, never beside paper/screen descriptions (prevents generators hallucinating `"50MM REPORT"` onto a clipboard!).
- **6-Part Still Prompt:** `(1) Subject & pose` → `(2) Set & spatial anchors` → `(3) Camera/lens/exact aspect/DoF` → `(4) Motivated light & color temp` → `(5) Natural skin/fabric material fidelity` → `(6) Clean-plate rule: "Single full-bleed photograph. No text, titles, borders, watermarks, or split panels."`
- **3-Panel Hero Sheet (1 actor per sheet):** *"Clean 3-panel photographic character sheet on flat `#E6E6E6` studio backdrop, even diffused 5000K softbox light. Same person across all 3 panels: `[exact age, regional features, natural skin tone, hair, build]`. Locked wardrobe: `[garment, color, fabric]`. Left: full-body front standing. Center: MCU 3/4 view, calm expression. Right: strict side profile. Natural skin texture, zero beauty filter, no text/labels/borders."*

---

## 2. 15-Second Multi-Shot Packing & Engine Strategy (Flow Primary → Muse Premium)

**Default Engine Priority:**
1. **Primary (Default): Google Flow — Flow Agent + Gemini Omni 1.2 Flash** (abundant credits, fast 10–15s multi-shot packing, rich native foley & room tone) paired with **Veo 3.1** (4–8s Start→End frames ONLY for intricate hand/prop precision). A full 35–50s commercial typically needs **just 3–5 Flow renders**, then sliced cleanly with native audio intact in Gate 06.
2. **Premium / Specialty Upgrade: Muse Video 2 / Muse Agent** — switch to Muse whenever a hero shot requires top-tier texture fidelity, watermark-free commercial delivery, or verified Gemini TTS WAV-driven lip-sync.

**Proven Flow Agent Setup:** Upload ONLY clean single-subject `char_*`, `set_*`, `prop_*`, and hero Start/End `kf_*` plates (never 2×2 boards or 3-panel sheets; keep UI/proof inserts for edit), **pin Agent Instructions**, toggle **Confirm before generating ON**, and paste the unified multi-shot brief asking Flow Agent to print its per-block plan, models, verbatim prompts, and credit estimate before rendering.

| Production Need | Best Engine & Model | Capabilities & Limits | Key Guardrails |
|---|---|---|---|
| **Primary: 10–15s multi-shot scene block (3–4 beats in 1 render)** | **Google Flow → Flow Agent + Gemini Omni 1.2 Flash** | **3–15s** (1s steps; 10s free, 15s Plus/Pro/Ultra), up to **6–10 image refs**, **real tactile native foley**, conversational tweaks, 360p/720p/1080p/4K. | Explicit timecodes (`0–5s / 5–10s / 10–15s`). Repeat `@` tag + hair/wardrobe in **every** block. Max **1 speaker/clip**. Avoid complex hand motion in 7–10s middle zone. Draft 720p first. Ask explicitly for **clean dry contact foley + room tone, NO music, NO random mumbled speech**. |
| **Tightly locked 4–8s hero shot, Start→End match cut, or tricky hand/pen physics** | **Google Flow → Veo 3.1** (`Frames to Video` or `Ingredients to Video`) | **4, 6, or 8s** single unbroken shot; Start+End bookends (≤8–10s); **Ingredients** max **3 `@` refs**. | Best for intricate opening/climax hand gestures. Keep paper/phone text minimal; never prompt technical numbers next to paper headers. |
| **Premium quality upgrade, watermark-free hero, or WAV lip-sync** | **Muse Video 2 / Muse Agent** | **4–30s**, up to 20 images (`@Image1`), 5 video refs, 5 audio clips; native timecoded cuts & WAV lip-sync. | Use for top-tier hero texture, commercial watermark-free delivery, or strict Gemini TTS WAV lip-sync (verify WAV first, then pack). |

### Multi-Shot Timecode Prompt Template (Flow Omni 1.2 Flash & Muse Video 2)
```text
GLOBAL LOOK: [Lighting direction/temp, lens feel, natural grain, zero text overlays, zero background music].
CAST/PROP LOCK: [@Image1 / @char = exact hair + wardrobe; @Image2 / @prop = exact object].

00:00–00:05 | [Shot size, camera move]: [@char with locked wardrobe] performs ONE clear physical action...
00:05–00:10 | Hard cut to [different shot size/angle]: [@char with locked wardrobe] performs ONE reaction/action...
00:10–00:15 | Hard cut to [tight/wide payoff]: [@char with locked wardrobe] completes beat and holds 1.5s clean tail.
AUDIO: [Specific physical contact foley + warm room tone; NO background music, NO background speech unless quoted].
```
*(For an unbroken single take on Omni 1.2 Flash, explicitly add: `"Single continuous unbroken shot, zero scene cuts."`)*

---

## 3. Critical-Path Queue Ordering & One Canonical Bundle (`packets.py bundle`)

**Always schedule by narrative criticality—NEVER put the climax last:**
1. **Priority 1:** Opening Hook / Pilot block (`S01`)
2. **Priority 2:** Closing Climax / Payoff block (protects ending from quota caps!)
3. **Priority 3:** Core causal proof & hero interaction
4. **Priority 4:** Supporting reactions / transitions
5. **Priority 5:** Secondary variant (only after Primary Film finishes!)

### Execution Modes & Canonical Packaging (Zero Multi-ZIP Sprawl)
- **`delegated-queue` (Default for external autonomous video agent):** ONE canonical ZIP with `00-ASSIGNMENT.txt` + `Queue.json` + resume ledger. External agent self-checks Priority #1, then runs quota-safe chunks of 4–6.
- **`manual-pilot` (Opt-in for manual clicking):** Ship Priority #1 first, inspect return, then release the rest.
- Build with **`packets.py bundle --replace`** (packs Video + shared Refs + TTS + Google Lyria prompts + optional hero SFX + `Queue.json` + `Expected.csv` into **ONE ZIP**, moving old ZIPs to `_superseded/`):

```bash
python3 "$SKILL_DIR/scripts/packets.py" bundle plan.json Production-Kit.zip --replace
```

---

## 4. Speech, Google AI Studio TTS, Google Lyria & Real Foley

Assign **one audio master per shot** at Gate 03. Never generate duplicate speech.

| Speech Mode | Order & Prompt Rule |
|---|---|
| **Native synced speech** | Put exact quoted line in 1 timestamp block + *"clean dry voice, room tone, no music"*. Skip TTS. Pilot regional pronunciation first. |
| **Audio-driven lip-sync** | **Strict 2-step:** Verify Gemini TTS WAV first → attach WAV to Muse packet. |
| **Off-screen / Narration** | Generate Gemini TTS first so timings match real speech. Video prompt: *"mouth closed / listening / no speech, keep physical contact foley"*. |
| **Visual-only + Native Foley + Music** | Omit Voice packet. Keep Flow/Muse native contact foley + room tone; layer un-ducked Lyria in NLE. |

### Google AI Studio Gemini 3.8 Flash TTS (Verified Browser Rules)
1. Inspect shared tab read-only first; keep model & Temperature (1) unchanged; **Filler words OFF**.
2. Strict **Speaker 1 / Speaker 2** alternation; zero empty blocks; max 2 speakers per session.
3. Put **only verbatim dialogue + verified inline `<tag>` expressions** (`<short pause>`, `<long pause>`, `<emphasis>`) inside speech boxes — **phonetically guide brand names** so Tamil/regional TTS never mispronounces the brand (e.g., never `"சகோ"` for SAGO).
4. Filter by requirement (never search by voice name; drop Language filter if Tamil/English-IN isn't listed); set a live **Style preset** on every block; verify every block, then click **Run ONCE**.

### Google Lyria Music (EXTERNAL ONLY) & Real Foley Rule
- **Google Lyria ONLY:** Build prompts from **reference track mechanics** (tempo, exact instruments, midrange speech pocket, **where music drops/enters**, natural 3–4s decay) — NEVER vague mood clichés like *"warm inspirational corporate guitar"*. **NEVER compose or synthesize local WAV/MP3 music.**
- **Real Foley ONLY:** Preserve the crisp physical foley already captured in Flow/Muse clips (pen clicks, latches, room tone) or supply verified real-recording SFX stems. **NEVER synthesize foley with NumPy white noise or sine waves.**
