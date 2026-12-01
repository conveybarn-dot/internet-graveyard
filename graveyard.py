#!/usr/bin/env python3
"""赛博墓场 · Internet Graveyard — CLI（第三版：守墓人/夜游/招魂/验尸/成就/转世图谱/节日版/墓碑 DIY/HTML 导出）。

仅使用 Python 标准库，零依赖。
上香/献花/扫墓成就计数只存在本地（默认 ~/.internet-graveyard/incense.json，
可用环境变量 GRAVEYARD_STATE_FILE 或 GRAVEYARD_INCENSE_FILE 改位置），
绝不写进 data/graves.json。
"""

from __future__ import annotations

import argparse
import calendar as _calendar
import html as _html
import json
import os
import random as _random
import sys
from collections import Counter
from datetime import date
from pathlib import Path

DATA_PATH = Path(__file__).resolve().parent / "data" / "graves.json"
TODAY = date.today()

ZONES = ["寿终正寝", "他杀", "自杀", "夭折"]
ZONE_DESC = {
    "寿终正寝": "寿终正寝：活够了年头，自然落幕",
    "他杀": "他杀：被收购后雪藏，或被政策、对手终结",
    "自杀": "自杀：死于自己的坏决策",
    "夭折": "夭折：不满 1 岁就没了",
}
TIERS = ["烈士碑", "普通碑", "衣冠冢"]
TIER_DESC = {
    "烈士碑": "烈士碑：改变过行业，值得立碑纪念",
    "普通碑": "普通碑：来过，红过，走了",
    "衣冠冢": "衣冠冢：什么都没留下，连遗物都找不着",
}
TIMELINE_LABELS = {"出生", "巅峰", "转折", "死亡", "身后", "告别"}

# 阴间日报「今日宜忌」：原创幽默，按日期轮换。
DAILY_TABOOS = [
    "宜：给老产品上柱香；忌：立 flag 说“这个产品肯定不会死”。",
    "宜：导出你的聊天记录和歌单；忌：把押金当存款，把会员当传家宝。",
    "宜：怀念 RSS 时代；忌：给新产品写墓志铭——它还活着呢。",
    "宜：翻一翻十年前的相册；忌：在停服公告下面问“什么时候恢复”。",
    "宜：给还在世的产品充个会员；忌：同时开三个同类 App，迟早要死两个。",
    "宜：学一学烈士碑的死法；忌：学一学自杀区的死法。",
    "宜：把今天的忌日讲给朋友听；忌：说“爷青回”，爷一般回不来。",
]

# ---------------------------------------------------------------- 守墓人

KEEPER_NAME = "老钟"
KEEPER_GREETINGS = [
    "来啦？墓场刚打扫过，碑都擦亮了，随便看，别客气。",
    "夜里风大，香自己点，碑自己读，我老钟就在门口坐着。",
    "又来一个活人。别急，慢慢逛，墓场里的故事比活人的多。",
    "今天碑上的字格外清楚，是个适合听故事的日子。",
    "进来吧，脚步轻一点——不是怕吵醒它们，是怕吵醒你自己的回忆。",
    "守墓第三十年，我发现一个规律：人来看墓，都是来看自己的青春。",
]
KEEPER_ZONE_COMMENTS = {
    "他杀": "这座是他杀。守墓这些年我看明白了：被别人杀死的，死前往往还挺体面。",
    "自杀": "这座是自杀。唉，自己作的死，碑都立得比别人沉一点。",
    "寿终正寝": "这座是寿终正寝。能活到寿终正寝的，都是有福气的，墓场里不多。",
    "夭折": "这座是夭折。来得快，去得也快，香要多上两柱。",
}
KEEPER_FESTIVAL_GREETINGS = {
    "清明节": "清明到了，墓场今天最忙，也最热闹。香多备一柱，话少说一句，都是体面人。",
    "中元节": "中元节，鬼门大开——别怕，今晚开的是墓场的大门，不是你家的大门。",
}

# ---------------------------------------------------------------- 夜游

NIGHT_ENCOUNTERS = [
    "一朵新鲜的花，不知被谁放在了「{name}」的碑前。没有脚步声，没有人影。",
    "风里飘来一句墓志铭，像是「{name}」在复读碑上的那行字：{quote}",
    "「{name}」碑前的烛火晃了三下，又自己稳住了。",
    "萤火虫在「{name}」的碑顶上停了一会儿，像在读碑文。",
    "远处传来一声轻响，像是「{name}」的时间线被人轻轻翻了一页。",
    "月光正好落在「{name}」的墓志铭上，那行字今晚看起来格外清楚。",
    "一只猫从「{name}」的碑后绕出来，看了你一眼，又慢悠悠地走了。",
    "「{name}」的碑前多了一枚硬币，正面朝上，像是有人刚许过愿。",
]

# ---------------------------------------------------------------- 节日

# 清明节（节气，公历 4 月 4 日或 5 日）：已核对 2026-2028 年。
QINGMING_DATES = {2026: (4, 5), 2027: (4, 5), 2028: (4, 4)}
# 中元节（农历七月十五）：已核对 2026-2028 年对应的公历日期。
ZHONGYUAN_DATES = {2026: (8, 27), 2027: (8, 16), 2028: (9, 3)}
FESTIVAL_YEARS = "2026-2028"


def festival_on(day: date) -> str | None:
    """某一天是不是清明节 / 中元节（只覆盖 2026-2028 年，其余年份返回 None）。"""
    if QINGMING_DATES.get(day.year) == (day.month, day.day):
        return "清明节"
    if ZHONGYUAN_DATES.get(day.year) == (day.month, day.day):
        return "中元节"
    return None


def death_anniversaries_on(graves: list[dict], day: date) -> list[tuple[dict, int]]:
    """某一天是哪些墓的忌日周年：[(墓， 周年数）]，只算确切卒日。"""
    result = []
    for grave in graves:
        if len(grave["died"]) != 10:
            continue
        d = parse_date(grave["died"])
        if d.month == day.month and d.day == day.day and day.year > d.year:
            result.append((grave, day.year - d.year))
    result.sort(key=lambda item: item[0]["died"])
    return result


# ---------------------------------------------------------------- 墓碑 DIY

TOMBSTONE_TEMPLATES = [
    "它来过，红过一阵，如今碑立在这里，路过的人都说：哦，是{name}啊。",
    "{name}这一生，教会我们一件事：再红的产品，也怕人不再回来。",
    "这里埋着{name}。它曾经以为自己不会死，墓场里每一座碑都这么以为过。",
    "{name}走了，留下一句没说完的话，和一群还在等更新的用户。",
    "生于想象，卒于现实——{name}的故事，墓场里每天都在重演。",
]
TOMBSTONE_JOKE_DISCLAIMER = "玩笑而已，诅咒无效，请勿当真"


def parse_date(text: str) -> date:
    """解析 YYYY-MM-DD / YYYY-MM / YYYY 三种写法，缺失部分补 1 日。"""
    parts = text.split("-")
    year = int(parts[0])
    month = int(parts[1]) if len(parts) > 1 else 1
    day = int(parts[2]) if len(parts) > 2 else 1
    return date(year, month, day)


def load_graves() -> list[dict]:
    with open(DATA_PATH, encoding="utf-8") as fh:
        data = json.load(fh)
    return data["graves"]


def fmt_date(text: str, approximate: bool = False) -> str:
    """只有缺失日/月的日期（YYYY-MM）才标“约”；确切日期不标。"""
    prefix = "约 " if len(text) < 10 else ""
    return prefix + text


def age_text(years: int) -> str:
    return "不满 1 岁" if years == 0 else f"{years} 岁"


def tombstone(grave: dict) -> str:
    """一座墓的墓碑文本。"""
    approx = bool(grave.get("approximate"))
    lines = [
        "🪦 " + grave["name"] + f"（{grave['name_en']}）",
        f"   生于 {fmt_date(grave['born'], approx)} ｜ 卒于 {fmt_date(grave['died'], approx)} ｜ 享年 {age_text(grave['age_years'])}",
        f"   分类：{grave['category']} ｜ 东家：{grave['company']}",
        f"   墓区：{grave.get('zone', '？')} ｜ 碑级：{grave.get('tier', '？')}",
        f"   死因：{grave['cause_of_death']}",
        f"   墓志铭：{grave['epitaph']}",
    ]
    if grave.get("date_note"):
        lines.append(f"   备注：{grave['date_note']}")
    if grave.get("zone_note"):
        lines.append(f"   墓区备注：{grave['zone_note']}")
    return "\n".join(lines)


def show_grave(grave: dict) -> str:
    """一座墓的完整生平：墓碑 + 时间线 + 遗言 + 陪葬品 + 转世 + 对照 + 时光机 + 香火。"""
    lines = [tombstone(grave), ""]
    counts = load_incense()
    incense = counts["incense"].get(grave["id"], 0)
    flowers = counts["flowers"].get(grave["id"], 0)
    if incense or flowers:
        lines.append(f"🕯️ 香火：上香 {incense} 柱 ｜ 献花 {flowers} 朵")
        lines.append("")
    timeline = grave.get("timeline") or []
    if timeline:
        lines.append("📜 生平时间线：")
        for point in timeline:
            lines.append(f"   {fmt_date(point['date'])}〔{point['label']}〕{point['text']}")
        lines.append("")
    if grave.get("last_words"):
        lines.append(f"💬 遗言：{grave['last_words']}")
        lines.append("")
    if grave.get("relics"):
        lines.append("⚰️ 陪葬品：")
        for relic in grave["relics"]:
            lines.append(f"   · {relic}")
        lines.append("")
    if grave.get("reincarnated_as"):
        lines.append(f"🔄 前世今生：{grave['name']} → {grave['reincarnated_as']}")
        lines.append("")
    if grave.get("rival"):
        rival = grave["rival"]
        lines.append(f"💔 扎心对照：活着的对手是 {rival['name']} —— {rival['note']}")
        lines.append("")
    if grave.get("wayback"):
        lines.append(f"🕰️ 遗体瞻仰（时光机）：{grave['wayback']}")
        lines.append("")
    if grave.get("what_if"):
        lines.append(f"🔮 招魂：想看它如果活到 2026 会怎样？运行 summon {grave['name']}")
        lines.append("")
    return "\n".join(lines).rstrip("\n")


def find_grave(graves: list[dict], query: str) -> dict | None:
    """按 id / 中文名 / 英文名精确匹配，找不到再试唯一子串匹配。"""
    q = query.strip()
    q_lower = q.lower()
    for grave in graves:
        if q == grave["id"] or q == grave["name"] or q_lower == grave["name_en"].lower():
            return grave
    matches = [g for g in graves
               if q in g["name"] or q_lower in g["name_en"].lower()]
    if len(matches) == 1:
        return matches[0]
    return None


def find_grave_or_report(graves: list[dict], query: str) -> dict | None:
    grave = find_grave(graves, query)
    if grave is not None:
        return grave
    matches = [g for g in graves
               if query in g["name"] or query.lower() in g["name_en"].lower()]
    if matches:
        names = "、".join(g["name"] for g in matches)
        print(f"“{query}”有多个匹配：{names}。请写全名字。")
    else:
        print(f"墓场里没有叫“{query}”的产品。是不是还没死？活着的我们不收。")
    return None


# ---------------------------------------------------------------- 本地状态：上香 / 献花 / 扫墓 / 夜游

def state_path() -> Path:
    override = os.environ.get("GRAVEYARD_STATE_FILE") or os.environ.get("GRAVEYARD_INCENSE_FILE")
    if override:
        return Path(override)
    return Path.home() / ".internet-graveyard" / "incense.json"


def load_incense() -> dict:
    """本地状态：上香、献花、扫墓到访、夜游次数。缺失字段补默认值，坏文件返回空状态。"""
    path = state_path()
    if not path.exists():
        return {"incense": {}, "flowers": {}, "visits": {}, "nights": 0}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return {
            "incense": dict(data.get("incense", {})),
            "flowers": dict(data.get("flowers", {})),
            "visits": dict(data.get("visits", {})),
            "nights": int(data.get("nights", 0)),
        }
    except (json.JSONDecodeError, OSError, ValueError, TypeError):
        return {"incense": {}, "flowers": {}, "visits": {}, "nights": 0}


def save_incense(data: dict) -> None:
    path = state_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")


def record_visit(grave_id: str) -> None:
    """记一次扫墓到访（show / worship / flower / night 都会记）。"""
    data = load_incense()
    data["visits"][grave_id] = data["visits"].get(grave_id, 0) + 1
    save_incense(data)


def record_night(grave_ids: list[str]) -> None:
    """记一次夜游，并把夜遇里提到的墓也记为到访。"""
    data = load_incense()
    data["nights"] = data.get("nights", 0) + 1
    for grave_id in grave_ids:
        data["visits"][grave_id] = data["visits"].get(grave_id, 0) + 1
    save_incense(data)


def worship_counts(grave_id: str) -> tuple[int, int]:
    data = load_incense()
    return data["incense"].get(grave_id, 0), data["flowers"].get(grave_id, 0)


def total_worship(grave_id: str) -> int:
    incense, flowers = worship_counts(grave_id)
    return incense + flowers


def ranked_worship(graves: list[dict]) -> list[tuple[dict, int, int, int]]:
    """按香火总数倒序：(墓， 香总数， 上香， 献花）。"""
    ranked = []
    for grave in graves:
        incense, flowers = worship_counts(grave["id"])
        total = incense + flowers
        if total > 0:
            ranked.append((grave, total, incense, flowers))
    ranked.sort(key=lambda item: (-item[1], -item[2], item[0]["name"]))
    return ranked


# ---------------------------------------------------------------- 守墓人 / 夜游 / 招魂 / 验尸 / 成就 / 转世

def keeper_text(grave: dict, day: date | None = None) -> str:
    """守墓人讲一座墓的故事：问候 + 墓志铭 + 一个时间线亮点 + 守墓人点评。"""
    day = day or TODAY
    festival = festival_on(day)
    if festival and festival in KEEPER_FESTIVAL_GREETINGS:
        greeting = KEEPER_FESTIVAL_GREETINGS[festival]
    else:
        greeting = KEEPER_GREETINGS[day.toordinal() % len(KEEPER_GREETINGS)]
    timeline = grave.get("timeline") or []
    highlight = None
    for point in timeline:
        if point["label"] in ("巅峰", "转折", "告别"):
            highlight = point
            break
    if highlight is None and timeline:
        highlight = timeline[-1]
    comment = KEEPER_ZONE_COMMENTS.get(grave.get("zone", ""), "这座墓，我守了很久，故事都在碑上写着呢。")
    lines = [
        f"守墓人{KEEPER_NAME}：{greeting}",
        "",
        f"今晚给你讲讲「{grave['name']}」吧。",
        f"墓志铭上写着：{grave['epitaph']}",
    ]
    if highlight is not None:
        lines.append(f"它一生里最值得说的一段，是 {fmt_date(highlight['date'])}：{highlight['text']}。")
    lines += ["", f"{KEEPER_NAME}说：{comment}"]
    if festival:
        lines.append(f"（今天是{festival}，墓场特别版。）")
    return "\n".join(lines)


def night_text(graves: list[dict], day: date | None = None) -> tuple[str, list[str]]:
    """夜游文本 + 夜遇里提到的墓 id（供记到访用）。三则夜遇均为虚构氛围彩蛋。"""
    day = day or TODAY
    picked = _random.sample(graves, 3)
    templates = _random.sample(NIGHT_ENCOUNTERS, 3)
    lines = [
        "🌕 墓场夜游",
        "",
        "        🌕",
        "    .  *  .   *  .",
        "  *   🪦  🪦  🪦   *",
        "    .  *  .   *  .",
        "   萤火虫三三两两地亮着，烛火在碑前轻轻晃。",
        "",
        "以下三则夜遇纯属氛围彩蛋、虚构想象，今晚墓场什么也没真的发生：",
        "",
    ]
    ids: list[str] = []
    for grave, template in zip(picked, templates):
        quote = grave.get("last_words") or grave["epitaph"]
        lines.append(f"  [氛围彩蛋/虚构] {template.format(name=grave['name'], quote=quote)}")
        ids.append(grave["id"])
    lines += ["", "夜游结束，天快亮了，守墓人老钟送你到门口。"]
    return "\n".join(lines), ids


def summon_text(grave: dict) -> str:
    """招魂：一句纯属虚构的 2026 年平行人生，带醒目标签。"""
    lines = [
        "以下纯属虚构，如有雷同，纯属巧合",
        "",
        f"🔮 招魂：{grave['name']} 如果活到 2026",
        "",
        grave["what_if"],
    ]
    return "\n".join(lines)


