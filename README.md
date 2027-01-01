# Sago Skills ⚡

A curated, battle-tested suite of agentic skills and automation CLI drivers for **Sago Automation**. Built for autonomous coding agents (Hermes, Pi, Claude Code, Codex, Cursor) and human operators.

---

## 📦 Included Skills

### 1. `sago-x-harvest` (X/Twitter Research & Motion Breakdown)
- **Path:** `skills/x-harvest/`
- **Capabilities:**
  - Harvest profiles, bios, and timeline posts without paid API keys via authenticated browser cookies.
  - Pull $\le 720$p video clips via `yt-dlp`.
  - Automatically extract 3-phase motion keyframes (**Approach**, **Immersion**, **Vista**) using `ffmpeg`.
  - Generates a grounded `REFSPEC.md` for downstream website and animation pipelines.
- **CLI:**
  ```bash
  python3 skills/x-harvest/harvest_x.py video https://x.com/status/123 --out-dir ./research
  python3 skills/x-harvest/harvest_x.py profile Teknium --limit 5
  python3 skills/x-harvest/harvest_x.py search "scrollytelling" --limit 5
  ```

---

### 2. `sago-flow-video` (Autonomous Google Flow Video Generation)
- **Path:** `skills/flow-video/`
- **Capabilities:**
  - Fully autonomous browser automation for Google Flow (Veo 2 & Gemini Omni 1.1 Flash) over Chrome DevTools Protocol (CDP port 9222).
  - Synthetic `ClipboardEvent('paste')` conditioning for 100% character and mascot consistency without file pickers.
  - Zero-touch in-memory blob interception (`URL.createObjectURL` hook) to extract MP4s without OS download shelves.
  - Automatic stream verification with `ffprobe` and keyframe extraction.
- **CLI:**
  ```bash
  python3 skills/flow-video/flow_driver.py --prompt "Cinematic clinic interior" --out-dir ./output/scene1
  python3 skills/flow-video/flow_driver.py --prompt "Doctor examining spine" --ref-image ./mascot.png
  ```

---

### 3. `sago-sites` (30-Minute Engine & Antislop Validator)
- **Path:** `skills/sago-sites/`
- **Capabilities:**
  - 30-minute Human-in-the-Loop website build protocol.
  - Automated Antislop Quality Gate audit tool (`audit_site.py`).
  - Viewport overflow checks at 1440px (desktop) and 390px (mobile).
  - Antislop R-02 (em dash ban), R-03 (lorem ipsum ban), and grounded facts verification.
- **CLI:**
  ```bash
  python3 skills/sago-sites/audit_site.py path/to/index.html --qa-dir ./qa
  ```

---


### 4. `bulk-product-verification` (Bulk E-Commerce Catalog Verification & Database Staging)
- **Path:** `skills/bulk-product-verification/`
- **Capabilities:**
  - Automated verification of bulk retail/e-commerce product catalogs before database ingestion.
  - Strict schema hygiene: lowercase `snake_case` specification keys, multilingual validation (`localNames.ta`, `localNames["ta-Latn"]`).
  - Physical selling basis & unit mechanics: decoupling pack contents from ordered unit, preventing volume-to-weight conversions, enforcing conservative cutting policies.
  - Visual provenance audit: category matching, OCR/marking inspection against nominal dimensions, and AI hallucination detection.
  - Search taxonomy defense: flags and sanitizes brand name bleeding in category aliases to prevent search routing hijack.
  - Multi-batch non-destructive duplicate and physical variant reconciliation (`canonical-sku-map.json`).
  - Zero-trust commercial defaults (`pricePaise: 0`, `priceStatus: "confirm"`, `stock: null`, `active: false`, `verified: false`).
- **CLI Tools:**
  ```bash
  # Validate a catalog batch against draft schema, selling basis, and commercial honesty
  python3 skills/bulk-product-verification/scripts/validate_catalog.py path/to/batch_folder

  # Non-destructively reconcile duplicates across multiple batches
  python3 skills/bulk-product-verification/scripts/reconcile_duplicates.py canonical-sku-map.json batch1 batch2 batch3
  ```

---

