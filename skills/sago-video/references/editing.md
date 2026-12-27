# Multimodal Raw-Clip Logging, Editable NLE Handoff (Default) & Restricted Draft Editing

Load this reference at **Gate 05 (Return Logging)** and **Gate 06 (NLE Handoff or Opt-In Draft Edit)**.

---

## 1. Why Flagship Commercials End in an Editable NLE Handoff (Not FFmpeg)

Commercial timing lives at **40–120 ms (1–3 frames)**: cutting 3 frames before a hand lands, holding 0.6s on an eye-blink before a smile breaks, dropping music out right before a real pen click. Code-based editing (`write Python/FFmpeg → render → inspect`) runs open-loop and repeatedly collapses into blind clip-stitching, lost native foley, synthetic noise beeps, and flat music.

**Therefore Gate 06 splits cleanly into two explicit modes:**
- **Mode A — `nle-handoff` (DEFAULT for all flagship commercials, humor, regional dialogue & brand films):** Video-watching multimodal AI logs every raw clip → `scripts/nle_handoff.py` exports **normalized, padded sub-clips with NATIVE AUDIO INTACT + clean separate Voice/Lyria/Overlay stems + `Timeline.fcpxml` + 1-page `CUT-SHEET.md`** → Creator finishes the **15–20 minute human cut** in DaVinci Resolve, CapCut, Premiere Pro, or Final Cut Pro.
- **Mode B — `autonomous-draft` (RESTRICTED OPT-IN ONLY):** Allowed strictly when the creator explicitly requests an automated cut for fast internal drafts, screen-recording demos, audiograms, caption burns, resizing, or locked-order templates. **Never allowed on a text-only shell model (Codex).**

---

## 2. Gate 05 — Mandatory Multimodal Raw-Clip Logging (`ShotLog.json`)

Before cutting OR exporting an NLE package, inspect every returned asset:
1. Run deterministic media decode & match:
   ```bash
   python3 "$SKILL_DIR/scripts/inspect_media.py" "$RETURNS_DIR" --verify --levels --match "$EXPECTED_CSV"
   ```
