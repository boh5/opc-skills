# OPC Skills

OPC Skills 是一个面向一人公司、独立开发者和小团队的开源 Agent Skills 集合。它包含产品机会研究、SEO 专项研究、零文档产品交互体验与 SEO/AI 双受众内容架构设计、深度研究先出方案（`deep-proposal`）与端到端工程交付闭环（`ship-flow`）、独立站 GA4 + 自托管 Umami 数据看板与归因标准化配置、外链获取、有来源依据的 AI/科技选题与 X 文案制作、两层模块化多平台推广套件（`promo-studio` + YouTube / X / Reddit / TikTok / Pinterest / Instagram / Threads / 小红书八个平级平台 Skill）、Reddit 账号养号、Reddit 消息处理，以及简笔插画解说视频制作。热度不等于商业机会，吸睛的标题也不等于事实已经得到证实。

## 三十一个平级 Skill

| Skill | 职责 |
| --- | --- |
| `product-opportunity-finder` | 通用产品机会入口：从当前社交、开发者、社区、发布和产品信号中找用户能理解的差异化产品，再检查现有替代品、成功路径、执行条件与分发方式。 |
| `seo-idea-finder` | 自包含总入口：从真实站点、页面、查询、客户任务或变化记录中持续挖掘，直到用户要求数量的机会通过基础准入门槛。 |
| `site-opportunity-scout` | 研究小站和增长站点，区分已验证事实、第三方估算、站长自述与推断。 |
| `keyword-demand-validator` | 验证关键词需求、趋势、意图与点击潜力，严格区分不同指标。 |
| `serp-competition-auditor` | 从页面、运营者、搜索意图和 SERP 功能层面检查真实竞争。 |
| `solo-business-evaluator` | 判断机会是否适合独立开发者实施、维护、防守和变现。 |
| `product-ux-design` | 设计并审计零文档、低摩擦的 Web 产品交互与双受众内容结构：交互面（Surface A）首屏直达可用工具、首次价值 `<= 3` 步且不强制前置登录、默认值与一键示例、精简正常路径文案、渐进式披露、补齐真实边界态，并保留密码/付款/隐私/报错四大高注意力例外；内容面（Surface B）将文档、FAQ、指南、JSON-LD 与 `/llms.txt` 隔离到折下或独立可收录路由，兼顾 SEO、AI/GEO 检索与搜索空降真人。 |
| `deep-proposal` | 先深研出方案再动手（不改生产代码）：检查真实代码现状、研究竞品与官方最佳实践、对复杂方案拉 2–3 个独立子 Agent 多角度评审并内部消化（不输出角色分栏长文）、UI/数据选型先附隔离 Demo 或对比图，输出 1-2-3 精简拍板方案。 |
| `ship-flow` | 端到端工程交付闭环：按需独立 worktree 隔离、从架构层面根治实现（不留废 fallback/兼容壳/墓碑测试）并同步必要数据与项目自有 Skill（禁改第三方已安装 Skill）、独立新子 Agent Review + Fix 闭环、真实浏览器 Desktop + Mobile UI/UX QA + Fix 闭环，按需以本地预览（`preview`，默认）或 PR 发版 + 线上验收（`release`）收尾。 |
| `site-analytics-setup` | 审计、标准化配置并可视化/数据双验收独立站的 GA4 与自托管 Umami（v3+）后台（14 个月事件保留、低日活关闭 Google Signals 防数据阈值隐藏、Search Console 关联、带顶部折线图的 11 卡 GA4 报告概况、Umami 漏斗/目标/ChatGPT 细分、可扩展双站 Dashboard 与单站转化 Board），并排查双端流量与归因口径差异。 |
| `site-bug-patrol` | 基于 `Dokploy + Cloudflare` 架构的跨站只读线上找 Bug 巡检（内置零依赖脚本 `scripts/patrol.mjs`）：动态枚举 Dokploy 线上应用/域名并自动匹配 Cloudflare Zone（以后新上线站点零配置自动覆盖），区分正常发版与静默崩溃/健康检查超时（自动关联崩溃前 5 分钟 CF 流量）、聚类容器报错日志并脱敏、用 `cf sql` 查 5xx/剔除扫描噪声后的真实 404 分组/缓存命中率退化/慢回源路径、双请求探测公网缓存头回归，维护本地去重台账，并只读映射本机源码定位新增 Bug 根因。 |
| `server-perf-patrol` | 通用 Linux 服务器只读 SSH 性能与容量巡检（内置零依赖脚本 `scripts/patrol.mjs`，服务器零脚本改动）：自动检测 24 小时 `sysstat`/`sar` CPU/负载/steal/iowait（缺失时回退实时 `/proc/stat`）、cgroup 容器或宿主机进程 CPU 与内存、区分正常发版与 OOM/健康检查超时重启、磁盘/inode 与大日志增长、自动发现 PostgreSQL/Redis 体积与热表写入/膨胀突增、可选内存态聚合 Traefik/Caddy/Nginx JSON 慢路由与高频冲击路由，并以本地 30 天趋势台账捕捉慢退化并去重告警。 |
| `site-seo-loop` | 无周期假设、API 优先、默认严格只读的独立站第一方 SEO/GEO 巡检与进攻增长闭环（内置 Python 3 零依赖脚本 `scripts/seo_loop.py`）：拉取 GSC 最新定稿 28 天/90 天表现、RFC 9309 `robots.txt` AI 爬虫规则与 `/llms.txt` 实质/死链体检、Sitemap 跨片查重与掉链 diff、HTML/Schema 漂移、限额 URL Inspection、可选 GA4/CrUX/Umami/`cf sql` 爬虫日志、授权 `ledger indexnow-submit` 与 28 天台账，并内置 `growthSignals` 在每轮强制输出 3 类可拍板的进攻增长提案（对照实时 SERP 缺口的旧页改法、`A vs B`/垂直小工具/一手数据新页、白帽 AI 引用榜单漏网外联清单）。 |
| `seo-page-refresh` | 承接 `site-seo-loop` 或直接页面简报，把有数据支撑的站内机会落地为高质量页面翻新（临门一脚 `striking-distance` / 高排名低 CTR / 长青页衰减）与受控高意图页（`A vs B` 对比页、垂直小工具页、一手数据研究页、`/llms.txt` 实体事实页）：实时核对 SERP 缺口与 Sitemap 真实内链，内置零依赖双门禁校验脚本 `scripts/check_page_draft.py`（占位符/AI 套话/过期年份/JSON-LD/基线保链/可选活链检查）与独立审稿复核，严禁盲目日更水文，发布后回写 28 天实验台账。 |
| `ai-tech-topic-scout` | 找 AI/科技最新消息、演示和有讨论价值的选题，核验来源、日期与值得写的角度。 |
| `x-post-writer` | 自主构思观点、发现与讨论内容，写个人中文 AI/科技 X 主帖、回复或系列续篇；无需用户每天提供故事。 |
| `backlink-builder` | 为已有网站找相关外链机会（含竞品外链反查交集与白帽 AI 引用榜单挖掘 `ai_cited_listicle`），完成已授权的提交，分别核验回执、公开链接、已验证外链存活巡检与后续搜索效果，并在发现 `linkable_asset_gap` 时衔接 `open-mcp-asset`。 |
| `open-mcp-asset` | 为已有网站低成本构建、确定性预检（`scripts/audit_asset.py`）并发布轻量开源 `stdio` MCP 包（GitHub + npm + 官方 MCP Registry）以获取 MCP 目录外链与 GEO 深链：默认极简外链 MVP 模式（1–2 个实用 `MIT` 工具 + 规范 README 深链），仅在自有干净高复用数据集时按需开启 `CC BY 4.0` 数据署名模式。 |
| `promo-studio` | 平台无关的推广母内容与渠道开关中枢（`0.14.0`）：三阶段解耦（选题素材 → 干净上下文原生写作 → 授权后发布），每轮聚焦 1 个核心主营品类选题并内置 `audience_locales` 市场分流，将 `key_facts` 设为事实上限、将免责声明隔离至 YouTube 底部与站点本身；实行 **按平台边界分流视觉品牌露出**——在允许画面带域名的平台（YouTube `16:9`/Shorts、X `native-video`/`visual-card`、Pinterest）直接清晰露出 **`BrandDomain`**，在 OCR 严格零域名平台（TikTok / Instagram / 小红书，`ocr_domain_free: true`）保持全链路零 `.com` 并通过可选 **`search_brand`** 使用 Google 独占可搜短品牌词（1 次录屏 + 1 次无域名配音双版本轻量导出 `9:16`）；兼顾 **YouTube `16:9` GEO 横屏解说为主（常驻 `BrandDomain` 字标 + 外挂 `.srt` 软字幕不烧硬字幕）**、手机安全区字标 + 中段口播 + `3–4s` 结尾停留、8 渠道 Fail-Closed 门禁、`accounts.json` 账号绑定与跨站共享号 72h 限频。 |
| `youtube-promoter` | YouTube 深度运营（`0.10.0`）：拆分写作参考（`voice-and-formats.md`）与后台发布防坑（`publishing-ops.md`），默认以 **`16:9` 横屏 GEO 搜索解说（`60–180s` + 安全角常驻清晰无框 `BrandDomain` 字标与片尾/封面域名露出 + 外挂 `.srt` 软字幕不烧硬字幕 + `≥ 3` 章节 + 首行与置顶评论双可点 `?utm_source=youtube` 外链）为主轨**（3 档/周时占多数 `≥ 2` 档，周更默认 `16:9`，禁止频道 `0` 条 `16:9` 时发 Shorts），将 `18–28s` Shorts（`≤ 1` 档/周）定位为带手机清晰安全区 `BrandDomain`（或 `SearchBrand`）收口与 `Related Video` 回链 `16:9` 视频的拉新辅轨，兼容长剪短切片与社区帖，含 Google 邮箱与品牌子频道绑定（`accounts.json`）、观看页发评身份复核、仅拟真 AI 勾披露、封面标题互补、`PUBLIC` 精确选择器与双视图核验。 |
| `x-promoter` | X (Twitter) 海外产品多形态深度运营（`0.7.0`）：拆分写作参考（`voice-and-formats.md`）与发布操作（`publishing-ops.md`），主帖默认优先 `18–28s` 原生视频 `native-video`（明确区分“主帖正文无链防降权”与“视频/图卡画面允许直接露 `BrandDomain`”，优先挂载带域名版 `9:16` 成片），配精炼 1–3 句人话无链主帖（自然带 `BrandName`）+ 默认自回复挂可点 `?utm_source=x` 外链（`link_in_reply: true`）、未索链回复零外链、DraftJS 剪贴板粘贴验链、尾部 `#tag` 下拉关闭、280 加权字数校验与搜索封禁 48–72h 冷却。 |
| `reddit-promoter` | Reddit 深度推广（`0.5.0`）：采用干净上下文事实上限与真人社区口吻（杜绝参数表与套话声明），统一消费 `opc-promo-pack/v1`、渠道锁与 `accounts.json` 账号绑定，默认 `prepare-only` 人工手动提交防自动化指纹、强制 CQS/账号成熟度门禁、默认干净无 UTM 规范链接、版规错峰、发后 5 分钟 `body !== "[ Removed by Reddit ]"` 熔断与双视图核验。 |
| `tiktok-promoter` | 海外 TikTok 深度推广（`0.7.0`）：拆分写作参考（`voice-and-formats.md`）与 Studio 发布操作（`publishing-ops.md`），严格默认 `18–28s` 配口播零域名 `9:16` 原生短视频 `video`（`ocr_domain_free: true`，高于 `photo-mode`），全链路硬拦截文案/画面 OCR/字幕/评论中的 URL 与 `.com`，同时以 Google 独占 **`SearchBrand`**（支持 `check_tiktok.py` 的 `search_brand` 校验，避免通用词品牌名被竞品截流）做「首行折叠前露 `SearchBrand`/`Google "<SearchBrand>"` + 手机安全区（`y ≥ 220px`）清晰无框常驻字标 + 中段 4–10s 口播自然点名 + `3–4s` 充裕 `Search "<SearchBrand>" on Google` 收口」，强制 Studio 下拉点选 `#tag` 芯片、仅拟真 AI 勾披露、手机端兜底与 24h 巡检。 |
| `pinterest-promoter` | Pinterest 长青视觉搜索推广（`0.4.0`）：支持 2:3 标准 Pin 与 Video Pin，采用 1–3 句自然搜索描述并自然带 `BrandName`（去参数堆砌）、直接 `?utm_source=pinterest` 目标外链，保留强制域名认领前置核验（`domain_claimed`）、硬拦截短链、前 40 字搜索词标题、描述性 Alt 文本、优先真实非 AI 图与 14 天 Fresh-Pin 错峰。 |
| `instagram-promoter` | 海外 Instagram 深度推广（`0.5.0`）：拆分写作参考（`voice-and-formats.md`）与网页发布操作（`publishing-ops.md`），默认高收藏 `4:5` 竖图 Carousel 轮播并用无第三方水印零域名 `18–28s` `9:16` Reels 轮换（`ocr_domain_free: true`），正文 0 URL / 0 `.com` 且使用 Google 独占 `SearchBrand`（首行折叠前露出 + 首图清晰可读字标 + 末图/Reels 安全区字标及 `3–4s` 结尾 `Search "<SearchBrand>" on Google` 引导 + Bio/Story `?utm_source=instagram` 归因），保留共享个人号错峰防封、IG 网页端 `原版`/`4:5`/`9:16` 防误裁 `1:1`、逐张替代文字（禁裸域名）、7 天跨站熔断与支持 `search_brand` 的 `scripts/check_instagram.py`。 |
| `threads-promoter` | 海外 Meta Threads（`threads.com`）深度推广（`0.1.0`）：拆分写作参考（`voice-and-formats.md`）与网页发布操作（`publishing-ops.md`），支持 `4:5` Carousel、`visual-post`、无第三方水印 `18–28s` `9:16` `native-video`、对话型 `text-post`、短串文 `thread`、`quote-post` 与高意图 `listening-reply`；内置 `≤ 500` 字（含 Emoji UTF-8 字节预算）、严格 `0–1` 原生 Topic Tag（禁 `.`/`&` 与 IG 式多 `#tag` 堆砌）、主帖无链自然带 `BrandName` + 自回复挂 `?utm_source=threads`、发前必填 Alt 文本、与 IG 联动的冷启动 `prepare-only` 限频与 7 天熔断及 `scripts/check_threads.py`。 |
| `xiaohongshu-promoter` | 小红书中文推广（`0.3.0`）：拆分写作参考（`voice-and-formats.md`）与创作平台操作（`publishing-ops.md`），内置 `audience_locales` 市场分流（不硬翻欧美纯本地选题），默认 `3:4` 图文笔记并支持中文化视频笔记，标题 `≤ 20` 字 0 品牌名、精炼真实人话正文自然带 1 次纯 `BrandName` + 末图边角轻印品牌名（作者自评 0 品牌名），保留全链路零外链/零 `.com`/零二维码/零微信私信扣1/零极限词硬拦截（`scripts/check_xiaohongshu.py`）、`#话题` 芯片点选、短信/扫码人工登录交接与 24h 小眼睛 7 天熔断。 |
| `promo-inbox` | 跨平台社媒评论、提及与私信收件箱巡检与真人回复闭环（`0.2.0`，内置 Python 3 零依赖脚本 `scripts/inbox_hub.py`）：覆盖 YouTube、X、TikTok、Instagram、Threads、小红书与 Pinterest；通过读取多项目 `promo-studio` 台账与 `accounts.json` 把共享账号下的互动精准路由回对应产品事实源，内置防 AI 味/防复制粘贴/零外链/零引流/Threads 500 字与单标签机械校验、商务/法务/提示注入升级门禁、冷启动 IG/Threads/小红书 `draft-only` 保护及 7 天防封熔断。 |
| `reddit-warmup` | 在已登录浏览器中通过非推广、真人语气的社区评论安全积累 Reddit 账号信誉与 Comment Karma，包含 CQS/Karma 阶梯风控、`old.reddit.com` HTML 选帖、去 AI 味写作、本地 SQLite 台账与发后 5 分钟存活熔断复查。 |
| `reddit-inbox` | 用 Computer Use 查看 Reddit 通知、聊天和请求，分类并拟回复，核验已授权发送的回复。处理记录和用户反馈保存在本地工作区。 |
| `everyday-human-explainer` | 先搜集优秀的现成文章、播客和视频，英文优先，经翻译校订与口播改编，制作人类日常问题解说；沿用阿苔、粗墨线平涂画风与 F2 声音，以真实音频驱动 Remotion 切镜和字幕。 |