### 5. `sago-video` (Clarity-First Commercial Producer, One-Paste Flow Master & Two-Mode Editing)
- **Path:** `skills/sago-video/`
- **Capabilities:**
  - **Locked `PROJECT-TRUTH` Contract (`gate.py lock`):** Locks buyer card, literal offer, verbatim creator format request, `project_type` (`spec-pitch` | `client-final` | `social-reel`), `creative_mode` (`showcase` default | `one-twist-story` on request), `edit_owner` (`agent-edits-pitch` | `human-nle-finish`), and explicit voiceover/music choices into `PROJECT-BRIEF.md` injected verbatim into every downstream prompt.
  - **Anti-Metaphor 30s Clarity & AI-Shootable Physics Filter:** Defaults to direct showcase clarity (brand + product + promise by ≤3s, ≤3 real proofs, mandatory spoken VO unless silent requested, zero object-decoding riddles), enforces a pre-visual AI-shootability check, and runs a strict Buyer-Persona Blind Stranger Test (≤5s showcase / ≤8s story, brand & CTA recalled, zero confusion flags).
  - **ONE Paste-Ready Flow Agent Master Prompt (`packets.py` v5):** Eliminates multi-file `.txt` copy-paste sprawl and removes all hardcoded Veo/Omni guesses—emits ONE `00-FLOW-AGENT-MASTER-PROMPT.txt` (auto-batched at ≤5 clips to prevent silent 360p downgrades & dropped clips) instructing Flow Agent to generate separate videos, ending with **exactly two creator fill-in lines** (`MODEL = ...` / `SETTINGS = ...`). Supports `--only` delta reruns and consolidated `Voice.md` / `Music.md`.
  - **Spec-Pitch vs. Client-Final Two-Mode Editing (`nle_handoff.py` & `inspect_media.py` v5):** `inspect_media.py` automatically detects silent `360p` downgrades and duplicate Flow generation IDs; `agent-edits-pitch` delivers clean rebuilt concept cuts with HarfBuzz/libass `Spacing=0` Tamil shaping and remote preview links; `human-nle-finish` accepts both `clips[]` and `files[]` shot logs, verifies screenplay sequence order, and builds `Timeline.fcpxml` + padded sub-clips + `CUT-SHEET.md`.
- **CLI Tools:**
  ```bash
  # Initialize & SHA-256 lock PROJECT-BRIEF.md (project_type, creative_mode, edit_owner)
  python3 skills/sago-video/scripts/gate.py init production.json --title "Campaign" --type spec-pitch --creative-mode showcase --owner agent-edits-pitch --review-lang ta
  python3 skills/sago-video/scripts/gate.py lock production.json --brief PROJECT-BRIEF.md

  # Emit ONE paste-ready Flow Master Prompt (last 2 lines for creator model/settings) + Voice.md + Music.md
  python3 skills/sago-video/scripts/packets.py bundle Plan.json Production/ --record production.json --zip Production-Kit.zip --replace
  python3 skills/sago-video/scripts/packets.py flow Plan.json Delta/ --record production.json --only F03,F06

  # Inspect returns (catches 360p downgrades & duplicate Flow generation IDs) + build NLE handoff
  python3 skills/sago-video/scripts/inspect_media.py ./returns --verify --levels --match Expected.csv
  python3 skills/sago-video/scripts/nle_handoff.py ShotLog.json NLE-Handoff/ --replace
  ```

---

### 6. [`sago-post`](skills/sago-post/SKILL.md) (Social posts and greetings)

Creates SAGO Automations still posters, short animated greetings and captions. The skill covers editable lettering, layered parallax, choosing a musical phrase and checking the result at phone size. Supply brand artwork and music privately when needed.

For example, “Make a 15-second SAGO Pongal greeting with the supplied music and a matching feed poster.” For an existing visual, ask for just the caption.

---

## 🛠️ Requirements & Setup

- **Python 3.10+**
- **System tools:** `ffmpeg`, `ffprobe`, `google-chrome`
- **Python packages:**
  ```bash
  pip install playwright yt-dlp
  playwright install chromium
  ```

---

## 🏢 Author & License

Developed by **Gokula Krishnan** & **Sago Automation**.  
Licensed under the [MIT License](LICENSE).
