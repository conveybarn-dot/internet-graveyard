![赛博墓场](assets/banner.png)

# 🪦 赛博墓场 · Internet Graveyard

🌐 在线体验：https://conveybarn-dot.github.io/internet-graveyard/

> 这里安葬着那些曾经红极一时、如今只剩回忆的互联网产品。
> 每一座墓，都是一段中国互联网史。

> *A graveyard for dead internet products — mostly Chinese, each with a tombstone: birth and death dates, cause of death, and an original epitaph.*

## 这是什么

赛博墓场是一座中文互联网产品墓场：收录已经停止服务、品牌退役或公司破产的互联网产品，每一个都有一块“墓碑”——生卒日期、死因和一句原创墓志铭。

目前共安葬 **36** 个产品，以中国产品为主（人人网、虾米音乐、熊猫直播、摩拜单车……），另有几位外国“客死他乡”的嘉宾（Google Reader、Vine、Google+……）。

每座墓还分进了四个**墓区**（按死因）、立了三种**碑级**（按分量），有**生平时间线**、核实过的**遗言**、**陪葬品**和**转世**去向；墓场里还能**上香献花**、查**忌日日历**、开**死亡证明**、看**阴间排行榜**和**阴间日报**、逛**墓园地图**。

v1.2.0 又添了新玩法：守墓人**老钟**会讲墓的故事；半夜可以**夜游**墓场；能给产品**招魂**（看它如果活到 2026）；能看**验尸报告**和**阳间对照**（活着的对手）；**遗物陈列馆**收着全部陪葬品，**时光机**能瞻仰产品旧官网；扫墓攒**成就**；**转世图谱**画出前世今生；清明、中元和忌日周年有**节日特别版**；还能给任意产品现编一块玩笑**墓碑**；`export --html` 能生成一个自包含的**深色墓园网页**，双击就能打开。

*What it is: a Chinese-language graveyard for dead internet products. Each grave has birth/death dates, a cause of death, and an original epitaph. 36 products so far, mostly Chinese, plus a few famous global ones. Graves are grouped into four zones by cause of death, graded into three tombstone tiers, and each has a verified timeline, last words, relics, and a reincarnation where one exists. You can also burn incense, check the death-anniversary calendar, issue a death certificate, and read the daily underworld briefing.*

## 怎么逛墓场

### 命令行（推荐）

零依赖，只需 Python 3.10+：

```bash
python graveyard.py list                    # 列出全部 36 座墓
python graveyard.py list --category 音乐     # 只看音乐类
python graveyard.py list --year 2019        # 只看 2019 年去世的
python graveyard.py list --zone 他杀         # 只看“他杀区”的墓
python graveyard.py list --tier 烈士碑       # 只看烈士碑
python graveyard.py search 虾米             # 搜索“虾米”
python graveyard.py show 虾米音乐           # 看一座墓的完整生平
python graveyard.py random                  # 随机挖开一座墓
python graveyard.py today                   # 今日忌日（见下）
python graveyard.py stats                   # 统计：墓区、碑级、分类、卒年
python graveyard.py worship 虾米音乐        # 上香 +1（只记本地）
python graveyard.py flower 虾米音乐         # 献花 +1（只记本地）
python graveyard.py top                     # 香火排行榜
python graveyard.py calendar                # 本月忌日日历
python graveyard.py calendar --month 2      # 2 月忌日日历
python graveyard.py certificate 虾米音乐    # 开一张死亡证明
python graveyard.py rankings                # 阴间排行榜
python graveyard.py daily                   # 阴间日报
python graveyard.py map                     # 墓园地图
python graveyard.py export                  # 生成 Markdown 墓场页（docs/graveyard.md）
python graveyard.py export --html           # 生成自包含 HTML 墓园页（docs/graveyard.html）
python graveyard.py keeper                  # 守墓人老钟讲一座墓的故事
python graveyard.py night                   # 夜游模式：月夜墓场 + 三则虚构氛围彩蛋
python graveyard.py summon 虾米音乐         # 招魂：它如果活到 2026（纯属虚构）
python graveyard.py autopsy "Google Reader" # 验尸报告
python graveyard.py relics                  # 遗物陈列馆
python graveyard.py achievements            # 扫墓成就（只记本地）
python graveyard.py lineage                 # 转世图谱
python graveyard.py tombstone --name 某App --born 2019 --died 2026 --cause 死于内卷
python graveyard.py --help                  # 中文帮助
```

