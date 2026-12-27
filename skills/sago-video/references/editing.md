# Anti-HTML Commercial Editing, Multi-Shot Trimming, Partial Returns & Director QA

Load this reference at **Gate 05 (Return Review)** and **Gate 06 (Editing, QA & Delivery)**.

---

## 1. Cut Thinking vs. HTML Layout Thinking

The "HTML website" look happens when an agent arranges boxes on a canvas and eases them in. **Commercial editing is cut thinking—meaning lives in the joins between moving shots and sound.**

### Always Do
1. **Slice, normalize & sculpt 10–15s multi-shot blocks:** Treat each returned 10–15s Omni/Muse clip as raw multi-angle coverage. Normalize mixed returns (e.g., 720p Omni + 1080p Veo) onto one consistent delivery canvas (Lanczos scale, matching fps/Rec.709), trim out any brief mid-stroke hand glitches or garbled paper text (cover with verified diegetic inserts), strip unintended clip audio when replacing with Gemini TTS + Lyria, and time every hard cut to real performance and sound.
2. **Cut sound first:** Lay verified dialogue/VO, continuous room tone, and Lyria music phrase structure first, then cut picture to performance and phrase boundaries—never a 2-second metronome.
3. **Cut on action & pair with reaction:** Start movement in shot A, finish in shot B. Follow every key line or reveal with a human reaction shot.
4. **Use J-cuts and L-cuts on dialogue:** Lead incoming audio or trail outgoing audio by 6–15 frames across cuts.
5. **Change shot size or angle (>30°) across every cut** (unless a jump cut is intentional).
6. **Vary shot rhythm & use match cuts as punctuation:** Hold on emotion/proof; trim tight on setup. Never imply false causality between unrelated people.
7. **Restrained typography:** ≤5 words per beat, placed cleanly inside title-safe margins, brand font only, motivated timing. Sync captions cleanly with high contrast on dark and light frames.
8. **Full sound bed:** Continuous room tone under every shot, foley on physical contact, Lyria score ducked cleanly under speech, and a deliberate beat of silence before the payoff.
9. **TV / mobile end hold:** Hold brand, offer, and phone/QR readable for ≥3–5 seconds; verify QR scan at reduced size.

### Never Do
- Rounded feature cards, icon grids, bullet lists, glassmorphism panels, gradient blobs, or floating drop-shadow device mockups.
- Ken Burns pans/zooms over static stills pretending to be video footage, or slideshow title cards between scenes.
- A whoosh, zoom, swipe, or crossfade on every cut (hard cuts carry ~90% of commercial edits).
- On-screen text repeating voice-over verbatim, or VO narrating what the picture already shows.
- Locally synthesized music, wall-to-wall flat-volume score, emojis, progress bars, or unrequested opening logo stings.

---

## 2. Return Review, Approved Deviations & Partial-Return Recovery (Gate 05)

Run `scripts/inspect_media.py` on every returned folder (handles `.mp4`, `.wav`, and native `.mp3` Lyria returns), then **watch and listen**:

```bash
python3 "$SKILL_DIR/scripts/inspect_media.py" "$RETURNS_DIR" --verify --levels --match "$EXPECTED_CSV"
python3 "$SKILL_DIR/scripts/inspect_media.py" "$CLIP_PATH" --qa-sheet "$QA_DIR/S01-qa.png"
```

Record every inspected clip in `production.json` (`accepted_returns`) with its exact status:
- **`accepted`:** Meets pass test; record usable `[in, out)` sub-ranges (especially inside 10–15s multi-shot blocks!).
- **`accepted-deviation`:** Creator explicitly accepted a minor departure from the script (e.g., index-finger tap instead of thumb). Record the deviation note so no later reviewer rejects or re-rolls it!
- **`retake`:** Supply versioned replacement prompt, failed timestamp, protected elements, and pass test.
- **`quota-blocked`:** External generator hit hourly/weekly cap before generating this ID.

