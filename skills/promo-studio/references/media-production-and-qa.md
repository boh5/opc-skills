# Multi-Format Media Production and Fail-Closed QA

Load this reference when choosing asset formats for an `opc-promo-pack/v1` bundle and verifying technical/visual/auditory QA before publishing. For short-form video scripting, TTS pacing, and native cover/carousel design principles, also load [organic-short-video-production.md](organic-short-video-production.md).

---

## 1. Match Asset Formats to the Topic & Enabled Channels

Produce only the formats that serve the currently enabled, audience-matched channels:

| Asset Tier | Target Specs | Best Served Channels | Typical Use Case |
| --- | --- | --- | --- |
| **`video_16x9`** | `1920×1080 @ 30fps`, **`60–180s`** (or up to `8m`), H.264 `yuv420p` BT.709 `+faststart` + AAC (+ external `.srt` soft captions — no burned captions) | **YouTube primary format** (`video`, majority `≥ 2×/week` on 3×/week schedules & default on `1×/week` schedules; GEO/AI search + clickable description/pinned-comment links + `Related Video` target for Shorts), optional X video | High-intent comparisons, walkthroughs, and how-to explainers naming `BrandName` and entities aloud with a legible persistent top-corner borderless **`BrandDomain`** wordmark (`30–36px`) + `BrandDomain` closing card (`ocr_domain_free: false` is fine on YouTube/X) and clean `.srt` captions for Google/AI citation & YouTube CC auto-translation |
| **`video_9x16`** | `1080×1920 @ 30fps`, **`18–28s`** (hard feed max `58s`), H.264 `yuv420p` BT.709 `+faststart` + AAC (burned safe-zone mobile captions) | **Dual-overlay from 1 capture + 1 domain-free audio pass:** domain-visible variant (`ocr_domain_free: false`) for X `native-video` & secondary YouTube Shorts (`≤ 1×/week` with `Related Video` bridge); domain-free variant (`ocr_domain_free: true`) for TikTok *(strict default)*, Instagram Reels, Threads `native-video`, and localized Xiaohongshu `video-note` | Tight `18–28s` TTS contrast/demo/POV with mobile-legible safe-zone (`y ≥ 220px`, `36–44px`) persistent borderless wordmark + mid-video `~4–10s` spoken mention + unrushed `3–4s` close: **`BrandDomain`** on X/YouTube (`ocr_domain_free: false`) and Google-unique **`SearchBrand` + `Search "<SearchBrand>" on Google`** on TikTok/IG (`ocr_domain_free: true`, 0 `.com`/URLs/`link in bio`) |
| **`pin_2x3`** | `1000×1500` crisp PNG | Pinterest Standard Pin | Searchable visual guides, pattern showcases, before/after cards |
| **`stills`** | `1–10` uniform PNGs (`1080×1350` `4:5`, `1080×1440` `3:4`, or `16:9`) | Instagram Carousels (`4:5` default for visual guides/collections), Threads `carousel` / `visual-post` (`4:5` slides or single proof card), Xiaohongshu Image Notes (`3:4` default, localized Chinese, `qr_free: true`, `ocr_domain_free: true`), X 2-panel comparison cards, Reddit galleries, YouTube Community Posts | Native photo-first collages, real screen captures, clean minimal note/quote covers (ban dark SaaS bento cards and unreadable 3-column spec tables) |
| **`plan_only` / `blocked`** | Concrete `shotlist` (`path` omitted/null, `qa_passed: false`) | Dry-run planning or environments without capture tooling | Never treated as publish-ready media |

---

## 2. Capture Hygiene, Safe Zones & AI Disclosure