### 直接看数据

墓志数据都在 [`data/graves.json`](data/graves.json) 里，一个产品一条记录，字段见下文。示例墓场页见 [`docs/sample-graveyard.md`](docs/sample-graveyard.md)。

*How to browse: use the Chinese CLI above (Python 3.10+, no dependencies), or read `data/graves.json` directly. A sample graveyard page is in `docs/sample-graveyard.md`.*

## 墓区与碑级

每座墓按死因分进一个墓区，按分量立一种碑。墓区是编辑判断，拿不准的见各条目的 `zone_note`。

| 墓区 | 含义 | 座数 |
|---|---|---|
| 寿终正寝 | 活够了年头，自然落幕（如 MSN 中国、雅虎通） | 5 |
| 他杀 | 被收购后雪藏，或被政策、对手终结（如虾米音乐、快播） | 18 |
| 自杀 | 死于自己的坏决策（如开心网、ofo） | 12 |
| 夭折 | 不满 1 岁就没了（如聊天宝） | 1 |

| 碑级 | 含义 | 座数 |
|---|---|---|
| 烈士碑 | 改变过行业，值得立碑纪念（如 Google Reader、快播、虾米音乐、摩拜单车） | 8 |
| 普通碑 | 来过，红过，走了 | 25 |
| 衣冠冢 | 什么都没留下，连遗物都找不着（如多米音乐、ofo、好好学习） | 3 |

```bash
python graveyard.py list --zone 他杀
python graveyard.py list --tier 烈士碑
python graveyard.py stats   # 也会按墓区、碑级分别计数
```

*Zones by cause of death: natural end (5), killed by others (18), self-inflicted (12), died before age 1 (1). Tiers: martyr monuments (8), ordinary tombstones (25), empty tombs with nothing left (3). Zone assignments are editorial judgments; ambiguous ones carry a `zone_note`.*

## 完整生平：show

`show` 能看到一座墓的全部：墓碑、**生平时间线**、**遗言**、**陪葬品**、**转世**和香火数。

```bash
python graveyard.py show 虾米音乐
python graveyard.py show 摩拜单车   # 前世今生：摩拜单车 → 美团单车
```

- **生平时间线**：每座墓 3–4 个核实过的日期点——出生 / 巅峰 / 转折 / 死亡（个别有“身后”“告别”）。36 座墓全有。
- **遗言**：只收真实公告原话。目前 11 座墓有遗言，例如虾米音乐“我们始终相信音乐的力量。”、快播“从此刻起，以前的‘快播模式’全面终结。”、熊猫直播“最后，不说再见，因为熊猫精神一直在。”没核实原话的墓，遗言留空，绝不编造。
- **陪葬品**：产品真正留下的东西。29 座墓有陪葬品，例如千千静听留下的用户自制皮肤、Google Reader 留下的 RSS 生态、虾米留下的 30 首歌告别歌单。
- **转世**：产品真正以另一种身份活下去的才写。12 座墓有转世，例如土豆网 → 优酷、千千静听 → 百度音乐、天天动听 → 阿里星球、Picasa → Google 相册。Vine 的“灵魂活在 TikTok 里”只是比喻，不算转世，没写。

*A grave's full life: `show` prints the tombstone, a verified timeline (birth / peak / turning point / death), last words (only real announcement quotes — 11 graves have them), relics left behind (29 graves), and a genuine reincarnation (12 graves, e.g. Mobike → Meituan Bike). Unverified fields are left blank, never invented.*

## 上香 / 献花