def autopsy_text(grave: dict) -> str:
    """验尸报告：致命伤与主治医师取自已核实的数据；抢救记录未核实则写不详，绝不编。"""
    autopsy = grave.get("autopsy") or {}
    fatal = autopsy.get("fatal_wound") or grave["cause_of_death"]
    rescue = autopsy.get("rescue") or "抢救记录不详"
    doctor = autopsy.get("doctor") or grave["company"]
    verdict = autopsy.get("verdict") or "死因见墓志铭，抢救记录不详，结论就是：别问了，问就是时代变的。"
    lines = [
        "验尸报告",
        "",
        f"死者：{grave['name']}（{grave['name_en']}）",
        f"死亡时间：{fmt_date(grave['died'])}",
        f"致命伤：{fatal}",
        f"抢救记录：{rescue}",
        f"主治医师：{doctor}",
        "",
        f"验尸官结论（个人意见）：{verdict}",
    ]
    return "\n".join(lines)


def achievement_status(state: dict, graves: list[dict]) -> list[dict]:
    """六项扫墓成就：标题、是否获得、进度文案。只读本地状态，不动墓场数据。"""
    visits = state.get("visits", {})
    visited = {gid for gid, count in visits.items() if count > 0}
    incense_total = sum(state.get("incense", {}).values())
    nights = state.get("nights", 0)
    by_id = {g["id"]: g for g in graves}
    zone_progress = []
    zone_full = False
    for zone in ZONES:
        members = [g for g in graves if g.get("zone") == zone]
        count = sum(1 for g in members if g["id"] in visited)
        zone_progress.append((zone, count, len(members)))
        if members and count == len(members):
            zone_full = True
    best_zone = max(zone_progress, key=lambda item: (item[1] / item[2] if item[2] else 0, item[1]))
    return [
        {"title": "第一炷香", "earned": incense_total >= 1,
         "progress": f"已上香 {incense_total} 柱"},
        {"title": "初级守墓人", "earned": len(visited) >= 10,
         "progress": f"已访 {len(visited)}/10 座墓"},
        {"title": "一区扫遍", "earned": zone_full,
         "progress": f"进度最好：{best_zone[0]}区 {best_zone[1]}/{best_zone[2]} 座"},
        {"title": "夭折区集齐", "earned": "liaotianbao" in visited,
         "progress": "聊天宝：" + ("已访" if "liaotianbao" in visited else "未访")},
        {"title": "夜游者", "earned": nights >= 1,
         "progress": f"已夜游 {nights} 次"},
        {"title": "全墓扫遍", "earned": len(visited) >= len(graves) and len(graves) > 0,
         "progress": f"已访 {len(visited)}/{len(graves)} 座墓"},
    ]


def lineage_pairs(graves: list[dict]) -> list[tuple[str, str]]:
    """已核实的转世链接：[(前世， 今生）]。"""
    return [(g["name"], g["reincarnated_as"]) for g in graves if g.get("reincarnated_as")]


def lineage_ascii(graves: list[dict]) -> str:
    pairs = lineage_pairs(graves)
    lines = ["转世图谱：前世今生", "", f"共 {len(pairs)} 条已核实的转世链接：", ""]
    for old, new in pairs:
        lines.append(f"  {old} → {new}")
    return "\n".join(lines)


def lineage_mermaid(graves: list[dict]) -> str:
    """转世图谱的 Mermaid 流程图（供 export 嵌入 Markdown）。"""
    pairs = lineage_pairs(graves)
    lines = ["flowchart TD"]
    for i, (old, new) in enumerate(pairs):
        lines.append(f'    a{i}["{old}"] --> b{i}["{new}"]')
    return "\n".join(lines)


def tombstone_diy_text(name: str, born: str | None, died: str | None, cause: str | None) -> str:
    """给任意产品现编一块玩笑墓碑：每次都印玩笑声明，绝不进 graves.json。"""
    born_text = born or "不详"
    died_text = died or "2026"
    cause_text = cause or "死因未明（玩笑碑，不考证）"
    index = sum(ord(ch) for ch in name) % len(TOMBSTONE_TEMPLATES)
    epitaph = TOMBSTONE_TEMPLATES[index].format(name=name)
    lines = [
        f"{TOMBSTONE_JOKE_DISCLAIMER}：这块碑是现编的玩笑，{name}就算还活着，也与本碑无关。",
        "",
        "  _______",
        " /       \\",
        f"|  {name}  |",
        f"| 生于 {born_text} ｜ 卒于 {died_text} |",
        f"| 死因：{cause_text} |",
        f"| 墓志铭：{epitaph} |",
        " \\_______/",
        "",
        f"{TOMBSTONE_JOKE_DISCLAIMER}。",
    ]
    return "\n".join(lines)


def cmd_list(args: argparse.Namespace) -> int:
    graves = load_graves()
    if args.category:
        graves = [g for g in graves if g["category"] == args.category]
    if args.year:
        graves = [g for g in graves if parse_date(g["died"]).year == args.year]
    if args.zone:
        graves = [g for g in graves if g.get("zone") == args.zone]
    if args.tier:
        graves = [g for g in graves if g.get("tier") == args.tier]
    if not graves:
        print("没有找到符合条件的墓。换个分类、年份、墓区或碑级试试。")
        return 0
    graves.sort(key=lambda g: g["died"])
    print(f"共 {len(graves)} 座墓（按卒年排序）：\n")
    for grave in graves:
        print(tombstone(grave))
        print()
    return 0


def cmd_search(args: argparse.Namespace) -> int:
    keyword = args.keyword
    graves = [
        g for g in load_graves()
        if keyword in g["name"] or keyword in g["name_en"].lower()
        or keyword.lower() in g["name_en"].lower()
        or keyword in g["company"] or keyword in g["category"]
        or keyword in g["cause_of_death"] or keyword in g["epitaph"]
        or keyword in g.get("zone", "") or keyword in g.get("tier", "")
    ]
    if not graves:
        print(f"没有找到与“{keyword}”有关的墓。")
        return 0
    print(f"找到 {len(graves)} 座墓：\n")
    for grave in graves:
        print(tombstone(grave))
        print()
    return 0


def cmd_show(args: argparse.Namespace) -> int:
    graves = load_graves()
    grave = find_grave_or_report(graves, args.name)
    if grave is None:
        return 1
    record_visit(grave["id"])
    print(show_grave(grave))
    return 0


def cmd_random(args: argparse.Namespace) -> int:
    grave = _random.choice(load_graves())
    print("今夜随机挖开的一座墓：\n")
    print(show_grave(grave))
    return 0


def cmd_today(args: argparse.Namespace) -> int:
    """今日忌日：卒于今天这个月日的产品（不限年份）。"""
    month, day = TODAY.month, TODAY.day
    graves = [
        g for g in load_graves()
        if len(g["died"]) == 10  # 只有确切卒日才算忌日，约到月份的不算
        and (d := parse_date(g["died"])) and d.month == month and d.day == day
    ]
    print(f"今日是 {TODAY:%Y 年 %m 月 %d 日}，今日忌日：")
    if not graves:
        print("今天没有产品忌日。墓场难得清静，去给别的墓上柱香吧。")
        return 0
    print(f"历史上的今天，有 {len(graves)} 个产品离开了我们：\n")
    for grave in graves:
        print(tombstone(grave))
        print()
    return 0


def cmd_stats(args: argparse.Namespace) -> int:
    graves = load_graves()
    by_category = Counter(g["category"] for g in graves)
    by_year = Counter(parse_date(g["died"]).year for g in graves)
    by_zone = Counter(g.get("zone", "？") for g in graves)
    by_tier = Counter(g.get("tier", "？") for g in graves)
    shortest = min(graves, key=lambda g: g["age_years"])
    longest = max(graves, key=lambda g: g["age_years"])
    worst_year, worst_count = by_year.most_common(1)[0]
    print(f"赛博墓场统计：共安葬 {len(graves)} 个产品。\n")
    print("按墓区（死因分区）：")
    for zone in ZONES:
        print(f"  {zone}：{by_zone.get(zone, 0)} 个")
    print("\n按碑级：")
    for tier in TIERS:
        print(f"  {tier}：{by_tier.get(tier, 0)} 个")
    print("\n按分类：")
    for category, count in by_category.most_common():
        print(f"  {category}：{count} 个")
    print("\n按卒年：")
    for year in sorted(by_year):
        print(f"  {year} 年：{by_year[year]} 个")
    print(f"\n最短命：{shortest['name']}（{age_text(shortest['age_years'])}，{shortest['born']}—{shortest['died']}）")
    print(f"最长寿：{longest['name']}（{age_text(longest['age_years'])}，{longest['born']}—{longest['died']}）")
    print(f"死亡最多的一年：{worst_year} 年，共 {worst_count} 个产品离世。")
    return 0


def cmd_worship(args: argparse.Namespace) -> int:
    graves = load_graves()
    grave = find_grave_or_report(graves, args.name)
    if grave is None:
        return 1
    data = load_incense()
    data["incense"][grave["id"]] = data["incense"].get(grave["id"], 0) + 1
    data["visits"][grave["id"]] = data["visits"].get(grave["id"], 0) + 1
    save_incense(data)
    total = data["incense"][grave["id"]]
    print(f"🕯️ 已为 {grave['name']} 上了一炷香（累计 {total} 柱）。")
    print(f"香火记在本地 {state_path()}，不进墓场数据。")
    return 0


def cmd_flower(args: argparse.Namespace) -> int:
    graves = load_graves()
    grave = find_grave_or_report(graves, args.name)
    if grave is None:
        return 1
    data = load_incense()
    data["flowers"][grave["id"]] = data["flowers"].get(grave["id"], 0) + 1
    data["visits"][grave["id"]] = data["visits"].get(grave["id"], 0) + 1
    save_incense(data)
    total = data["flowers"][grave["id"]]
    print(f"🌸 已为 {grave['name']} 献了一朵花（累计 {total} 朵）。")
    print(f"花数记在本地 {state_path()}，不进墓场数据。")
    return 0


def cmd_top(args: argparse.Namespace) -> int:
    graves = load_graves()
    ranked = ranked_worship(graves)
    print("🕯️ 香火排行榜：\n")
    if not ranked:
        print("还没有人上过香、献过花。墓场冷冷清清，快去给喜欢的产品上柱香吧：")
        print("  python graveyard.py worship 虾米音乐")
        return 0
    for i, (grave, total, incense, flowers) in enumerate(ranked, 1):
        print(f"  {i}. {grave['name']}：{total}（上香 {incense} 柱，献花 {flowers} 朵）")
    return 0


def death_anniversaries(graves: list[dict], month: int) -> list[tuple[int, dict]]:
    """某个月的忌日：(日， 墓）。只有确切卒日（YYYY-MM-DD）才算。"""
    result = []
    for grave in graves:
        if len(grave["died"]) != 10:
            continue
        d = parse_date(grave["died"])
        if d.month == month:
            result.append((d.day, grave))
    result.sort(key=lambda item: (item[0], item[1]["died"]))
    return result


def cmd_calendar(args: argparse.Namespace) -> int:
    month = args.month if args.month is not None else TODAY.month
    if not 1 <= month <= 12:
        print("月份不对：请输入 1–12。")
        return 1
    year = TODAY.year
    graves = load_graves()
    anniversaries = death_anniversaries(graves, month)
    marked = {day for day, _ in anniversaries}
    print(f"🗓️ 忌日日历：{year} 年 {month} 月（* 号那天有产品忌日）\n")
    print(" 日  一  二  三  四  五  六")
    for week in _calendar.monthcalendar(year, month):
        cells = []
        for day in week:
            if day == 0:
                cells.append("   ")
            elif day in marked:
                cells.append(f"{day:2d}*")
            else:
                cells.append(f"{day:2d} ")
        print(" ".join(cells))
    print()
    if not anniversaries:
        print(f"{month} 月没有产品忌日。这个月，墓场放假。")
        return 0
    print(f"{month} 月共有 {len(anniversaries)} 个忌日：")
    for day, grave in anniversaries:
        d = parse_date(grave["died"])
        print(f"  {month} 月 {day} 日 · {grave['name']}（享年 {age_text(grave['age_years'])}，{d.year} 年卒）")
    return 0


def certificate_text(grave: dict) -> str:
    lines = [
        "死亡证明",
        "",
        "兹证明：",
        "",
        f"  {grave['name']}（{grave['name_en']}），{grave['company']} 旗下产品，",
        f"  生于 {fmt_date(grave['born'])}，于 {fmt_date(grave['died'])} 逝世，享年 {age_text(grave['age_years'])}。",
        f"  死因：{grave['cause_of_death']}",
        f"  墓区：{grave.get('zone', '？')}；碑级：{grave.get('tier', '？')}。",
        f"  墓志铭：{grave['epitaph']}",
        "",
        "特此证明。该产品已确认死亡，请勿再向其发送验证码。",
        "",
        "  赛博墓场管理处（盖章）",
        f"  {TODAY:%Y 年 %m 月 %d 日}",
    ]
    return "\n".join(lines)


def certificate_markdown(grave: dict) -> str:
    lines = [
        "# 死亡证明",
        "",
        "兹证明：",
        "",
        f"**{grave['name']}**（{grave['name_en']}），{grave['company']} 旗下产品，",
        f"生于 {fmt_date(grave['born'])}，于 {fmt_date(grave['died'])} 逝世，享年 {age_text(grave['age_years'])}。",
        "",
        f"- 死因：{grave['cause_of_death']}",
        f"- 墓区：{grave.get('zone', '？')}；碑级：{grave.get('tier', '？')}",
        f"- 墓志铭：{grave['epitaph']}",
    ]
    if grave.get("last_words"):
        lines.append(f"- 遗言：{grave['last_words']}")
    if grave.get("reincarnated_as"):
        lines.append(f"- 前世今生：{grave['name']} → {grave['reincarnated_as']}")
    lines += [
        "",
        "特此证明。该产品已确认死亡，请勿再向其发送验证码。",
        "",
        "赛博墓场管理处（盖章）",
        "",
        f"{TODAY:%Y 年 %m 月 %d 日}",
    ]
    return "\n".join(lines)


def cmd_certificate(args: argparse.Namespace) -> int:
    graves = load_graves()
    grave = find_grave_or_report(graves, args.name)
    if grave is None:
        return 1
    if args.out:
        output = Path(args.out)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(certificate_markdown(grave), encoding="utf-8")
        print(f"死亡证明已写出：{output}")
        return 0
    print(certificate_text(grave))
    return 0


def cmd_rankings(args: argparse.Namespace) -> int:
    graves = load_graves()
    print("🏆 阴间排行榜：\n")
    shortest = sorted(graves, key=lambda g: (g["age_years"], g["died"]))[:5]
    print("最短命（英年早逝组）：")
    for i, grave in enumerate(shortest, 1):
        print(f"  {i}. {grave['name']}：{age_text(grave['age_years'])}（{grave['born']}—{grave['died']}）")
    print("\n最长寿（寿终正寝组）：")
    longest = sorted(graves, key=lambda g: (-g["age_years"], g["died"]))[:5]
    for i, grave in enumerate(longest, 1):
        print(f"  {i}. {grave['name']}：{age_text(grave['age_years'])}（{grave['born']}—{grave['died']}）")
    print("\n香火最旺（人气组）：")
    ranked = ranked_worship(graves)
    if not ranked:
        print("  暂无香火——还没有人上过香、献过花。")
    else:
        for i, (grave, total, incense, flowers) in enumerate(ranked[:5], 1):
            print(f"  {i}. {grave['name']}：{total}（上香 {incense} 柱，献花 {flowers} 朵）")
    print("\n死因分区之最：")
    by_zone = Counter(g.get("zone", "？") for g in graves)
    for zone, count in by_zone.most_common():
        print(f"  {zone}区：{count} 座墓")
    top_zone, top_count = by_zone.most_common(1)[0]
    print(f"  → 墓场里 {top_zone}的最多，共 {top_count} 座。")
    return 0


def daily_markdown(graves: list[dict], day: date | None = None) -> str:
    day = day or TODAY
    month, day_num = day.month, day.day
    today_graves = [
        g for g in graves
        if len(g["died"]) == 10 and (d := parse_date(g["died"]))
        and d.month == month and d.day == day_num
    ]
    recent = sorted(graves, key=lambda g: g["died"], reverse=True)[:5]
    ranked = ranked_worship(graves)[:5]
    taboo = DAILY_TABOOS[day.toordinal() % len(DAILY_TABOOS)]
    festival = festival_on(day)
    anniversaries = death_anniversaries_on(graves, day)
    lines = [
        f"# 📰 阴间日报 · {day:%Y 年 %m 月 %d 日}",
        "",
        "赛博墓场每日简报：今天谁忌日、最近谁入土、谁家香火最旺。",
        "",
    ]
    if festival == "清明节":
        lines += [
            "## 清明节特别版",
            "",
            "今天是清明节，墓场一年里最忙的一天：香多备一柱，话少说一句，都是体面人。",
            "",
        ]
    elif festival == "中元节":
        lines += [
            "## 中元节特别版",
            "",
            "今天是中元节，传说中鬼门大开的日子——别怕，今晚开的是墓场的大门，不是你家的大门。",
            "",
        ]
    if anniversaries:
        lines += ["## 忌日周年", ""]
        for grave, years in anniversaries:
            lines.append(f"- 今年是{grave['name']}去世{years}周年（{grave['died']} 卒，享年 {age_text(grave['age_years'])}）。")
        lines.append("")
    lines += ["## 今日忌日", ""]
    if today_graves:
        for grave in today_graves:
            lines.append(f"- {grave['name']}（{grave['name_en']}）：{grave['born']}—{grave['died']}，"
                         f"享年 {age_text(grave['age_years'])}。{grave['epitaph']}")
    else:
        lines.append("今天没有产品忌日。墓场难得清静。")
    lines += ["", "## 最近入土", ""]
    for grave in recent:
        lines.append(f"- {grave['name']}：卒于 {grave['died']}，享年 {age_text(grave['age_years'])}，"
                     f"墓区 {grave.get('zone', '？')}，碑级 {grave.get('tier', '？')}。")
    lines += ["", "## 香火排行前 5", ""]
    if ranked:
        for i, (grave, total, incense, flowers) in enumerate(ranked, 1):
            lines.append(f"{i}. {grave['name']}：{total}（上香 {incense} 柱，献花 {flowers} 朵）")
    else:
        lines.append("暂无香火——还没有人上过香、献过花。")
    lines += ["", "## 今日宜忌", "", taboo, ""]
    return "\n".join(lines)