### Partial-Return / Quota-Halt Handling
Never stay paralyzed when a primary variant returns most clips (e.g., 14/16 clips + VO + Lyria MP3) and hits a quota limit while a secondary variant sits at 0%:
1. Inspect and accept all usable returned assets for the **active variant** (`--variant`).
2. Check `gate.py check production.json assemble-partial --variant <id>` — you may cut and align the covered sections privately, mark the exact missing time window cleanly, and hand the creator a tiny **delta recovery queue** containing *only* the missing priority IDs (never re-rolling accepted clips!).
3. Keep `deliver` blocked until the variant's required clips are complete (or the creator explicitly approves an editorial cover) AND all 7 Director QA checks pass.

---

## 3. Section-Editor Assignment Contract (Gate 06)

When splitting an edit across visible section-editor threads ([bb.md](bb.md#5-gate-06--dedicated-visible-section-editors)), give each editor:
- Approved screenplay beat & emotional intent + any `accepted-deviation` notes
- Exclusive sequence range `[in, out)`, exact fps, resolution, aspect, Rec.709 color target
- Accepted media paths (and chosen sub-clip time ranges from multi-shot blocks) + verified audio stems
- Incoming/outgoing boundary stills, motion direction, eyelines, crossing J/L audio notes, and handles
- Protected lines, verified numbers/proof, dedicated private output folder, playable H.264/48kHz spec, and pass test
- Hard rule: **never overwrite sources, neighbouring sections, or master; no delegation**

---

## 4. 7-Point Director QA Gate (Mandatory Before Showing Creator)

Run on **every subagent section** (checked with neighbouring joins) **and** the final master:

1. **Full decode, audio provenance & spec:** Run `inspect_media.py <file> --verify --levels --qa-sheet <qa.png>`. Zero decode errors, exact dimensions/fps/aspect/duration, 48kHz audio (~−15 LUFS web / brief spec, < −1 dBTP), and **verified Lyria-only music provenance** (zero local synth tracks).
2. **HTML Freeze Test:** Open the 5-frame `--qa-sheet` PNG visually. **Any frame looking like a web page, feature card, or slide FAILS immediately.**
3. **Muted watch:** Does the story read and hold attention from frame 1 without sound?
4. **Audio-only listen:** No dead air, pops, level jumps at joins, or speech buried under music; foley lands on contact.
5. **Cut motivation & joins:** Loop every cut and boundary (`--join-next`); verify action/eyeline/sound motivation, zero flash frames, zero transition mush from sliced multi-shot clips, zero false causality.
6. **Continuity & identity:** Face, wardrobe, product/insert numbers, lighting, and grade hold consistent; zero morphing hands or gibberish text.
7. **Speech & captions:** Lip sync within ~2 frames, speaker clear, Tamil/English pronunciation, amounts, and caption contrast verified at desktop and phone sizes.

*Honest limitation:* If this host cannot watch/hear actual media playback, state exactly what remains unverified—never certify creative sign-off blindly.

### Timecoded Revision Note Format (Back to Same Editor — Max 5 Notes/Round)
```text
[P1] 00:07.12–00:08.03 | Cut leaves her face before the punchline finishes | Payoff must land on Amma's reaction | L-cut dialogue 10 frames over MCU reaction, trim incoming wide | Keep music drop at 00:08.00
```

---

## 5. Final Master & Delivery

- Assemble validated picture sections against **one continuous 48kHz audio mix** (avoiding AAC padding glitches at cuts), progressive H.264 `yuv420p` `+faststart`.
- Deliver verified viewing copy (captioned + clean + SRT/VTT as requested), runtime, key decisions, remaining limits, and **clickable absolute file paths** (URL-encoded spaces in bb Markdown).
- Keep source rushes, failed cuts, and `_superseded/` archives out of client packages.
- **External writes are separate permissions:** Drive upload, sharing, publishing, and email each require explicit approval (verify remote ID & permissions before reporting links).