```bash
python graveyard.py worship 虾米音乐   # 上香 +1
python graveyard.py flower 虾米音乐    # 献花 +1
python graveyard.py top                # 香火排行榜
```

香火数**只存在本地**，默认 `~/.internet-graveyard/incense.json`，绝不写进 `data/graves.json`，仓库数据保持干净。想换位置：设环境变量 `GRAVEYARD_INCENSE_FILE`（测试也用它）。

```bash
GRAVEYARD_INCENSE_FILE=/tmp/my-incense.json python graveyard.py worship 虾米音乐
```

*Burn incense / offer flowers: counts are stored only locally (default `~/.internet-graveyard/incense.json`, overridable with `GRAVEYARD_INCENSE_FILE`) and never written into the repo data.*

## 今日忌日

每天都有产品在历史上忌日。

“今日忌日”就是：**卒于今天这个月日的产品，不限年份**。比如 2 月 5 日是虾米音乐的忌日，7 月 1 日是 Google Reader 的忌日。

```bash
python graveyard.py today
```

每天来墓场转一圈，看看历史上的今天谁离开了我们——这是本项目每天的钩子。只有确切卒日（写到日）才算忌日，约到月份的不算。

*Today in history: `today` lists products that died on this month-day in any year — e.g. Xiami Music on Feb 5, Google Reader on Jul 1. Only exact death dates count.*

## 忌日日历

```bash
python graveyard.py calendar            # 本月
python graveyard.py calendar --month 2  # 2 月：悟空问答（3 日）、虾米音乐（5 日）、米聊（19 日）、多米音乐（28 日）
```

按月画一张日历，标出每天的忌日（`*` 号），下面列出当月全部忌日。同样，只有确切卒日才上榜。

*A monthly calendar marking each day a product died on that date.*

## 死亡证明

```bash
python graveyard.py certificate 虾米音乐
python graveyard.py certificate 摩拜单车 --out docs/cert-mobike.md  # 写成 Markdown
```

一纸正式又好笑的死亡证明：兹证明某某于某日逝世，享年几岁，死因如何，墓区碑级，末尾提醒“请勿再向其发送验证码”。

*A formal, funny death certificate in Chinese; `--out` writes it as Markdown.*

## 阴间排行榜

```bash
python graveyard.py rankings
```

四张榜：**最短命**（聊天宝不满 1 岁居首）、**最长寿**（雅虎通 20 岁居首）、**香火最旺**（按本地上香献花数）、**死因分区之最**（他杀区 18 座墓最多）。

*Rankings: shortest-lived, longest-lived, most worshipped, and the biggest zone by cause of death.*

## 阴间日报

```bash
python graveyard.py daily
python graveyard.py daily --out docs/daily-2026-11-29.md  # 写成 Markdown
```

每天一份 Markdown 简报：**今日忌日** + **最近入土**（最近 5 个，按卒日倒序）+ **香火排行前 5** + **今日宜忌**（一句原创幽默，每天轮换）。

*A daily Markdown briefing: today's death anniversaries, the 5 most recently buried, the top 5 by incense, and one original humorous "do / don't" line that rotates daily.*

## 墓园地图

```bash
python graveyard.py map
```

一张 ASCII 墓园地图：四个墓区的位置和每区墓数、名单。`export` 生成的 Markdown 墓场页里也包含这张地图。

*An ASCII map of the graveyard with the four zones and grave counts per zone; also included in the exported page.*

## 守墓人老钟

墓场的守墓人叫**老钟**，守墓第三十年，话不多，但每座墓的故事他都记得。

```bash
python graveyard.py keeper
```

老钟先跟你打个招呼（问候语按日期轮换），再随机讲一座墓：墓志铭、它一生里最值得说的一段、再加一句老钟自己的点评。清明、中元那天来，老钟有节日特别版的开场白。

*The Keeper is Lao Zhong, the graveyard's keeper for thirty years. `keeper` greets you, then tells one random grave's story: its epitaph, one highlight from its timeline, and a comment in his own voice. He has special greetings on Qingming and Ghost Festival.*

