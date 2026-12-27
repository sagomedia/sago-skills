# Ad Director Craft, Dialogue Table-Read & Multi-Shot Filmmaking

Load this reference at **Gate 01 (Discover)**, **Gate 02 (Pitch)**, and **Gates 03–04 (Screenplay & Visual Lock)**.

---

## 1. Talk Like an Ad Director & Verify Brand Truth (Gate 01)

Never open with an intake form. Infer what is visible from the brief and links, then open with three beats:
1. **Human problem in one sentence:** Who hesitates, and why?
2. **A provisional creative angle you can defend.**
3. **1–2 sharp questions** whose answers actually change the film.

**Brand Identity Verification Hierarchy (prevent stale-palette errors):**
1. Creator-uploaded current logo / brand kit (**highest authority**).
2. Official active brand page / LinkedIn / primary website header.
3. Historical promo videos or demo projects (**lowest authority** — never treat an old video's colors as current brand identity without confirming with the creator!).
If two brand sources conflict (e.g., spelling or logo colors), flag the conflict explicitly before Gate 02.

**Creator Review Language & Dual-Format Sequencing:**
- Confirm or match the creator's preferred **review language** (e.g., concise Tamil/Tanglish story beats in chat even if an English LinkedIn cut is also planned).
- When the creator wants **multiple formats/languages** (e.g., WhatsApp 9:16 Tamil + LinkedIn 16:9 English), warn honestly about generator quota multiplication and default to **Primary Film first (end-to-end) → Secondary Variant second** (or shared multi-shot coverage) so quota delivers **1 finished film** instead of stalling at 40% of two.

---

## 2. Live Niche Research Protocol

Research 6–10 real ads in the **same niche, region, language, and channel** before dispatching pitches. Log per ad: `0–3s hook`, `structure`, `proof device`, `sound & register`, `end hold`.
- Label every source honestly: **watched** (actually viewed) vs **read** (article/case study). Never leak client secrets into search queries.
- **Channel defaults:**
  - *Tamil local TV / WhatsApp:* Colloquial local dialect, authentic everyday people, sharp sound hook, offer & contact held ≥3s. *Cliché:* slow-motion stock family laughing.
  - *Reels / Shorts:* Face or physical motion in second 1, legible muted with synced captions, native 9:16. *Cliché:* "Wait for it…" + mismatched trending audio.
  - *B2B / Software:* Real painful workflow → crisp click/proof moment → concrete outcome. *Cliché:* floating 3D device mockups, icon grids, stock handshakes.
- Deliver only: **2 patterns to borrow**, **1 cliché to skip**, and **1 ownable gap** with source links. Pass the identical digest to every Gate 02 pitch author.

---

## 3. Judging Competing Treatments (Gate 02)

Score every original pitch on five kill tests (a failed test sends the pitch back to its author):
- **Hook:** Stops a thumb muted at frame 1, or pulls TV eyes off a phone in 3s?
- **Human tension:** Clear "who wants what, and what's in the way" in one sentence?
- **Visual proof (Competitor Swap Test):** Put a rival's logo on it—if the ad still works unchanged, it fails.
- **AI shootability:** Keep critical-path hard shots (close-up fingers manipulating tiny objects, legible moving text, >2 people touching) to ≤2 per film; otherwise simplify or use diegetic inserts.
- **Cultural authenticity:** Would a local viewer from that town wince at dialect, wardrobe, home/shop interior, or natural skin tone?

**Diversity check:** If competing models converge on the same central prop/hook, send the secondary duplicate(s) back *in place* for a genuinely distinct concept before presenting. Never add an unsolicited director story or silent hybrid.

---

## 4. Human Dialogue Test (Gate 03 Table-Read)

Before showing any dialogue screenplay to the creator, run the **2-model Writers' Room Table-Read** ([bb.md](bb.md#3-gate-03--mandatory-writers-room-table-read)) against four tests:
1. **No-camera test:** Would a real person say this line if no camera were in the room?
2. **No demo-speak:** Does the listener *already know* what the speaker is explaining? (Coworkers never explain their own software to each other.)
3. **Picture-first test:** Can the visual carry the number/fact silently so dialogue only carries human intent?
4. **Local dialect test:** Does the Tamil/Tanglish/Indian English sound overheard in that town, not translated from English marketing copy?

| Robotic Demo-Speak (Kill) | Human Dialogue (Keep) |
|---|---|
| *"That comes to eight hundred and fifty rupees."* | *"Does that include the visit?"* |
| *"SAGO has organised all 46 service calls by area."* | *"பி டீம் இப்ப எங்க இருக்காங்க?"* |

**Explicit Soundtrack Declaration:** Every screenplay presented for approval MUST state the soundtrack decision in one visible line (e.g., *"Music: Google Lyria instrumental planned"* or *"Music: Intentionally score-free — SFX & room tone only"*) so it is never silently omitted.

---

## 5. High-Craft AI Filmmaking & 15s Multi-Shot Craft (Gates 03–04)

### Visual Bible (1 page, locked before stills)
- **Format & lenses:** Aspect (`16:9`/`9:16`) + fixed focal vocabulary (`24/35mm` wide, `50mm` human eye, `85mm` intimate reaction).
- **Motivated light & palette:** Real practical light source (window, tube light, desk lamp), consistent key direction, 3 world colors + restrained brand accent, natural skin pores/grain, zero glossy plastic filter.

### Identity, World & Diegetic Proof Inserts
- **One actor per sheet, always:** Never put two actors in one reference sheet (causes face/age blending). Build 3-panel turnaround sheets **only for 1–2 recurring hero leads**; use single clean plates (`ing_char_*`) for brief supporting faces.
- **Diegetic Product / UI Inserts (solve the raw-screenshot clash):** Raw website screenshots often look pasted-on next to warm live-action footage. Decide at Gate 03 whether proof shots use:
  - *(a) Real screen recording* (for clean SaaS demos), OR
  - *(b) Diegetic Cinematic Inserts* — restyled to match the scene's wood/hand/lighting with **exact verified numbers/facts** and a subtle corner `"For illustration only"` label, validated with **1 sample insert in Pass 4A** before generating the rest.
- **Re-anchor to masters:** Never feed a flawed generated video frame back as a reference.

### Motivated Camera & 15s Multi-Shot Directing
Specify **one physical verb + one motivated camera move** per shot beat (`Push-in` = realization; `Locked-off static` = comedy/stillness; `Subtle handheld` = urgency; `Low angle` = stature; `Overhead` = craft ritual; `Rack focus` = attention shift; `Slow track` = space/time). Never chain *"and then"* inside one beat.

**Multi-Shot Packing Discipline (10–15s clips on Muse Video 2 or Flow Omni 1.2 Flash):**
- Pack **3–4 related beats of ONE location/scene** into a single **10–15s timecoded prompt** (`0–4s: ... 4–9s: Hard cut to ... 9–15s: Cut to ...`), giving complex physical beats **4–5 seconds** each so the editor gets rich coverage to trim cleanly in Gate 06.
- **Repeat anchor tokens in EVERY timestamp block** (`@Image1` / `@char` + immutable hair/wardrobe string) — never assume the model remembers block 1 during block 3.
- **Guardrails:** Keep **max 1 speaker per 15s clip** (avoid multi-speaker ping-pong lip swaps); avoid complex fast action in the 7–10s "middle collapse" zone; keep intricate 2-person handoffs or macro product physics on dedicated 4–8s hero takes.

### Directed vs. AI Slop Quick Check

| AI Slop (Reject) | Directed Commercial (Target) |
|---|---|
| Centered subject staring at lens, plastic skin | Off-axis eyeline, asymmetric framing, real texture & DoF |
| Light from nowhere, floating drift camera | Visible motivated light source, locked or purposeful move |
| Stock smiling family, demo-speak dialogue | Believable human contrast, overheard local speech |
| Raw pasted web cards over warm film | Diegetic lit phone/paper proof or clean native screen demo |
