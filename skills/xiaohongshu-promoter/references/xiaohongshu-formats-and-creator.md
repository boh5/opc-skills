# Xiaohongshu Formats, Anti-Redirect Compliance, and Creator Platform Publishing

Load this reference when preparing Xiaohongshu (`小红书`) `image-note` or `video-note` assets, auditing `站外引流` / QR-code / ad-law risks, or publishing through `https://creator.xiaohongshu.com/publish/publish`.

---

## 1. Format Specs, Priority & Visual Compliance

**Format Priority:** default to **`image-note` (`图文笔记`)** whenever crisp `3:4` portrait visual cards exist (high `收藏` save rate and strong search indexability for craft patterns, checklists, and venue seat comparisons); use **`video-note` (`视频笔记`)** for 3D walkthroughs or transformations once localized with Chinese subtitles/voiceover and a clean `3:4`/`9:16` cover.

| Format | Dimensions / Length | Best Use Case | Key Rule |
| --- | --- | --- | --- |
| **`image-note`** *(Default on XHS)* | `3–9` slides recommended (min `1`, max `18`), ideal **`3:4` (`1080×1440` or `1242×1660`)** PNG/JPG | 拼豆/十字绣图纸实测、配色避坑、演唱会各看台 3D 视角对比清单 | Slide 1 封面决定点击率（6–14 字大标题 + 强对比实景图）；**严禁任何二维码（需裁掉工具导出底栏 QR 码）、严禁 `.com` 域名、严禁 TikTok/抖音/IG 水印** |
| **`video-note`** *(Localized Chinese video)* | `9:16` (`1080×1920`) or `3:4` (`1080×1440`), H.264 `yuv420p` + AAC, `15–60s` + custom `cover_path` | 3D 场馆全景运镜、照片转图纸动态前后对比 | 必须带**中文字幕/画面文案**与清晰音轨 (`has_audio: true`)，严禁直接搬运纯英文无中字视频；全片 OCR/语音零外链、零裸域名、零二维码、零平台水印 |

---

## 2. Canonical `xiaohongshu.json` Dispatch Schema (for `scripts/check_xiaohongshu.py`)

```json
{
  "format": "image-note",
  "content_language": "zh-CN",
  "brand_domain": "example.test",
  "verified_urls": {
    "https://example.test/": 200
  },
  "has_qr_code": false,
  "has_third_party_watermark": false,
  "media_paths": [
    "assets/xhs-01-cover-3x4.png",
    "assets/xhs-02-trap-3x4.png",
    "assets/xhs-03-clean-3x4.png",
    "assets/xhs-04-hoop-3x4.png"
  ],
  "media_qa_passed": true,
  "ai_modified": false,
  "ai_realistic_media": false,
  "title": "照片转十字绣防杂色：36色vs12色实测",
  "cover_text": "照片转十字绣别开默认抖动｜杂色直降73%",
  "slide_texts": [
    "36色+抖动：1464个单格杂色、11卷线不到25针",
    "关掉抖动降到12色：杂色少73%，省下三分之二绣线",
    "同张64x64图纸：14ct配6寸框，18ct缩成4寸挂件"
  ],
  "body": "之前把冬日小鸟照片直接转成十字绣图纸，默认开着36色加抖动，结果整张图冒出一千多个单格杂色，还有11卷DMC绣线整张图只用不到25针，买线和换线都太劝退了。\n\n后来把颜色收紧到12个DMC色号并关掉抖动，同张64×64图纸的单格杂色直接降了73%，色块干净很多，也不浪费线。\n\n另外顺手对比了两种常用绣布成品尺寸：\n- 14ct 绣布：约 11.6×11.6cm，刚好放进 6 寸绣绷\n- 18ct 绣布：约 9.0×9.0cm，缩了约 22%，适合做 4 寸挂件\n\n这组对比图和色号清单是用浏览器里的免费小工具 MeltDots 直接转出来导出的，不用登录就能看色号和针数，新手试错成本低很多。",
  "tags": ["十字绣图纸", "拼豆图纸", "手工DIY", "DMC绣线", "像素画"],
  "first_comment": "大家平时做照片转图纸习惯用 14ct 还是 18ct 绣布？"
}
```

*(Keep `title`, `body`, `cover_text`, `slide_texts`, `on_screen_text`, and `first_comment` strictly free of `http(s)://` URLs, bare domains, WeChat/QQ/DM-bait/homophone redirect cues, off-platform marketplace names, and advertising-law superlatives. For `video-note`, set `"format": "video-note"`, provide a Chinese-subtitled MP4 in `"media_paths"`, set `"has_audio": true`, `"duration_sec"`, and a clean `"cover_path"`.)*

---

## 3. Compliance Red Lines (`站外引流` & `广告法`)

