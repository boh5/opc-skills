# Xiaohongshu Voice, Visual Craft, and Compliance (Authoring Reference)

Load this reference during **clean-context creative drafting** (zero Creator Platform DOM or account-ops clutter). Anchor cover style and tone to the project's `.promo-studio/<profile>/reference-hits.md` when present.

---

## 1. Hard Bounds Box (Keep in Mind While Writing)

- **Title:** `≤ 20` Chinese chars, **0 brand name**, plain searchable phrasing (no clickbait).
- **Body:** `≤ 1,000` chars (often **1–5 crisp sentences** when visuals carry the proof!), **mention plain `BrandName` naturally 1×** (never `> 1`, never in `title` or author `first_comment`).
- **Hard Bans (Text + Images + Video):** **0** `http(s)://` URLs, **0** `.com`/TLD domains, **0** QR codes (`has_qr_code: false`), **0** TikTok/Douyin/CapCut/IG watermarks, **0** WeChat/QQ/`+v`/`私信领`/`评论扣1`/`主页链接` redirect cues, **0** ad-law superlatives (`全网第一`/`最好用`/`100%还原`).
- **Tags & Fact Ceiling:** `2–8` `#话题` Chinese tags (max `10`, zero `##`). Every number cited must exist in `pack.json`'s `key_facts` — use `0–2` everyday numbers naturally, never dump engineering telemetry (`°`/`cm 视高`) or legal panic disclaimers (`不售票`/`纯个人非官方`).

---

## 2. What Actually Wins on Xiaohongshu vs. What Flops

Real live high-save Xiaohongshu notes let **covers + slides do 90% of the work** while body copy reads like a real person talking casually:
- **Winning patterns:**
  - *Maker / free tool share:* plain title (`我做了个免费的……小工具`) + clean native cover (notebook/memo/editorial text card or real output visual) + **2–4 human sentences** explaining the frustration that made you build it, naming `BrandName` naturally once (`"干脆自己写了个免费小工具叫 BrandName"`).
  - *Saveable visual guide / collection:* full-bleed real multi-view collage or clear visual proof + concise slide-by-slide index (`图2… 图3…`) + natural peer closing (`"有想看/想试的可以评论区说"`).
  - *Unified personal voice on shared accounts:* sound like one real hobbyist/indie maker sharing personal projects, never alternating corporate ad personas.
- **Patterns that die at 1–4 likes (ban completely):**
  - Work-report structures (`"我的做法分三步：第一……第二……第三……"` / `1️⃣ 2️⃣ 3️⃣` telemetry dumps).
  - Engineering specs & legal panic labels (`0° 平地无坡度(坐姿视线 1.2m)` / `纯个人功课笔记（不售票）`).
  - Dark-mode SaaS Tailwind bento cards with neon borders, fake `1/5` corner pills, or ugly raw settings forms.

---

## 3. Clean `xiaohongshu.json` Example (for `scripts/check_xiaohongshu.py`)

```json
{
  "format": "image-note",
  "content_language": "zh-CN",
  "brand_name": "CraftGrid",
  "brand_domain": "example.test",
  "account_tier": "cold",
  "verified_urls": {
    "https://example.test/": 200
  },
  "has_qr_code": false,
  "has_third_party_watermark": false,
  "media_paths": [
    "assets/xhs-01-cover-3x4.png",
    "assets/xhs-02-compare-3x4.png",
    "assets/xhs-03-print-3x4.png"
  ],
  "media_qa_passed": true,
  "ai_modified": false,
  "ai_realistic_media": false,
  "title": "我做了个免费的照片转拼豆图纸网站",
  "cover_text": "我做了个免费照片转拼豆图纸小网站，不用登录直接导打印图",
  "slide_texts": [
    "图1：手写笔记封面 + 橘猫成品图",
    "图2：小板 vs 大板实测对比",
    "图3：1:1 打印图垫在板子下面直接拼（尾角轻印 CraftGrid）"
  ],
  "body": "之前每次想拿猫猫照片拼豆，不是要充会员就是导出来一堆杂色根本没法拼，干脆自己写了个免费小网站叫 CraftGrid。\n\n支持常见色号，还能直接导 1:1 打印图垫在板子下面照着摆，不用注册。\n\n图2是小板和大板的对比，图3是打印出来的样子，有想转的图也可以发评论区我顺手帮你看效果～",
  "tags": ["拼豆图纸", "拼豆", "照片转拼豆", "手工DIY"]
}
```
*(Keep `first_comment` omitted on `cold` accounts; reply naturally with plain `BrandName` only when a real reader asks in comments. For `video-note`, supply a Chinese-subtitled MP4 with `has_audio: true`, `duration_sec`, and a clean `cover_path`.)*
