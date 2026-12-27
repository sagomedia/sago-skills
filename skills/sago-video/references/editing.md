# Anti-HTML Commercial Editing, Director QA & Delivery

Load this reference at **Gate 05 (Return Review)** and **Gate 06 (Editing, QA & Delivery)**.

---

## 1. Cut Thinking vs. HTML Layout Thinking

The "HTML website" look happens when an agent arranges boxes on a canvas and eases them in. **Commercial editing is cut thinking—meaning lives in the joins between moving shots and sound.**

### Always Do
1. **Cut sound first:** Lay verified dialogue/VO, room tone, and music phrase structure first, then cut picture to performance and phrase boundaries—never a mechanical 2-second grid.
2. **Cut on action & pair with reaction:** Start movement in shot A, finish in shot B. Follow every key line or reveal with a human reaction shot.
3. **Use J-cuts and L-cuts on dialogue:** Lead incoming audio or trail outgoing audio by 6–15 frames across cuts so conversations flow naturally.
4. **Change shot size or angle (>30°) across every cut** (unless a jump cut is deliberate).
5. **Vary shot rhythm:** Hold longer on emotion or visual proof; trim tight on setup.
6. **Use match cuts as punctuation:** Graphic matches, motion continuations, and sound bridges that reinforce meaning (never imply false causality between unrelated people).
7. **Prove the claim visibly:** Show real product action or actual UI long enough to read, punching in cleanly on the payoff moment.
8. **Restrained typography:** ≤5 words per beat, placed cleanly within the frame composition inside title-safe margins, brand font only, motivated timing. Style Reels captions cleanly synced to speech with high contrast on dark/light areas.
9. **Full sound bed:** Continuous room tone under every shot, dry foley on every physical contact, music ducked under speech, and a deliberate beat of silence before the hero payoff.
10. **TV end hold:** Hold brand, offer, and phone/QR readable from a sofa for ≥3–5 seconds; verify QR scannability at reduced sizes.

### Never Do
- Rounded feature cards, icon grids, bullet lists, glassmorphism panels, gradient blobs, or floating drop-shadow device mockups.
- Ken Burns pans/zooms over static stills pretending to be video footage, or slideshow title cards between scenes.
- A whoosh, zoom, swipe, or crossfade on every cut (hard cuts carry 90% of commercial work).
- On-screen text repeating voice-over verbatim, or voice-over narrating what the picture already shows.
- Wall-to-wall flat-volume stock music, emojis, animated progress bars, or an unrequested opening logo sting.

---

## 2. Pacing Skeletons

- **30s Local TV Commercial:** `0–3s` Hook → `3–12s` Human tension → `12–20s` Turn → `20–25s` Visible proof → `25–30s` Brand, offer & readable contact hold.
- **15–30s Reels / Shorts:** Visual/human motion in second 1, faster compression of the same arc, legible completely muted, payoff early enough to survive scroll.

---

## 3. Return Inspection Before Editing (Gate 05)

Run `scripts/inspect_media.py` on every return batch, then **watch and listen**:

```bash
python3 "$SKILL_DIR/scripts/inspect_media.py" "$RETURNS_DIR" --verify --levels --match "$EXPECTED_CSV"
python3 "$SKILL_DIR/scripts/inspect_media.py" "$CLIP_PATH" --qa-sheet "$QA_DIR/S01-qa.png"
```

Report per shot ID: **keep**, **trim/repair**, **retake**, or **optional upgrade** with usable `[in, out)` range, timestamped observation, and impact on the cut.
- If a retake is needed, supply the exact versioned replacement prompt (`S02-v2`), failed timestamp, protected elements, reference file, and pass test—then **END THE TURN**.
- Preserve accepted originals; never regenerate a good take unnecessarily.

---

## 4. Section-Editor Assignment Contract (Gate 06)

When splitting a multi-part edit across visible editing subagents (see [bb.md](bb.md#4-gate-06--dedicated-visible-section-editors)), give each editor:
- Approved screenplay beat & emotional intent
- Exclusive sequence range `[in, out)`, exact fps, resolution, aspect, and Rec.709 color target
- Accepted source media paths & verified audio stems
- Incoming/outgoing boundary stills, motion direction, eyelines, and crossing J/L audio notes (+ head/tail handles)
- Protected lines, claims, product frames, and framing constraints
- Dedicated private output folder, exact filename, playable H.264/48kHz audio export spec, and pass test
- Explicit rule: **never overwrite sources, neighbouring sections, or master; no delegation**

---

## 5. 7-Point Director QA Gate (Mandatory Before Showing Creator)

Run this gate on **every subagent section** (played with the end of the previous section and start of the next) **and** on the final assembled master:

1. **Full decode & spec:** Run `scripts/inspect_media.py <file> --verify --levels --qa-sheet <qa.png>`. Zero decode errors, exact dimensions/fps/aspect/duration, clean 48kHz audio (~−15 LUFS web / brief spec, true peak < −1 dBTP), no clicks or black frames.
2. **HTML Freeze Test:** Open the generated 5-frame `--qa-sheet` PNG and inspect all 5 frames visually. **If any frame looks like a web page, feature card, or PowerPoint slide, FAIL immediately.**
3. **Muted watch:** Watch moving picture muted—does the story read and hold attention from frame 1?
4. **Audio-only listen:** Listen without picture—no dead air, pops, level jumps at joins, or speech buried by music; foley lands on contact.
5. **Cut motivation & joins:** Loop every cut and section boundary; confirm action/eyeline/sound motivation, zero flash frames, zero false causality.
6. **Continuity & identity:** Face, wardrobe, product label, lighting, and color grade hold consistent; zero morphing hands or gibberish text.
7. **Speech & captions:** Lip sync within ~2 frames, speaker always clear, Tamil/English pronunciation, amounts, and caption shaping/contrast verified on both desktop and phone sizes.

*Limitation honesty:* If the current environment cannot play or inspect actual video/audio frames, state clearly what remains unverified and do not certify creative approval blindly.

### Timecoded Revision Note Format (Back to the Same Editor)
Send at most **5 prioritized notes** (`P1` must-fix, `P2` polish) per round:

```text
[P1] 00:07.12–00:08.03 | Cut leaves her face before the punchline finishes | Payoff must land on Amma's reaction | L-cut dialogue 10 frames over MCU reaction, trim incoming wide | Keep music drop at 00:08.00
```

Re-watch fixed renders + neighbouring joins. **Keep rejected versions private. Only show work that clears all 7 checks.**

---

## 6. Final Master & Delivery

- Assemble validated normalized picture sections against **one continuous 48kHz audio mix** (avoiding AAC encoder padding glitches at cuts), H.264 `yuv420p` progressive `+faststart`, matching delivery spec.
- Deliver verified viewing copy (captioned + clean + SRT/VTT if requested), exact runtime, key decisions, remaining limits, and clickable **absolute file paths** (URL-encoded spaces in bb Markdown links).
- Keep source rushes, failed cuts, and working scratch folders out of client handoff packages.
- **External actions are separate permissions:** Saving to Google Drive, changing sharing permissions, publishing, or emailing each require explicit approval (confirm destination/recipients, verify uploaded ID & access before reporting the link).