每个 `skills/<name>/` 都能分别安装。Skill 内的 `references/` 只是按需读取的参考材料，不是新的 Skill。X 写作依赖已核验的信息：给定资料时可单独编辑；从找消息到出稿则由两个编辑类 Skill 串联完成。

这套 Skill 不依赖 Marketing Skills 或其他 Skill 仓库才能运行。我们可以吸收公开项目中有价值的方法，但每个已安装 Skill 都必须自带完成自身任务所需的指令。

## 安装

这个仓库不需要 `package.json`；`npx` 运行的是外部 [`skills`](https://github.com/vercel-labs/skills) CLI。

在本地克隆目录中查看可安装项：

```bash
npx skills add . --list
```

安装通用产品机会 Skill：

```bash
npx skills add . --skill product-opportunity-finder --agent codex --global --yes
```

只安装 SEO 自包含主 Skill：

```bash
npx skills add . --skill seo-idea-finder --agent codex --global --yes
```

安装 AI/科技选题与 X 写作这两个 Skill：

```bash
npx skills add . --skill ai-tech-topic-scout x-post-writer --agent codex --global --yes
```

单独安装插画解说视频 Skill：

```bash
npx skills add . --skill everyday-human-explainer --agent codex --global --yes
```

安装外链建设与开源 MCP 资产工作流：

```bash
npx skills add . --skill backlink-builder open-mcp-asset --agent codex --global --yes
```

安装两层模块化多平台推广套件（`promo-studio` + 八个平级平台 Skill）：

```bash
npx skills add . --skill promo-studio youtube-promoter x-promoter reddit-promoter tiktok-promoter pinterest-promoter instagram-promoter threads-promoter xiaohongshu-promoter --agent codex --yes
```

安装跨平台社媒评论与私信收件箱 Skill：

```bash
npx skills add . --skill promo-inbox --agent codex --yes
```

安装 Reddit 账号养号 Skill：

```bash
npx skills add . --skill reddit-warmup --agent codex --yes
```

在当前克隆的仓库里安装 Reddit 消息 Skill：

```bash
npx skills add . --skill reddit-inbox --agent codex --yes
```

安装零文档产品交互与 SEO/AI 双受众内容设计 Skill：

```bash
npx skills add . --skill product-ux-design --agent codex --yes
```

安装 GA4 + Umami 站内数据分析标准化配置 Skill：

```bash
npx skills add . --skill site-analytics-setup --agent codex --global --yes
```

安装跨站线上找 Bug 只读巡检 Skill（Dokploy + Cloudflare 自动发现）：

```bash
npx skills add . --skill site-bug-patrol --agent antigravity --yes
```

安装通用 Linux 服务器只读 SSH 性能与趋势巡检 Skill（服务器零脚本）：

```bash
npx skills add . --skill server-perf-patrol --agent antigravity --yes
```

安装 API 优先的第一方站点 SEO/GEO 巡检与页面刷新闭环 Skill：

```bash
npx skills add . --skill site-seo-loop seo-page-refresh --agent codex --yes
```

安装先出方案与端到端工程交付工作流 Skill：

```bash
npx skills add . --skill deep-proposal ship-flow --agent antigravity --global --yes
```

安装全部三十一个 Skill：

```bash
npx skills add . --skill '*' --agent codex --global --yes
```

从公开 GitHub 仓库直接安装：

```bash
npx skills add boh5/opc-skills --skill product-opportunity-finder --agent codex --global --yes
npx skills add boh5/opc-skills --skill seo-idea-finder --agent codex --global --yes
npx skills add boh5/opc-skills --skill promo-studio youtube-promoter x-promoter reddit-promoter tiktok-promoter pinterest-promoter instagram-promoter threads-promoter xiaohongshu-promoter --agent codex --yes
npx skills add boh5/opc-skills --skill promo-inbox --agent codex --yes
npx skills add boh5/opc-skills --skill reddit-warmup --agent codex --yes
npx skills add boh5/opc-skills --skill reddit-inbox --agent codex --yes
npx skills add boh5/opc-skills --skill '*' --agent codex --global --yes
```

仓库同时包含 `.codex-plugin/plugin.json`，因此也可以把整套内容作为一个仅包含 Skills 的 Codex Plugin 分发。`product-opportunity-finder` 可以独立完成非 SEO 产品机会研究。只安装 `seo-idea-finder` 不会安装或自动调用另外四个 SEO 专项 Skill；SEO 主 Skill 会完成基础检查，完整安装后才能显式调用专家 Skill 做深度复核。

套件 `0.7.0` 版本在插画解说视频之外，新增外链发现、已授权提交和公开链接核验。Skill `2.4.0` 保留从现成原作翻译/改编、跨题材叙事节奏及上方字幕默认规格，新增“写视频口播而非论文汇报”的文案约束（先读完原作全稿再对照或改写、去论文引用腔、补直观因果桥、精简记忆点且收尾不加排比复盘）。这只是版本元数据，不代表已经发布 GitHub Release 或公开 Plugin。

只安装 `x-post-writer` 也不会自动安装选题 Skill。需要从最新消息开始时，使用上面的成对安装命令，并让运行环境同时提供这两个 Skill。它们不会自行安装、建立定时任务或发帖。公开仓库安装命令只有在这些新增改动推送后才会包含新 Skill。

公开提交到 Plugins Directory 还需要经过验证的开发者或企业身份、政策声明、评审用例和通过 Skill 扫描。对于当前这个纯 Skills Plugin，网站、支持、隐私和条款 URL 是可选项；如填写，必须是与发布者匹配的真实公开 HTTPS 地址。详见 [发布检查清单](docs/release-checklist.md)。

## 深度研究方案与端到端工程交付（`deep-proposal` & `ship-flow`）

这两个 Skill 把「先想清楚再动手」和「高标准闭环交付」拆开固化，省去每次重复叮嘱评审、真实 QA 与发版纪律：

- `deep-proposal` 只研不改生产代码：核查真实代码现状、竞品实现与官方最佳实践；面对复杂或架构级决策时，派 2–3 个不同视角的独立子 Agent 交叉评审并内部消化（绝不把 `PM:/UI:` 角色分栏原文堆给用户）；遇到视觉/UI 或数据选型先出隔离 Demo 或对比图表；最终用「结论先行 + 1-2-3 方案 + 单个拍板问题」交付。
- `ship-flow` 承接已确认方案并跑完交付闭环：按需在独立 worktree/分支隔离开发、架构级根治（不打补丁、不留无用 fallback/墓碑测试）、补齐必需构建/测试/数据步骤并同步受影响的**项目自有** Skill（严禁修改第三方安装的 Skill）、启动独立全新子 Agent 做 Code Review + Fix 循环、用真实浏览器做 Desktop 与 Mobile 双端 UI/UX QA + Fix 循环，最后按授权二选一收尾——默认本地起服给预览链接（`preview`），明确授权发版时走 PR 合并并完成线上真实 URL 验收（`release`）。

```text
用 $deep-proposal 结合当前代码和主流竞品，深度研究这套缓存与路由方案怎么优化，复杂权衡拉多视角子 Agent 评审后，给 1-2-3 精简方案（先别改生产代码）。
```

```text
用 $ship-flow 在独立 worktree 按方案实施，同步必要数据和自有 Skill，做独立子 Agent Review 和真实浏览器桌面/移动端 QA，完事本地启动给我看。
```

## 零文档产品交互与 SEO/AI 双受众内容设计

`product-ux-design` 为独立站、交互式工具和 Web 产品建立「双表面架构」：在**交互表面（Surface A）**默认访客零记忆、零耐心、不看说明书——桌面与移动端首屏直接给到可用入口，首次拿到核心结果（TTFV）严格 `<= 3` 步且不设前置登录墙，用合理默认值和一键示例消除空白冷启动，禁用全屏新手引导轮播，正常路径 UI 说明压在 `<= 3` 行以内，用渐进式披露收纳进阶参数而非阉割功能，同时在**密码/登录、付款/定价、隐私/上传、报错恢复**四个高注意力时刻给出完整、具体、保留用户输入的信息；在**内容与文档表面（Surface B）**，不指望用文档补救烂交互，而是把指南、对比表、FAQ、JSON-LD 与 `/llms.txt` 清晰放在交互折下或独立可收录路由，采用结论前置、事实表格、无灌水反废话标准，同时服务搜索引擎（SEO）、AI 回答/Agent（GEO）以及从搜索直接空降的真人，并提供一键回跳工具入口。

```text
用 $product-ux-design 审计我产品的首页、核心工具工作台、移动端流程以及折下 FAQ/文档结构，按 P0/P1/P2 给出具体的前后对照修改方案，严格区分交互面（Surface A）与 SEO/AI 内容面（Surface B）。
```

## 独立站数据分析配置（GA4 + Umami）

`site-analytics-setup` 用于新站上线或老站盘点时，把 GA4 与自托管 Umami（v3+）整理成统一、有图表、可复核的标准配置，而不是拍脑袋乱配。它先只读审计两边的真实事件量、时区、保留期、Search Console 关联和现有看板，给方案待确认后再落地；覆盖 GA4 的 14 个月保留、低日活关闭 Google Signals 防阈值隐藏、用带走势折线图的 5 行 11 卡「核心流量概况」替代无图表的「用户行为」模板，以及 Umami 的漏斗/目标/`ChatGPT 访客` 细分、按站纵向扩展的主 `Dashboard` 与单站深度 `Boards`；落地后强制截图+数据双验收，并内置 GA4 与 Umami 跨平台口径差异诊断（ChatGPT 丢 Referer 掉进 Direct、时区错位与日内延迟、SPA 浏览量剪刀差与 Core Web Vitals 顺带巡检）。

```text
用 $site-analytics-setup 审计我网站的 GA4 和 Umami 配置（近 7 天真实事件、保留期、时区、Search Console 关联、漏斗、目标、细分和看板），先给我一套精简标准化方案，等我确认后再配置并截图+数据双验收。
```

## 跨站线上找 Bug 巡检（Dokploy + Cloudflare）

`site-bug-patrol` 面向「不想折腾重型监控面板、不要实时报警，只想定期把隐藏线上 Bug 捞出来」的独立站集群。内置零依赖脚本 `scripts/patrol.mjs` 动态拉取 Dokploy 运行中应用与绑定域名，自动匹配 Cloudflare Zone（未来新站上线零配置自动覆盖），区分正常发版与静默崩溃/健康检查超时（自动联动崩溃窗口 CF 流量）、聚类并脱敏容器报错日志、通过 `cf sql` 发现 5xx / 剔除扫描垃圾后的真实 404 分组 / 缓存退化 / 慢回源路径、双请求检测公网 `Set-Cookie`/`no-store` 缓存回归，通过本地 `state.json` 台账去重，并只读对照本机源码仓库定位新增 Bug 根因（绝不自动改代码或重启容器）。

```text
用 $site-bug-patrol 对我所有 Dokploy + Cloudflare 线上站点跑一次 24 小时只读找 Bug 巡检，只读定位新增或恶化 Bug 的源码根因，输出精简全站状态表和问题清单。
```

## 通用 Linux 服务器性能与容量巡检（SSH 只读 + 30 天趋势台账）

`server-perf-patrol` 面向一台或多台 Linux 服务器，**不在目标主机安装任何 `.sh` 脚本或监控守护进程**。内置零依赖 Node 采集器（`scripts/patrol.mjs`）每次经 SSH stdin 流式执行只读探针，自动探测 `sysstat`/`sar` 24 小时 CPU 与负载历史（缺失时自动回退 `/proc/stat`）、多秒 cgroup 容器 CPU 与内存（无 Docker 时自动盯宿主机进程）、区分正常发版与 OOM/健康检查超时强杀、监测真实挂载点/inode 及关键日志文件增长、自动发现 PostgreSQL/Redis 体积与热表写入/死元组膨胀、可选内存态聚合 Traefik/Caddy/Nginx JSON 慢路由与高频洪峰路由，并通过本机 `.server-perf-patrol/ledger.json` 30 天台账捕捉 7 天基线漂移与连续内存泄漏（全绿仅输出 3–4 行速览，有异常才按 1/2/3 展开）。

```text
用 $server-perf-patrol 对已配置的 Linux 主机跑一次只读 SSH 性能巡检，对比本地 30 天趋势台账，全绿输出 3–4 行摘要，有异常按 1/2/3 给出元凶与建议操作。
```

## 第一方站点 SEO/GEO 巡检与优化闭环（GSC + 漂移 + AI 爬虫/llms + 受控 IndexNow）

`site-seo-loop` 是无周期假设（节奏完全交给外部 Schedule 或按需手动触发）、API 优先且默认只读的站内 SEO/GEO 优化闭环。内置零依赖 Python 3 标准库脚本 `scripts/seo_loop.py`，通过 `.local/site-seo-loop/config.json` 隔离各站配置，一站式完成 GSC 显式 28 天/90 天采集（支持 Web + Image 分阈值与匿名查询占比核算）、RFC 9309 `robots.txt` AI 检索爬虫放行解析、`/llms.txt`（及可选 `/llms-full.txt`）实质与同源死链/`noindex` 抽查、Sitemap 跨片查重与跨轮掉链对比、HTML/canonical 尾斜杠/JSON-LD/SSR 违禁链接与 preload 基线漂移检测、限额 URL Inspection、可选 GA4/CrUX/Umami AI 来路及只读 `cf sql` 爬虫日志、授权 `ledger indexnow-submit` 抓取通知，并以本地 `ledger.json` 管好 28 天实验观察锁与已拒绝提案去重。

```text
用 $site-seo-loop 对当前项目跑一次 API 优先的只读 SEO 体检，复盘到期的 28 天实验，详版报告落盘本地并输出 15–25 行 P0/P1/P2 决策速览。
```

## 站内页面刷新与高意图 SEO/GEO 页面生产

`seo-page-refresh` 承接 `site-seo-loop` 的下游执行缺口，但严格拒绝盲目日更 AI 水文。它聚焦有真实数据支撑的 `1–3` 页小步迭代：刷新临门一脚（`striking-distance`）、高排名低 CTR 或长青衰减页面（遵守 `site-seo-loop` 的 28 天实验锁并保留既有有效链接与 URL），或按蓝图起草高意图页面（`A vs B` 对比页、垂直交互小工具页、一手数据研究页、`/llms.txt` 实体消歧事实页）。每份改动须同时通过确定性脚本 `scripts/check_page_draft.py`（检查占位符、AI 套话、过期年份、JSON-LD、基线保链、Sitemap 内链归属与可选活链校验）和独立审稿复核，输出草稿/PR 审批，上线后再回写 28 天实验台账。

```text
用 $seo-page-refresh 按最新 site-seo-loop 报告刷新排名前 2 个临门一脚长青页：对照实时 SERP 补缺口和 Sitemap 真实内链，跑过 scripts/check_page_draft.py 和独立审稿复核，先给可审查的改动 diff，不要自动上线。
```

## 外链获取

`backlink-builder` 从社交帖子、竞品被推荐的页面、垂直资源页与发布目录里筛选适合已有网站的机会。它核对实际规则、免费入口和历史提交，准备准确资料，并按用户已有授权完成提交。高 DR 优先仍要保留指标来源、时间与适用域名，不能把主站分数当成新页面的权重。

```text
用 $backlink-builder 给我的网站找相关的免费外链机会。优先反查竞品的资源推荐页，核对目录现行规则，去重已有申请后，使用已批准的公开产品资料和联系邮箱直接提交。预算 0 元。已上线链接与待审核申请分开报告，不开启周期监控。
```

只需要方案时，提供帖子或网站并说明不提交。Skill 不要求付费外链数据库或 X 登录。回执只能证明申请已送出，公开外链要另开页面核验；链接属性、新增引用域名、搜索收录、来源流量和转化分别记录，未知指标保持未知。遵守宿主实际的账号与工具限制，已经授权的常规动作不逐站重复确认。

## Reddit 账号养号

`reddit-warmup` 在已登录浏览器中通过非推广、真人语气的社区评论安全积累 Reddit 账号信誉与 Comment Karma。它会先诊断账号实时状态（Comment Karma、外链占比、已加入版块与版主消息信号），按 Comment Karma 阶梯严格限制推广比例，通过 `old.reddit.com` HTML/DOM 扫描 Rising 前排帖与高赞楼层二层回复机会，按去 AI 排版味规范和 6 项门禁起草评论，用 Python 3 在工作区 `<workspace>/.reddit-warmup/<profile>/state.sqlite` 维护去重与 Karma 台账，并在已授权发评后 5 分钟复查 `body` 抓静默删评（`[ Removed by Reddit ]`）并触发熔断。

```text
用 $reddit-warmup 诊断我已登录的 Reddit 账号状态，在后台标签页扫描适合养号的 Rising 帖子，帮我起草 2–3 条零外链、真人语气的英文评论并附中文翻译供我审查。本地台账保存在 /absolute/path/to/private-workspace，先不要发布。
```

请把 `.reddit-warmup/` 保持私有并在 Git 中忽略。账号养稳后发独立推广帖可配合 `reddit-promoter`，持续跟进帖子回复和私信可配合 `reddit-inbox`。

## Reddit 社区推广

`reddit-promoter` 为已有网站、工具或内容库策划、准备并在你明确审查确认后发布价值优先的 Reddit 推广帖。它会先核对目标社区现行版规、账号历史发帖与旧帖在版块首页的实时位置以做好错峰防刷屏；优先用低链接密度的原生重写作替代短时间跨版转发（Crosspost）；跨语言写帖时附完整逐句中文审校翻译；发布后分别核验登录态作者视图与独立无痕匿名可见性，并把素材、截图、评论和见解快照归档到项目目录（如 `marketing/reddit/`）。

```text
用 $reddit-promoter 检查我最近在 Reddit 的发帖和各候选版块版规，为我的网站准备一组价值优先的图库帖和低外链英文文案，附完整中文翻译，填进发帖草稿等我审查确认后再发布。
```

Reddit 的帖子浏览量、赞同率和自然评论与网站第一方来源流量/转化分开记录，不把浏览量当成站内转化。如需持续跟进帖子回复和 Reddit Chat 私信，可搭配 `reddit-inbox` 使用。

## Reddit 消息处理

`reddit-inbox` 通过 Computer Use 操作已登录的 Reddit 网页，按你给定的范围查看通知、聊天和请求，为新增消息分类并拟回复。需要代发时，按本次授权操作，并在目标评论或会话里核验结果。本地状态脚本需要 Python 3。

安装后用 `$reddit-inbox` 调用。在 Codex 中打开本仓库，也可以直接让它按 [Skill 文件](skills/reddit-inbox/SKILL.md)执行。首次运行可以先查看消息、拟回复并核对覆盖范围。如果验证后设置桌面定时任务，让手动运行和定时任务共用同一个本地工作区和配置名。

```text
用 $reddit-inbox 查看 u/example 的 Reddit 通知、聊天和请求。把处理记录保存在 /absolute/path/to/private-workspace，先给我回复草稿。
```

Skill 包里是可复用指令和模板。每位使用者的 `state.sqlite`、`learn.MD` 和 `cases.md` 放在所选工作区的 `.reddit-inbox/<profile>/`，配置名默认为 `default`。请把该目录作为私有数据保存。本仓库已在 Git 中忽略 `.reddit-inbox/`。

## 模块化多平台推广套件（`promo-studio` + 八个平级平台 Skill）

产品推广采用对称的两层架构，兼顾“先出母内容不重复劳动”和“每个平台深度多形态运营”：

1. **`promo-studio`（上游内容与渠道开关中枢）**：读取项目营销事实并优先从站内实时目录/近期热门活动/应季专题抓取高意图选题，先查本地及跨项目共享渠道锁（`--channel-locks`，例如 Reddit 影子封禁时一键停掉所有共用账号项目的 Reddit，不影响其他健康渠道），执行 14 天冷却去重（去重时自动剥离 `utm_*` 保持规范 URL 唯一）与外链 HTTP 200 / 软 404 实测，提供 `promo_hub.py tag-url` 统一生成简洁的 `utm_source=<channel>` 归因链接（避免移动端 App 内置浏览器跳 Safari/Chrome 时丢 `document.referrer` 变成 `direct`），按主题产出博主原生感多形态母素材（支持 Remotion `9:16` 短视频、本地 TTS 自然口播、停顿对齐防碰撞字幕、无版权 Lo-Fi/手工配乐、Shorts/TikTok/Reels/Threads 通用无水印纯品牌搜索收尾，以及 `16:9` 视频、`2:3` 竖图 Pin、`4:5` IG/Threads 轮播图或 `3:4` 小红书去码图卡），执行 Fail-Closed 视觉抽帧 + 成品音频双重质检（`probe-media --extract-frames --extract-audio`）与复盘一方统计 Session 剔除安全爬虫口径，最终输出标准 `opc-promo-pack/v1`（`pack.json`）。
2. **八个平级深度平台 Skill**（既可消费 `opc-promo-pack/v1`，也可独立单跑）：
   - `youtube-promoter`：Shorts、搜索向 16:9 长视频（含封面-标题自检）、长剪短切片、社区帖（外链带 `?utm_source=youtube`）；
   - `x-promoter`：对比图卡、原生短视频、3–7 条干货 Thread、Quote 热点、`f=live` 实时搜索高意图精准回复（外链与主页 Bio 带 `?utm_source=x`）；
   - `reddit-promoter`：图库帖、原生视频帖、长文教程、Play A 求助帖定制图回复（含同域名防连发、5 分钟静默删评熔断，默认干净无 UTM 规范链接）；
   - `tiktok-promoter`：9:16 原生短视频、Photo Mode 多图滑屏（全链路无外链/裸域名，开通主页链接后 Bio 带 `?utm_source=tiktok`）；
   - `pinterest-promoter`：2:3 标准 Pin、Video Pin（含域名认领前置校验、关键词标题、无刷屏标签描述、Alt 文本、Board/Topics、AI 披露与 `?utm_source=pinterest` 目标直链）；
   - `instagram-promoter`：无第三方水印 `9:16` Reels、`4:5` 竖图 Carousel（网页端显式选 `Original`/`4:5` 防误裁 `1:1`、描述性 Alt 文本、`3–5` 标签、Bio/Story 链接带 `?utm_source=instagram`）；
   - `threads-promoter`：海外 Meta Threads（`threads.com`）对话型 `≤ 500` 字帖子、`4:5` Carousel、无水印 `9:16` 短视频、短串文、Quote 与精准回复（严格 `≤ 1` 原生 Topic Tag、主帖无链 + 自回复 `?utm_source=threads`、发前必填 Alt 文本、与 IG 联动的冷启动限频与 7 天熔断）；
   - `xiaohongshu-promoter`：按需启用的小红书中文推广，默认 `3:4` 图文笔记并支持中文化视频笔记（`≤ 20` 字标题、全链路零外链/零裸域名/零二维码/零站外引流词与极限词、`#话题` 下拉点选芯片、短信/扫码登录交接与 24h 小眼睛诊断）。

```text
用 $promo-studio 检查各渠道开关（加载共享渠道锁），结合项目营销文档挑一个近 14 天没做过的选题，实测外链返回 HTTP 200，产出并质检母素材包，再按已启用渠道交给 youtube-promoter / x-promoter / reddit-promoter / tiktok-promoter / pinterest-promoter / instagram-promoter / threads-promoter / xiaohongshu-promoter 各自原生适配与校验。本轮仅干跑试测，不要真的发布。
```

请将 `.promo-studio/`、`.promo-inbox/`、`.promo-channels.json` 与 `.local/promo-packs/` 保持私有并在 Git 中忽略。多项目共用同一套浏览器账号时，发帖定时任务建在各自项目下（错开 3–5 小时）并共用同一份 `--channel-locks`；评论与私信处理则在统一的 ops 工作区建 **1 个 `promo-inbox` 定时任务**，一次扫完所有共享号并按帖子归属精准路由回各自产品事实源。

## 简笔插画解说视频

`everyday-human-explainer` 默认制作 **Curiosity-driven Animated Explainer（好奇心驱动的叙事解说）** 系列，工作定位为 **Everyday Human Explainer**，并未确定频道名。母题是“人类如何解决日常问题”：现代人习以为常的事，以前如何解决，今天的习惯又为何形成。具体问题可以横跨史前、古代、近代与现代，按解释需要涉及历史、人体、科技、社会习惯和相关心理机制。每期围绕一个具体生活问题，讲清解决方式、机制或由来，不扩展成无边界的冷知识合集。

默认先搜集优秀的现成文章、播客或视频，优先英文环境，也接受合适的中文作品。找到具体作品后，分别核实可观察表现与内容质量，取得原文或转录，再进入文案：英文先翻译校订，再适度口播改编；中文直接口播改编。用户没给来源时由 Agent 自主搜集，不要求每期指定作品，也不默认从零脑补脚本；已有中文原稿不必另找英文作品替代。来源、事实边界与可用范围随稿保留；能公开读到不代表可以完整转载。

选题沿用六类问题：没有 X 之前、遇到 Y 怎么办、怎样做到、最早的证据（不捏造“第一人”）、代入过一天，以及今天为何仍如此。文案采用中文口语、悬念推进和轻幽默，适合时使用第二人称代入；保留原文视角、立场、有效叙事结构与证据强度。制作沿用已认可的阿苔形象、粗墨线平涂画风、F2 女声与 Qwen Base BF16，以及 1080 × 1920、30fps 竖屏格式。只有用户明确要求才改变这些风格与制作设定，单期选题可以跨年代和学科，不必重新定义系列。

按包内 [系列叙事与声画节奏](skills/everyday-human-explainer/references/storytelling-rhythm.md) 跨题材制作：从具体情境进入，旁白推进动作和解释，画面跟着换重点。情境、物件特写、人物反应和简洁说明图各有用途，环境与白底按当前任务取舍；切镜跟随真实发音，复杂关系与结果要留时间看懂。镜头数、同图微推和换标签不能证明这种观看感。内部粗剪检查后继续完成请求的全片；数值筛查、逐镜静帧与连续听看分开记录，没有连续检查就不能声称节奏通过。包内不放原视频或字幕，也不要求每次取得它们。

```text
用 $everyday-human-explainer 为下一期搜集优秀的人类日常题材文章、播客或视频。优先英文，中文也可以；核实具体作品并取得原文，英文先翻译校订，再适度改成中文口播。沿用阿苔、画风、F2 声音与竖屏格式，按真实音频安排切镜与字幕，给出 Remotion 预览并导出 MP4。
```

这个 Skill 可以独立安装，附带制作方法、系列配置和已认可的原创角色参考图。规划、文案与美术可在没有私有资料时独立使用；复现 F2 需要通过显式 `private-root` 配置载入另行保存的本地声音资料，私有资料不放在 `skills/` 内，也不随公开包分发。缺少 F2 时如实报告并继续不受影响的工作，不能自行替换固定声音。使用宿主实际可用的制作工具，缺少能力时如实说明。制作视频不包含账号发布。

## AI/科技选题 → X 草稿

写作 Skill 已内置 Humanizer 3.0.0，作为按需的局部校对资源，无需另装。宿主支持且允许子代理时，由干净上下文的作者从原始材料出发，按简短的[作者任务](skills/x-post-writer/references/author.md)直接成稿；用户选定参照或本次需要文风对照时，再读相关样例。调用方先按[交付核对](skills/x-post-writer/references/review.md)检查读者能否直接看懂，再核对来源、事实和最终加权长度，不默认整篇润色。用户明确的意思、事实范围和署名必须保留；研究 Agent 自拟的角度可以舍弃。公开摘录与合成练习有明确标注，不冒充本人的经历或已认可范文。

自动选题优先“暴论、事实、发现”：有理由的鲜明判断、有信息量的事实，或值得分享的观察与新用法，不设固定比例。用户明确要求的祝贺、小反应和教程仍按各自目的写。评论结合原帖正在说的事，使用双方已有的背景，不自动添评审意见、操作建议或结尾道理。调用方复核成稿的意思与事实，不以“更完整”为由再扩写。

个人帖先确定自己想说什么：观点、可公开的经历、围绕热点的想法或真想讨论的问题，都能独立成帖，不必先找一条新闻。开放选题可以从账号方向自主形成具体判断、反例、吐槽或设想，也可以研究公开讨论；不依赖用户先做事、讲故事或提供立场。比较最多三个候选，选有具体取舍或信息的一项。本账号已授权创作第一人称故事，正文不强制加假设或虚构标签；故事可选，用户给定意思就直接写。新增的[观点对照样例](skills/x-post-writer/references/angles.md)教选内容，语气样例教表达，两者分开。涉及外部事实再核验，正文不强塞发布日期、资料摘要或文章链接；借用别人的具体结果和论点仍须明确署名。没有外部链接的原创观点可以用空的来源数组交付。创作情节不充当研究或实测证据；明确要求真实、材料改写、新闻摘要或教程时按对应任务写。Skill 内附[实际查看过的中文 X 文案样本](skills/x-post-writer/references/chinese-x-patterns.md)。

用户没有指定形式时，按内容和现有讨论选择新发、回复或引用，没有默认优先项或固定比例。选择回复／引用时，交付目标原帖、简短上下文和可用文案，目标链接放在正文外。个人观点正文默认不带资料链接；核验资料留在复核信息里。先检查读者脱离提示词和资料页能否读懂，再检查字数。

配图按需：能增加信息、感受或笑点就配，单纯重复正文就不配，纯文字也可以是完整成品。需要配图时使用合适素材，或由运行 Skill 的 Agent 明确画面意图、构图和图中文字后生成并检查；“交接示意”等制作说明留在图外。用户明确要图时，交付实际图片或如实说明阻碍。详见 [配图交付说明](skills/x-post-writer/references/images.md)。

原创插画默认用正常彩色的抽象简笔画，通过夸张表情、动作和比例制造戏剧感与荒诞幽默。Skill 附带可安装的风格参考图和生图用的具体要求；每次按帖子内容重新构思场景，不固定复用参考图的道具和构图。明确指定的其他画风、真实截图和数据图仍按各自需要处理。

持续写作时，可以传入账号定位、认可的文风样本、可公开素材、已写／待发／已发内容和读者反馈。Skill 据此选择新帖、续篇或回复，也可以返回“本轮不出稿”。支持有依据的反共识观点，直接挑战具体论点或常见做法，不虚构争议或个人信念。案例和解释类内容不必都是最近新闻，但仍须保留日期、来源和限制。历史记录由调用方保存；Skill 不负责调度、自动记忆或发布。可选的结构化交接见 [账号上下文说明](skills/x-post-writer/references/account-context.md)。

直接调用写作入口，需要时再补资料：

```text
使用 $x-post-writer，围绕我给的话题，结合我的关注点和立场，选择值得表达的内容。由你判断适合新发还是加入已有讨论，再给中文文案，按内容需要决定是否配图。需要了解当前讨论或核验事实时，用 $ai-tech-topic-scout。只出草稿，不发布。
```

只想看选题时：

```text
使用 $ai-tech-topic-scout，找最近 48 小时最多 5 个 AI/科技选题，说明发生了什么、为什么值得写、建议角度、来源日期和关键限制。区分真实观察到的讨论与可能引发讨论的判断。
```

前一步交付 `opc-topic-pack/v1` 信息包，保留事件标识、来源、事实、限制和时效。后一步复用当前信息包，不重做整轮搜索；缺证据或关键消息过期时只补查相关部分。无法访问的数据保持未知，不编造新闻、热度、测试体验或爆款概率。公开网页研究不要求 X 登录、额外模型 API 或你的私有项目；无法查看 X 时也不会声称已经核验 X 热议。

需要新闻发现时默认扫描最近 48 小时，最多推荐 5 个选题。写作默认交付一个最值得采用的动作，按内容选择新发、回复或引用；用户指定形式或要求多条时照做。直接观点写作不必扫描新闻。数量是上限，宁缺毋滥；正常无新消息与访问失败分别报告。草稿保留实际使用的来源、必要署名、合适格式和长度检查结果。可选校验脚本使用 `twitter-text` 处理中文、Emoji、链接和线程编号，不把普通字数当作 X 长度。

这两个编辑类 Skill 的 0.2 版增加独立的受众筛选：官方、真实、近期，不等于普通读者值得看，必须有来源支持的具体看点。活动日期不能当成所有功能的发布日期；是否完成看约定范围，而不是搜索次数，未完成的必需检查不能推进成功扫描记录。可选长度脚本增加 JSON 标准输入，无需临时草稿文件，但仍须遵守运行环境权限；校验结果必须对应最终交付的原文。

后续配置周期任务时，传入账号上下文，让 Skill 先选要表达的内容，再按需补查、写作。新闻发现另传时区、窗口和预算；有保存需求时传明确目录。信息包可在对话中交接，不必落盘；保存时使用准确的运行 ID，并区分“看过、写过、实际发布过”。Skill 本身不是调度器，也不会因为被定时调用就获得发帖权限。

## 验证与辅助脚本

`evals/` 里有真实提示词、失败条件和评分标准，用来验证 Skill 是否会编造数据、混淆指标、过度外推或给出含糊结论。它不是空目录。

编辑类 Skill 自带局部 `scripts/`，分别检查信息包交接和 X 加权长度。X 校验器使用局部锁定的 npm 依赖；仓库根目录仍然不需要 npm 应用，也没有绑定某个抓取器。安装与测试命令见 [evals/README.md](evals/README.md)。结构检查和样例测试不等于涨粉效果验证。

## 产品与 SEO 研究模式和项目上下文

`seo-idea-finder` 和 `solo-business-evaluator` 默认采用这套选型条件：一个人做得出且维护得动、主要靠 SEO 获客且不依赖持续人工营销、所处方向有**已实测的真实搜索需求与自然流量池**（先查竞品自然流量和代表词搜索量，再深挖数据底座）、至少能支撑 **10 万个有独立价值的页面**、现有产品有具体可改善的缺口。页面容量要有去重后的数据/内容与不同用户任务支撑，不把同义词或参数组合算成规模，也不把大公开数据库、小 Sitemap 或无流量竞品当成有搜索需求；同时核算目标规模下的生成、更新、服务成本和维护工时。10 万页是选型要求，不是首发数量或排名保证；用户或明确项目上下文可以覆盖默认条件。

- `product-opportunity-finder` 从当前痛点、变通做法、请求、变化、发布、Issue 或采用记录开始。X、Hacker News、GitHub、Reddit、Product Hunt、Indie Hackers、V2EX、Linux.do 和目标用户社区是发现渠道，不是市场成立的证明。
- 通用产品候选必须让目标用户听得懂、完成真实工作流、通过功能等价竞品检查、说清第一批用户从哪里来，并且符合开发者约束。冷门不等于机会。
- 现有竞品不是自动否决。有产品已经做了某项功能时，只能否定这个功能差异点；细分人群、工作流、分发、信任、数据、服务、速度或经济模型仍可能形成真实切口。
- 研究成功项目时，要把产品本身的价值与社交或平台放大分开，把可复用方法与时机、既有受众、资本、专有资源和运气分开。最终产生的新机会还要重新查当前替代品，不能复制原产品。
- 两个入口 Skill 都把用户要求的数量当成交付目标。被淘汰、重复、含糊或只剩“继续研究”的项目不能占位；不够就继续挖，除非出现真实阻塞。

- 先根据已有条件选择一个主发现模式：现有网站扩张、已知人群/市场、开放式跨市场挖掘，或新词快攻。
- 每个候选都必须追溯到真实的第一方、站点、页面、查询、客户任务、SERP 或变化记录。X、社区、评论和站长故事只能提供线索，不能证明搜索需求或低竞争。
- 开放式挖掘从**已验证的搜索需求与流量池**出发，不先挑 10 万行冷门数据库再倒推需求。在将需求标为“未知”前，先按合规方式检查当前可用的数据源、已登录的浏览器工具（不做未授权登录）以及可访问的公开域名流量概览和免费关键词搜索量工具（不绕过验证码/付费墙，不自动抓取 Google）；没有付费平台时仍可使用公开网页证据，但必须区分大类头词与目标页长尾词、明确来源并让缺失指标保持未知，不能冒充完整的平台关键词研究，也不能凭记忆或摘要引用流量数字。
- 先用便宜的准入门槛淘汰弱候选，再做深入检查。直接竞品全是 `N/A`/极低流量且缺乏直接搜索量证据、或常规长青站点的搜索需求尚未量化的候选，不能占最终合格名额。进入昂贵验证前，要按用户、输入、处理过程、输出、工作流限制、所属生态和购买方式建立“产品功能指纹”，再去官方产品页面反查名字不同但实质相同的现有产品。
- 用户要求的 `N` 是完成目标。被淘汰、重复、需求与 SERP 都未知、只有“值得研究”的候选不能占位；不够就继续从真实数据里挖下一批。
- 只有用户硬性预算、数据源耗尽、缺少授权或必要数据确实无法访问时，才能以不足 `N` 结束，并且必须明确说明任务未完成，不能用弱候选补满。
- `quick`、`standard`、`deep` 只表示证据深度，不再强制 `4N` 候选池或任意的外部观察次数公式。公开网页模式会把决定性的竞品撞车检查提前；一个切入点已经失效就立即换下一个，不再为它写完整长报告，达到 `N` 个通过项后即停止常规挖掘。
- 默认汇报先讲具体产品和首选，不展示内部候选账本、查询计数或工具轨迹；只有用户要求尽调或可复核记录时才附加。
- 有竞品不是自动否决。如果竞品已经具备我们声称的功能，只否定这个差异点，再检查产品、细分人群、数据、工作流、分发、信任、服务、速度或经济模型是否仍有真实优势。只要对产品做了实质性改题，就必须重建功能指纹并重新反查竞品，不能沿用原题的结论。
- 一个实时链接不等于保存了当时的观察。关键证据需要记录观察时间、数据周期、市场/设备、提取方式、支持的结论与限制。
- 数字止损线必须说明依据：历史基线、样本/统计目标、实验成本与最低回报，或用户设定的目标；没有依据时先给校准周期或公式。

项目可以选择提供 `.agents/opportunity-research.md`，保存市场、语言、开发者能力、排除项和已批准数据源等稳定事实。它不是必需文件，也不会授予写文件、登录、购买、发消息或扩大研究范围的权限；除非用户明确要求，否则 Skill 不会创建或修改它。

## 核心原则

- 事实、第一方测量、第三方估算、站长自述和推断必须分开。
- 搜索量、趋势指数、SEO 难度、广告竞争、排名、站点流量和收入不是同一个指标。
- 同义词搜索量不能直接相加；同一运营者的多个域名要合并判断。
- 单次本地化 SERP 只能算带日期的样本，不能说成稳定的全国排名。
- 必须按功能指纹反查当前产品，不能把“搜不到自创名称”当成“没有同类产品”；功能撞车只否定这个切入点，不等于整个市场自动无效。
- 产品/SEO 研究中，只有用户要求数量的来源可追溯候选都通过准入门槛才算正常完成；如果遇到真实阻塞，必须把不足数量明确标为未完成，不能拿未知或淘汰项补位。
- 完整产品/SEO 研究要给出排序产品、第一选择、切入优势、投入和持续工作、风险与有依据的止损线。编辑选题则按数量上限精选，不凑数，也不强加产品商业论证或 SEO 检查。

## 开发验证

```bash
npx skills add . --list
jq -c . evals/cases.jsonl >/dev/null
jq -c . evals/routing.jsonl >/dev/null
```

系统 Skill/Plugin 校验器、行为评测门槛和公开发布前置条件见 [发布检查清单](docs/release-checklist.md)。更多方法依据见 [docs/research-basis.md](docs/research-basis.md)，组件版本见 [VERSIONS.md](VERSIONS.md)，贡献规则见 [CONTRIBUTING.md](CONTRIBUTING.md)。