def cmd_daily(args: argparse.Namespace) -> int:
    graves = load_graves()
    text = daily_markdown(graves)
    if args.out:
        output = Path(args.out)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(text, encoding="utf-8")
        print(f"阴间日报已写出：{output}")
        return 0
    print(text)
    return 0


def render_map(graves: list[dict]) -> str:
    """墓园地图：四个墓区 + 每区墓数与名单。"""
    by_zone: dict[str, list[dict]] = {zone: [] for zone in ZONES}
    for grave in graves:
        by_zone.setdefault(grave.get("zone", "？"), []).append(grave)
    lines = [
        "墓园地图",
        "",
        "                    北",
        "              +----------+",
        "              | 寿终正寝区 |",
        "              +-----+----+",
        "        +-----------+-----------+",
        "   +----+----+ +----+----+ +----+----+",
        "   |  他杀区  | |  自杀区  | |  夭折区  |",
        "   +----+----+ +----+----+ +----+----+",
        "        +-----------+-----------+",
        "              +-----+-----+",
        "              |  入口 ^  |",
        "              +-----------+",
        "",
        f"共 {len(graves)} 座墓，分四个墓区安葬：",
        "",
    ]
    for zone in ZONES:
        members = sorted(by_zone.get(zone, []), key=lambda g: g["died"])
        names = "、".join(g["name"] for g in members)
        lines.append(f"[{zone}区] {len(members)} 座 -- {ZONE_DESC[zone]}")
        lines.append(f"  {names}")
        lines.append("")
    return "\n".join(lines).rstrip("\n")


def cmd_map(args: argparse.Namespace) -> int:
    print(render_map(load_graves()))
    return 0


def render_markdown(graves: list[dict]) -> str:
    """把全部墓志渲染为 Markdown 墓场页。"""
    lines = [
        "# 🪦 赛博墓场",
        "",
        "这里安葬着那些曾经红极一时、如今只剩回忆的互联网产品。",
        "生卒日期均已对照公开资料核实，约数已标注“约”，来源见每座墓的数据文件。",
        "",
        f"共 {len(graves)} 座墓，最后更新：{TODAY:%Y-%m-%d}。",
        "",
        "## 墓区与碑级",
        "",
        "每座墓按死因分进四个墓区，按分量立三种碑：",
        "",
    ]
    by_zone = Counter(g.get("zone", "？") for g in graves)
    for zone in ZONES:
        lines.append(f"- **{zone}区**（{by_zone.get(zone, 0)} 座）：{ZONE_DESC[zone]}")
    by_tier = Counter(g.get("tier", "？") for g in graves)
    for tier in TIERS:
        lines.append(f"- **{tier}**（{by_tier.get(tier, 0)} 座）：{TIER_DESC[tier]}")
    lines += [
        "",
        "## 墓园地图",
        "",
        "```",
        render_map(graves),
        "```",
        "",
        "## 转世图谱",
        "",
        "以下转世链接均为已核实的真实延续（12 条）：",
        "",
        "```mermaid",
        lineage_mermaid(graves),
        "```",
        "",
        "```",
        lineage_ascii(graves),
        "```",
        "",
        "## 今日忌日",
        "",
        "每天来看看：历史上的今天，有哪些产品离开了我们。",
        "在命令行运行 `python graveyard.py today` 即可查看当天的忌日。",
        "",
        "## 墓志",
        "",
    ]
    for grave in sorted(graves, key=lambda g: g["died"]):
        approx = "（约）" if grave.get("approximate") else ""
        lines.append(f"### {grave['name']}（{grave['name_en']}）{approx}")
        lines.append("")
        lines.append(f"- 生卒：{grave['born']} — {grave['died']}，享年 {age_text(grave['age_years'])}")
        lines.append(f"- 分类：{grave['category']} ｜ 东家：{grave['company']}")
        lines.append(f"- 墓区：{grave.get('zone', '？')} ｜ 碑级：{grave.get('tier', '？')}")
        lines.append(f"- 死因：{grave['cause_of_death']}")
        lines.append(f"- 墓志铭：{grave['epitaph']}")
        if grave.get("date_note"):
            lines.append(f"- 备注：{grave['date_note']}")
        if grave.get("zone_note"):
            lines.append(f"- 墓区备注：{grave['zone_note']}")
        if grave.get("timeline"):
            lines.append("- 生平时间线：")
            for point in grave["timeline"]:
                lines.append(f"  - {point['date']}〔{point['label']}〕{point['text']}")
        if grave.get("last_words"):
            lines.append(f"- 遗言：{grave['last_words']}")
        if grave.get("relics"):
            lines.append("- 陪葬品：" + "；".join(grave["relics"]))
        if grave.get("reincarnated_as"):
            lines.append(f"- 前世今生：{grave['name']} → {grave['reincarnated_as']}")
        if grave.get("rival"):
            lines.append(f"- 扎心对照：活着的对手是 {grave['rival']['name']} —— {grave['rival']['note']}")
        if grave.get("wayback"):
            lines.append(f"- 遗体瞻仰（时光机）：{grave['wayback']}")
        if grave.get("notable"):
            lines.append("- 事迹：" + "；".join(grave["notable"]))
        lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("数据来源：`data/graves.json`，每条均附来源链接。")
    lines.append("想添一座墓？见 README 的“如何添一座墓”。")
    return "\n".join(lines)


def cmd_keeper(args: argparse.Namespace) -> int:
    grave = _random.choice(load_graves())
    print(keeper_text(grave))
    return 0


def cmd_night(args: argparse.Namespace) -> int:
    graves = load_graves()
    text, ids = night_text(graves)
    record_night(ids)
    print(text)
    return 0


def cmd_summon(args: argparse.Namespace) -> int:
    graves = load_graves()
    grave = find_grave_or_report(graves, args.name)
    if grave is None:
        return 1
    if not grave.get("what_if"):
        print(f"「{grave['name']}」没有招魂剧本：没给它编过 2026 年的平行人生。")
        return 0
    print(summon_text(grave))
    return 0


def cmd_autopsy(args: argparse.Namespace) -> int:
    graves = load_graves()
    grave = find_grave_or_report(graves, args.name)
    if grave is None:
        return 1
    print(autopsy_text(grave))
    return 0


def cmd_relics(args: argparse.Namespace) -> int:
    graves = load_graves()
    with_relics = [g for g in graves if g.get("relics")]
    total = sum(len(g["relics"]) for g in with_relics)
    print(f"⚰️ 遗物陈列馆：共 {total} 件遗物，分藏于 {len(with_relics)} 座墓中。\n")
    for grave in sorted(with_relics, key=lambda g: g["died"]):
        print(f"「{grave['name']}」：")
        for relic in grave["relics"]:
            print(f"   · {relic}")
        print()
    return 0


def cmd_achievements(args: argparse.Namespace) -> int:
    graves = load_graves()
    state = load_incense()
    items = achievement_status(state, graves)
    earned = sum(1 for item in items if item["earned"])
    print(f"🏆 扫墓成就：已获得 {earned}/{len(items)} 项（只记本地 {state_path()}，不进墓场数据）。\n")
    for item in items:
        mark = "已获得" if item["earned"] else "未获得"
        print(f"  [{mark}] {item['title']} —— {item['progress']}")
    return 0


def cmd_lineage(args: argparse.Namespace) -> int:
    graves = load_graves()
    print(lineage_ascii(graves))
    print("\n同一张图谱的 Mermaid 流程图已写入导出的 Markdown 墓场页（见 export 的“转世图谱”一节）。")
    return 0


def cmd_tombstone(args: argparse.Namespace) -> int:
    print(tombstone_diy_text(args.name, args.born, args.died, args.cause))
    return 0


# ---------------------------------------------------------------- HTML 导出（自包含静态页）