- **Block analytics beacons** (`google-analytics`, `googletagmanager`, `doubleclick`, `umami`, etc.) during headless Playwright/CDP capture so recordings never pollute production traffic.
- **Full visual readiness & zero stray chrome:** wait until all canvases/fonts/images finish loading; hide cookie banners, scrollbars, and debug overlays.
- **Hero-first visual opening & native spatial transitions:** open Frame `0–3s` on the product's strongest, cleanest macro/hero view (never a cramped or cluttered close-up), record native in-app transitions (smooth zoom/glide-in, pull-out, live interactive clicks) continuously rather than slamming hard-reload cuts together, keep overlays lightweight so real footage fills `≥ 85–90%` of the frame, and prefer live pull-out motion behind closing cards over dead static end-screens.
- **True `24–30 fps` motion continuity (zero low-FPS stretching or blend ghosting):** capture `1:1` `24–30 fps` source frames for every moving shot (e.g., deterministic `duration_sec × 30` stepped high-quality JPEG frames or verified zero-drop real-time capture). Never stretch sparse `5–15 fps` screenshots into a `30 fps` container using `ffmpeg`'s `framerate` linear alpha-blending filter (which causes double-exposure ghosting and stepped judder), avoid ping-pong reversing shots mid-narration, and use CRF-first encoding (`-crf 18`–`20`) without starving `1080p` motion bitrate.
- **Frame-0 motion:** open `video_9x16` directly on real motion (never freeze `frames 0..5` on a static poster). Keep custom covers strictly as separate `video_cover` PNGs.
- **Social safe zones (`1080×1920`):** top hooks inside `y: 220–400px`, bottom captions & closing `BrandName` credit above `y = 1500px`, left/right margins clear of the `140px` right action rail, core subject centered in the middle `4:5` (`1080×1350`) crop.
- **Asset metadata flags enforced by `promo_hub.py`:** set `has_audio: true` on videos, `ocr_domain_free: true` on assets targeting TikTok/IG/Xiaohongshu (and `ocr_domain_free: false` honestly on domain-visible YouTube/X/Pinterest variants — `promo_hub.py` allows YouTube/X to consume `ocr_domain_free: false` while failing closed for TikTok/IG/Xiaohongshu unless a separate `ocr_domain_free: true` asset exists), `qr_free: true` and `locale: "zh-CN"` (or `zh-*`) on Xiaohongshu assets, and accurate AI provenance (`ai_modified: true, ai_realistic_media: false` for non-impersonating TTS over authentic captures; `ai_realistic_media: true` ONLY for realistic synthetic people/scenes/cloned voices).

---

## 3. Mandatory Fail-Closed Dual-Sensory QA Gate

Before marking any asset `qa_passed: true`:

1. **Probe & extract:** run `promo_hub.py probe-media --file <path> [--extract-frames <qa-dir> --count 6 --extract-audio <qa-dir>/final-mix.wav]`. Confirm `warnings: []` (zero codec/pixel-format warnings, `has_audio: true` (`aac`), and clean `motion_qa` with zero interleaved frame-drop stutter or `framerate`-filter linear-blend ghosting warnings).
2. **Visual audit (`read_file` on every still & extracted QA frame):** verify zero spinners/blank frames, zero colliding captions, zero bulky SaaS HUD pills or white modal popups, zero `.com`/QR leaks on OCR-strict assets (`TikTok`/`IG`/`Xiaohongshu`), **instantly mobile-legible persistent borderless wordmark strictly inside safe zones (`y ≥ 220px`, `≥ 36px` on `9:16`; top safe corner `30–36px` on `16:9` — `BrandDomain` on YouTube/X, Google-unique `SearchBrand` without `.com` on TikTok/IG)** + unrushed `3–4s` closing hold (`BrandDomain` on YouTube/X, `Search "<SearchBrand>" on Google` on TikTok/IG), and every cited number present in `key_facts` (Fact Ceiling — never required to display every bullet).
3. **Auditory audit (`read_file` on `final-mix.wav`):** confirm natural conversational delivery, accurate brand/number pronunciation, smooth BGM ducking, and zero buzz/clipping.
4. **Fail closed:** broken/uninspected media stays `qa_passed: false` and cannot enter `send-pending`. Still-capable channels may continue if separate QA-passed stills exist.
