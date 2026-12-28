# Multimodal Raw-Clip Logging, Tamil Typography & Two-Mode Editing

Load this reference at **Gate 05 (Return Inspection & Logging)** and **Gate 06 (Agent Pitch Edit OR Human NLE Handoff)**.

---

## 1. Gate 05 — Deterministic Check + Multimodal Watch (`ShotLog.json`)

Every time external clips, TTS WAVs, or Lyria tracks return:
1. **Run `inspect_media.py` first** to catch silent `360p` downgrades, duplicate Flow generation IDs (e.g., `2633301e.mp4` + `2633301e_720p.mp4`), missing audio tracks, and missing job IDs:
   ```bash
   python3 "$SKILL_DIR/scripts/inspect_media.py" "$RETURNS_DIR" --verify --levels --match "$EXPECTED_CSV"
   ```
2. **Watch and listen end-to-end on a native video+audio model** (if lead is text-only Codex, delegate to ONE persistent `acp-antigravity` Gemini worker per [bb.md](bb.md#5-gate-0506--one-persistent-multimodal-worker-when-lead-is-text-only)). Never judge motion from 5-frame strips alone.
3. **Write standardized `ShotLog.json`** (same schema accepted directly by `nle_handoff.py` and `gate.py`—zero adapter scripts needed):
   - Exact internal hard cuts and usable `[in_s, out_s)` ranges (never blind `-t` trimming!)
   - **Sequence order matching the approved screenplay** (never place a punchline before its reveal!)
   - **Native foley & ambience to KEEP** (`keep_native_audio: true` — pen clicks, latches, street air, brake hiss; NEVER strip raw audio blindly with `-an`)
   - Specific defects (360p, garbled text, physics break, TTS mispronunciation) + **editorial rescue plan** (cut around, substitute usable coverage, or 1 targeted delta retake via `packets.py --only`).
   - **Platform watermark rule:** Never strip or circumvent platform watermarks. On `spec-pitch`, keep honest original framing and disclose the watermark clearly; on `client-final`, upgrade to clean authorized exports / Muse Video 2.

---

## 2. Gate 06 Mode Router — Respect `edit_owner` From Gate 01

### Mode A: `agent-edits-pitch` (DEFAULT for `spec-pitch` & Fast Demos)
When the creator asked for a pitch/demo (`edit_owner == "agent-edits-pitch"`), **DO NOT dump an unfinished NLE folder and lecture them to go film 6 pickups.** Deliver a watchable, clearly labeled concept pitch cut end-to-end:

1. **Multimodal Editor Only:** Must run on a video+audio-watching model (`edit.editor_multimodal: true`). Text-only Codex cannot cut video directly.
2. **Clean-Rebuild Rule (Zero Patching Over Old Cuts):** Whenever VO, music track/BPM, or narrative order changes, **rebuild completely fresh from the raw source clips in `ShotLog.json` + new audio master**—NEVER overlay new audio or subtitles onto a previously baked MP4!
3. **Showcase vs. Story Pacing:**
   - *Showcase / Fast Reel:* Open on the strongest moving visual + spoken brand/offer within 3s; cut briskly to Lyria beats; keep clean room tone + native contact hits under ducked Lyria; zero awkward dead silence in the first 10s.
   - *One-Twist Story:* Keep native foley alive, use J/L dialogue cuts (6–15 frames), never place a character's offscreen voice over their visibly closed mouth (cut to product/reaction), hold final CTA ≥4–5s.
4. **Audio Rules:** Real Google AI Studio VO + real Google Lyria music + native clip foley. Never synthesize local music. Only allow custom-programmed SFX if `spec-pitch` AND the creator explicitly requested it (`audio.sfx.creator_override: true`).
5. **Tamil / Indic Subtitle & Kinetic Title Shaping (UNBREAKABLE):**
   - **HARD-BAN FFmpeg `drawtext`** for Tamil or any Indic script (breaks vowel signs and pulli).
   - **Hero / Kinetic Titles:** Render transparent RGBA PNGs using **Headless Chromium/Playwright (HTML/CSS + `Noto Sans Tamil` / `Baloo Thambi 2`)** or **Pango-Cairo / Pillow with `Layout.RAQM`**, then composite via FFmpeg `overlay`. Animate **whole shaped words**—never letter-by-letter!
   - **Burned Subtitles (`libass`):** Enforce UTF-8 NFC, `Noto Sans Tamil`, and **`Spacing=0`** (non-zero ASS spacing detaches Tamil pulli!).
   - **Mandatory Visual Frame Check:** Extract and inspect full-res frames of EVERY Tamil title card and subtitle beat before exporting!
6. **1 Blind Watch QA + Remote Playable Delivery:**
   - Run `inspect_media.py <master.mp4> --verify --levels --qa-sheet <qa.png>` (0 decode errors, ~−15 LUFS / <−1 dBTP, 5-frame HTML Freeze Test clean).
   - Run **ONE** unbriefed multimodal watch check verifying story order, audio sync, Tamil shaping, and comprehension (note any `spec-pitch` watermark/res caveats honestly).
   - **Deliver a real clickable remote preview link** via `bb connect expose <port>` (or valid clickable local file link)—**NEVER broken `sandbox:` links**.

### Mode B: `human-nle-finish` (DEFAULT for `client-final` Broadcast & Paid Ads)
For flagship client commercials where frame-accurate ±3-frame feel and broadcast clearance matter, run `scripts/nle_handoff.py` on the multimodal-verified `ShotLog.json`:

```bash
python3 "$SKILL_DIR/scripts/nle_handoff.py" ShotLog.json NLE-Handoff/ --replace
```

Delivers into `NLE-Handoff/`:
- **`subclips/`:** Normalized delivery-canvas sub-clips with **`±0.5s` handles** and **48kHz stereo native clip audio preserved** (note: normalized to H.264 CRF 16 + 48kHz AAC/PCM for smooth NLE scrubbing).
- **`stems/voice/` & `stems/music/`:** Separate clean Gemini TTS WAVs + **un-ducked** Google Lyria music track.
- **`overlays/`:** Clean verified transparent/high-res visual proof assets (zero PIL/OpenCV fake phone UI).
- **`Timeline.fcpxml`:** Standards-valid FCPXML 1.9 timeline (DaVinci Resolve, CapCut, Premiere Pro, Final Cut Pro) with V1/A1 primary sub-clips, V2 overlays, A2 voice, A3 music, and beat/foley/silence markers—verified in screenplay sequence order!
- **`CUT-SHEET.md`:** 1-page 15–20 minute human finishing guide + 3-person cold-viewer phone test checklist.

---

## 3. Delivery Hygiene (Both Modes)

- Keep failed takes, `_superseded/` archives, and scratch files out of clean delivery folders.
- Report exact runtime, audio specs, honest caveats (e.g., pitch watermarks / unverified RERA claims), and clickable links.
- Separate explicit creator permission is required before Drive upload, external sharing, publishing, or emailing.