HTML_CSS = """
* { box-sizing: border-box; }
:root {
  --night-0: #05070F;
  --paper: #EFE7D3;
  --paper-dim: #C9C2AE;
  --muted: #8E96AB;
  --amber: #E8B34B;
  --candle: #FFC978;
  --seal: #D05545;
  --serif: "Songti SC", "Noto Serif CJK SC", "STSong", serif;
  --sans: "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif;
}
html { scroll-behavior: smooth; }
body { margin: 0; background: var(--night-0); color: var(--paper); font-family: var(--sans); line-height: 1.7; overflow-x: hidden; }
button { font-family: inherit; }
:focus-visible { outline: 2px solid var(--amber); outline-offset: 2px; }
.sr-only { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }

/* ---------- 天空层：渐变夜空 + 星空画布 + 月亮 + 暗角 ---------- */
.backdrop { position: fixed; inset: 0; z-index: 0; background: linear-gradient(180deg, #0A1030 0%, #0C1434 30%, #0E1B30 52%, #0C241A 76%, #081A10 100%); pointer-events: none; }
#sky { position: fixed; inset: 0; z-index: 1; pointer-events: none; }
.moon { position: fixed; top: 54px; right: 6%; width: 96px; height: 96px; z-index: 1; border-radius: 50%; background: radial-gradient(circle at 38% 34%, #FFFBEF 0%, #F6EED6 42%, #E4D6B0 68%, #CDBD93 100%); box-shadow: 0 0 24px 6px rgba(246, 238, 214, .28), 0 0 90px 30px rgba(190, 200, 255, .14); pointer-events: none; }
.moon::before { content: ""; position: absolute; inset: 0; border-radius: 50%; background: radial-gradient(circle at 62% 58%, rgba(160, 145, 105, .5) 0 9%, transparent 10%), radial-gradient(circle at 30% 62%, rgba(160, 145, 105, .45) 0 7%, transparent 8%), radial-gradient(circle at 55% 28%, rgba(160, 145, 105, .4) 0 5%, transparent 6%); }
.moon::after { content: ""; position: absolute; inset: -70px; border-radius: 50%; background: radial-gradient(circle, rgba(246, 238, 214, .12) 0%, transparent 62%); }
.vignette { position: fixed; inset: 0; z-index: 3; pointer-events: none; background: radial-gradient(120% 90% at 50% 42%, transparent 55%, rgba(2, 4, 10, .55) 100%); }
header.masthead, .notice, .stats, .controls, #register, #empty, footer { position: relative; z-index: 4; }

/* ---------- 园门：标题、印章、守墓人 ---------- */
.masthead { max-width: 960px; margin: 0 auto; padding: 84px 20px 0; text-align: center; }
.masthead-top { display: flex; justify-content: center; align-items: flex-start; gap: 28px; }
.masthead h1 { font-family: var(--serif); font-size: 3.4rem; line-height: 1.15; margin: 0; letter-spacing: .14em; font-weight: 700; color: #F6EFDB; text-shadow: 0 0 32px rgba(246, 238, 214, .35), 0 2px 0 rgba(0, 0, 0, .45); }
.masthead .sub { font-family: var(--serif); font-size: 1.08rem; color: var(--paper-dim); margin: 14px 0 0; }
.keeper { font-family: var(--serif); font-size: .98rem; color: var(--amber); margin: 10px 0 0; }
.keeper::before { content: ""; display: inline-block; width: 8px; height: 8px; border-radius: 50%; background: var(--candle); box-shadow: 0 0 10px 2px rgba(255, 201, 120, .85); margin-right: 9px; vertical-align: 1px; animation: flicker 2.4s ease-in-out infinite; }
.seal { flex: none; width: 76px; height: 76px; border: 3px solid var(--seal); border-radius: 6px; color: var(--seal); display: flex; align-items: center; justify-content: center; font-family: var(--serif); font-size: 2.6rem; font-weight: 700; transform: rotate(-4deg); margin-top: 6px; animation: stamp .6s ease-out both; box-shadow: 0 0 26px rgba(208, 85, 69, .28); }
@keyframes stamp { from { opacity: 0; transform: rotate(-4deg) scale(1.18); } to { opacity: 1; transform: rotate(-4deg) scale(1); } }
@keyframes flicker { 0%, 100% { opacity: 1; } 45% { opacity: .5; } 60% { opacity: .92; } 75% { opacity: .62; } }

/* ---------- 今日忌日讣告条 + 统计 ---------- */
.notice { max-width: 720px; margin: 30px auto 0; padding: 0 20px; }
.today-banner { border: 1px solid rgba(232, 179, 75, .42); background: rgba(232, 179, 75, .08); border-radius: 12px; padding: 11px 18px; font-family: var(--serif); font-size: 1.06rem; margin: 0; text-align: center; box-shadow: inset 0 0 26px rgba(232, 179, 75, .1), 0 0 30px rgba(232, 179, 75, .08); }
.today-banner.anniversary { border-color: rgba(232, 179, 75, .65); background: rgba(232, 179, 75, .13); box-shadow: inset 0 0 30px rgba(232, 179, 75, .16), 0 0 40px rgba(232, 179, 75, .16); }
.stats { max-width: 720px; margin: 14px auto 0; padding: 0 20px; color: var(--muted); font-size: .92rem; text-align: center; }

/* ---------- 控制条：搜索 + 墓区筛选（吸顶毛玻璃） ---------- */
.controls { position: sticky; top: 0; z-index: 20; background: rgba(5, 7, 15, .78); backdrop-filter: blur(10px); -webkit-backdrop-filter: blur(10px); border-bottom: 1px solid rgba(255, 255, 255, .09); margin-top: 26px; padding: 12px 20px; }
.controls-inner { max-width: 1080px; margin: 0 auto; display: flex; gap: 10px 20px; flex-wrap: wrap; align-items: center; justify-content: center; }
.search-wrap { position: relative; flex: 1 1 260px; max-width: 400px; }
.search-wrap::before { content: ""; position: absolute; left: 16px; top: 50%; width: 11px; height: 11px; border: 2px solid var(--muted); border-radius: 50%; transform: translateY(-70%); pointer-events: none; }
.search-wrap::after { content: ""; position: absolute; left: 26px; top: 50%; width: 2px; height: 8px; background: var(--muted); transform: translateY(-10%) rotate(-45deg); pointer-events: none; }
#search { width: 100%; background: rgba(255, 255, 255, .06); border: 1px solid rgba(255, 255, 255, .16); border-radius: 999px; color: var(--paper); font-family: var(--serif); font-size: 1rem; padding: 10px 18px 10px 40px; outline: none; }
#search:focus { border-color: var(--amber); box-shadow: 0 0 0 3px rgba(232, 179, 75, .22); }
#search::placeholder { color: #7C8296; }
.filters { display: flex; gap: 4px; flex-wrap: wrap; }
.filter-btn { background: transparent; border: 1px solid transparent; border-radius: 999px; padding: 8px 14px; font-family: var(--serif); font-size: 1rem; color: var(--muted); cursor: pointer; }
.filter-btn .dot { display: inline-block; width: 8px; height: 8px; border-radius: 50%; background: var(--zc, var(--amber)); margin-right: 7px; vertical-align: 1px; box-shadow: 0 0 8px var(--zc, var(--amber)); }
.filter-btn:hover { color: var(--paper); }
.filter-btn.active { color: #0A0E1C; background: var(--amber); font-weight: 700; }
.filter-btn.active .dot { background: #0A0E1C; box-shadow: none; }
#result-count { color: var(--muted); font-size: .9rem; min-width: 0; }

/* ---------- 墓区山丘 ---------- */
#register { max-width: 1080px; margin: 0 auto; padding: 8px 20px 30px; }
.zone-plot { margin: 46px 0; border-radius: 26px; background: linear-gradient(180deg, rgba(23, 61, 38, .88), rgba(10, 31, 20, .94)); border: 1px solid rgba(255, 255, 255, .07); box-shadow: 0 24px 60px rgba(0, 0, 0, .5), inset 0 1px 0 rgba(255, 255, 255, .08); overflow: hidden; position: relative; scroll-margin-top: 96px; transition: opacity .3s ease, filter .3s ease; }
.zone-plot::before { content: ""; position: absolute; inset: 0 0 auto 0; height: 130px; background: radial-gradient(60% 100% at 50% 0%, rgba(190, 220, 255, .1), transparent 70%); pointer-events: none; }
.zone-plot::after { content: ""; position: absolute; left: 0; right: 0; bottom: 0; height: 26px; background: repeating-linear-gradient(90deg, transparent 0 14px, rgba(46, 110, 66, .55) 14px 15px, transparent 15px 27px); -webkit-mask-image: linear-gradient(180deg, transparent, #000); mask-image: linear-gradient(180deg, transparent, #000); pointer-events: none; }
.zone-plot.hide { display: none; }
.zone-head { padding: 26px 26px 0; display: flex; align-items: baseline; gap: 14px; flex-wrap: wrap; position: relative; }
.zone-head h2 { font-family: var(--serif); font-size: 1.7rem; margin: 0; color: var(--zc); text-shadow: 0 0 20px var(--zc); }
.zone-count { color: var(--muted); font-size: .95rem; }
.zone-flavor { font-family: var(--serif); color: var(--paper-dim); margin: 8px 26px 0; font-size: 1rem; position: relative; }
.stones { display: grid; grid-template-columns: repeat(auto-fill, minmax(104px, 1fr)); gap: 22px 14px; padding: 24px 22px 32px; perspective: 1100px; position: relative; }

/* ---------- 墓碑 ---------- */
.grave { margin: 0; opacity: 0; transform: translateY(26px) rotate(var(--tilt, 0deg)) translateZ(var(--z, 0px)); transition: opacity .6s ease, transform .6s ease; transition-delay: var(--d, 0ms); }
.grave.in { opacity: 1; transform: translateY(0) rotate(var(--tilt, 0deg)) translateZ(var(--z, 0px)); }
.grave.hide { display: none; }
.grave.dim { opacity: .2; filter: grayscale(.7) blur(.4px); }
.stone { -webkit-appearance: none; appearance: none; position: relative; width: 100%; min-height: 138px; border: 1px solid rgba(0, 0, 0, .35); border-radius: 46% 46% 8px 8px / 30% 30% 8px 8px; background: linear-gradient(180deg, #D8D2BE, #A9A28C 70%, #7E7767); color: #2A2418; padding: 20px 8px 12px; display: flex; flex-direction: column; align-items: center; justify-content: flex-start; gap: 2px; cursor: pointer; box-shadow: 0 10px 22px rgba(0, 0, 0, .55), inset 0 1px 0 rgba(255, 255, 255, .5); transition: transform .35s ease, box-shadow .35s ease, filter .35s ease; }
.stone::after { content: ""; position: absolute; left: 12%; right: 12%; bottom: -9px; height: 10px; background: radial-gradient(50% 100% at 50% 0, rgba(0, 0, 0, .55), transparent 70%); pointer-events: none; }
.stone:hover, .stone:focus-visible { transform: translateY(-10px) scale(1.05); box-shadow: 0 22px 34px rgba(0, 0, 0, .65), 0 0 34px rgba(255, 201, 120, .45), inset 0 1px 0 rgba(255, 255, 255, .6); }
.stone.open { outline: 2px solid var(--amber); outline-offset: 2px; box-shadow: 0 0 0 3px rgba(232, 179, 75, .45), 0 0 42px rgba(255, 201, 120, .55), inset 0 1px 0 rgba(255, 255, 255, .6); }
.stone.martyr { min-height: 164px; background: linear-gradient(180deg, #E9E2CC, #B8AF94 68%, #8A8271); box-shadow: 0 14px 30px rgba(0, 0, 0, .6), 0 0 0 1px rgba(232, 179, 75, .35), 0 0 26px rgba(232, 179, 75, .22), inset 0 1px 0 rgba(255, 255, 255, .55); }
.stone.cenotaph { border-style: dashed; opacity: .94; }
.stone .mark { display: block; width: 10px; height: 10px; margin: 0 auto 7px; }
.stone .mark.martyr { border-radius: 50%; background: var(--amber); box-shadow: 0 0 12px 3px rgba(232, 179, 75, .85); animation: flicker 2.2s ease-in-out infinite; }
.stone .mark.cenotaph { border: 1.5px solid var(--amber); background: transparent; }
.stone .s-name { font-family: var(--serif); font-size: 1.12rem; font-weight: 700; line-height: 1.35; display: block; }
.stone .s-years { font-size: .8rem; color: #5C5546; display: block; margin-top: 4px; }
.grave.hit .stone { box-shadow: 0 0 0 2px var(--amber), 0 0 28px rgba(255, 201, 120, .55), 0 10px 22px rgba(0, 0, 0, .55); }
.grave-detail { display: none; }

#empty { display: none; max-width: 720px; margin: 0 auto; padding: 60px 20px; font-family: var(--serif); font-size: 1.15rem; color: var(--muted); text-align: center; }
#empty.show { display: block; }
footer { max-width: 1080px; margin: 0 auto; padding: 20px 20px 56px; color: var(--muted); font-size: .85rem; text-align: center; border-top: 1px solid rgba(255, 255, 255, .08); }

/* ---------- 详情卷轴（点碑开卷） ---------- */
#sheet-backdrop { position: fixed; inset: 0; z-index: 40; background: rgba(2, 4, 10, .62); backdrop-filter: blur(3px); -webkit-backdrop-filter: blur(3px); }
#sheet-backdrop[hidden], #sheet[hidden] { display: none; }
#sheet { position: fixed; z-index: 50; left: 0; right: 0; bottom: 0; display: flex; justify-content: center; pointer-events: none; }
.sheet-card { pointer-events: auto; position: relative; width: min(680px, 100%); max-height: 86vh; overflow-y: auto; background: linear-gradient(180deg, #1A2138, #0D1322 70%); border: 1px solid rgba(255, 255, 255, .12); border-bottom: none; border-radius: 22px 22px 0 0; padding: 28px 26px 20px; box-shadow: 0 -18px 60px rgba(0, 0, 0, .6), 0 0 0 1px rgba(232, 179, 75, .15); animation: sheetUp .38s cubic-bezier(.2, .9, .25, 1) both; }
@keyframes sheetUp { from { opacity: 0; transform: translateY(44px); } to { opacity: 1; transform: translateY(0); } }
#sheet-close { position: absolute; top: 14px; right: 14px; width: 40px; height: 40px; border-radius: 50%; background: rgba(255, 255, 255, .08); color: var(--paper); border: 1px solid rgba(255, 255, 255, .2); font-size: 1.3rem; line-height: 1; cursor: pointer; z-index: 2; }
#sheet-close:hover { border-color: var(--amber); color: var(--candle); }
#sheet-body h2 { font-family: var(--serif); font-size: 1.9rem; line-height: 1.3; margin: 0 0 2px; padding-right: 44px; }
#sheet-body h2 .mark { display: inline-block; width: 10px; height: 10px; margin-right: 9px; vertical-align: 2px; }
#sheet-body h2 .mark.martyr { background: var(--amber); box-shadow: 0 0 10px 2px rgba(232, 179, 75, .8); }
#sheet-body h2 .mark.cenotaph { border: 1.5px solid var(--amber); background: transparent; }
#sheet-body .en { color: var(--muted); font-size: .88rem; margin: 0 0 6px; }
#sheet-body .dates { font-family: var(--serif); font-size: 1rem; margin: 0 0 6px; color: var(--paper-dim); }
#sheet-body .tags { font-size: .86rem; color: var(--muted); margin: 0; }
#sheet-body .epitaph { font-family: var(--serif); font-size: 1.35rem; line-height: 1.8; margin: 18px 0 12px; padding-left: 14px; border-left: 3px solid var(--amber); color: #F4EDD8; text-shadow: 0 0 24px rgba(255, 201, 120, .25); }
#sheet-body .cause, #sheet-body .rival { margin: 0 0 8px; font-size: .98rem; }
#sheet-body .lbl { color: var(--amber); font-family: var(--serif); }
#sheet-body .wayback { margin: 0 0 4px; }
#sheet-body .wayback a { color: var(--paper); text-decoration: underline; text-underline-offset: 3px; font-size: .92rem; }
#sheet-body .wayback a:hover { color: var(--candle); }
#sheet-body details { margin-top: 12px; background: rgba(255, 255, 255, .04); border: 1px solid rgba(255, 255, 255, .08); border-radius: 10px; padding: 10px 14px; font-size: .95rem; }
#sheet-body summary { cursor: pointer; font-family: var(--serif); color: var(--amber); }
#sheet-body details ul { margin: 8px 0; padding-left: 20px; }
#sheet-body details p { margin: 8px 0; }
.sheet-foot { display: flex; gap: 10px; justify-content: space-between; align-items: center; margin-top: 22px; padding-top: 14px; border-top: 1px solid rgba(255, 255, 255, .1); }
.sheet-foot button { position: relative; background: rgba(255, 255, 255, .07); color: var(--paper); border: 1px solid rgba(255, 255, 255, .16); border-radius: 999px; padding: 9px 16px; font-size: .95rem; cursor: pointer; }
.sheet-foot button:hover { border-color: var(--amber); color: var(--candle); }
#incense-btn .flame-dot { display: inline-block; width: 8px; height: 8px; border-radius: 50%; background: var(--candle); box-shadow: 0 0 10px 2px rgba(255, 201, 120, .9); margin-right: 7px; vertical-align: 1px; animation: flicker 2s ease-in-out infinite; }
.incense-pop { position: absolute; left: 50%; top: -8px; transform: translateX(-50%); color: var(--candle); font-size: .85rem; white-space: nowrap; pointer-events: none; animation: floatUp 1.25s ease-out forwards; text-shadow: 0 0 12px rgba(255, 201, 120, .8); }
@keyframes floatUp { 0% { opacity: 0; transform: translate(-50%, 6px); } 25% { opacity: 1; } 100% { opacity: 0; transform: translate(-50%, -42px); } }

@media (min-width: 720px) {
  #sheet { top: 0; bottom: 0; align-items: center; padding: 24px; }
  .sheet-card { border-bottom: 1px solid rgba(255, 255, 255, .12); border-radius: 20px; max-height: 84vh; }
}
@media (max-width: 640px) {
  .masthead { padding-top: 64px; }
  .masthead h1 { font-size: 2.3rem; }
  .masthead-top { gap: 16px; }
  .seal { width: 60px; height: 60px; font-size: 2rem; border-width: 2px; }
  .moon { width: 62px; height: 62px; top: 40px; right: 5%; }
  .stones { grid-template-columns: repeat(auto-fill, minmax(92px, 1fr)); gap: 16px 10px; padding: 20px 14px 28px; }
  .stone { min-height: 122px; }
  .stone.martyr { min-height: 146px; }
  .zone-head { padding: 22px 18px 0; }
  .zone-head h2 { font-size: 1.4rem; }
  .zone-flavor { margin: 6px 18px 0; }
  .controls { padding: 10px 12px; }
  #sheet-body h2 { font-size: 1.6rem; }
  #sheet-body .epitaph { font-size: 1.2rem; }
  .keeper-btn { right: 12px; bottom: 12px; padding: 9px 14px; }
}
/* ---------- 墓园鸟瞰图 ---------- */
.overview { max-width: 1080px; margin: 8px auto 0; padding: 0 20px; position: relative; z-index: 4; text-align: center; }
.overview h2 { font-family: var(--serif); font-size: 1.3rem; margin: 0; color: var(--paper); }
.overview-hint { color: var(--muted); font-size: .9rem; margin: 4px 0 0; }
.overview svg { width: 100%; max-width: 920px; height: auto; display: block; margin: 6px auto 0; }
.ov-zone { cursor: pointer; }
.ov-zone ellipse { transition: opacity .25s ease; }
.ov-zone:hover ellipse, .ov-zone:focus ellipse { opacity: 1; }
.ov-zone text { font-family: var(--serif); fill: var(--paper); text-anchor: middle; pointer-events: none; }
.ov-zone .ov-name { font-size: 17px; font-weight: 700; }
.ov-zone .ov-count { font-size: 13px; fill: var(--paper-dim); }

/* ---------- 章节标题 ---------- */
.section-title { font-family: var(--serif); font-size: 1.5rem; text-align: center; margin: 0 0 6px; color: #F6EFDB; }
.section-sub { text-align: center; color: var(--muted); font-size: .92rem; margin: 0 0 18px; }

/* ---------- 竖向时间轴（卷轴里） ---------- */
#sheet-body .timeline { list-style: none; margin: 10px 0 0; padding: 0 0 0 16px; border-left: 2px solid rgba(232, 179, 75, .45); }
#sheet-body .timeline li { position: relative; margin: 0 0 14px; padding-left: 10px; line-height: 1.65; }
#sheet-body .timeline li::before { content: ""; position: absolute; left: -22px; top: 7px; width: 10px; height: 10px; border-radius: 50%; background: var(--amber); box-shadow: 0 0 10px rgba(232, 179, 75, .8); }
#sheet-body details[open] .timeline li { animation: tlIn .45s ease both; }
#sheet-body details[open] .timeline li:nth-child(2) { animation-delay: .08s; }
#sheet-body details[open] .timeline li:nth-child(3) { animation-delay: .16s; }
#sheet-body details[open] .timeline li:nth-child(4) { animation-delay: .24s; }
@keyframes tlIn { from { opacity: 0; transform: translateX(12px); } to { opacity: 1; transform: none; } }
.tl-date { font-family: var(--serif); color: var(--amber); margin-right: 6px; }
.tl-label { color: var(--paper-dim); margin-right: 6px; }

/* ---------- 烈士碑：金边 + 烛光 ---------- */
.stone.martyr { border: 2px solid rgba(232, 179, 75, .85); }
.stone.martyr::before { content: ""; position: absolute; top: -16px; left: 50%; width: 12px; height: 18px; margin-left: -6px; background: radial-gradient(circle at 50% 78%, #FFF3CF 0%, #FFC978 45%, #E8862E 75%, transparent 78%); border-radius: 50% 50% 50% 50% / 62% 62% 38% 38%; box-shadow: 0 0 16px 4px rgba(255, 201, 120, .55); animation: flicker 2.2s ease-in-out infinite; pointer-events: none; }

/* ---------- 节日飘落：白花 / 纸钱 ---------- */
.petals { position: fixed; inset: 0; z-index: 2; overflow: hidden; pointer-events: none; display: none; }
body.festival-qingming .petals, body.festival-zhongyuan .petals { display: block; }
.petal { position: absolute; top: -30px; animation: petalFall linear infinite; }
body.festival-qingming .petal { width: 12px; height: 12px; background: rgba(255, 255, 255, .85); border-radius: 60% 0 60% 0; }
body.festival-zhongyuan .petal { width: 10px; height: 14px; background: rgba(232, 179, 75, .9); border-radius: 2px; }
@keyframes petalFall { 0% { transform: translateY(-30px) rotate(0deg); opacity: 0; } 8% { opacity: .9; } 92% { opacity: .85; } 100% { transform: translateY(105vh) rotate(340deg); opacity: 0; } }

/* ---------- 年份筛选 ---------- */
.year-filters { display: flex; gap: 4px; flex-wrap: wrap; justify-content: center; }
.year-btn { background: transparent; border: 1px solid rgba(255, 255, 255, .14); border-radius: 999px; padding: 6px 11px; font-size: .85rem; color: var(--muted); cursor: pointer; }
.year-btn:hover { color: var(--paper); border-color: rgba(255, 255, 255, .35); }
.year-btn.active { color: #0A0E1C; background: var(--amber); border-color: var(--amber); font-weight: 700; }

/* ---------- 扫墓成就 ---------- */
.achievements { max-width: 720px; margin: 30px auto 0; padding: 0 20px; position: relative; z-index: 4; }
.ach-progress { text-align: center; color: var(--paper-dim); margin: 0 0 10px; font-family: var(--serif); }
.ach-bar { height: 8px; border-radius: 99px; background: rgba(255, 255, 255, .1); overflow: hidden; }
#ach-bar-fill { height: 100%; width: 0; background: linear-gradient(90deg, #E8B34B, #FFC978); border-radius: 99px; transition: width .5s ease; }
.ach-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(180px, 1fr)); gap: 10px; margin-top: 16px; }
.ach { border: 1px solid rgba(255, 255, 255, .1); border-radius: 12px; padding: 12px 14px; background: rgba(255, 255, 255, .03); opacity: .55; }
.ach.earned { opacity: 1; border-color: rgba(232, 179, 75, .6); background: rgba(232, 179, 75, .08); box-shadow: 0 0 20px rgba(232, 179, 75, .1); }
.ach-name { font-family: var(--serif); font-weight: 700; display: block; }
.ach.earned .ach-name::before { content: "✓ "; color: var(--amber); }
.ach-desc { font-size: .85rem; color: var(--muted); display: block; margin-top: 2px; }
.ach-note { text-align: center; color: var(--muted); font-size: .85rem; margin-top: 14px; }

/* ---------- 忌日日历 ---------- */
.calendar-sec { max-width: 720px; margin: 40px auto 0; padding: 0 20px; position: relative; z-index: 4; }
.cal-head { display: flex; align-items: center; justify-content: center; gap: 18px; margin-bottom: 12px; }
.cal-head button { background: rgba(255, 255, 255, .07); color: var(--paper); border: 1px solid rgba(255, 255, 255, .16); border-radius: 999px; padding: 7px 14px; cursor: pointer; font-size: .9rem; }
.cal-head button:hover { border-color: var(--amber); color: var(--candle); }
#cal-title { font-family: var(--serif); font-size: 1.1rem; min-width: 110px; text-align: center; }
.calendar { width: 100%; border-collapse: collapse; table-layout: fixed; }
.calendar th { color: var(--muted); font-size: .85rem; padding: 6px 0; font-weight: 400; }
.calendar td { text-align: center; padding: 0; height: 44px; border: 1px solid rgba(255, 255, 255, .06); }
.cal-day { width: 100%; height: 100%; background: transparent; border: none; color: var(--paper-dim); font-size: .95rem; cursor: pointer; font-family: inherit; }
.cal-day:hover { background: rgba(255, 255, 255, .06); }
.cal-day.today { color: var(--amber); font-weight: 700; box-shadow: inset 0 0 0 1px var(--amber); }
.cal-day.has { color: #F6EFDB; font-weight: 700; position: relative; }
.cal-day.has::after { content: ""; position: absolute; left: 50%; bottom: 6px; width: 6px; height: 6px; margin-left: -3px; border-radius: 50%; background: var(--amber); box-shadow: 0 0 8px rgba(232, 179, 75, .9); }
.cal-day.selected { background: rgba(232, 179, 75, .2); }
.cal-detail { margin-top: 14px; font-size: .95rem; text-align: center; min-height: 1.7em; }
.cal-detail button { background: none; border: none; color: var(--candle); font-family: var(--serif); font-size: 1rem; cursor: pointer; text-decoration: underline; text-underline-offset: 3px; padding: 2px 6px; }
.cal-note { text-align: center; color: var(--muted); font-size: .85rem; }

/* ---------- 墓志铭生成器 ---------- */
.diy { max-width: 720px; margin: 40px auto 0; padding: 0 20px; position: relative; z-index: 4; }
.diy-form { display: flex; gap: 8px; flex-wrap: wrap; justify-content: center; }
.diy-form input { background: rgba(255, 255, 255, .06); border: 1px solid rgba(255, 255, 255, .16); border-radius: 999px; color: var(--paper); font-family: var(--serif); font-size: .95rem; padding: 9px 16px; outline: none; }
.diy-form input:focus { border-color: var(--amber); }
#diy-name { flex: 1 1 200px; max-width: 260px; }
.diy-form input:not(#diy-name) { flex: 0 1 110px; }
#diy-btn { background: var(--amber); color: #0A0E1C; border: none; border-radius: 999px; padding: 9px 20px; font-size: .95rem; font-weight: 700; cursor: pointer; }
.diy-result { margin-top: 18px; }
.diy-result[hidden] { display: none; }
.diy-stone { max-width: 420px; margin: 0 auto; border: 1px solid rgba(0, 0, 0, .35); border-radius: 46% 46% 10px 10px / 30% 30% 10px 10px; background: linear-gradient(180deg, #D8D2BE, #A9A28C 70%, #7E7767); color: #2A2418; padding: 26px 22px 18px; text-align: center; font-family: var(--serif); box-shadow: 0 14px 30px rgba(0, 0, 0, .55); }
.diy-stone .diy-name { font-size: 1.3rem; font-weight: 700; }
.diy-stone .diy-dates { font-size: .9rem; color: #5C5546; margin-top: 4px; }
.diy-stone .diy-epitaph { font-size: 1.05rem; line-height: 1.7; margin: 12px 0 0; }
.diy-disclaimer { text-align: center; color: var(--muted); font-size: .85rem; margin-top: 12px; }

/* ---------- 守墓人聊天 ---------- */
.keeper-btn { position: fixed; right: 18px; bottom: 18px; z-index: 30; background: rgba(13, 19, 34, .92); color: var(--candle); border: 1px solid rgba(232, 179, 75, .55); border-radius: 999px; padding: 11px 18px; font-family: var(--serif); font-size: .98rem; cursor: pointer; box-shadow: 0 8px 26px rgba(0, 0, 0, .5), 0 0 20px rgba(232, 179, 75, .15); }
.keeper-btn:hover { border-color: var(--amber); }
#keeper-chat { position: fixed; inset: 0; z-index: 60; display: flex; align-items: center; justify-content: center; padding: 20px; background: rgba(2, 4, 10, .66); backdrop-filter: blur(3px); -webkit-backdrop-filter: blur(3px); }
#keeper-chat[hidden] { display: none; }
.keeper-card { position: relative; width: min(520px, 100%); background: linear-gradient(180deg, #1A2138, #0D1322 70%); border: 1px solid rgba(255, 255, 255, .12); border-radius: 20px; padding: 26px 24px 20px; box-shadow: 0 18px 60px rgba(0, 0, 0, .6); }
.keeper-card h3 { font-family: var(--serif); margin: 0 0 4px; font-size: 1.4rem; }
.keeper-hello { color: var(--paper-dim); margin: 0 0 14px; font-size: .95rem; }
.keeper-qa { display: flex; flex-direction: column; gap: 8px; }
.keeper-qa button { text-align: left; background: rgba(255, 255, 255, .05); color: var(--paper); border: 1px solid rgba(255, 255, 255, .14); border-radius: 10px; padding: 10px 14px; font-family: var(--serif); font-size: .98rem; cursor: pointer; }
.keeper-qa button:hover { border-color: var(--amber); color: var(--candle); }
.keeper-answer { margin-top: 14px; padding: 12px 14px; background: rgba(232, 179, 75, .08); border: 1px solid rgba(232, 179, 75, .3); border-radius: 10px; font-family: var(--serif); line-height: 1.8; min-height: 3em; }
.keeper-answer:empty { display: none; }
#keeper-close { position: absolute; top: 12px; right: 12px; width: 36px; height: 36px; border-radius: 50%; background: rgba(255, 255, 255, .08); color: var(--paper); border: 1px solid rgba(255, 255, 255, .2); font-size: 1.2rem; cursor: pointer; }

/* ---------- 午夜彩蛋：飘过的遗言 ---------- */
.midnight-quote { position: fixed; z-index: 5; left: 0; white-space: nowrap; font-family: var(--serif); font-size: 1.05rem; color: rgba(246, 239, 219, .85); text-shadow: 0 0 18px rgba(255, 201, 120, .5); pointer-events: none; animation: quoteDrift 10s linear forwards; }
@keyframes quoteDrift { from { transform: translateX(105vw); opacity: 0; } 8% { opacity: 1; } 88% { opacity: 1; } to { transform: translateX(-110%); opacity: 0; } }

/* ---------- 分享卡 ---------- */
.sheet-foot { flex-wrap: wrap; }
.sheet-foot .share-btn { border-color: rgba(232, 179, 75, .5); color: var(--candle); }
.share-panel { margin-top: 18px; border-top: 1px solid rgba(255, 255, 255, .1); padding-top: 16px; text-align: center; }
.share-panel[hidden] { display: none; }
#share-canvas { width: 100%; max-width: 420px; height: auto; border-radius: 12px; box-shadow: 0 12px 34px rgba(0, 0, 0, .55); }
.share-actions { display: flex; gap: 10px; justify-content: center; margin-top: 12px; }
.share-actions a, .share-actions button { background: rgba(255, 255, 255, .07); color: var(--paper); border: 1px solid rgba(255, 255, 255, .16); border-radius: 999px; padding: 9px 16px; font-size: .95rem; cursor: pointer; text-decoration: none; }
.share-actions a:hover, .share-actions button:hover { border-color: var(--amber); color: var(--candle); }

/* ---------- 留言 ---------- */
.comments { max-width: 720px; margin: 40px auto 0; padding: 0 20px 10px; position: relative; z-index: 4; }
.sheet-comments { margin-top: 20px; border-top: 1px solid rgba(255, 255, 255, .1); padding-top: 16px; }
.sheet-comments[hidden] { display: none; }
.sheet-comments h3 { font-family: var(--serif); font-size: 1.15rem; margin: 0 0 4px; }
.comments-note { color: var(--muted); font-size: .95rem; text-align: center; padding: 18px 0; }

@media (prefers-reduced-motion: reduce) {
  html { scroll-behavior: auto; }
  *, *::before, *::after { animation: none !important; transition: none !important; }
  .grave { opacity: 1; transform: none; }
}
"""

