# Visual Lock, ONE-File Flow Agent Master Prompt & Audio Production

Load this reference at **Gate 04 (Visual Lock)** and **Gate 05 (Production Packaging)**.

---

## 1. Gate 04 — Lean, Accurate Visual Lock (Real Photos First)

**Asset Classification Rule:** Classify every reference explicitly before generating anything:
- **`client-original`** — Real site photos, product packshots, logos. **Use these directly!** Pre-crop them in Python (`16:9` or `9:16`) to exact target framing before upload—NEVER ask Flow Agent to "crop 84px from top" and NEVER regenerate a documented client location just to make it look prettier.
- **`generated-character` / `generated-prop`** — Generated in-house via Antigravity (`image-generator`; fall back to built-in image tool immediately if Antigravity hits `429`). One actor per sheet; neutral grey backdrop; natural skin texture & regional realism.
- **`pitch-visualization`** — Clearly tagged visual stand-ins allowed ONLY on `spec-pitch` when real street/entrance photos don't exist yet (keep signage surfaces blank/unlettered so verified Tamil titles go on cleanly in edit).

### Three Lean Passes (Target ~6–12 Generated Images Max — Zero Unrequested PDFs)
1. **Pass 4A (Look Lock):** 1 hero character/set plate + 1 clean hero proof sample (no `"For illustration only"` stamp). Stop briefly for creator look check.
2. **Pass 4B (1-Roll Blocking):** Max **1** rough 2×2/3×3 board in primary aspect (never v2/v3 cosmetic surgery on a rough grid; never crop grid cells into video).
3. **Pass 4C (Upload-Ready References):** Exact target-aspect, clean single-subject plates + pre-cropped client photos placed in `References/` with simple, unambiguous filenames (`ref_01_site_wide.jpg`, `ref_02_hero_dad.png`).

### Prompt Hygiene (Prevent Attribute Bleeding & `"50MM REPORT"`)
```text
REFERENCE BINDINGS
@face = ref_01_dad.png — identity, age, skin tone, hair & wardrobe ONLY.
@site = ref_02_plots.jpg — exact photographed geography & viewing angle ONLY.

IMAGE
One full-bleed photograph. [Subject] already in [stable pose]. [Exact spatial layout].
Natural motivated light from [direction]. Authentic skin/fabric texture; zero glamour polish.
Leave [top third / bottom 18%] visually quiet for editorial Tamil typography.

EXCLUSIONS
No generated lettering, labels, road signs, logos, borders, watermarks, or split panels.
No invented buildings, extra jewellery, or extra amenities.
```
*Keep focal length (`50mm`), shot IDs, and instructions OUT of physical paper/sign descriptions so generators never print `"50MM REPORT"` onto documents.*

---

## 2. Gate 05 — ONE Copy-Pasteable Flow Agent Master Prompt (Creator Owns Model Choice)

**NEVER give the creator 5–7 separate `.txt` files to copy-paste one by one, and NEVER hardcode `Veo 3.1` vs `Omni 1.2 Flash` inside clip instructions.**

Use `packets.py flow` or `packets.py bundle` to emit **ONE paste-once file: `00-FLOW-AGENT-MASTER-PROMPT.txt`** (auto-split into `Batch-A` + `Batch-B` ONLY when a project exceeds **5 clips**, because >5 clips in one Flow turn triggers silent `360p` downgrades and dropped final clips!).

### Exact Master Prompt Structure (Generated Automatically by `packets.py`)
1. **Verbatim `PROJECT-BRIEF.md`** (context only — never spoken or printed on screen).
2. **Strict Separate-Clips Contract:** *"Generate EXACTLY N separate, standalone video files (`CLIP_01`..`CLIP_0N`). Call video generation ONCE per `CLIP_ID`. NEVER stitch `CLIP_ID`s together, NEVER make a montage across `CLIP_ID`s, and NEVER generate duplicate takes."*
3. **Preflight & Anti-360p Floor:** *"Before generating, print a numbered table (`CLIP_ID | Duration | Structure | Aspect | Refs | Model | Resolution`) confirming count = N. Use the exact resolution on the bottom SETTINGS line for EVERY clip — NEVER silently fall back to 360p."*
4. **Attached Reference Map:** Every pre-cropped filename paired with a **5-word visual fingerprint** (protects binding even if Flow hides filenames).
5. **Clip Blocks (`CLIP_01`..`CLIP_0N`) — Model-Agnostic:**
   - Specify ONLY what the shot *needs*: duration (`4–15s`), `ONE UNBROKEN TAKE` vs `MULTI-SHOT (2–3 internal cuts with exact local 00:00–00:XXs timecodes)`, exact attached reference(s), **positive physical action only** (never pink-elephant negative bans like *"no forward blade"*!), and explicit audio/speech rule (`none` / `narration` / `native`).
   - Do **NOT** write `"Veo"`, `"Omni"`, `"Flash"`, or implicit Veo triggers (`"Start image ... End image ..."`) unless the creator specifically requests Start/End interpolation.
