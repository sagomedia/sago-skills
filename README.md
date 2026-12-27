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

### 5. `sago-video` (Ad Director & Dual-Engine AI Video Production)
- **Path:** `skills/sago-video/`
- **Capabilities:**
  - **6 evidence-driven gates** (`01 Discover → 02 Pitch → 03 Screenplay → 04 Visual Lock → 05 Production → 06 Edit & QA`) enforced via `scripts/gate.py` so agents never rush past decisions or fake rough renders.
  - **Ad-director conversation & live niche research:** Researches real niche/regional ads (honestly tagged `watched` vs `read`) and asks 1–2 sharp questions instead of an intake form.
  - **Visible cross-provider ideation in bb:** Dynamically discovers top models per family across live providers (e.g., Astra, Neon, Opus), spawns one visible child thread per model with the exact same brief, never invents an extra director story, and revises in place inside the original thread.
  - **In-house image lock (0 video credits):** Coding agent generates 1-actor-per-sheet 3-panel character sheets, clean prop/set plates, storyboard contact sheets, and full-res native `16:9`/`9:16` start & end keyframes before any video generation.
  - **Dual external video engine:** Supports **Muse Video 2** (multi-modal `@Image`/video/audio refs, audio-driven lip-sync) and **Google Flow / Veo 3.1 / Flow Agent** (pinned Project Style Rules, max-3 `@` Ingredients to Video, Frames to Video start/end bookends, Scenebuilder Extend/Jump To, Fast pilot before Quality).
  - **Speech, music & anti-HTML commercial editing:** Natural speech routing (native synced dialogue, verified Google AI Studio Gemini 3.8 Flash TTS, off-screen/VO, or visual-only + dry SFX + Lyria 4), dedicated visible section editors, and a 7-point Director QA Gate with a 5-frame HTML Freeze Test contact sheet (`inspect_media.py --qa-sheet`).
- **CLI Tools:**
  ```bash
  # Track and enforce production gates
  python3 skills/sago-video/scripts/gate.py init production.json --title "Campaign"
  python3 skills/sago-video/scripts/gate.py next production.json
  python3 skills/sago-video/scripts/gate.py check production.json generate-video

  # Package offline ZIPs for Muse, Google Flow, AI Studio TTS, Lyria 4, or SFX
  python3 skills/sago-video/scripts/packets.py flow plan.json Flow-v1.zip
  python3 skills/sago-video/scripts/packets.py muse plan.json Muse-v1.zip
  python3 skills/sago-video/scripts/packets.py voice plan.json Voice-v1.zip

  # Verify returns and generate 5-frame HTML Freeze Test QA sheet
  python3 skills/sago-video/scripts/inspect_media.py ./returns --verify --match Expected.csv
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