HTML_JS = """
(function () {
  /* ---------- 评论系统 giscus 配置（集中在此一处） ----------
     giscus 用 GitHub Discussions 存评论。需要在 GitHub 仓库里先开启
     Discussions 并安装 giscus 应用，然后把下面三个占位符换成真实值：
     repoId：仓库 ID；category：讨论分类名；categoryId：该分类的 ID。
     换好后留言区自动生效；占位符状态下只显示一行友好提示。 */
  var GISCUS = {
    repo: 'conveybarn-dot/internet-graveyard',
    repoId: 'R_kgDOWBW8iw',
    category: 'General',
    categoryId: 'DIC_kwDOWBW8i84DMXDr',
    mapping: 'specific',
    strict: '0',
    reactionsEnabled: '1',
    emitMetadata: '0',
    inputPosition: 'top',
    theme: 'dark',
    lang: 'zh-CN'
  };

  var reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* ---------- 星空：分层星 + 银河带 + 星云 + 流星 + 萤火虫 ---------- */
  var sky = document.getElementById('sky');
  var ctx = sky.getContext('2d');
  var W = 0, H = 0;
  var mouse = { x: -9999, y: -9999 };
  var scrollY = 0;
  var layers = [];
  var nebulae = [];
  var fireflies = [];
  var meteors = [];
  var meteorRate = 0.006;
  var raf = null;

  function rand(a, b) { return a + Math.random() * (b - a); }

  function makeStars(count, sizeMin, sizeMax, alphaMin, alphaMax, twMin, twMax, par) {
    var arr = [];
    for (var i = 0; i < count; i++) {
      arr.push({
        x: Math.random(), y: Math.random(),
        r: rand(sizeMin, sizeMax),
        a: rand(alphaMin, alphaMax),
        tw: rand(twMin, twMax),
        ph: rand(0, Math.PI * 2),
        par: par,
        warm: Math.random() < 0.22
      });
    }
    return arr;
  }

  function initSky() {
    var DPR = Math.min(window.devicePixelRatio || 1, 2);
    W = window.innerWidth; H = window.innerHeight;
    sky.width = Math.floor(W * DPR);
    sky.height = Math.floor(H * DPR);
    sky.style.width = W + 'px';
    sky.style.height = H + 'px';
    ctx.setTransform(DPR, 0, 0, DPR, 0, 0);
    var density = (W * H) / 14000;
    layers = [
      makeStars(Math.floor(density * 2.2), 0.4, 1.0, 0.12, 0.4, 0.0006, 0.002, 0.006),
      makeStars(Math.floor(density * 1.0), 0.8, 1.7, 0.3, 0.65, 0.001, 0.0035, 0.016),
      makeStars(Math.floor(density * 0.42), 1.5, 2.6, 0.5, 0.95, 0.002, 0.005, 0.038)
    ];
    var milky = [];
    var mi;
    for (mi = 0; mi < Math.floor(density * 2.6); mi++) {
      var t = Math.random();
      milky.push({
        x: t + rand(-0.06, 0.06),
        y: t * 0.72 + rand(-0.05, 0.05),
        r: rand(0.3, 0.9), a: rand(0.05, 0.22),
        tw: rand(0.0004, 0.0012), ph: rand(0, Math.PI * 2), par: 0.01, warm: false
      });
    }
    layers.push(milky);
    nebulae = [
      { x: 0.22, y: 0.24, r: 0.42, hue: '88, 60, 160', a: 0.05, drift: 0.00004, ph: 0 },
      { x: 0.78, y: 0.62, r: 0.5, hue: '40, 90, 130', a: 0.045, drift: -0.00003, ph: 2 },
      { x: 0.55, y: 0.12, r: 0.36, hue: '150, 70, 90', a: 0.04, drift: 0.00005, ph: 4 }
    ];
    fireflies = [];
    var n = Math.max(10, Math.min(22, Math.floor(W / 70)));
    var j;
    for (j = 0; j < n; j++) {
      fireflies.push({
        x: Math.random(), y: rand(0.45, 0.98),
        vx: rand(-0.00012, 0.00012), vy: rand(-0.00008, 0.00008),
        ph: rand(0, Math.PI * 2), tw: rand(0.001, 0.0028),
        r: rand(1.4, 2.6), hue: Math.random() < 0.7 ? '255, 201, 120' : '190, 224, 138'
      });
    }
  }

  function drawStar(s, t) {
    var px = (mouse.x - W / 2) * s.par;
    var py = (mouse.y - H / 2) * s.par + scrollY * s.par * 0.6;
    var x = s.x * W + px;
    var y = s.y * H + py;
    var a = s.a * (0.55 + 0.45 * Math.sin(t * s.tw + s.ph));
    if (a <= 0.02) return;
    ctx.beginPath();
    ctx.arc(x, y, s.r, 0, Math.PI * 2);
    ctx.fillStyle = s.warm ? 'rgba(255, 224, 178, ' + a + ')' : 'rgba(226, 233, 255, ' + a + ')';
    ctx.fill();
    if (s.r >= 1.6) {
      var g = ctx.createRadialGradient(x, y, 0, x, y, s.r * 4);
      g.addColorStop(0, 'rgba(255, 255, 255, ' + (a * 0.28) + ')');
      g.addColorStop(1, 'rgba(255, 255, 255, 0)');
      ctx.fillStyle = g;
      ctx.beginPath();
      ctx.arc(x, y, s.r * 4, 0, Math.PI * 2);
      ctx.fill();
    }
  }

  function drawFrame(t) {
    ctx.clearRect(0, 0, W, H);
    var i, j;
    for (i = 0; i < nebulae.length; i++) {
      var nb = nebulae[i];
      var nx = (nb.x + Math.sin(t * nb.drift + nb.ph) * 0.02) * W;
      var ny = nb.y * H;
      var nr = nb.r * Math.max(W, H) * (0.92 + 0.08 * Math.sin(t * 0.00012 + nb.ph));
      var ng = ctx.createRadialGradient(nx, ny, 0, nx, ny, nr);
      ng.addColorStop(0, 'rgba(' + nb.hue + ', ' + nb.a + ')');
      ng.addColorStop(1, 'rgba(' + nb.hue + ', 0)');
      ctx.fillStyle = ng;
      ctx.fillRect(nx - nr, ny - nr, nr * 2, nr * 2);
    }
    for (i = 0; i < layers.length; i++) {
      for (j = 0; j < layers[i].length; j++) drawStar(layers[i][j], t);
    }
    if (meteors.length === 0 && Math.random() < meteorRate) {
      meteors.push({ x: rand(0.1, 0.75) * W, y: rand(0.02, 0.3) * H, vx: rand(5, 8), vy: rand(2.4, 3.6), life: 1 });
    }
    for (i = meteors.length - 1; i >= 0; i--) {
      var m = meteors[i];
      var grad = ctx.createLinearGradient(m.x, m.y, m.x - m.vx * 16, m.y - m.vy * 16);
      grad.addColorStop(0, 'rgba(255, 255, 255, ' + (0.9 * m.life) + ')');
      grad.addColorStop(1, 'rgba(255, 255, 255, 0)');
      ctx.strokeStyle = grad;
      ctx.lineWidth = 1.8;
      ctx.beginPath();
      ctx.moveTo(m.x, m.y);
      ctx.lineTo(m.x - m.vx * 16, m.y - m.vy * 16);
      ctx.stroke();
      m.x += m.vx; m.y += m.vy; m.life -= 0.016;
      if (m.life <= 0 || m.x > W + 200) meteors.splice(i, 1);
    }
    for (i = 0; i < fireflies.length; i++) {
      var f = fireflies[i];
      f.x += f.vx + Math.sin(t * 0.0004 + f.ph) * 0.00006;
      f.y += f.vy + Math.cos(t * 0.0005 + f.ph) * 0.00005;
      if (f.x < -0.02) f.x = 1.02; if (f.x > 1.02) f.x = -0.02;
      if (f.y < 0.4) f.y = 0.4; if (f.y > 1.0) f.y = 1.0;
      var fa = 0.35 + 0.65 * Math.abs(Math.sin(t * f.tw + f.ph));
      var fx = f.x * W + (mouse.x - W / 2) * 0.012;
      var fy = f.y * H + (mouse.y - H / 2) * 0.012;
      var fg = ctx.createRadialGradient(fx, fy, 0, fx, fy, f.r * 5);
      fg.addColorStop(0, 'rgba(' + f.hue + ', ' + (0.85 * fa) + ')');
      fg.addColorStop(0.4, 'rgba(' + f.hue + ', ' + (0.25 * fa) + ')');
      fg.addColorStop(1, 'rgba(' + f.hue + ', 0)');
      ctx.fillStyle = fg;
      ctx.beginPath();
      ctx.arc(fx, fy, f.r * 5, 0, Math.PI * 2);
      ctx.fill();
    }
  }

  function loop(t) {
    drawFrame(t);
    raf = requestAnimationFrame(loop);
  }

  function startSky() {
    if (reduceMotion) { drawFrame(1200); return; }
    if (raf === null) raf = requestAnimationFrame(loop);
  }
  function stopSky() {
    if (raf !== null) { cancelAnimationFrame(raf); raf = null; }
  }

  initSky();
  startSky();
  window.addEventListener('resize', function () { initSky(); if (reduceMotion) drawFrame(1200); });
  window.addEventListener('mousemove', function (e) { mouse.x = e.clientX; mouse.y = e.clientY; });
  window.addEventListener('scroll', function () { scrollY = window.scrollY || 0; }, { passive: true });
  document.addEventListener('visibilitychange', function () {
    if (document.hidden) stopSky(); else startSky();
  });

  /* ---------- 守墓人老钟：每天换一句 ---------- */
  var keeperLines = [
    '今晚月色正好，慢慢逛，别急着走。',
    '人来看墓，都是来看自己的青春。',
    '这儿的墓碑，点一下就能听它讲故事。',
    '香火不用多，一炷心意就够了。',
    '有的墓看着小，生前可红过。',
    '夜深了，萤火虫出来，就说明墓场醒了。'
  ];
  var keeperEl = document.getElementById('keeper-line');
  if (keeperEl) {
    var dayNo = Math.floor(Date.now() / 86400000);
    keeperEl.textContent = '守墓人老钟：' + keeperLines[dayNo % keeperLines.length];
  }

  /* ---------- 墓碑入场：滚到哪亮到哪 ---------- */
  var graves = Array.prototype.slice.call(document.querySelectorAll('.grave'));
  if ('IntersectionObserver' in window && !reduceMotion) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (en.isIntersecting) { en.target.classList.add('in'); io.unobserve(en.target); }
      });
    }, { threshold: 0.15 });
    graves.forEach(function (g) { io.observe(g); });
  } else {
    graves.forEach(function (g) { g.classList.add('in'); });
  }

  /* ---------- 点碑开卷：详情卷轴 ---------- */
  var sheet = document.getElementById('sheet');
  var sheetBody = document.getElementById('sheet-body');
  var backdrop = document.getElementById('sheet-backdrop');
  var current = null;

  function visibleGraves() {
    return graves.filter(function (g) { return !g.classList.contains('hide'); });
  }

  /* ---------- 本地状态：到访 / 上香 / 夜游（只记在浏览器里） ---------- */
  var WEB_STORE_KEY = 'graveyard-web-v1';
  function loadWebStore() {
    try {
      var raw = window.localStorage.getItem(WEB_STORE_KEY);
      if (!raw) return { visits: {}, incense: {}, nights: 0, lastNight: '' };
      var data = JSON.parse(raw);
      data.visits = data.visits || {};
      data.incense = data.incense || {};
      data.nights = data.nights || 0;
      data.lastNight = data.lastNight || '';
      return data;
    } catch (e) { return { visits: {}, incense: {}, nights: 0, lastNight: '' }; }
  }
  var webStore = loadWebStore();
  function saveWebStore() {
    try { window.localStorage.setItem(WEB_STORE_KEY, JSON.stringify(webStore)); } catch (e) {}
  }
  function readIncense(id) { return webStore.incense[id] || 0; }
  function writeIncense(id, n) { webStore.incense[id] = n; saveWebStore(); }
  function recordVisit(id) {
    if (!webStore.visits[id]) { webStore.visits[id] = 1; saveWebStore(); }
  }
  function totalIncense() {
    var sum = 0;
    for (var k in webStore.incense) sum += webStore.incense[k];
    return sum;
  }
  function topIncense() {
    var best = null, bestN = 0;
    for (var k in webStore.incense) { if (webStore.incense[k] > bestN) { best = k; bestN = webStore.incense[k]; } }
    return best ? { id: best, n: bestN } : null;
  }

  function openSheet(article) {
    current = article;
    var detail = article.querySelector('.grave-detail');
    sheetBody.innerHTML = detail ? detail.innerHTML : '';
    var countEl = document.getElementById('incense-count');
    if (countEl) countEl.textContent = String(readIncense(article.dataset.id || article.dataset.name));
    recordVisit(article.dataset.id || article.dataset.name);
    renderAchievements();
    var sheetComments = document.getElementById('sheet-comments');
    if (sheetComments) {
      sheetComments.hidden = false;
      loadGiscus(document.getElementById('grave-comments'), 'grave-' + (article.dataset.id || article.dataset.name));
    }
    if (sharePanel) sharePanel.hidden = true;
    graves.forEach(function (g) {
      var b = g.querySelector('.stone');
      if (b) b.classList.toggle('open', g === article);
    });
    backdrop.hidden = false;
    sheet.hidden = false;
    document.body.style.overflow = 'hidden';
    var closeBtn = document.getElementById('sheet-close');
    if (closeBtn) closeBtn.focus();
  }

  function closeSheet() {
    current = null;
    backdrop.hidden = true;
    sheet.hidden = true;
    document.body.style.overflow = '';
    var sheetComments = document.getElementById('sheet-comments');
    if (sheetComments) {
      sheetComments.hidden = true;
      var gc = document.getElementById('grave-comments');
      if (gc) gc.innerHTML = '';
    }
    if (sharePanel) sharePanel.hidden = true;
    graves.forEach(function (g) {
      var b = g.querySelector('.stone');
      if (b) b.classList.remove('open');
    });
  }

  function stepSheet(dir) {
    if (!current) return;
    var list = visibleGraves();
    var i = list.indexOf(current);
    if (i === -1) return;
    var next = list[(i + dir + list.length) % list.length];
    if (next) openSheet(next);
  }

  graves.forEach(function (article) {
    var btn = article.querySelector('.stone');
    if (btn) btn.addEventListener('click', function () { openSheet(article); });
  });
  document.getElementById('sheet-close').addEventListener('click', closeSheet);
  backdrop.addEventListener('click', closeSheet);
  document.getElementById('sheet-prev').addEventListener('click', function () { stepSheet(-1); });
  document.getElementById('sheet-next').addEventListener('click', function () { stepSheet(1); });
  document.getElementById('incense-btn').addEventListener('click', function () {
    if (!current) return;
    var id = current.dataset.id || current.dataset.name;
    var n = readIncense(id) + 1;
    writeIncense(id, n);
    var countEl = document.getElementById('incense-count');
    if (countEl) countEl.textContent = String(n);
    renderAchievements();
    var pop = document.createElement('span');
    pop.className = 'incense-pop';
    pop.textContent = '+1 炷香';
    this.appendChild(pop);
    setTimeout(function () { if (pop.parentNode) pop.parentNode.removeChild(pop); }, 1300);
  });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && !sheet.hidden) closeSheet();
  });

  /* ---------- 搜索 + 墓区筛选 ---------- */
  var activeZone = '全部';
  var query = '';
  var empty = document.getElementById('empty');
  var resultCount = document.getElementById('result-count');
  var plots = Array.prototype.slice.call(document.querySelectorAll('.zone-plot'));

  function applyFilter() {
    var shown = 0;
    graves.forEach(function (row) {
      var okZone = activeZone === '全部' || row.dataset.zone === activeZone;
      var okYear = !activeYear || row.dataset.year === activeYear;
      var okQuery = !query || row.dataset.name.indexOf(query) !== -1 || row.dataset.en.toLowerCase().indexOf(query.toLowerCase()) !== -1;
      var ok = okZone && okYear && okQuery;
      row.classList.toggle('hide', !ok);
      row.classList.toggle('hit', !!query && ok);
      if (ok) shown++;
    });
    plots.forEach(function (plot) {
      var zone = plot.dataset.zone;
      plot.classList.toggle('hide', activeZone !== '全部' && zone !== activeZone);
    });
    empty.classList.toggle('show', shown === 0);
    if (resultCount) {
      resultCount.textContent = (query || activeZone !== '全部' || activeYear) ? '找到 ' + shown + ' 座墓' : '';
    }
  }

  document.getElementById('search').addEventListener('input', function (e) {
    query = e.target.value.trim();
    applyFilter();
  });
  /* ---------- 墓区选择（筛选按钮 + 鸟瞰图共用） ---------- */
  function selectZone(zone, scroll) {
    document.querySelectorAll('.filter-btn').forEach(function (b) { b.classList.toggle('active', b.dataset.zone === zone); });
    activeZone = zone;
    applyFilter();
    if (scroll && zone !== '全部' && !reduceMotion) {
      var plot = document.querySelector('.zone-plot[data-zone="' + zone + '"]');
      if (plot) plot.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  }
  document.querySelectorAll('.filter-btn').forEach(function (btn) {
    btn.addEventListener('click', function () { selectZone(btn.dataset.zone, true); });
  });
  document.querySelectorAll('.ov-zone').forEach(function (zoneEl) {
    zoneEl.addEventListener('click', function () { selectZone(zoneEl.dataset.zone, true); });
    zoneEl.addEventListener('keydown', function (e) {
      if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); selectZone(zoneEl.dataset.zone, true); }
    });
  });

  /* ---------- 年份筛选 ---------- */
  var activeYear = '';
  document.querySelectorAll('.year-btn').forEach(function (btn) {
    btn.addEventListener('click', function () {
      document.querySelectorAll('.year-btn').forEach(function (b) { b.classList.remove('active'); });
      btn.classList.add('active');
      activeYear = btn.dataset.year || '';
      applyFilter();
    });
  });

  /* ---------- 扫墓成就 ---------- */
  var ACH_DEFS = [
    { key: 'first-incense', name: '第一炷香', desc: '上过一炷香' },
    { key: 'junior-keeper', name: '初级守墓人', desc: '逛过 10 座墓' },
    { key: 'one-zone', name: '一区扫遍', desc: '集齐任意一个墓区' },
    { key: 'baby-zone', name: '夭折区集齐', desc: '看过聊天宝' },
    { key: 'night-owl', name: '夜游者', desc: '半夜来过墓场' },
    { key: 'all-graves', name: '全墓扫遍', desc: '逛过全部 36 座墓' }
  ];
  function achievementState() {
    var visited = Object.keys(webStore.visits);
    var zoneFull = false;
    var zones = GRAVEYARD_DATA.zoneMembers;
    for (var z in zones) {
      var members = zones[z];
      var done = members.length > 0 && members.every(function (id) { return !!webStore.visits[id]; });
      if (done) zoneFull = true;
    }
    return {
      visited: visited.length,
      earned: {
        'first-incense': totalIncense() >= 1,
        'junior-keeper': visited.length >= 10,
        'one-zone': zoneFull,
        'baby-zone': !!webStore.visits['liaotianbao'],
        'night-owl': webStore.nights >= 1,
        'all-graves': visited.length >= GRAVEYARD_DATA.total && GRAVEYARD_DATA.total > 0
      }
    };
  }
  function renderAchievements() {
    var grid = document.getElementById('ach-grid');
    var countEl = document.getElementById('ach-count');
    var barFill = document.getElementById('ach-bar-fill');
    if (!grid) return;
    var state = achievementState();
    if (countEl) countEl.textContent = '已扫 ' + state.visited + '/' + GRAVEYARD_DATA.total + ' 座';
    if (barFill) barFill.style.width = Math.round(state.visited / GRAVEYARD_DATA.total * 100) + '%';
    grid.querySelectorAll('.ach').forEach(function (el) {
      var key = el.dataset.ach;
      el.classList.toggle('earned', !!state.earned[key]);
      if (state.earned[key]) {
        var desc = el.querySelector('.ach-desc');
        if (desc) desc.textContent = '已获得';
      }
    });
  }

  /* ---------- 忌日日历 ---------- */
  var calYear = new Date().getFullYear();
  var calMonth = new Date().getMonth() + 1;
  var calSelected = null;
  function calAnniversaries(m) {
    var map = {};
    GRAVEYARD_DATA.dates.forEach(function (d) {
      var parts = d.died.split('-');
      if (parseInt(parts[1], 10) === m) {
        var day = parseInt(parts[2], 10);
        if (!map[day]) map[day] = [];
        map[day].push(d);
      }
    });
    return map;
  }
  function showCalDetail(day) {
    var detail = document.getElementById('cal-detail');
    if (!detail) return;
    var map = calAnniversaries(calMonth);
    var list = map[day] || [];
    if (!list.length) { detail.textContent = calMonth + ' 月 ' + day + ' 日没有产品忌日。'; return; }
    detail.innerHTML = '';
    var label = document.createElement('span');
    label.textContent = calMonth + ' 月 ' + day + ' 日忌日：';
    detail.appendChild(label);
    list.forEach(function (g, i) {
      var b = document.createElement('button');
      b.type = 'button';
      b.textContent = g.name;
      b.addEventListener('click', function () {
        var article = document.querySelector('.grave[data-id="' + g.id + '"]');
        if (article) openSheet(article);
      });
      detail.appendChild(b);
      if (i < list.length - 1) detail.appendChild(document.createTextNode('、'));
    });
  }
  function renderCalendar() {
    var title = document.getElementById('cal-title');
    var table = document.getElementById('calendar-table');
    var detail = document.getElementById('cal-detail');
    if (!title || !table) return;
    title.textContent = calYear + ' 年 ' + calMonth + ' 月';
    var map = calAnniversaries(calMonth);
    var first = new Date(calYear, calMonth - 1, 1).getDay();
    var days = new Date(calYear, calMonth, 0).getDate();
    var today = new Date();
    var html = '<thead><tr><th>日</th><th>一</th><th>二</th><th>三</th><th>四</th><th>五</th><th>六</th></tr></thead><tbody>';
    var day = 1;
    for (var w = 0; w < 6 && day <= days; w++) {
      html += '<tr>';
      for (var d = 0; d < 7; d++) {
        if ((w === 0 && d < first) || day > days) { html += '<td></td>'; continue; }
        var cls = 'cal-day';
        if (map[day]) cls += ' has';
        if (today.getFullYear() === calYear && today.getMonth() + 1 === calMonth && today.getDate() === day) cls += ' today';
        if (calSelected === day) cls += ' selected';
        html += '<td><button type="button" class="' + cls + '" data-day="' + day + '">' + day + '</button></td>';
        day++;
      }
      html += '</tr>';
    }
    html += '</tbody>';
    table.innerHTML = html;
    table.querySelectorAll('.cal-day').forEach(function (btn) {
      btn.addEventListener('click', function () {
        calSelected = parseInt(btn.dataset.day, 10);
        renderCalendar();
        showCalDetail(calSelected);
      });
    });
    if (calSelected && map[calSelected]) showCalDetail(calSelected);
    else if (detail && !calSelected) detail.textContent = '';
  }
  document.getElementById('cal-prev').addEventListener('click', function () {
    calMonth--; if (calMonth < 1) { calMonth = 12; calYear--; } calSelected = null; renderCalendar();
  });
  document.getElementById('cal-next').addEventListener('click', function () {
    calMonth++; if (calMonth > 12) { calMonth = 1; calYear++; } calSelected = null; renderCalendar();
  });
  renderCalendar();

  /* ---------- 墓志铭生成器 ---------- */
  document.getElementById('diy-btn').addEventListener('click', function () {
    var name = document.getElementById('diy-name').value.trim();
    var born = document.getElementById('diy-born').value.trim();
    var died = document.getElementById('diy-died').value.trim();
    var cause = document.getElementById('diy-cause').value.trim();
    var result = document.getElementById('diy-result');
    var esc = function (s) { return s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;'); };
    if (!name) {
      result.hidden = false;
      result.innerHTML = '<p class="diy-disclaimer">先写个产品名，老钟再给你立碑。</p>';
      return;
    }
    var sum = 0;
    for (var i = 0; i < name.length; i++) sum += name.charCodeAt(i);
    var epitaph = GRAVEYARD_DATA.diyTemplates[sum % GRAVEYARD_DATA.diyTemplates.length].replace('{name}', name);
    result.hidden = false;
    result.innerHTML =
      '<div class="diy-stone"><div class="diy-name">' + esc(name) + '</div>' +
      '<div class="diy-dates">生于 ' + esc(born || '不详') + ' ｜ 卒于 ' + esc(died || '2026') + '</div>' +
      '<div class="diy-dates">死因：' + esc(cause || '死因未明（玩笑碑，不考证）') + '</div>' +
      '<p class="diy-epitaph">' + esc(epitaph) + '</p></div>' +
      '<p class="diy-disclaimer">' + esc(GRAVEYARD_DATA.diyDisclaimer) + '：这块碑是现编的玩笑，生成结果不写入墓场数据。</p>';
  });

  /* ---------- 守墓人老钟对话 ---------- */
  var keeperBtn = document.getElementById('keeper-btn');
  var keeperChat = document.getElementById('keeper-chat');
  var keeperAnswer = document.getElementById('keeper-answer');
  function keeperAnswerFor(q) {
    if (q === 'how-long') return '三十年。我发现一个规律：人来看墓，都是来看自己的青春。';
    if (q === 'top-incense') {
      var top = topIncense();
      if (!top) return '还没人上过香。你来上第一柱？点开任意一座墓，卷轴下面就有上香的按钮。';
      return '眼下香火最旺的是「' + (GRAVEYARD_DATA.names[top.id] || top.id) + '」，' + top.n + ' 柱香。';
    }
    if (q === 'today') {
      var now = new Date();
      var list = GRAVEYARD_DATA.dates.filter(function (d) {
        var p = d.died.split('-');
        return parseInt(p[1], 10) === now.getMonth() + 1 && parseInt(p[2], 10) === now.getDate();
      });
      if (!list.length) return '今天没有产品忌日，墓场清静。';
      return '今天是 ' + list.map(function (g) {
        return g.name + '（' + (now.getFullYear() - parseInt(g.died.split('-')[0], 10)) + ' 周年）';
      }).join('、') + ' 的忌日。';
    }
    if (q === 'busiest-year') return GRAVEYARD_DATA.busiestYear + ' 年死得最多，一年走了 ' + GRAVEYARD_DATA.busiestCount + ' 座，墓场那年最忙。';
    if (q === 'how-many') {
      var parts = [];
      for (var z in GRAVEYARD_DATA.zoneCounts) parts.push(z + '区 ' + GRAVEYARD_DATA.zoneCounts[z] + ' 座');
      return '一共 ' + GRAVEYARD_DATA.total + ' 座墓：' + parts.join('、') + '。';
    }
    return '';
  }
  document.querySelectorAll('#keeper-qa button').forEach(function (btn) {
    btn.addEventListener('click', function () {
      keeperAnswer.textContent = '老钟：' + keeperAnswerFor(btn.dataset.q);
    });
  });
  keeperBtn.addEventListener('click', function () { keeperChat.hidden = false; });
  document.getElementById('keeper-close').addEventListener('click', function () { keeperChat.hidden = true; });
  keeperChat.addEventListener('click', function (e) { if (e.target === keeperChat) keeperChat.hidden = true; });

  /* ---------- 节日皮肤（客户端按今天日期判断） ---------- */
  function applyFestival() {
    var now = new Date();
    var key = now.getFullYear() + '-' + ('0' + (now.getMonth() + 1)).slice(-2) + '-' + ('0' + now.getDate()).slice(-2);
    var fest = GRAVEYARD_DATA.festivals[key];
    var petals = document.getElementById('petals');
    if (!fest) return;
    if (fest === '清明节') document.body.classList.add('festival-qingming');
    if (fest === '中元节') document.body.classList.add('festival-zhongyuan');
    if (keeperEl) keeperEl.textContent = '守墓人老钟：' + (GRAVEYARD_DATA.festivalGreetings[fest] || '');
    if (petals) {
      var html = '';
      for (var i = 0; i < 16; i++) {
        var left = (Math.random() * 100).toFixed(1);
        var dur = (9 + Math.random() * 9).toFixed(1);
        var delay = (-Math.random() * 14).toFixed(1);
        html += '<span class="petal" style="left:' + left + '%; animation-duration:' + dur + 's; animation-delay:' + delay + 's;"></span>';
      }
      petals.innerHTML = html;
    }
  }
  applyFestival();

  /* ---------- 午夜彩蛋（0–5 点） ---------- */
  function applyMidnight() {
    var h = new Date().getHours();
    if (h >= 0 && h < 5) {
      document.body.classList.add('midnight');
      meteorRate = 0.02;
      var today = new Date().toISOString().slice(0, 10);
      if (webStore.lastNight !== today) { webStore.nights += 1; webStore.lastNight = today; saveWebStore(); }
      renderAchievements();
      var words = GRAVEYARD_DATA.lastWords;
      if (words.length && !reduceMotion) {
        var showQuote = function () {
          var w = words[Math.floor(Math.random() * words.length)];
          var q = document.createElement('div');
          q.className = 'midnight-quote';
          q.textContent = '“' + w.text + '” —— ' + w.name;
          q.style.top = (12 + Math.random() * 55) + 'vh';
          document.body.appendChild(q);
          setTimeout(function () { if (q.parentNode) q.parentNode.removeChild(q); }, 10500);
        };
        showQuote();
        setInterval(showQuote, 22000);
      }
    }
  }
  applyMidnight();

  /* ---------- 分享卡 ---------- */
  var sharePanel = document.getElementById('share-panel');
  function wrapText(ctx2d, text, maxWidth) {
    var lines = [];
    var cur = '';
    for (var i = 0; i < text.length; i++) {
      var ch = text[i];
      if (ctx2d.measureText(cur + ch).width > maxWidth && cur) { lines.push(cur); cur = ch; }
      else cur += ch;
    }
    if (cur) lines.push(cur);
    return lines;
  }
  function drawShareCard() {
    if (!current) return;
    var c = document.getElementById('share-canvas');
    var x = c.getContext('2d');
    var W2 = 900, H2 = 1125;
    var g = x.createLinearGradient(0, 0, 0, H2);
    g.addColorStop(0, '#0A1030'); g.addColorStop(0.55, '#0E1B30'); g.addColorStop(1, '#081A10');
    x.fillStyle = g; x.fillRect(0, 0, W2, H2);
    x.strokeStyle = 'rgba(232, 179, 75, .65)'; x.lineWidth = 3;
    x.strokeRect(36, 36, W2 - 72, H2 - 72);
    x.fillStyle = '#F6EED6';
    x.beginPath(); x.arc(730, 150, 52, 0, Math.PI * 2); x.fill();
    x.fillStyle = 'rgba(246, 238, 214, .25)';
    x.beginPath(); x.arc(730, 150, 74, 0, Math.PI * 2); x.fill();
    x.fillStyle = '#E8B34B';
    x.font = '700 34px "Songti SC", "Noto Serif CJK SC", serif';
    x.textAlign = 'center';
    x.fillText('赛 博 墓 场', W2 / 2, 130);
    var name = current.dataset.name || '';
    var detail = current.querySelector('.grave-detail');
    var dates = detail ? detail.querySelector('.dates') : null;
    var epitaphEl = detail ? detail.querySelector('.epitaph') : null;
    x.fillStyle = '#F6EFDB';
    x.font = '700 64px "Songti SC", "Noto Serif CJK SC", serif';
    x.fillText(name, W2 / 2, 300);
    x.fillStyle = '#C9C2AE';
    x.font = '30px "Songti SC", "Noto Serif CJK SC", serif';
    if (dates) x.fillText(dates.textContent, W2 / 2, 360);
    x.fillStyle = '#F4EDD8';
    x.font = '36px "Songti SC", "Noto Serif CJK SC", serif';
    var lines = wrapText(x, epitaphEl ? epitaphEl.textContent : '', 700);
    var y = 480;
    lines.forEach(function (ln) { x.fillText(ln, W2 / 2, y); y += 56; });
    x.fillStyle = '#8E96AB';
    x.font = '26px "PingFang SC", "Microsoft YaHei", sans-serif';
    x.fillText('赛博墓场 · conveybarn-dot.github.io/internet-graveyard', W2 / 2, H2 - 90);
    var dl = document.getElementById('share-download');
    dl.href = c.toDataURL('image/png');
    dl.download = 'graveyard-' + (current.dataset.id || 'card') + '.png';
  }
  document.getElementById('share-btn').addEventListener('click', function () {
    if (!current) return;
    drawShareCard();
    sharePanel.hidden = false;
    sharePanel.scrollIntoView({ behavior: reduceMotion ? 'auto' : 'smooth', block: 'nearest' });
  });
  document.getElementById('share-close').addEventListener('click', function () { sharePanel.hidden = true; });

  /* ---------- 评论：giscus ---------- */
  function giscusConfigured() {
    return GISCUS.repoId.indexOf('GISCUS_') !== 0 && GISCUS.categoryId.indexOf('GISCUS_') !== 0;
  }
  function loadGiscus(container, term) {
    if (!container) return;
    container.innerHTML = '';
    if (!giscusConfigured()) {
      var note = document.createElement('p');
      note.className = 'comments-note';
      note.textContent = '留言功能正在接入中，稍后再来。';
      container.appendChild(note);
      return;
    }
    var s = document.createElement('script');
    s.src = 'https://giscus.app/client.js';
    s.async = true;
    s.setAttribute('crossorigin', 'anonymous');
    s.setAttribute('data-repo', GISCUS.repo);
    s.setAttribute('data-repo-id', GISCUS.repoId);
    s.setAttribute('data-category', GISCUS.category);
    s.setAttribute('data-category-id', GISCUS.categoryId);
    s.setAttribute('data-mapping', GISCUS.mapping);
    s.setAttribute('data-term', term);
    s.setAttribute('data-strict', GISCUS.strict);
    s.setAttribute('data-reactions-enabled', GISCUS.reactionsEnabled);
    s.setAttribute('data-emit-metadata', GISCUS.emitMetadata);
    s.setAttribute('data-input-position', GISCUS.inputPosition);
    s.setAttribute('data-theme', GISCUS.theme);
    s.setAttribute('data-lang', GISCUS.lang);
    container.appendChild(s);
  }
  loadGiscus(document.getElementById('wall-comments'), 'graveyard-wall');
  renderAchievements();
})();
"""