6. **EXACTLY TWO CREATOR FILL-IN LINES AT THE VERY BOTTOM (Nothing After Them!):**
   ```text
   MODEL = [Fill exact model — e.g., Gemini Omni 1.2 Flash for ALL clips | overrides: NONE]
   SETTINGS = [Fill resolution, aspect & takes — e.g., 1080p (never 360p), 16:9, 1 take per clip]
   ```
   *(The creator fills/confirms those last two lines in 2 seconds and pastes once—full control over Omni 1.2 Flash vs Veo vs future models!)*

### Packaging CLI (`scripts/packets.py`)
```bash
# Flow-only one-file master + References + Queue + Expected.csv (+ optional ZIP)
python3 "$SKILL_DIR/scripts/packets.py" flow Plan.json Production/ --record production.json --zip Production-Flow.zip --replace

# Full canonical bundle (Flow Master and/or Muse + consolidated Voice.md + Music.md + Queue + Expected)
python3 "$SKILL_DIR/scripts/packets.py" bundle Plan.json Production/ --record production.json --zip Production-Kit.zip --replace

# Fast delta rerun for ONLY failed/missing IDs (never re-runs accepted clips!)
python3 "$SKILL_DIR/scripts/packets.py" flow Plan.json Production/ --record production.json --only F03,F06
```
**1-Retake Cap:** If a physical shot fails once on Flow, simplify the staging or cut around it in edit. Never loop 3 regeneration batches fighting the same impossible physics.

---

## 3. Video Motion Speech Discipline, Google AI Studio TTS & Google Lyria

### Exact Speech-Mode Prompt Rules (Prevent Closed-Mouth Dialogue!)
| Speech Mode | Mandatory Motion Instruction in Clip Prompt |
|---|---|
| **`none`** | *"Relaxed closed mouth. Zero speech or mumbling. Keep clean natural room tone and physical contact sound."* |
| **`offscreen` / `narration`** | *"Speaker stays outside the frame; any visible person listens silently. Preserve clean native room tone."* (NEVER lay a character's voice over that same character's closed mouth in edit!) |
| **`native`** | *"Only [Character] speaks once, mouth clearly visible, synchronized lips, exact words: `"[verbatim line]"`. Zero other speech."* |
| **`wav-sync` (Muse)** | *"Lip-sync strictly to attached verified WAV at original pace. Generate no replacement voice."* |

### Google AI Studio Gemini 3.8 Flash TTS (`Voice.md`)
- Inspect shared tab read-only first; keep model & Temperature (1) unchanged; **Filler words OFF**.
- Strict **Speaker 1 / Speaker 2** alternation (max 2 speakers/session; zero empty blocks; live Style preset on every block; filter voices by requirement—never search by name).
- Paste **ONLY verbatim dialogue + verified inline tags** (`<short pause>`, `<long pause>`, `<emphasis>`) into speech boxes.
- **Phonetic Lock Table:** Always write spoken Tamil/local phonetic cues for brands and towns (preserving doubled consonants and avoiding misreads like `"சகோ"` for SAGO) and measure actual returned WAV duration before locking edit timings.

### Google Lyria Music (`Music.md` — EXTERNAL ONLY)
- Build every Lyria prompt from **track mechanics** (exact duration, BPM, specific instruments, open midrange speech pocket for VO, energy lifts, natural 3–4s decay, **lyrics blank / zero vocals**)—never vague clichés like *"warm corporate inspirational"*.
- **NEVER compose or synthesize local WAV/MP3 music.** If the creator explicitly wants no music, lock `audio.music.provider = "none"` at Gate 01; never omit music by accident.