## 夜游模式

半夜睡不着，可以来墓场夜游：月亮、萤火虫、三座碑前摇曳的烛火，再加三则夜遇。

```bash
python graveyard.py night
```

三则夜遇（比如碑前多了一朵不知谁放的花、烛火晃了三下）全部标着**氛围彩蛋 / 虚构**，开头就写明“今晚墓场什么也没真的发生”。夜游一次，记一次夜游成就。

*Night tour: an ASCII moonlit graveyard and three atmospheric encounters, all clearly labeled as fictional ambience — nothing really happened.*

## 招魂：它如果活到 2026

```bash
python graveyard.py summon 虾米音乐
```

16 座墓有招魂剧本：一句原创想象——如果它活到 2026 会怎样。每次输出开头都印着大字：**以下纯属虚构，如有雷同，纯属巧合**。没有剧本的墓会直说没有，不现编。

*Summoning: for 16 graves, one original fictional line imagining the product alive in 2026 — always headed with a big "pure fiction" label. Graves without a script say so.*

## 阳间对照与时光机

`show` 现在多出两行：

- **扎心对照**：活着的对手是谁。36 座墓都有在世的对照产品，例如虾米音乐的对照是网易云音乐——只写“至今仍在运营”这类可核实的状态。
- **遗体瞻仰（时光机）**：产品旧官网在 web.archive.org 上的快照链接。35 座墓有链接，每条都在写进数据前用 curl 实测返回 HTTP 200；Google Reader 找不到可用的快照，就省略了，没编。

```bash
python graveyard.py show 虾米音乐
```

*Each grave now shows its living rival (36/36, only verifiable "still operating" facts) and, where available, a Wayback Machine snapshot of its old homepage (35/36, each verified HTTP 200 before inclusion; Google Reader has none and is omitted).*

## 验尸报告

```bash
python graveyard.py autopsy "Google Reader"
python graveyard.py autopsy ofo小黄车
```

一纸正式又好笑的验尸单：**致命伤**（已核实的死因）、**抢救记录**（真实抢救过才写，例如 Google Reader 超 10 万人请愿、摩拜被美团 27 亿美元收购；没核实的就写“抢救记录不详”，绝不编）、**死亡时间**、**主治医师**（所属公司），最后是一句标明“个人意见”的验尸官结论。15 座墓有完整的验尸档案，其余的也能开——缺失项自动回退为“不详”。

*Autopsy report: fatal wound, rescue attempts (only verified ones — e.g. the 100,000-signature petition for Google Reader; otherwise "rescue record unknown"), time of death, and the "attending physician" (the company). 15 graves have full autopsy files; the command works for all 36.*

## 遗物陈列馆

```bash
python graveyard.py relics
```

全部 45 件陪葬品，按墓分组陈列，一次看完：千千静听的用户自制皮肤、虾米的 30 首歌告别歌单、快播的 QVOD 内核……

*The relic hall lists all 45 relics grouped by grave.*

## 扫墓成就

```bash
python graveyard.py achievements
```

扫墓攒称号，六项：**第一炷香**（第一次上香）、**初级守墓人**（访过 10 座墓）、**一区扫遍**（访完任意一个墓区）、**夭折区集齐**（访过聊天宝）、**夜游者**（夜游一次）、**全墓扫遍**（访完 36 座）。`show` / `worship` / `flower` / `night` 每次到访都记数。进度只存在本地（默认 `~/.internet-graveyard/incense.json`，可用 `GRAVEYARD_STATE_FILE` 换位置），不进墓场数据。

*Six visit achievements, tracked only locally: first incense, 10 graves visited, one whole zone, the infant-death grave, one night tour, all 36 graves.*

## 转世图谱

```bash
python graveyard.py lineage
```

12 条已核实的转世链接，画成 ASCII 图谱；`export` 生成的 Markdown 页里还有同一张图的 Mermaid 流程图。

*The reincarnation graph: 12 verified links as ASCII, plus a Mermaid flowchart in the exported Markdown page.*

