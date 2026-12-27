# Image-First Pipeline, Dual Video Engines (Muse & Google Flow) & Audio

Load this reference at **Gate 03 (Screenplay sound/shot planning)**, **Gate 04 (In-House Visual Lock)**, and **Gate 05 (External Video & Audio Packets)**.

---

## 1. In-House Image-First Pipeline (Coding Agent → 0 Video Credits)

The coding agent generates **all visual foundations in-house** (e.g., Antigravity `image-generator` / Nano Banana / Codex image gen) and gets explicit visual approval **before** spending a single Muse or Google Flow credit.

| Stage | Output Files | Role | Feeds Video Engine? |
|---|---|---|---|
| **1. Cast Lock** | `char_<name>_sheet.png` (3-panel) + `ing_char_<name>.png` (single plate) | Lock face, hair, skin tone, build & wardrobe | Sheet: **NO** (human/image ref). Single plate: **YES** |
| **2. Prop & Set Lock** | `ing_prop_<name>.png` + `ing_set_<name>.png` | Lock real product geometry/label & empty set lighting | **YES** (clean single-entity plates) |
| **3. Beat Blocking** | `board_v1.png` (2×2 or 3×3 contact sheet) | Approve framing, eyelines, shot variety & proof | **NO** (never crop/animate grid cells) |
| **4. Keyframe Lock** | `S01_start.png`, `S01_end.png` | Exact opening/closing anchors in delivery aspect (`16:9`/`9:16`) | **YES** (primary frame anchor) |

### Gate 04 Pacing & Anti-Loop Discipline
- **Split large visual passes into fast check-ins:** When a film has >3 characters or dual aspects (`16:9` + `9:16`), finish **Pass 4A (Cast + Prop + Set sheets)** and check in with the creator before drawing boards or keyframes.
- **No perfectionist loops on rough storyboard grids:** Contact sheets are blocking previews only—cap at **1 generation per board** (re-roll only if framing/story is unreadable; never run v2/v3 surgical edits for tiny hand/watch details on a grid—save pixel precision for final full-res keyframes).
- **One primary aspect for blocking:** Draw blocking boards in the primary aspect only unless the secondary aspect requires genuinely different staging.
- **No unrequested PDF lookbooks:** Present direct image links/sheets cleanly so the creator can approve fast.

### Universal 6-Part Image Prompt Formula (Plates & Keyframes)
1. **Subject & Pose:** Locked character/prop identity, posture, hand placement, gaze, micro-expression.
2. **Environment & Set:** Spatial anchors (e.g., *"teak counter frame-left, brass bell near doorway"*).
3. **Camera & Framing:** Shot size, lens feel (`35/50/85mm`), height/angle, exact `16:9` or `9:16`, DoF.
4. **Lighting & Color:** Motivated key direction, color temp (`3400K` warm indoor vs daylight fill), palette.
5. **Material Fidelity:** Real skin texture, fabric weave, condensation/dust, natural lens character.
6. **Clean-Plate Rules:** *"Single full-bleed photograph. No text, titles, borders, watermarks, UI overlays, or split panels."*

### 3-Panel Character Sheet Prompt Formula (One Actor Per Sheet)
> Clean 3-panel photographic character sheet on flat neutral `#E6E6E6` studio backdrop, even diffused 5000K softbox lighting, no cast shadows. Same person across all 3 panels: `[exact age, regional features, accurate skin tone, facial structure, hairstyle, build]`. Locked wardrobe: `[garment, fabric, color, accessories]`. Left panel: full-body front standing neutral pose. Center panel: medium close-up 3/4 view, natural calm expression. Right panel: strict side profile. Natural skin texture, zero beauty filter. No text, no labels, no panel numbers, no borders.

### Dual-Engine Ingredient Contract
Every file in `ingredients/` must work cleanly in **both** Muse and Google Flow:
- **One entity per plate:** Separate character (`ing_char_*`), product/prop (`ing_prop_*`), and empty set (`ing_set_*`).
- **Aspect discipline:** `1:1` or `4:3` centered clean plates for `ing_*`; **exact delivery aspect (`16:9` or `9:16`) full-bleed** for `S##_start.png` / `S##_end.png`.
- **Visual Lock Checklist (Gate 04 must pass before any video packet):**
  - [ ] Identity invariance across sheet, single plate, and keyframes
  - [ ] Wardrobe, prop geometry, and real label integrity locked
  - [ ] Consistent key-light side and color temperature across cuts
  - [ ] Eyelines and 180° screen direction match across adjacent shots
  - [ ] Natural hands/grips, grounded shadows, zero gibberish text/borders
  - [ ] Motion headroom (start frame leaves space for the scripted movement)