| Category | Strictly Blocked (Hard Error in `check_xiaohongshu.py`) | Compliant Alternative |
| --- | --- | --- |
| **Links & Domains** | Any `http(s)://...` URL or bare domain (`meltdots.com`, `seatvp.com`, `*.com`/`*.cn`) in text, images, video, or comments | Mention the plain brand name naturally (`MeltDots` / `Seat Viewpoint`) without TLD |
| **QR Codes & Watermarks** | Exported PNG/PDF QR footers (`has_qr_code: true`), WeChat QR codes, TikTok/Douyin/CapCut/IG logos (`has_third_party_watermark: true`) | Crop or render clean `3:4` cards with plain text caption only |
| **Private-Domain Redirects** | `微信`/`微信号`/`+v`/`vx`/`wx`/`威信`/`薇信`/`公众号`/`QQ`/`私信领`/`私信发`/`评论扣1`/`主页链接`/`戳链接`/`网盘`/`淘宝`/`闲鱼`/`拼多多`/`抖音`/`B站`/phone numbers | Deliver full standalone value in the note; answer genuine questions naturally in comments with plain brand name only |
| **Ad-Law Superlatives** | `全网第一`/`行业第一`/`最好用`/`全网最强`/`全网唯一`/`国家级`/`史上最`/`100%还原`/`绝对精准` | Use exact, verifiable numbers (`杂色降低73%`, `前排距主舞台约45米`, `20套常见拼豆色卡`) |

---

## 4. Creator Platform Publishing Guardrails (`creator.xiaohongshu.com`, Authorized Runs Only)

1. **Account pre-flight (`accounts.json`):** confirm `accounts.json` holds a user-confirmed `xiaohongshu` binding (`login_account`, `target_handle` 小红书号, `target_name` 昵称, switch/create policies).
2. **Session & login gate:** open `https://creator.xiaohongshu.com/publish/publish`. If redirected to `creator.xiaohongshu.com/login` (`redirectReason=401`) or shown SMS verification, App QR code login, or slide CAPTCHA, **stop immediately without bypassing, pause `xiaohongshu` or hand off to the user via `handoff()`**, leaving other channels untouched.
3. **Fail-closed media & compliance gate:** require `check_xiaohongshu.py --for-publish` exit `0`, `media_qa_passed: true`, `has_qr_code: false`, and `has_third_party_watermark: false` before reserving `send-pending`.
4. **Upload flow on `creator.xiaohongshu.com` (verified live on desktop web):**
   - **Open the target tab directly by URL query:** navigate to `https://creator.xiaohongshu.com/publish/publish?target=image` (`上传图文`, `accept=".jpg,.jpeg,.png,.webp"`, `multiple`, up to `18` images) or `https://creator.xiaohongshu.com/publish/publish?target=video` (`上传视频`). Avoid blind `.creator-tab` clicks because the DOM contains an offscreen duplicate `.creator-tab` at negative coordinates (`-9678, -9898`) and nested `span.title` overlays.
   - Upload QA-passed `3:4` portrait assets via `input[type="file"]` (avoid `16:9` widescreen images, which letterbox heavily in the mobile preview); dismiss the `"图片可以编辑啦，快来试试吧"` tooltip via **`我知道了`** if shown; verify slide order and mobile `笔记预览` / `封面预览`.
   - Fill **标题** in `input[placeholder="填写标题会有更多赞哦"]` (`≤ 20` chars — confirm zero truncation) and **正文** in `div.tiptap.ProseMirror[contenteditable="true"]` (verify live `.../1000` counter).
   - **Select every `#话题` from `#creator-editor-topic-container .item`:** type `#<tag>` sequentially inside `.ProseMirror`, wait for the floating topic list (`#creator-editor-topic-container .item`, which also displays live view counts), click the matching item, and confirm real `<a class="tiptap-topic" data-topic="...">` chips appear inside `.ProseMirror` (raw plain text `#tag` fails topic indexing).
   - Under **`内容设置` → `添加内容类型声明`**, select **`笔记含AI合成内容`** when AI-generated artwork or synthetic voiceover requires disclosure (other options: `虚构演绎，仅供娱乐`, `内容包含营销广告`, `内容来源声明`).
   - Reserve `send-pending`, click **`发布`** once (or **`暂存离开`** only when explicitly asked for a draft / `仅自己可见` under `更多设置` only when explicitly asked for a private preview), and never double-click submit before inspecting `https://creator.xiaohongshu.com/new/note-manager`.
5. **Post-publish verification & 24h `小眼睛` audit:**
   - Check `creator.xiaohongshu.com/new/note-manager` for moderation status (`审核中` → `正常展示`, zero `违规`/`不适宜公开推荐` warnings) before recording `published`.
   - Verify public accessibility in an independent logged-out view (closing temporary tabs immediately): mark `verified-public` (`--verified-logged-out 1`) ONLY if the note loads publicly logged-out; if blocked by a login wall, record `published` (`--verified-logged-out 0`) honestly.
   - Re-check at ~24h for `小眼睛` (views), `收藏`, `点赞`, and `评论`. If views stay `< 50` after 24h, inspect Creator Platform「笔记诊断」/「违规申诉」before scheduling the next note, and keep Xiaohongshu metrics strictly separate from first-party website visits.