def _grave_card_html(grave: dict, idx: int = 0) -> str:
    esc = _html.escape
    name = esc(grave["name"])
    name_en = esc(grave["name_en"])
    tier = grave.get("tier", "")
    stone_class = "stone"
    mark = ""
    if tier == "烈士碑":
        stone_class += " martyr"
        mark = '<span class="mark martyr" aria-hidden="true"></span>'
    elif tier == "衣冠冢":
        stone_class += " cenotaph"
        mark = '<span class="mark cenotaph" aria-hidden="true"></span>'
    born_year = esc(str(grave["born"])[:4])
    died_year = esc(str(grave["died"])[:4])
    tilt = ((idx * 37) % 7) - 3
    delay = (idx % 12) * 60
    depth = (idx % 3) * 14
    lines = [
        f'<article class="grave" data-zone="{esc(grave.get("zone", ""))}" '
        f'data-id="{esc(grave.get("id", ""))}" data-name="{name}" data-en="{name_en}" '
        f'data-year="{esc(str(grave["died"])[:4])}" '
        f'style="--tilt: {tilt}deg; --d: {delay}ms; --z: {depth}px;">',
        f'<button class="{stone_class}" type="button" aria-label="打开{name}的墓，看它的生平">',
        mark,
        f'<span class="s-name">{name}</span>',
        f'<span class="s-years">{born_year} — {died_year}</span>',
        "</button>",
        '<div class="grave-detail" hidden>',
        f"<h2>{mark}{name}</h2>",
        f'<p class="en">{name_en}</p>',
        f'<p class="dates">{esc(grave["born"])} — {esc(grave["died"])} ｜ 享年 {age_text(grave["age_years"])}</p>',
        f'<p class="tags">{esc(grave.get("zone", ""))}区、{esc(tier)}、{esc(grave["category"])}</p>',
        f'<p class="epitaph">“{esc(grave["epitaph"])}”</p>',
        f'<p class="cause"><span class="lbl">死因</span>：{esc(grave["cause_of_death"])}</p>',
    ]
    if grave.get("rival"):
        lines.append(f'<p class="rival"><span class="lbl">扎心对照</span>：活着的对手是 {esc(grave["rival"]["name"])} —— {esc(grave["rival"]["note"])}</p>')
    if grave.get("wayback"):
        url = esc(grave["wayback"], quote=True)
        lines.append(f'<p class="wayback"><a href="{url}">遗体瞻仰（时光机）</a></p>')
    details = []
    timeline = grave.get("timeline") or []
    if timeline:
        items = "".join(
            f"<li><span class=\"tl-date\">{esc(point['date'])}</span>"
            f"<span class=\"tl-label\">〔{esc(point['label'])}〕</span>"
            f"<span class=\"tl-text\">{esc(point['text'])}</span></li>"
            for point in timeline)
        details.append(f"<details><summary>生平时间线</summary><ol class=\"timeline\">{items}</ol></details>")
    if grave.get("last_words"):
        details.append(f"<details><summary>遗言</summary><p>{esc(grave['last_words'])}</p></details>")
    if grave.get("relics"):
        items = "".join(f"<li>{esc(r)}</li>" for r in grave["relics"])
        details.append(f"<details><summary>陪葬品</summary><ul>{items}</ul></details>")
    if grave.get("reincarnated_as"):
        details.append(f"<details><summary>前世今生</summary><p>{name} → {esc(grave['reincarnated_as'])}</p></details>")
    if grave.get("what_if"):
        details.append(f"<details><summary>招魂（纯属虚构）</summary><p>以下纯属虚构，如有雷同，纯属巧合：{esc(grave['what_if'])}</p></details>")
    lines.extend(details)
    lines.append("</div>")
    lines.append("</article>")
    return "\n".join(lines)