## 节日特别版

清明节、中元节和忌日周年，`daily` 和 `keeper` 会出特别版：

| 节日 | 覆盖年份 | 日期 |
|---|---|---|
| 清明节 | 2026–2028 | 2026-04-05、2027-04-05、2028-04-04 |
| 中元节（农历七月十五） | 2026–2028 | 2026-08-27、2027-08-16、2028-09-03 |

其他年份没有特别版（会正常输出，不报错）。忌日周年不限年份：那天是某座墓的忌日，`daily` 会报“今年是某某去世 N 周年”（例如 2026 年 2 月 5 日：今年是虾米音乐去世 5 周年）。

*Festival editions for Qingming and Ghost Festival (explicit tables cover 2026–2028; other years fall back to the normal edition) and death anniversaries ("this year marks the Nth anniversary").*

## 墓碑 DIY（玩笑）

```bash
python graveyard.py tombstone --name 某App --born 2019 --died 2026 --cause 死于内卷
```

给任意产品现编一块玩笑墓碑——哪怕它还活着。每次输出都印着**玩笑而已，诅咒无效，请勿当真**，墓志铭由模板按名字自动生成。DIY 的碑**绝不进** `data/graves.json`。

*A joke tombstone for any product you name, even living ones — always labeled as a joke, never added to the data.*

## HTML 墓园页

```bash
python graveyard.py export --html
```

生成 `docs/graveyard.html`：一个**自包含**的静态页面——所有样式和脚本都内联，**除评论系统外不依赖任何 CDN，离线能打开，手机上也能看**。双击 `docs/graveyard.html` 即可打开。

页面是一座可以走进去逛的**沉浸式夜游墓园**：分层视差星空（银河带、星云、流星）+ 发光的月亮 + 草地上飘动的萤火虫，四个墓区（寿终正寝 / 他杀 / 自杀 / 夭折）是四座带颜色的草地山丘，36 座墓碑立在山丘上，烈士碑更高大还带金边和常亮烛光；顶部是**今日忌日讣告条**和守墓人老钟每天换一句的招呼；**墓园鸟瞰图**一眼看清四个区，点一块区域直接走到那座山丘；**墓区筛选**是吸顶毛玻璃控制条里的药丸按钮，**年份筛选**（2011–2024）一点就能看某年走的墓；**搜索框**可实时搜产品名，命中的墓碑会发光；点任意一座墓碑，墓碑亮起烛光，底部滑出一张详情卷轴（墓志铭、生卒年、死因、扎心对照、时光机、竖向生长的时间线、遗言、陪葬品、转世和招魂），卷轴里可以上一座、下一座连续逛，还能**上香**（次数记在本地浏览器里，刷新还在），点**生成分享卡**能画一张墓志铭卡片图下载保存，卷轴底部有**祭拜留言**；**扫墓成就**会记下你逛过的墓（已扫 X/36 座，集齐有徽章）；**忌日日历**标出每个月哪天是谁的忌日，点日期能看当天忌日的墓；**墓志铭生成器**能给任意产品现编一块玩笑墓碑；右下角能**找老钟聊聊**（答案都取自墓场数据）；0 点到 5 点打开是**午夜场**，流星更多，还会随机飘出一句真实遗言；清明、中元当天自动换**节日皮肤**（白花、纸钱飘落）。页面底部还有**墓园留言墙**。评论用 giscus（GitHub Discussions 驱动），需要在仓库开启 Discussions 并填好配置里的三个 ID 才能用，未配置时留言区只显示一行提示。墓碑滚到哪亮到哪，动效都支持减弱动效偏好。36 座墓一座不少。页面里唯一的外部链接是时光机 Wayback 链接和 giscus 评论脚本。