---

## 2. Dual Video Engine: Muse Video 2 vs. Google Flow (Veo 3.1)

Choose the engine by **available credits + shot requirement**. Ask or confirm which engine the creator wants for this wave before packing.

| Shot Need / Constraint | Best Engine & Mode | Why | Fallback |
|---|---|---|---|
| **Muse credits available + complex multi-ref scene** (>3 refs, or video/audio ref) | **Muse Video 2 / Muse Agent** | Rich multi-modal ingredients (up to 20 images, 5 video refs, 5 audio clips via `@Image` tags), 4–30s, timecoded beats | Split into ≤8s shots in Flow |
| **Audio-driven lip-sync to verified Gemini TTS WAV** | **Muse Video 2** (image + verified audio ref) | Native audio-visual co-generation synced to supplied voice | Flow Veo 3.1 native speech (only if pilot passes) or off-screen cutaway |
| **Long continuous single take (10–30s)** | **Muse Video 2** (timecoded prompt) | Single uninterrupted generation | **Flow Scenebuilder → Extend** |
| **Localized edit to an existing take** | **Muse Video 2** (video ref edit) | Preserves original motion while editing target attribute | **Flow Agent** single-clip chat tweak |
| **Out of Muse credits — consistent multi-shot ad** | **Google Flow → Flow Agent** | Pinned Project Style Rules, conversational storyboarding, batch variations, single-clip revisions | Manual Flow Ingredients/Frames per shot |
| **Exact transition, match cut, or product reveal between two locked frames** | **Google Flow → Frames to Video** (Veo 3.1) | Bookends exact `S##_start.png` and `S##_end.png`—tightest spatial control | Muse start/end image refs |
| **Consistent cast + prop + set (4–8s, no Muse credits)** | **Google Flow → Ingredients to Video** (Veo 3.1) | Locks **max 3 `@` ingredients** (`@char`, `@prop`, `@set`) + native 48kHz audio | Composite Start frame in-house → Frames to Video |
| **Extend a winning Flow clip or jump to next beat** | **Google Flow → Scenebuilder (`Extend` / `Jump To`)** | Carries motion, lighting, and scene continuity past ~8s | Export clean last frame → new Frames-to-Video shot |

### Credit-Saving Discipline (Mandatory)
1. **Wave 1 Hardest-Shot Pilot:** Always ship **1 highest-risk shot first** (lip-sync, hero hand-product interaction, or main character anchor). Inspect the returned clip by eye/ear before releasing Wave 2.
2. **Fast before Quality / Short before Long:** In Google Flow, validate motion, physics, and Tamil/speech clarity on **Veo 3.1 Fast** first; upgrade to **Veo 3.1 Quality** only after the prompt proves out.
3. **Max 2 rolls before pivoting:** If a shot fails the same physical defect twice, stop re-rolling—tighten the in-house Start/End keyframes or switch mode (e.g., Ingredients → Frames-to-Video, or on-camera line → reaction cutaway).

### Live UI Verification Gate
Platform limits shift. Before promising a batch, confirm live on the active UI:
- **Muse:** Current per-shot slot caps, exact tag syntax (`@Image1` vs upload order), audio-driven WAV upload support, duration limits, and Tamil speech quality on Wave 1 pilot.
- **Google Flow:** Strict max-3 `@` ingredient cap, whether Frames-to-Video and Ingredients-to-Video can combine, `9:16` vertical availability across Fast/Quality/Scenebuilder, native audio toggle, and Tamil pronunciation on pilot.
- **Google AI Studio:** Active model (Gemini 3.8 Flash TTS), available Style presets, Expression tags, and selectable voices via filters.

---

## 3. Packaging Commands (`scripts/packets.py`)

Use `scripts/packets.py` to produce clean, verified ZIPs offline (never invokes any paid generator):

```bash
python3 "$SKILL_DIR/scripts/packets.py" muse  plan.json Muse-v1.zip
python3 "$SKILL_DIR/scripts/packets.py" flow  plan.json Flow-v1.zip
python3 "$SKILL_DIR/scripts/packets.py" voice plan.json Voice-v1.zip
python3 "$SKILL_DIR/scripts/packets.py" music plan.json Music-v1.zip
python3 "$SKILL_DIR/scripts/packets.py" sfx   plan.json Effects-v1.zip
```