def render_html(graves: list[dict], day: date | None = None) -> str:
    """自包含静态墓场页：样式与脚本全部内联，离线可打开；外部链接只有时光机 Wayback 链接和评论系统 giscus 的脚本（未配置时不加载）。"""
    day = day or TODAY
    anniversaries = death_anniversaries_on(graves, day)
    if anniversaries:
        banner = "今日忌日：" + "、".join(
            f"{g['name']}（去世 {n} 周年）" for g, n in anniversaries)
        banner_class = "today-banner anniversary"
    else:
        banner = "今日无产品忌日，墓场清静。"
        banner_class = "today-banner"
    by_zone = Counter(g.get("zone", "？") for g in graves)
    zone_text = "、".join(f"{zone}{by_zone.get(zone, 0)}座" for zone in ZONES)
    stats_text = f"共 {len(graves)} 座墓，其中{zone_text}。"
    zone_flavor = {
        "寿终正寝": "寿终正寝——走完了自己的一生，体面落幕。",
        "他杀": "他杀——不是自己不想活，是被人按下了关机键。",
        "自杀": "自杀——自己放弃了自己，留下一句没说完的话。",
        "夭折": "夭折——还没来得及长大，就先走了。",
    }
    zone_color = {"寿终正寝": "#E0A83F", "他杀": "#E0705F", "自杀": "#A98BE0", "夭折": "#7FB8DE"}
    # ---- 嵌进页面的数据（全部取自 graves.json 和已有的 CLI 常量，不新编事实）----
    year_counts = Counter(g["died"][:4] for g in graves)
    busiest_year, busiest_count = max(sorted(year_counts.items()), key=lambda item: item[1])
    festivals = {}
    for year, (m, d) in QINGMING_DATES.items():
        festivals[f"{year}-{m:02d}-{d:02d}"] = "清明节"
    for year, (m, d) in ZHONGYUAN_DATES.items():
        festivals[f"{year}-{m:02d}-{d:02d}"] = "中元节"
    data_payload = {
        "total": len(graves),
        "zoneCounts": {z: by_zone.get(z, 0) for z in ZONES},
        "zoneMembers": {z: [g["id"] for g in graves if g.get("zone") == z] for z in ZONES},
        "years": {str(y): c for y, c in sorted(year_counts.items())},
        "busiestYear": busiest_year,
        "busiestCount": busiest_count,
        "dates": [{"id": g["id"], "name": g["name"], "died": g["died"]} for g in graves if len(g["died"]) == 10],
        "lastWords": [{"name": g["name"], "text": g["last_words"]} for g in graves if g.get("last_words")],
        "festivals": festivals,
        "festivalGreetings": KEEPER_FESTIVAL_GREETINGS,
        "diyTemplates": TOMBSTONE_TEMPLATES,
        "diyDisclaimer": TOMBSTONE_JOKE_DISCLAIMER,
        "names": {g["id"]: g["name"] for g in graves},
    }
    data_script = "var GRAVEYARD_DATA = " + json.dumps(data_payload, ensure_ascii=False).replace("<", "\\u003c") + ";"
    # ---- 墓园鸟瞰图（纯内联 SVG，无外部图片）----
    ov_positions = {"寿终正寝": 120, "他杀": 350, "自杀": 580, "夭折": 810}
    ov_parts = ['<section class="overview" aria-label="墓园鸟瞰图">',
                '<h2>墓园鸟瞰</h2>',
                '<p class="overview-hint">点一块区域，直接走到那座山丘。</p>',
                '<svg viewBox="0 0 920 240" role="group" aria-label="四个墓区示意图">',
                '<text x="460" y="24" text-anchor="middle" fill="#8E96AB" font-size="13">墓园正门 · 沿小路走进四座山丘</text>']
    for zone in ZONES:
        cx = ov_positions[zone]
        color = zone_color[zone]
        count = by_zone.get(zone, 0)
        stones = ""
        for off in (-38, 0, 38):
            stones += (f'<path d="M {cx + off - 8} 168 L {cx + off - 8} 152 '
                       f'A 8 8 0 0 1 {cx + off + 8} 152 L {cx + off + 8} 168 Z" fill="#D8D2BE" fill-opacity="0.9"/>')
        ov_parts.append(
            f'<g class="ov-zone" data-zone="{zone}" tabindex="0" role="button" aria-label="{zone}区，共 {count} 座">'
            f'<ellipse cx="{cx}" cy="172" rx="104" ry="44" fill="{color}" fill-opacity="0.22" stroke="{color}" stroke-width="1.5"/>'
            f'{stones}'
            f'<text class="ov-name" x="{cx}" y="206">{zone}区</text>'
            f'<text class="ov-count" x="{cx}" y="228">{count} 座</text></g>')
    ov_parts.append('<path d="M 40 232 Q 460 200 880 232" fill="none" stroke="rgba(239, 231, 211, .35)" stroke-width="2" stroke-dasharray="8 6"/>')
    ov_parts.append('</svg></section>')
    overview_html = "\n".join(ov_parts)
    # ---- 年份筛选按钮 ----
    year_buttons = "".join(
        f'<button class="year-btn" data-year="{y}">{y} 年·{c}</button>'
        for y, c in sorted(year_counts.items()))
    year_filters = ('<div class="year-filters">'
                    '<button class="year-btn active" data-year="">全部年份</button>'
                    + year_buttons + '</div>')
    # ---- 扫墓成就 ----
    ach_defs = [
        ("first-incense", "第一炷香", "上过一炷香"),
        ("junior-keeper", "初级守墓人", "逛过 10 座墓"),
        ("one-zone", "一区扫遍", "集齐任意一个墓区"),
        ("baby-zone", "夭折区集齐", "看过聊天宝"),
        ("night-owl", "夜游者", "半夜来过墓场"),
        ("all-graves", "全墓扫遍", "逛过全部 36 座墓"),
    ]
    ach_items = "".join(
        f'<div class="ach" data-ach="{key}"><span class="ach-name">{name}</span>'
        f'<span class="ach-desc">{desc}</span></div>' for key, name, desc in ach_defs)
    achievements_html = (
        '<section class="achievements" id="achievements" aria-label="扫墓成就">'
        '<h2 class="section-title">扫墓成就</h2>'
        '<p class="ach-progress"><span id="ach-count">已扫 0/36 座</span></p>'
        '<div class="ach-bar"><div id="ach-bar-fill"></div></div>'
        f'<div class="ach-grid" id="ach-grid">{ach_items}</div>'
        '<p class="ach-note">到访和香火只记在你的浏览器里，不会上传。</p></section>')
    # ---- 忌日日历 ----
    calendar_html = (
        '<section class="calendar-sec" id="calendar-sec" aria-label="忌日日历">'
        '<h2 class="section-title">忌日日历</h2>'
        '<p class="section-sub">点亮的日子有产品忌日，点一下看看是谁。</p>'
        '<div class="cal-head"><button id="cal-prev" type="button">← 上个月</button>'
        '<span id="cal-title"></span>'
        '<button id="cal-next" type="button">下个月 →</button></div>'
        '<table class="calendar" id="calendar-table"></table>'
        '<div id="cal-detail" class="cal-detail"></div>'
        '<p class="cal-note">只有确切卒日的墓才标在日历上。</p></section>')
    # ---- 墓志铭生成器 ----
    diy_html = (
        '<section class="diy" id="diy" aria-label="墓志铭生成器">'
        '<h2 class="section-title">墓志铭生成器</h2>'
        '<p class="section-sub">给任意产品现编一块玩笑墓碑，玩笑而已，诅咒无效。</p>'
        '<div class="diy-form">'
        '<label class="sr-only" for="diy-name">产品名</label>'
        '<input id="diy-name" placeholder="产品名，如：某 App">'
        '<label class="sr-only" for="diy-born">生年</label>'
        '<input id="diy-born" placeholder="生年（可选）">'
        '<label class="sr-only" for="diy-died">卒年</label>'
        '<input id="diy-died" placeholder="卒年（可选）">'
        '<label class="sr-only" for="diy-cause">死因</label>'
        '<input id="diy-cause" placeholder="死因（可选）">'
        '<button id="diy-btn" type="button">立碑</button>'
        '</div>'
        '<div id="diy-result" class="diy-result" hidden></div></section>')
    # ---- 墓园留言墙 ----
    wall_html = (
        '<section class="comments" id="comments-wall" aria-label="墓园留言墙">'
        '<h2 class="section-title">墓园留言墙</h2>'
        '<p class="section-sub">来都来了，留句话再走。</p>'
        '<div id="wall-comments"></div></section>')
    ordered = sorted(graves, key=lambda g: g["died"])
    plots = []
    for zone in ZONES:
        zone_graves = [g for g in ordered if g.get("zone") == zone]
        if not zone_graves:
            continue
        cards = "\n".join(_grave_card_html(g, i) for i, g in enumerate(zone_graves))
        plots.append(
            f'<section class="zone-plot" data-zone="{zone}" style="--zc: {zone_color[zone]};" aria-label="{zone}区">'
            f'<div class="zone-head"><h2>{zone}区</h2><span class="zone-count">共 {len(zone_graves)} 座</span></div>'
            f'<p class="zone-flavor">{zone_flavor[zone]}</p>'
            f'<div class="stones">{cards}</div></section>'
        )
    plots_html = "\n".join(plots)
    filter_buttons = "".join(
        f'<button class="filter-btn{" active" if z == "全部" else ""}" data-zone="{z}">'
        + (f'<span class="dot" style="--zc: {zone_color[z]};" aria-hidden="true"></span>' if z in zone_color else '')
        + f'{z}</button>'
        for z in ["全部"] + ZONES)
    parts = [
        "<!DOCTYPE html>",
        '<html lang="zh-CN">',
        "<head>",
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        "<title>赛博墓场 · Internet Graveyard</title>",
        "<style>" + HTML_CSS + "</style>",
        "</head>",
        "<body>",
        '<div class="petals" id="petals" aria-hidden="true"></div>',
        '<div class="backdrop" aria-hidden="true"></div>',
        '<canvas id="sky" aria-hidden="true"></canvas>',
        '<div class="moon" aria-hidden="true"></div>',
        '<div class="vignette" aria-hidden="true"></div>',
        '<header class="masthead">',
        '<div class="masthead-top">',
        "<div>",
        "<h1>赛博墓场</h1>",
        '<p class="sub">这里安葬着那些曾经红极一时、如今只剩回忆的互联网产品。</p>',
        '<p class="keeper" id="keeper-line">守墓人老钟：今晚月色正好，慢慢逛，别急着走。</p>',
        "</div>",
        '<div class="seal" aria-hidden="true">墓</div>',
        "</div>",
        "</header>",
        '<div class="notice">',
        f'<p class="{banner_class}">{_html.escape(banner)}</p>',
        "</div>",
        f'<p class="stats">{stats_text}</p>',
        '<div class="controls"><div class="controls-inner">',
        '<div class="search-wrap"><label class="sr-only" for="search">搜索产品名</label>',
        '<input id="search" type="search" placeholder="搜索产品名，如：虾米">',
        "</div>",
        f'<div class="filters">{filter_buttons}</div>',
        year_filters,
        '<span id="result-count" role="status"></span>',
        "</div></div>",
        overview_html,
        '<main id="register">',
        plots_html,
        "</main>",
        '<p id="empty">没有找到这座墓，换个名字或者换个墓区试试。</p>',
        achievements_html,
        calendar_html,
        diy_html,
        wall_html,
        "<footer>赛博墓场 · 数据来源 data/graves.json ｜ 墓志铭为原创写作 ｜ 招魂内容纯属虚构 ｜ 时光机链接指向 web.archive.org ｜ 评论由 giscus（GitHub Discussions）提供</footer>",
        '<div id="sheet-backdrop" hidden></div>',
        '<div id="sheet" role="dialog" aria-modal="true" aria-label="墓碑详情" hidden>',
        '<div class="sheet-card">',
        '<button id="sheet-close" type="button" aria-label="关闭">×</button>',
        '<div id="sheet-body"></div>',
        '<div class="sheet-foot">',
        '<button id="sheet-prev" type="button">← 上一座</button>',
        '<button id="incense-btn" type="button"><span class="flame-dot" aria-hidden="true"></span>上香 <span id="incense-count">0</span></button>',
        '<button id="share-btn" class="share-btn" type="button">生成分享卡</button>',
        '<button id="sheet-next" type="button">下一座 →</button>',
        "</div>",
        '<div class="share-panel" id="share-panel" hidden>',
        '<canvas id="share-canvas" width="900" height="1125"></canvas>',
        '<div class="share-actions">',
        '<a id="share-download" href="#" download="graveyard-card.png">下载分享卡</a>',
        '<button id="share-close" type="button">关闭</button>',
        '</div>',
        '</div>',
        '<div class="sheet-comments" id="sheet-comments" hidden>',
        '<h3>祭拜留言</h3>',
        '<div id="grave-comments"></div>',
        '</div>',
        "</div>",
        "</div>",
        '<button class="keeper-btn" id="keeper-btn" type="button">找老钟聊聊</button>',
        '<div id="keeper-chat" role="dialog" aria-modal="true" aria-label="和守墓人老钟聊天" hidden>',
        '<div class="keeper-card">',
        '<button id="keeper-close" type="button" aria-label="关闭">×</button>',
        '<h3>守墓人老钟</h3>',
        '<p class="keeper-hello">在墓场守了三十年，什么问题都能答两句——答案都在碑上写着呢。</p>',
        '<div class="keeper-qa" id="keeper-qa">'
        '<button type="button" data-q="how-long">你在这守了多久？</button>'
        '<button type="button" data-q="top-incense">谁的香火最旺？</button>'
        '<button type="button" data-q="today">今天是谁的忌日？</button>'
        '<button type="button" data-q="busiest-year">哪年死得最多？</button>'
        '<button type="button" data-q="how-many">墓场里有多少座墓？</button>'
        '</div>',
        '<div class="keeper-answer" id="keeper-answer"></div>',
        '</div>',
        '</div>',
        "<script>" + data_script + "</script>",
        "<script>" + HTML_JS + "</script>",
        '<noscript><style>.grave { opacity: 1 !important; transform: none !important; }</style></noscript>',
        "</body>",
        "</html>",
    ]
    return "\n".join(parts)