*An HTML graveyard page (`export --html`, default `docs/graveyard.html`): fully self-contained — all CSS/JS inline, no CDN except the comment system, opens offline by double-clicking, mobile-friendly. An immersive night graveyard you can walk through: a layered parallax starfield (Milky Way band, nebulae, shooting stars) with a glowing moon and fireflies drifting over the grass; the four zones (natural death / murdered / suicide / died young) are four grassy mounds in different colours, with 36 tombstones standing on them — martyr stones taller with a gold rim and an ever-burning candle. A today-in-history notice strip and a daily greeting from the Keeper (Old Zhong) sit at the top; a bird's-eye overview map shows all four zones at a glance and jumps you to a mound; zone filters live in a sticky frosted-glass bar, and year filters (2011–2024) show who died in a given year; live search makes matching stones glow; tapping any tombstone lights its candle and slides up a detail scroll (epitaph, dates, cause of death, living rival, Wayback snapshot, a vertical growing timeline, last words, relics, reincarnation, and the clearly-labelled fictional summoning), with prev/next navigation, a local-only incense offering that persists across reloads, a share-card generator (draws a downloadable epitaph card on canvas), and per-grave comments. A visit tracker shows your progress (X/36 graves) with six badges to collect; a death-anniversary calendar marks each month's anniversaries; an epitaph generator writes a joke tombstone for any product; a chat button lets you ask the Keeper questions (all answers come from the graveyard data); visiting between midnight and 5 a.m. turns on a midnight mode with more shooting stars and floating verified last words; Qingming and Zhongyuan festivals switch on a seasonal skin (falling white flowers / paper money). A general comment wall sits at the bottom. Comments run on giscus (GitHub Discussions); the repo needs Discussions enabled and the three IDs filled in the in-page config to work — until then the comment areas show a friendly placeholder. Stones light up as you scroll to them, and all motion respects reduced-motion settings. All 36 graves included; the only external links are the Wayback snapshots and the giscus comment script.*

## 如何添一座墓

欢迎添墓！请按以下格式往 `data/graves.json` 的 `graves` 数组里加一条：

```json
{
  "id": "example",
  "name": "示例产品",
  "name_en": "Example",
  "category": "社交",
  "company": "示例公司",
  "born": "2010-01-01",
  "died": "2020-01-01",
  "age_years": 10,
  "cause_of_death": "一句话说明死因。",
  "epitaph": "一句原创的中文墓志铭。",
  "zone": "他杀",
  "tier": "普通碑",
  "timeline": [
    {"date": "2010-01-01", "label": "出生", "text": "上线"},
    {"date": "2020-01-01", "label": "死亡", "text": "停止服务"}
  ],
  "notable": ["一两件值得记住的事"],
  "sources": ["https://来源链接1", "https://来源链接2"]
}
```

可选字段：`last_words`（真实公告原话）、`relics`（真实遗物）、`reincarnated_as`（真实转世）、`zone_note`（墓区拿不准时说明）、`rival`（在世的对手 + 一句事实短评）、`autopsy`（只写核实的抢救记录）、`wayback`（实测返回 HTTP 200 的 web.archive.org 快照链接）、`what_if`（一句原创虚构想象，输出时必打“纯属虚构”标签）。

规则：

1. **必须是真的死了**：服务已停止、品牌已退役或公司已破产清算。还活着的、只传闻要死的，一律不收；拿不准就别加。
2. **日期必须核实**：生卒日期要对照维基百科、官方公告或新闻报道；只知年份或月份时，写 `YYYY-MM` 或约数，并在 `date_note` 里说明，同时加 `"approximate": true`。
3. **“卒日”取最有代表性的公开日期**：服务停止日、品牌退役日或破产清算受理日，并在 `date_note` 里写清楚这个日期是什么意思（例如“摩拜品牌退役日，App 于 2020 年 12 月 14 日停止服务”）。
4. **墓志铭必须原创**：自己写的中文，一句，幽默、怀旧都可以；只调侃产品与公司，不嘲笑真实的人。
5. **时间线、遗言、陪葬品、转世只写可核实的**：时间线每个点都要有公开来源；遗言必须是真实公告原话，找不到原话就留空；陪葬品、转世也只写真实的。宁可留空，不编故事。
6. **墓区、碑级必须填**：`zone` 从寿终正寝 / 他杀 / 自杀 / 夭折里选，`tier` 从烈士碑 / 普通碑 / 衣冠冢里选；拿不准的写 `zone_note` 说明。
7. 加完后跑一遍测试：`python -m unittest discover -s tests -v`。

