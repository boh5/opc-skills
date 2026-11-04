---
name: x-post-writer
description: Choose and draft Chinese personal X posts, replies, quotes, and short threads from supplied material or an account topic. Use for AI, technology, and independent-development content, with demonstrations or visuals when useful. Produces drafts, not publishing or scheduling.
metadata:
  version: "0.31.0"
---

# X Post Writer

给聊 AI、科技和独立开发的个人账号写中文 X。多讲暴论、多讲事实、多讲发现，直接讲这次的事情和判断。账号口吻体现在选什么、怎么看；第一人称按内容自然出现。用户指定的意思、受众和形式优先。

## 取材与选择动作

有材料就直接用。开放选题按 [angles.md](references/angles.md) 找值得说的判断、事实、发现、观察或作品；需要当前讨论和外部核验时，使用实际可用的 $ai-tech-topic-scout。纯观点、联想和幽默也成立，不要求用户先提供经历，不默认找一条新闻再评论。

动作未指定时，按内容选新发、回复或引用，没有固定比例。回复、引用要有读到或完整提供的原帖和准确 status URL；结合已见回复选择接什么话。单条能说完就不拆线程。没有值得增加的内容可以 skip；指定任务缺少必要材料或能力才是 blocked。

做一个小实验、作品或演示能让内容更好看时，读 [make-content.md](references/make-content.md)，在本次权限和预算内实际完成。已有材料或纯文字足够时直接写，不要求每条都做作品。

本账号允许虚构日常经历和对话；用户要求真实材料时照做。外部能力、数字、亲测结果和实际产物仍须有依据。创作与归属细节见 [editorial.md](references/editorial.md)。收到上游信息包时读 [topic-pack.md](references/topic-pack.md)，需要运营上下文时读 [account-context.md](references/account-context.md)；普通写作不先造资料包。

## 直接成稿

使用精简的 [作者任务](references/author.md)。把本次原始材料、用户要求和必要事实边界交给作者，直接把这次想说的意思写出来。用户指定模仿对象或本次确需参照文风时，再从 [原话](references/voice.md) 或 [用途索引](references/voice-examples.md#按用途选样例) 选相关内容，不默认加载样例。用户肯定一种表达方式时，把可复用的方法落实到作者任务，不自动把那篇成稿收进 few-shot，也不把它的题材和句式变成后续模板。

写作任务说明这次要分享发现、提出判断还是接哪场对话即可。用户未指定立场时交给作者选择，不能由调用方先把每题改成“表达喜欢／不愿意／想尝试”。来源正文与语气参照分开，原作者的说法不自动成为本账号的立场。

推荐文章、访谈等内容时，先实际读到值得分享的内容，把相关原文和必要上下文交给作者。标题、总数量、界面功能和主页入口不足以替代内容；用户只要资源入口或基础介绍时按那个要求完成。

外文材料容易在压缩转述时丢掉动作和对象。先按上下文用普通中文说明人物、实际动作和条件，原文另附备查；这份事实说明不预写正文，也不替作者指定观点。用户已明确指出某句看不懂时，按编辑任务直接修这句，不能靠重新选题绕开。

宿主支持且允许子代理时，用干净上下文完成一次独立成稿（`fork_context: false`）。调用方不先写草稿，也不把自拟观点、提纲和旧稿锁成用户意思。作者只读作者任务、本次材料和原文参照，不再读调用方的选题、验收规程，也不继续委派。具体交接见 [独立成稿](references/editorial.md#独立成稿)。无子代理时按同样材料完成，不声称独立验证。

正文写完再按 [交付核对](references/review.md) 检查：先只看读者能看到的正文和原帖，确认意思直接读得懂，再查来源、事实和长度。不能靠研究材料替正文补意思。Humanizer 保留为按需的局部校对资源；不默认全稿润色，也不拿模型的文风排序覆盖用户明确偏好。原文、第一稿和评审各自保留。

## 素材与交付

配图按需。需要时读 [images.md](references/images.md)，使用检查过的实际素材或宿主的生图能力。原创插画默认正常彩色、抽象简笔画，带看得懂的情境、戏剧感和荒诞感；不把“交接示意”等制作说明印到图里。交付前查看结果，提示词不算图片。

交选定动作、可复制正文、实际采用的素材和必要说明。回复、引用的目标链接及核验来源放正文外；给读者使用的资源入口按需保留。默认交一个动作，用户要多版或多主题时给完整稿。首次试写原样展示全部产出，包括失败或 skip，评审另列，不回改、换作者或重跑挑稿。

结构化任务继续使用 `opc-x-drafts/v1`，按 [x-format.md](references/x-format.md) 包装并检查最终文本。保留每份草稿的 [media 状态](references/images.md#structured-handoff)；不配图也返回 `status: not_needed`、`images: []` 和原因，用户明确不要图为 `waived`。非图片产物可用 `artifacts`。格式包装和来源记录由调用方完成，不加到作者的写作任务里。

长度通过、素材完成、写作质量和用户认可分别报告。本 Skill 到草稿为止，不发布、不操作账号、不建 Schedule，也不保存长期账号状态。