def cmd_export(args: argparse.Namespace) -> int:
    graves = load_graves()
    if args.html:
        output = Path(args.output) if args.output else Path("docs/graveyard.html")
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(render_html(graves), encoding="utf-8")
        print(f"墓场 HTML 页已生成：{output}（共 {len(graves)} 座墓，自包含，离线可打开）")
        return 0
    output = Path(args.output) if args.output else Path("docs/graveyard.md")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(render_markdown(graves), encoding="utf-8")
    print(f"墓场页面已生成：{output}（共 {len(graves)} 座墓）")
    return 0

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="graveyard.py",
        description="赛博墓场：浏览已故互联网产品的墓志铭。",
    )
    sub = parser.add_subparsers(dest="command")

    p_list = sub.add_parser("list", help="列出所有墓，可按分类、卒年、墓区或碑级筛选。")
    p_list.add_argument("--category", help="只看某一分类，如：音乐、社交、直播。")
    p_list.add_argument("--year", type=int, help="只看某一年去世的产品，如：2019。")
    p_list.add_argument("--zone", choices=ZONES, help="只看某一墓区，如：他杀。")
    p_list.add_argument("--tier", choices=TIERS, help="只看某一碑级，如：烈士碑。")
    p_list.set_defaults(func=cmd_list)

    p_search = sub.add_parser("search", help="按关键词搜索墓志铭。")
    p_search.add_argument("keyword", nargs="+", help="关键词，如：虾米、直播、腾讯。")
    p_search.set_defaults(func=cmd_search)

    p_show = sub.add_parser("show", help="看一座墓的完整生平：时间线、遗言、陪葬品、转世、对照、时光机。")
    p_show.add_argument("name", nargs="+", help="产品名，如：虾米音乐。")
    p_show.set_defaults(func=cmd_show)

    p_random = sub.add_parser("random", help="随机挖开一座墓。")
    p_random.set_defaults(func=cmd_random)

    p_today = sub.add_parser("today", help="今日忌日：历史上的今天去世的产品。")
    p_today.set_defaults(func=cmd_today)

    p_stats = sub.add_parser("stats", help="统计：墓区、碑级、分类、卒年、最短命与最长寿。")
    p_stats.set_defaults(func=cmd_stats)

    p_worship = sub.add_parser("worship", help="上香 +1（只记本地，不进墓场数据）。")
    p_worship.add_argument("name", nargs="+", help="产品名，如：虾米音乐。")
    p_worship.set_defaults(func=cmd_worship)

    p_flower = sub.add_parser("flower", help="献花 +1（只记本地，不进墓场数据）。")
    p_flower.add_argument("name", nargs="+", help="产品名，如：虾米音乐。")
    p_flower.set_defaults(func=cmd_flower)

    p_top = sub.add_parser("top", help="香火排行榜：谁家香火最旺。")
    p_top.set_defaults(func=cmd_top)

    p_calendar = sub.add_parser("calendar", help="忌日日历：标出某个月每天的忌日。")
    p_calendar.add_argument("--month", type=int, default=None,
                            help="月份 1–12，默认当月。")
    p_calendar.set_defaults(func=cmd_calendar)

    p_cert = sub.add_parser("certificate", help="开一张死亡证明。")
    p_cert.add_argument("name", nargs="+", help="产品名，如：虾米音乐。")
    p_cert.add_argument("--out", default=None, help="写成 Markdown 文件，如：docs/cert-xiami.md。")
    p_cert.set_defaults(func=cmd_certificate)

    p_rank = sub.add_parser("rankings", help="阴间排行榜：最短命 / 最长寿 / 香火最旺 / 死因分区之最。")
    p_rank.set_defaults(func=cmd_rankings)

    p_daily = sub.add_parser("daily", help="阴间日报：今日忌日 + 最近入土 + 香火排行 + 今日宜忌。")
    p_daily.add_argument("--out", default=None, help="写成 Markdown 文件。")
    p_daily.set_defaults(func=cmd_daily)

    p_map = sub.add_parser("map", help="墓园地图：四个墓区与每区墓数。")
    p_map.set_defaults(func=cmd_map)

    p_export = sub.add_parser("export", help="生成 Markdown 墓场页面，或加 --html 生成自包含 HTML 页。")
    p_export.add_argument("--output", default=None,
                          help="输出路径，默认 Markdown 为 docs/graveyard.md，HTML 为 docs/graveyard.html。")
    p_export.add_argument("--html", action="store_true", help="生成自包含 HTML 页（离线可打开）。")
    p_export.set_defaults(func=cmd_export)

    p_keeper = sub.add_parser("keeper", help="守墓人老钟讲一座墓的故事。")
    p_keeper.set_defaults(func=cmd_keeper)

    p_night = sub.add_parser("night", help="夜游模式：月夜墓场 + 三则虚构氛围彩蛋。")
    p_night.set_defaults(func=cmd_night)

    p_summon = sub.add_parser("summon", help="招魂：看某产品如果活到 2026 会怎样（纯属虚构）。")
    p_summon.add_argument("name", nargs="+", help="产品名，如：虾米音乐。")
    p_summon.set_defaults(func=cmd_summon)

    p_autopsy = sub.add_parser("autopsy", help="验尸报告：致命伤、抢救记录、死亡时间、主治医师。")
    p_autopsy.add_argument("name", nargs="+", help="产品名，如：Google Reader。")
    p_autopsy.set_defaults(func=cmd_autopsy)

    p_relics = sub.add_parser("relics", help="遗物陈列馆：列出全部陪葬品，按墓分组。")
    p_relics.set_defaults(func=cmd_relics)

    p_ach = sub.add_parser("achievements", help="扫墓成就：已获得的称号与进度（只记本地）。")
    p_ach.set_defaults(func=cmd_achievements)

    p_lineage = sub.add_parser("lineage", help="转世图谱：前世今生的 ASCII 图与 Mermaid 流程图。")
    p_lineage.set_defaults(func=cmd_lineage)

    p_tomb = sub.add_parser("tombstone", help="墓碑 DIY：给任意产品现编一块玩笑墓碑（不进数据）。")
    p_tomb.add_argument("--name", required=True, help="产品名，如：某 App。")
    p_tomb.add_argument("--born", default=None, help="生年，如：2019。")
    p_tomb.add_argument("--died", default=None, help="卒年，如：2026。")
    p_tomb.add_argument("--cause", default=None, help="死因，如：死于内卷。")
    p_tomb.set_defaults(func=cmd_tombstone)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    # 名字/关键词支持多词（如 Google Reader）：nargs="+" 收到的是
    # 列表，这里拼回一个字符串再分发。
    for field in ("name", "keyword"):
        value = getattr(args, field, None)
        if isinstance(value, list):
            setattr(args, field, " ".join(value))
    try:
        if not getattr(args, "func", None):
            parser.print_help()
            sys.stdout.flush()
            return 0
        code = args.func(args)
        # 在 try 内主动 flush：输出若已被 head 截断，BrokenPipeError
        # 必须在这里抛出来（而不是等解释器退出时才刷缓冲，那时
        # 的报错会变成 "Exception ignored" 且拦不住，时灵时不灵）。
        sys.stdout.flush()
        return code
    except BrokenPipeError:
        # 输出被 head 等命令提前截断时，安静退出，不打印堆栈。
        devnull = os.open(os.devnull, os.O_WRONLY)
        os.dup2(devnull, sys.stdout.fileno())
        return 0


if __name__ == "__main__":
    sys.exit(main())