*How to add a grave: append one entry to `data/graves.json` in the format above. Only truly dead products, verified dates (mark approximations), original epitaphs, and run the tests after. Timelines, last words, relics, and reincarnations must be verifiable — leave them blank rather than inventing them. `zone` and `tier` are required.*

## 数据诚实说明

- 每条记录的生卒日期都已对照维基百科、官方公告或新闻报道核实，来源附在每条的 `sources` 字段里。
- 拿不准的日期已标 `"approximate": true`，并在 `date_note` 里写明约到什么程度、取的是哪个公开日期。本版有约数的条目：千千静听（生年约 2002 年夏）、虾米音乐（约 2008 年上线）、多米音乐（约 2009 年成立）、ofo（约 2019 年 12 月停摆）、乐视手机（约 2017 年 11 月离场）、Google Wave（卒日约 2012 年 4 月 30 日）、好好学习（约 2017 年上线）。
- 有些产品的“死”不是一天的事（例如土豆网并入优酷、PPS 被百度收购、摩拜品牌退役）：我们取最有代表性的公开日期，并在 `date_note` 里说清楚。
- **时间线只写可核实的事实**：36 座墓全有 3–4 个点，日期来自生卒、事迹或已核实的官宣日（如 Google Reader 2013-03-13 宣布关闭、Vine 2016-10-27 宣布停用、企鹅电竞 2022-04-07 发布退市公告）。年、月精度的点按该精度理解，不冒充确切日期。
- **遗言只收真实公告原话**：11 座墓有遗言（虾米音乐、天天动听、熊猫直播、企鹅电竞、米聊、快播、悟空问答、网易博客、Google Reader、Vine、Google+）。其余 25 座墓没有遗言，不是因为忘了写，是因为没找到可核实的临终原话——例如人人网、ofo、开心网、多米音乐都没有留下能逐字核对的告别原文。
- **陪葬品 29 座墓有，转世 12 座墓有**：都是真实可查的遗留物或延续（例如摩拜单车 → 美团单车）。Vine 没写转世：它的“灵魂活在 TikTok 里”只是比喻，不是真正的延续。
- **墓区、碑级是编辑判断，不是事实**：分类标准见上文，拿不准的 5 座墓（人人网、雅虎中国、悟空问答、多米音乐、Inbox by Gmail）在 `zone_note` 里写明了两可之处。不同意可以提 Issue 讨论。
- **阳间对照只写活着的对手**：36 座墓都有对照，只写“至今仍在运营”这类可核实的状态，不编数据、不编排名。
- **验尸报告的抢救记录只写核实的**：15 座墓有完整验尸档案；其余墓的抢救记录写“抢救记录不详”。验尸官结论是原创幽默，标明了“个人意见”，不是事实。
- **时光机链接逐条实测过**：35 条 web.archive.org 快照在写进数据前都用 curl 测过，返回 HTTP 200 才收录，快照年份落在产品存活期内；Google Reader 找不到可用快照，已省略。
- **虚构内容一律标明**：招魂剧本（16 座墓）和夜游的三则夜遇都是原创虚构，输出时必带“纯属虚构”或“氛围彩蛋 / 虚构”标签；墓碑 DIY 每次都印“玩笑而已，诅咒无效，请勿当真”，且绝不进数据文件。
- **节日日期已核对**：清明节（2026-04-05、2027-04-05、2028-04-04）和中元节（2026-08-27、2027-08-16、2028-09-03）对照了公开日历，代码里只覆盖 2026–2028 年，其他年份无特别版。
- 墓志铭全部为原创中文写作，未抄袭任何现有墓志铭或网络段子；“今日宜忌”也为原创幽默。
- 本项目会错也会过时：发现日期有误，欢迎提 Issue 或 PR 指正，附上来源链接。

