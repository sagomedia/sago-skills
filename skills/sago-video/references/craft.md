# Clarity-First Commercial Craft, Project Truth & AI-Shootable Scripting

Load this reference at **Gate 01 (Project Truth)**, **Gate 02 (Concepts)**, and **Gate 03 (Script & Clarity)**.

---

## 1. Gate 01 — Deep Project Understanding Before Any Creative Idea

Before proposing a single creative twist, establish what the customer actually buys and what the creator actually wants made. Extract what is visible from links/files first, then ask ONLY the consequential missing questions in one short turn:

1. **Buyer Card (1 sentence + top 3 purchase checks):** Who buys this, in which town, and what 3 real things do they verify before paying?
   - *Local plot buyer (e.g., Tirunelveli):* DTCP/RERA approval, exact location & commute (school/road/bus stand), price/loan & site visit.
   - *Local gold shopper (e.g., Madurai / Tirunelveli):* 916/BIS hallmark, making/wastage (*சேதாரம்*) or custom design capability, trusted family shop.
   - *SMB software/service buyer:* Exact daily pain removed, visible proof of the workflow working, price/demo contact.
2. **Exact Creator Format Request (quoted verbatim):** Quote the creator's own words (e.g., *"fast-paced After Effects / Premiere reel TV ad showcasing their places"*). Never overwrite an editing-style request with a comedy skit.
3. **Classify Three Decisions Explicitly:**
   - **`project_type`:** `spec-pitch` (fast prospect demo) | `client-final` (paid/broadcast release) | `social-reel`
   - **`creative_mode`:** `showcase` (DEFAULT) | `one-twist-story` (ONLY if creator asks for comedy/story/emotional)
   - **`edit_owner`:** `agent-edits-pitch` (default for `spec-pitch`) | `human-nle-finish` (default for `client-final`)
4. **Explicit Sound Decisions:** Lock `voiceover` (e.g., `tamil-female-narration` or explicit `none`) and `music` (`google-lyria` or explicit `none`) up front—never leave them blank and accidentally produce a dry silent ad.
5. **Brand Identity Hierarchy:** (1) Creator-uploaded logo/kit → (2) Active live website/social header → (3) Old videos (lowest authority—always confirm before reusing old colors).
6. **Lock `PROJECT-BRIEF.md` via `gate.py lock`:** Paste the locked `PROJECT TRUTH` block verbatim into EVERY downstream prompt (pitches, scripts, visuals, Flow, Voice, Music, Edit). Blind cold-viewer tests are the ONLY deliberate exception.

---

## 2. Mode Router & Hard 30-Second Clarity Caps (Kill Metaphor Overload)

**Category familiarity is how ordinary viewers recognize and trust an ad.** Fix generic ads with **real specifics** (real photos, real places, real numbers, crisp pacing, authentic local voice)—NOT with bizarre riddles.

### Mode A: `SHOWCASE` (DEFAULT — Real Estate, Jewellery, Retail, SaaS, Promos, Fast Reels)
| Window (30s) | What MUST Happen |
|---|---|
| **0–3s** | The real product/place at its strongest (hero push, real site/item) **+ spoken AND on-screen: Brand + What it is + Where** |
| **3–22s** | **≤3 concrete proof points** (≥3s each, 1 spoken VO line + 1 ≤5-word label: real distance, real feature, real workflow, real craft) |
| **22–30s** | **Offer + Location + Phone / WhatsApp / Visit CTA**, held ≥4–5s, spoken once, with Brand spoken a second time |

- Fast cuts are fine (10–15 energetic cuts), provided there is **1 promise, ≤3 proofs, and 0 metaphors**.
- **Music:** Wall-to-wall beat-synced Lyria music ducked cleanly under Tamil/local VO is **correct** here.
- **Optional Editing Reference:** Borrow **pace, transitions, kinetic typography, and music energy ONLY**—never let a style reference invent a story premise.