2. **Watch and listen end-to-end with a native video+audio multimodal model** (if lead is text-only Codex, delegate to an `acp-antigravity` Gemini child per [bb.md](bb.md#5-gate-0506--multimodal-shot-logger--unbriefed-mp4-cold-viewer)). **Never rely on 5-frame PNG strips alone.**
3. Write `ShotLog.json` recording for every returned multi-shot clip:
   - Exact internal hard cuts and usable `[in_s, out_s)` sub-shot ranges (NEVER blind `-t` duration fitting!)
   - **`keep_native_audio: true`** + timestamped **native foley gold** (e.g., *"00:06.5 crisp real pen click; 00:10.0–00:11.0 real metal toolbox latches; 00:12–00:14 real washer spin"* — **NEVER strip raw clip audio blindly with `-an`!**)
   - Glitches, stray generator mumbles, or hallucinated text (e.g., `"50MM REPORT"`) to trim out or safely frame around (note: **never** strip/circumvent platform watermarks; switch to watermark-free tiers/Muse for clean commercial finals)
   - TTS pronunciation or cadence defects (e.g., brand misread as `"சகோ"`) requiring a quick audio retake
   - Approved creator deviations (`accepted-deviation` + note) so nobody re-rolls accepted takes.

### Partial-Return / Quota-Halt Recovery
If the active variant returns most clips before hitting a generator cap, accept all usable returns, log them into `ShotLog.json`, run `gate.py check production.json assemble-partial --variant <id>`, export the partial NLE handoff marking the exact gap, and issue a tiny **delta queue** for ONLY the missing critical IDs.

---

## 3. Gate 06 Mode A — Editable NLE Handoff (`scripts/nle_handoff.py`)

Run the deterministic NLE handoff builder on the multimodal-verified `ShotLog.json`:

```bash
python3 "$SKILL_DIR/scripts/nle_handoff.py" ShotLog.json NLE-Handoff/
```

What `nle_handoff.py` delivers into `NLE-Handoff/` (zero destructive baking, ready in seconds):
- **`subclips/`:** Every logged sub-shot sliced from the multi-shot Flow/Muse originals with **configurable head/tail handles (default `+0.5s` / 12 frames)**, normalized to one delivery canvas/fps/Rec.709, and **native clip audio preserved untouched (`48kHz PCM/AAC`)**.
- **`stems/voice/`:** Clean, separate Gemini TTS clips (never baked into a flat mix).
- **`stems/music/`:** Raw, **un-ducked** Google Lyria track so the human editor can drop it in right on a physical click and carve real silence.
- **`overlays/`:** Clean verified transparent/high-res visual proof assets (zero `PIL`/OpenCV-drawn fake phones, zero `"For illustration only"` stamps).
- **`Timeline.fcpxml`:** Standards-valid **FCPXML 1.9** timeline importing cleanly into DaVinci Resolve, Final Cut Pro, Premiere Pro, and CapCut:
  - **V1 (Primary Storyline):** Trimmed sub-clips with handles
  - **V2 (Lane +1):** Clean proof overlay placements at exact story beats
  - **A1 (Attached to V1):** Untouched native clip foley & room tone
  - **A2 (Lane -1):** Separate Voice / TTS stems aligned to gestures
  - **A3 (Lane -2):** Un-ducked Lyria music starting at the scripted drop beat (NOT frame 0!)
  - **Markers:** Silence drops, hit sync points, glitch/retake callouts.
- **`CUT-SHEET.md`:** A 1-page human finishing guide for Gokul's **15–20 minute NLE session**: beat-by-beat timings, native foley hits to solo/feature, where to pull music to zero, L-cut nudge targets, and a 3-person cold-viewer test checklist before publishing.

---

## 4. Gate 06 Mode B — Restricted Multimodal Draft Editing (Opt-In ONLY)

Only use when `edit.mode == "autonomous-draft"` is explicitly requested (internal rough cuts, screen demos, audiograms, batch resizing, caption burns).

### Unbreakable Mode B Rules (Enforced by `gate.py`)
1. **Multimodal editor required (`editor_multimodal: true`):** Must run on a video+audio-watching model. Text-only shell models are hard-blocked.
2. **Shot-log required (`shot_log_file`):** Every cut must come from logged `[in_s, out_s)` boundaries in `ShotLog.json` — zero blind `-t` concatenation, zero stale audio/SRT reuse from an earlier cut.
3. **Zero synthetic audio (`audio.music.local_synthesis: false`, `audio.sfx.local_synthesis: false`):** Never synthesize music OR NumPy/FFmpeg white-noise/sine-wave foley. Use native clip foley + verified real SFX + Lyria only, with scripted silence windows.
4. **Zero code-drawn proof graphics (`edit.code_drawn_ui: false`):** Never manufacture phone UIs, bills, or ghost-pen ink trails with `PIL`/`OpenCV`. Use verified screen captures or clean graphic plates.
5. **Unbriefed Blind MP4 Cold-Viewer Gate:** Before delivering ANY Mode B MP4, spawn a **fresh, unbriefed multimodal thread** (`evaluator_thread != director_thread`) with ZERO script/brief context to watch the actual MP4 and verify:
   - Cold comprehension **≤15s** (or ≤35% duration), correct product & causal mechanism identified
   - Correct brand name heard (catches TTS mispronunciations)
   - Zero audio-visual desync, zero synthetic beeps, zero flat wall-to-wall music
   - **7-point Technical & Visual QA:** `inspect_media.py --verify --levels --qa-sheet` passes with 0 decode errors, ~−15 LUFS / <−1 dBTP, and 5-frame HTML Freeze Test clean.

### Delivery Hygiene (Both Modes)
- Give clickable absolute file paths (URL-encoded spaces in bb Markdown), runtime, exact remaining caveats, and remind the creator to run a **10-minute 3-person cold-viewer phone watch** before client publication.
- Separate explicit permissions for Drive upload, sharing, publishing, or email.