*Data honesty: every date was checked against Wikipedia, official announcements, or news reports (sources on each entry). Uncertain dates are marked `approximate` with an explanation. For mergers and brand retirements, the most representative public date is used and explained. Timelines contain only verifiable facts (36/36 graves). Last words are real announcement quotes only (11 graves); the other 25 have none because no verifiable farewell text was found — not invented. Relics (29) and reincarnations (12) are real and checkable. Zones and tiers are editorial judgments, with ambiguous cases explained in `zone_note`. Epitaphs are original writing.*

## 和 Killed by Google 有什么不一样

英文世界有个著名的 [Killed by Google](https://killedbygoogle.com/)，只收录 Google 一家公司的死产品。

赛博墓场不一样：

| | Killed by Google | 赛博墓场 |
|---|---|---|
| 范围 | 只收 Google 的产品 | 全网产品，**以中国互联网产品为主** |
| 语言 | 英文 | **中文** |
| 写法 | 客观讣告 | **墓志铭文学**：每座墓一句原创墓志铭 |
| 每日钩子 | 按时间线浏览 | **今日忌日**：每天一个忌日提醒 |
| 墓场玩法 | 无 | **墓区 / 碑级 / 上香 / 忌日日历 / 死亡证明 / 阴间日报** |

不是复制，是另一座墓场、另一种写法。

*Comparison: Killed by Google covers only Google's products, in English, as obituaries. This graveyard covers mainly Chinese internet products, in Chinese, with original epitaph literature — different content, not a copy.*

## 数据字段说明

| 字段 | 说明 |
|---|---|
| `id` | 唯一标识，小写英文 |
| `name` / `name_en` | 中文名 / 英文名 |
| `category` | 社交 / 音乐 / 视频 / 直播 / 出行 / 手机 / 工具 / 问答 / 博客 / 通讯 |
| `company` | 所属公司 |
| `born` / `died` | 生日 / 卒日，`YYYY-MM-DD` 或 `YYYY-MM` |
| `age_years` | 享年（足岁） |
| `cause_of_death` | 一句话死因 |
| `epitaph` | 一句原创墓志铭 |
| `zone` | 墓区：寿终正寝 / 他杀 / 自杀 / 夭折 |
| `tier` | 碑级：烈士碑 / 普通碑 / 衣冠冢 |
| `zone_note` | 墓区拿不准时的说明（可选） |
| `timeline` | 生平时间线：`date` + `label`（出生/巅峰/转折/死亡/身后/告别）+ `text`，只写可核实的 |
| `last_words` | 遗言：真实公告原话（可选，未核实留空） |
| `relics` | 陪葬品：真实遗留物列表（可选） |
| `reincarnated_as` | 转世：真实延续成的产品（可选） |
| `rival` | 阳间对照：在世的竞争产品名 + 一句事实短评（`name` + `note`），只写可核实的状态 |
| `what_if` | 招魂剧本：一句原创虚构想象（它如果活到 2026），输出时必打“纯属虚构”标签 |
| `autopsy` | 验尸档案：`fatal_wound`（致命伤）、`rescue`（已核实的抢救记录）、`doctor`（主治医师）、`verdict`（验尸官结论，个人意见） |
| `wayback` | 时光机：web.archive.org 上旧官网快照的链接，写进数据前逐条实测返回 HTTP 200 |
| `notable` | 1–2 件值得记住的事 |
| `sources` | 1–2 个真实来源链接 |
| `approximate` / `date_note` | 约数标记 / 日期说明（可选） |

*Fields: see the table above; `born`/`died` are `YYYY-MM-DD` or `YYYY-MM`, `approximate` marks uncertain dates. New in v1.1.0: `zone`, `tier`, `timeline`, `last_words`, `relics`, `reincarnated_as`. New in v1.2.0: `rival`, `what_if`, `autopsy`, `wayback`.*

## 许可证

MIT 许可证，见 [LICENSE](LICENSE)。

*License: MIT.*