### Packet JSON Shapes
- **`muse`:** `shots[]` with `id`, `seconds`, `aspect`, `prompt`, `accept`, optional `required`, and one of `source`, `text_only: true`, or `inputs: [{slot, file, use}]` (`subject|object|setting|first|last|clip`) + optional linked `lines[]`.
- **`flow`:** Optional `project_style_rules` (writes copy-paste `00-FLOW-AGENT-BRIEF.md`), plus `shots[]` with `id`, `mode` (`ingredients|frames|scenebuilder|text`), `tier` (`fast|quality`), `seconds`, `aspect`, `prompt`, `accept`, and inputs:
  - `mode: "ingredients"` → `inputs[]` (**enforced max 3** images with `tag` e.g. `@char`, `file`, `use`)
  - `mode: "frames"` → `start_frame` and/or `end_frame`
  - `mode: "scenebuilder"` → `action` (`extend|jump_to`) + `source_clip` (optional filename note)
- **`voice`:** `voices` dict + `turns[]` (or linked `lines[]` with `mode != native`), `available_styles`, `approved_tags`. Outputs `Assignment.txt` (complete inline browser-agent copy), numbered speech-only `.txt` files, `Blocks.json`, and `Expected.csv`.
- **`music` / `sfx`:** `cues[]` with `id`, `seconds`, `placement`, `prompt`, `accept`.

---

## 4. Speech, Voice, Music & SFX Routing

Assign **one audio master per shot** at Gate 03. Never generate duplicate speech tracks.

| Mode | When to Use | Order & Prompt Rule |
|---|---|---|
| **Native synced speech** | Short natural line on camera & pilot passes voice/language test | 1-step: include exact line + *"clean dry voice, subtle room tone, no music"* in Muse/Flow prompt. **Skip TTS.** |
| **Audio-driven lip-sync** | Exact voice lock, brand pronunciation, or Tamil precision on camera | **Strict 2-step:** (1) Generate & verify Gemini TTS WAV first → (2) Attach exact WAV to Muse lip-sync packet. |
| **Off-screen / Narration** | Reaction shots, cutaways, motivated narrator (never describe the picture) | Generate Gemini TTS first so shot lengths match real speech. Video prompt: *"mouth closed / listening / no speech"*. |
| **Visual-only + Foley + Music** | Muted-friendly Reels, rituals, visual punchlines | Omit Voice packet. Video prompt: *"no speech, no music"*. Layer dry SFX, room tone, and optional Lyria 4 in edit. |

### Google AI Studio Gemini 3.8 Flash TTS Rules (Verified Browser Workflow)
When preparing `Assignment.txt` or guiding a browser agent on `aistudio.google.com/generate-speech`:
1. **Inspect read-only first:** Confirm model, temperature (leave unchanged, default 1), voice filters, Style presets, and Expression picker before changing anything.
2. **Strict Speaker 1 / Speaker 2 alternation:** First character to speak = Speaker 1. One block per speaker turn; merge consecutive same-speaker lines with line breaks. Never leave an empty block (disables Run). Max 2 distinct speakers per run; split larger casts into separate runs.
3. **Never put directions in speech boxes:** Only verbatim dialogue + verified inline `<tag>` expressions (`<short pause>`, `<long pause>`, `<emphasis>` — no bracket notes, no speaker labels, no invented tags).
4. **Filter by requirement, never search by voice name:** Catalog names can be paid-locked. Filter by Style/Pitch/Gender/Use case; relax one filter at a time (e.g., drop Language when Tamil/English-IN isn't listed—preset voices still read Tamil). Never trigger paid Voice Design or Remix unless requested.
5. **Style preset on every block:** Map intent to a live displayed preset (`Friendly`, `Professional`, `Energetic`, `Calm`, `Dramatic`); never type custom style text. Keep **Filler words OFF** for exact commercial scripts.
6. **Verify every block, then click Run ONCE:** Pause autoplay, report duration, voice selections, and download availability. Never auto-retry on error without approval.

### Lyria 4 Music & Dry SFX Rules
- **Lyria 4 (only where score helps):** Every prompt states: (1) duration + **instrumental only (leave lyrics blank)**, (2) mood & instrumentation, (3) midrange speech pocket if under dialogue, (4) lift/pause timestamps, (5) 3–4s natural resolution & decay (never abrupt cut). Trim returned music by whole musical phrases before requesting a regeneration.
- **Dry SFX & Room Tone:** Request isolated single-event dry strikes (`F01`, `F02`) with clean lead-in and full natural decay (*"no voices, no music, no reverb wash"*), plus 15–30s continuous location room tone (`RT01`).
