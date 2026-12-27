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

### 5. `sago-video` (Assistant-First Hybrid AI Film Studio — Flow, Muse & NLE Handoff)
- **Path:** `skills/sago-video/`
- **Capabilities:**
  - **Honest Human-vs-AI Ownership Contract + 6 lean gates (`scripts/gate.py` v4):** AI handles creative exploration, lateral-reference deconstruction, blind cold-viewer testing, Antigravity visual lock, 15s Flow/Muse production bundles, and multimodal NLE assembly; the human creator owns taste anchoring, 3-person cold-viewer checks, and the final 15–20 minute NLE cut.
  - **Borrowed-Spine Lateral Reference Engine (Gate 01–02):** Replaces same-category competitor blog reading (mode collapse) with an outside-category watched/creator reference spine (`kind: "watched-lateral"` / `"creator-ref"`) + **One Problem / One Business** focus + visible cross-provider pitching in bb.
  - **Blind Cold-Viewer Comprehension Gate + Tension & Silence Curve (Gate 03):** Strips director notes and sends only the literal Screen Layer to an unbriefed thread (`seconds_to_comprehension <= 15s`, visible `Action → Mechanism → Outcome` causal bridge, phonetic brand pronunciation check, explicit silence drops before payoffs).
  - **Antigravity-fast Visual Lock + 15s Multi-Shot Bundles (Gate 04–05):** Routes stills to Antigravity (~10–20s/img), packs 10–15s multi-shot blocks (**Google Flow Flow Agent + Gemini Omni 1.2 Flash** primary + **Veo 3.1** 4–8s hero shots + **Muse Video 2** premium upgrade), Google AI Studio TTS, and **Google Lyria ONLY** into one canonical ZIP (`packets.py bundle --replace`). Hard-bans both local synthesized music AND NumPy/FFmpeg synthetic foley.
  - **Mode A Editable NLE Handoff (Default, `scripts/nle_handoff.py`) vs. Restricted Mode B (`autonomous-draft`):** Multimodal video+audio shot-logging preserves real native clip foley (never blind `-an` stripping), slices padded sub-clips with `±0.5s` handles, packages separate Voice & un-ducked Lyria stems, and outputs **FCPXML 1.9 (`Timeline.fcpxml`)** (DaVinci Resolve / CapCut / Premiere / Final Cut Pro) + a 1-page **`CUT-SHEET.md`**. Restricted Mode B hard-blocks blind text-only editors (Codex) and PIL/OpenCV fake proof UI, requiring a separate unbriefed multimodal MP4 watch.
- **CLI Tools:**
  ```bash
  # Track and enforce v4 gates (lateral spine, blind stranger test, anti-synth music & foley, Mode A/B)
  python3 skills/sago-video/scripts/gate.py init production.json --title "Campaign" --review-lang ta
  python3 skills/sago-video/scripts/gate.py check production.json deliver --variant whatsapp_ta

  # Package ONE canonical bundle (Flow + Muse + Voice + Lyria + Queue.json)
  python3 skills/sago-video/scripts/packets.py bundle plan.json Production-Kit.zip --replace

  # Build an editable NLE handoff (Timeline.fcpxml + padded sub-clips with native audio + CUT-SHEET.md)
  python3 skills/sago-video/scripts/nle_handoff.py ShotLog.json NLE-Handoff/ --replace

  # Verify returns (.mp4, .wav, native .mp3 Lyria) and generate 5-frame HTML Freeze Test QA sheet
  python3 skills/sago-video/scripts/inspect_media.py ./returns --verify --match Expected.csv
  ```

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
