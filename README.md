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

### 5. `sago-video` (Ad Director & 15s Multi-Shot Dual-Engine AI Video Production)
- **Path:** `skills/sago-video/`
- **Capabilities:**
  - **Hard Asset-Ownership Contract + 6 evidence-driven gates** (`01 Discover → 02 Pitch → 03 Screenplay → 04 Visual Lock → 05 Production → 06 Edit & QA`) enforced via `scripts/gate.py` (brand verification, SHA-256 screenplay approval-drift lock, mandatory 2-model dialogue table-read, Lyria-only music provenance, per-variant `--variant` & `assemble-partial` quota recovery).
  - **Ad-director conversation & visible bb collaboration:** Live niche research (tagged `watched` vs `read`), visible cross-provider ideation (Astra, Neon, Opus, etc.) with convergence pushback, mandatory Writers' Room dialect table-read, and creator `review_language` summaries in chat.
  - **Antigravity-fast in-house visual lock (0 video credits):** Routes Gate 04 image generation to Antigravity (`image-generator` / Nano Banana — ~10–20s/img vs ~90s on Codex) across budgeted passes (4A Look + sample diegetic `"For illustration only"` UI insert → 4B max-1-roll blocking grid → 4C mode-specific anchors).
  - **15s multi-shot packing across Muse Video 2 & Google Flow:** Packs 3–4 beats per 10–15s clip (**Muse Video 2** or **Google Flow Gemini Omni 1.2 Flash** up to 15s / **Veo 3.1** 4–8s hero & Start/End frames / **Flow Agent** pinned instructions) into **one canonical bundle** (`packets.py bundle --replace`) ordered by critical-path priority (**Hook → Climax → Proof**) so 45–60s films finish in ~4–8 generations instead of hitting quota walls.
  - **External-only speech & Lyria music + anti-HTML editing QA:** Google AI Studio Gemini 3.8 Flash TTS, **Google Lyria ONLY** for BGM (never local synthesis), multi-shot slicing & sound-first editing, visible section editors, and 7-point Director QA with a 5-frame HTML Freeze Test (`inspect_media.py --qa-sheet`).
- **CLI Tools:**
  ```bash
  # Track and enforce v3 gates (per-variant, partial assembly, hash lock, Lyria provenance)
  python3 skills/sago-video/scripts/gate.py init production.json --title "Campaign" --review-lang ta
  python3 skills/sago-video/scripts/gate.py hash screenplay.md
  python3 skills/sago-video/scripts/gate.py check production.json assemble-partial --variant whatsapp_ta

  # Package ONE canonical bundle (Muse + Flow + Voice + Lyria + Queue.json) and archive old ZIPs
  python3 skills/sago-video/scripts/packets.py bundle plan.json Production-Kit.zip --replace

  # Verify variant returns (.mp4, .wav, native .mp3 Lyria) and generate 5-frame HTML Freeze Test QA sheet
  python3 skills/sago-video/scripts/inspect_media.py ./returns --verify --match Expected.csv --variant whatsapp_ta
  python3 skills/sago-video/scripts/inspect_media.py ./cut.mp4 --qa-sheet ./qa.png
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