### Mode B: `ONE-TWIST STORY` (ONLY When Creator Explicitly Requests Story / Comedy)
- **Max 1 location (+ end card)** or at most 2 cuts; **≤2 speaking characters**; **exactly 3 beats**: Setup (`0–8s`) → Twist (`8–20s`) → Product Payoff + Spoken Offer (`20–30s`).
- The product MUST appear by **second 6** and directly *cause* the twist. The twist must read from **one still frame**.
- **Hard Bans in 30s:**
  - Object-decoding riddles (*two chillies = asymmetric moustache*, *brass weight = tilted scale*).
  - Withheld-secret "dramatic irony" (*"we see it first, 0.4s hush"*).
  - Multi-step gags or 10+ beat mini-movies squeezed into 30 seconds.
  - Multi-business portfolio anthologies (stick to 1 business + 1 offer).

### Universal Hard Caps (30s Film — Halve for 15s)
| Rule | Hard Cap |
|---|---|
| Concepts the viewer must decode | **1** (zero stacked twists) |
| Proof points (Showcase) / Beats (Story) | **≤3** |
| Locations (Story mode) | **1** (+ end card) |
| Brand spoken aloud | **≥2×** (by 3s and at close), unless creator explicitly chooses silent |
| Spoken VO / dialogue | **Mandatory (~≤45 Tamil words / ~≤65 English words)**; measure actual TTS before final lock |
| On-screen text cards | **≤6 cards**, ≤5 words each, ≥1.5s readable hold; phone/CTA held ≥4s |
| Deliberate silence | Optional, at most 1 pause ≤0.3s, **never in the first 10s** |
| Screenshot Test | Stills at **2s, 12s, and 26s** each immediately show *what is being sold* |

---

## 3. Gate 02 — Three Grounded Concept Routes (Respect Creator's Request)

Never push models into competing on weird props. Every pitch round must include:
- **Route A — Direct Showcase:** Delivers the creator's exact requested editing style/format straight up with zero metaphor.
- **Route B — Simple Human Benefit:** One everyday buyer moment proving one concrete benefit in 3 beats.
- **Route C — Optional Clean Creative Hook:** A sharper visual hook that STILL makes Brand + Product + Offer unmistakable by 3–6s.

**Do not punish convergence on the obvious right answer.** Reject a pitch ONLY if it breaks the 30s caps, ignores `creator_request`, or depends on unshootable physics.

---

## 4. Gate 03 — AI-Shootable Physics Filter & Buyer Clarity Check

Run this **before** locking the screenplay or generating a single image:

| REJECT on the Critical Path (AI Video Breaks These) | REPLACE With (AI Nails These in 1 Take) |
|---|---|
| Finger permanently deforming/bending half a moustache or hair | Recognition glance, proud smile, clean product close-up |
| Rear-trailing measuring tape / rope behind a walking body | Clean stride without trailing prop + editorial wipe transition |
| Mirrored left-vs-right asymmetry required across multiple cuts | Distinct overall silhouette / unmistakable single shape |
| Tiny finger-on-photo alignment or sketch morphing into metal | Prearranged clean compositions separated by a hard cut |
| Synthetic 3D drone orbit stitching unrelated photos together | Separate anchored real-photo shots matched rhythmically in edit |

**One-Action Rule:** Max **1 subject + 1 primary physical verb + 1 motivated camera move** per beat. If a tiny physical glitch ruins comprehension of the ad, rewrite the beat now—Start/End frames do NOT guarantee physical causality.

**Phonetic & Clarity Lock:**
- Maintain a 4-column table for every brand and town name: `Written | Spoken Tamil/Local | Phonetic Guide | Auditioned (Y/N)` (e.g., prevent `SAGO` → `"சகோ"` / bro, verify complex doubled consonants in town and shop names).
- Never stamp `"For illustration only"` across hero product shots (breaks trust). For `spec-pitch`, label the preview cleanly in the header/delivery note instead.
