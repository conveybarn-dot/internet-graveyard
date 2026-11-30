"""赛博墓场的冒烟测试：数据有效性 + CLI 全部命令。

仅用标准库 unittest，运行：python -m unittest discover -s tests -v
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "graves.json"
CLI = ROOT / "graveyard.py"

REQUIRED_FIELDS = {
    "id", "name", "name_en", "category", "company",
    "born", "died", "age_years", "cause_of_death", "epitaph", "sources",
}


def run_cli(*args, env=None):
    merged = dict(os.environ)
    if env:
        merged.update(env)
    return subprocess.run(
        [sys.executable, str(CLI), *args],
        capture_output=True, text=True, cwd=ROOT, timeout=30, env=merged,
    )


def parse_date(text):
    parts = text.split("-")
    return date(int(parts[0]), int(parts[1]) if len(parts) > 1 else 1,
                int(parts[2]) if len(parts) > 2 else 1)


class TestData(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
        cls.graves = cls.data["graves"]

    def test_json_loads_and_has_graves(self):
        self.assertGreaterEqual(len(self.graves), 30, "墓的数量不应少于 30 座")

    def test_required_fields_present(self):
        for grave in self.graves:
            missing = REQUIRED_FIELDS - set(grave)
            self.assertEqual(missing, set(), f"{grave.get('id')} 缺字段：{missing}")

    def test_no_duplicate_ids(self):
        ids = [g["id"] for g in self.graves]
        self.assertEqual(len(ids), len(set(ids)), "id 出现重复")

    def test_dates_sane(self):
        today = date.today()
        for grave in self.graves:
            born, died = parse_date(grave["born"]), parse_date(grave["died"])
            self.assertLess(born, died, f"{grave['id']}：卒年早于生年")
            self.assertLessEqual(died, today, f"{grave['id']}：卒日在未来")
            self.assertLessEqual(born, today, f"{grave['id']}：生日在未来")

    def test_age_years_consistent(self):
        for grave in self.graves:
            born, died = parse_date(grave["born"]), parse_date(grave["died"])
            expected = died.year - born.year - ((died.month, died.day) < (born.month, born.day))
            self.assertEqual(grave["age_years"], expected,
                             f"{grave['id']}：age_years 应为 {expected}")

    def test_epitaph_present_and_original_length(self):
        for grave in self.graves:
            self.assertTrue(grave["epitaph"].strip(), f"{grave['id']}：墓志铭为空")
            self.assertGreaterEqual(len(grave["epitaph"]), 10, f"{grave['id']}：墓志铭过短")
            self.assertTrue(grave["cause_of_death"].strip(), f"{grave['id']}：死因缺失")

    def test_sources_are_urls(self):
        for grave in self.graves:
            self.assertTrue(grave["sources"], f"{grave['id']}：没有来源")
            for url in grave["sources"]:
                self.assertTrue(url.startswith(("http://", "https://")),
                                f"{grave['id']}：来源不是 URL：{url}")

    def test_categories_known(self):
        allowed = {"社交", "音乐", "视频", "直播", "出行", "手机", "工具", "问答", "博客", "通讯"}
        for grave in self.graves:
            self.assertIn(grave["category"], allowed, f"{grave['id']}：未知分类")


class TestCLI(unittest.TestCase):
    def test_list(self):
        result = run_cli("list")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("人人网", result.stdout)
        self.assertIn("虾米音乐", result.stdout)

    def test_list_filter_category(self):
        result = run_cli("list", "--category", "音乐")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("虾米音乐", result.stdout)
        self.assertNotIn("人人网", result.stdout)

    def test_list_filter_year(self):
        result = run_cli("list", "--year", "2019")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("熊猫直播", result.stdout)
        self.assertNotIn("虾米音乐", result.stdout)

    def test_search(self):
        result = run_cli("search", "虾米")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("虾米音乐", result.stdout)

    def test_search_no_result(self):
        result = run_cli("search", "不存在的产品XYZ")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("没有找到", result.stdout)

    def test_random(self):
        result = run_cli("random")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("墓志铭", result.stdout)

    def test_today(self):
        result = run_cli("today")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("今日忌日", result.stdout)

    def test_stats(self):
        result = run_cli("stats")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("最短命", result.stdout)
        self.assertIn("最长寿", result.stdout)
        self.assertIn("死亡最多的一年", result.stdout)

    def test_export(self):
        out = Path(__file__).resolve().parent / "tmp-graveyard.md"
        try:
            result = run_cli("export", "--output", str(out))
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue(out.exists())
            text = out.read_text(encoding="utf-8")
            self.assertIn("# 🪦 赛博墓场", text)
            self.assertIn("虾米音乐", text)
        finally:
            out.unlink(missing_ok=True)

    def test_help_in_chinese(self):
        result = run_cli("--help")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("赛博墓场", result.stdout)


class TestDisplay(unittest.TestCase):
    """回归测试：约数标记只应出现在不完整的日期上，不能安到确切卒日上。"""

    def test_fmt_date_partial_gets_yue(self):
        sys.path.insert(0, str(ROOT))
        import graveyard
        self.assertTrue(graveyard.fmt_date("2009-01").startswith("约"))
        self.assertTrue(graveyard.fmt_date("2019-12").startswith("约"))

    def test_fmt_date_full_has_no_yue(self):
        sys.path.insert(0, str(ROOT))
        import graveyard
        self.assertEqual(graveyard.fmt_date("2013-07-21"), "2013-07-21")
        self.assertEqual(graveyard.fmt_date("2021-02-05"), "2021-02-05")

    def test_tombstone_does_not_mark_exact_death_approximate(self):
        sys.path.insert(0, str(ROOT))
        import graveyard
        grave = next(g for g in json.loads(DATA_PATH.read_text(encoding="utf-8"))["graves"]
                     if g["id"] == "xiami")
        self.assertIn("卒于 2021-02-05", graveyard.tombstone(grave))
        self.assertNotIn("卒于 约", graveyard.tombstone(grave))


class TestZonesTiers(unittest.TestCase):
    """墓区与碑级：每座墓都有，且在允许的集合里。"""

    @classmethod
    def setUpClass(cls):
        cls.graves = json.loads(DATA_PATH.read_text(encoding="utf-8"))["graves"]

    def test_zone_values_allowed(self):
        allowed = {"寿终正寝", "他杀", "自杀", "夭折"}
        for grave in self.graves:
            self.assertIn(grave.get("zone"), allowed, f"{grave['id']}：未知墓区")

    def test_tier_values_allowed(self):
        allowed = {"烈士碑", "普通碑", "衣冠冢"}
        for grave in self.graves:
            self.assertIn(grave.get("tier"), allowed, f"{grave['id']}：未知碑级")

    def test_zone_counts(self):
        counts = Counter(g["zone"] for g in self.graves)
        self.assertEqual(dict(counts), {"他杀": 18, "自杀": 12, "寿终正寝": 5, "夭折": 1})

    def test_tier_counts(self):
        counts = Counter(g["tier"] for g in self.graves)
        self.assertEqual(dict(counts), {"烈士碑": 8, "普通碑": 25, "衣冠冢": 3})

    def test_liaotianbao_is_infant_death(self):
        grave = next(g for g in self.graves if g["id"] == "liaotianbao")
        self.assertEqual(grave["zone"], "夭折")
        self.assertEqual(grave["age_years"], 0)


class TestNewFields(unittest.TestCase):
    """时间线 / 遗言 / 陪葬品 / 转世：只写可核实的，缺失就是缺失。"""

    @classmethod
    def setUpClass(cls):
        cls.graves = json.loads(DATA_PATH.read_text(encoding="utf-8"))["graves"]
        cls.by_id = {g["id"]: g for g in cls.graves}

    def test_timeline_present_for_all(self):
        with_timeline = [g for g in self.graves if g.get("timeline")]
        self.assertGreaterEqual(len(with_timeline), 20, "时间线覆盖不应少于 20 座墓")

    def test_timeline_shape_and_order(self):
        allowed_labels = {"出生", "巅峰", "转折", "死亡", "身后", "告别"}
        for grave in self.graves:
            for point in grave.get("timeline", []):
                self.assertIn("date", point)
                self.assertIn("label", point)
                self.assertIn("text", point)
                self.assertIn(point["label"], allowed_labels, f"{grave['id']}：未知标签")
                self.assertTrue(point["text"].strip(), f"{grave['id']}：时间线文字为空")
                parse_date(point["date"])  # 日期必须能解析
            # 时间线按年月不降序（日期精度有年/月/日三种，按年月比）
            keys = [(parse_date(p["date"]).year, parse_date(p["date"]).month)
                    for p in grave.get("timeline", [])]
            self.assertEqual(keys, sorted(keys), f"{grave['id']}：时间线乱序")

    def test_timeline_starts_with_birth_ends_with_death(self):
        for grave in self.graves:
            timeline = grave.get("timeline", [])
            if not timeline:
                continue
            self.assertEqual(timeline[0]["label"], "出生", f"{grave['id']}：时间线应从出生开始")
            labels = [p["label"] for p in timeline]
            self.assertIn("死亡", labels, f"{grave['id']}：时间线缺死亡点")

    def test_last_words_only_where_verified(self):
        with_words = [g for g in self.graves if g.get("last_words")]
        self.assertEqual(len(with_words), 11, "遗言应为 11 条已核实的公告原话")
        xiami = self.by_id["xiami"]
        self.assertIn("我们始终相信音乐的力量", xiami["last_words"])
        self.assertIn("快播模式", self.by_id["qvod"]["last_words"])
        self.assertIn("熊猫精神", self.by_id["panda-tv"]["last_words"])
        # 没核实原话的墓，遗言必须留空，不能编
        for gid in ("renren", "ofo", "kaixin001", "duomi"):
            self.assertNotIn("last_words", self.by_id[gid], f"{gid}：遗言未核实，不应编造")

    def test_relics_shape(self):
        with_relics = [g for g in self.graves if g.get("relics")]
        self.assertGreaterEqual(len(with_relics), 20)
        for grave in with_relics:
            self.assertIsInstance(grave["relics"], list)
            for relic in grave["relics"]:
                self.assertTrue(relic.strip(), f"{grave['id']}：陪葬品为空")
        self.assertIn("30 首歌告别歌单",
                      "；".join(self.by_id["xiami"]["relics"]))

    def test_reincarnation_only_real_continuations(self):
        with_re = [g for g in self.graves if g.get("reincarnated_as")]
        self.assertEqual(len(with_re), 12)
        self.assertEqual(self.by_id["mobike"]["reincarnated_as"], "美团单车")
        self.assertIn("优酷", self.by_id["tudou"]["reincarnated_as"])
        self.assertEqual(self.by_id["qianqian-jingting"]["reincarnated_as"], "百度音乐")
        # Vine 的“灵魂活在 TikTok”是比喻，不是转世，必须留空
        self.assertNotIn("reincarnated_as", self.by_id["vine"])
        self.assertNotIn("reincarnated_as", self.by_id["google-reader"])


class TestNewCommands(unittest.TestCase):
    def test_list_filter_zone(self):
        result = run_cli("list", "--zone", "夭折")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("聊天宝", result.stdout)
        self.assertNotIn("虾米音乐", result.stdout)

    def test_list_filter_tier(self):
        result = run_cli("list", "--tier", "烈士碑")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("虾米音乐", result.stdout)
        self.assertIn("快播", result.stdout)
        self.assertNotIn("聊天宝", result.stdout)

    def test_list_shows_zone_and_tier(self):
        result = run_cli("list", "--category", "音乐")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("墓区：他杀", result.stdout)
        self.assertIn("碑级：烈士碑", result.stdout)

    def test_search_tier_keyword(self):
        result = run_cli("search", "烈士碑")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("虾米音乐", result.stdout)

    def test_show_xiami_full(self):
        result = run_cli("show", "虾米音乐")
        self.assertEqual(result.returncode, 0, result.stderr)
        for needle in ("墓志铭", "生平时间线", "遗言", "陪葬品",
                       "墓区：他杀", "碑级：烈士碑", "我们始终相信音乐的力量"):
            self.assertIn(needle, result.stdout)

    def test_show_reincarnation(self):
        result = run_cli("show", "摩拜单车")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("前世今生", result.stdout)
        self.assertIn("美团单车", result.stdout)

    def test_show_unknown_returns_error(self):
        result = run_cli("show", "不存在的产品XYZ")
        self.assertEqual(result.returncode, 1)
        self.assertIn("没有叫", result.stdout)

    def test_stats_shows_zones_and_tiers(self):
        result = run_cli("stats")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("按墓区", result.stdout)
        self.assertIn("他杀：18 个", result.stdout)
        self.assertIn("按碑级", result.stdout)
        self.assertIn("烈士碑：8 个", result.stdout)

    def test_list_piped_to_head_exits_cleanly(self):
        # 回归测试：list | head 提前截断输出时，不应打印 BrokenPipe 堆栈。
        proc = subprocess.run(
            f"{sys.executable} {CLI} list | head -2",
            shell=True, capture_output=True, text=True, cwd=ROOT, timeout=30,
        )
        self.assertEqual(proc.returncode, 0)
        self.assertNotIn("Traceback", proc.stderr)
        self.assertNotIn("BrokenPipeError", proc.stderr)

    def test_calendar_february(self):
        result = run_cli("calendar", "--month", "2")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("虾米音乐", result.stdout)
        self.assertIn("2 月 5 日", result.stdout)
        self.assertIn("悟空问答", result.stdout)

    def test_calendar_excludes_approximate_month_only(self):
        # ofo 卒日只到月份（2019-12），不能算在 12 月 1 日的忌日里
        result = run_cli("calendar", "--month", "12")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("ofo小黄车", result.stdout)

    def test_calendar_bad_month(self):
        result = run_cli("calendar", "--month", "13")
        self.assertEqual(result.returncode, 1)
        self.assertIn("月份不对", result.stdout)

    def test_certificate_stdout(self):
        result = run_cli("certificate", "虾米音乐")
        self.assertEqual(result.returncode, 0, result.stderr)
        for needle in ("死亡证明", "兹证明", "逝世", "享年 13 岁",
                       "墓区：他杀", "赛博墓场管理处"):
            self.assertIn(needle, result.stdout)

    def test_certificate_out_file(self):
        out = Path(__file__).resolve().parent / "tmp-cert.md"
        try:
            result = run_cli("certificate", "摩拜单车", "--out", str(out))
            self.assertEqual(result.returncode, 0, result.stderr)
            text = out.read_text(encoding="utf-8")
            self.assertIn("# 死亡证明", text)
            self.assertIn("前世今生", text)
            self.assertIn("美团单车", text)
        finally:
            out.unlink(missing_ok=True)

    def test_rankings(self):
        result = run_cli("rankings")
        self.assertEqual(result.returncode, 0, result.stderr)
        for needle in ("最短命", "最长寿", "香火最旺", "死因分区之最",
                       "聊天宝", "他杀的最多"):
            self.assertIn(needle, result.stdout)

    def test_daily_stdout(self):
        result = run_cli("daily")
        self.assertEqual(result.returncode, 0, result.stderr)
        for needle in ("阴间日报", "今日忌日", "最近入土", "香火排行", "今日宜忌",
                       "人人网"):
            self.assertIn(needle, result.stdout)

    def test_daily_out_file(self):
        out = Path(__file__).resolve().parent / "tmp-daily.md"
        try:
            result = run_cli("daily", "--out", str(out))
            self.assertEqual(result.returncode, 0, result.stderr)
            text = out.read_text(encoding="utf-8")
            self.assertIn("# 📰 阴间日报", text)
            self.assertIn("## 最近入土", text)
        finally:
            out.unlink(missing_ok=True)

    def test_map(self):
        result = run_cli("map")
        self.assertEqual(result.returncode, 0, result.stderr)
        for needle in ("墓园地图", "他杀区", "18 座", "自杀区", "12 座",
                       "寿终正寝区", "5 座", "夭折区", "1 座", "聊天宝"):
            self.assertIn(needle, result.stdout)

    def test_export_has_new_sections(self):
        out = Path(__file__).resolve().parent / "tmp-graveyard2.md"
        try:
            result = run_cli("export", "--output", str(out))
            self.assertEqual(result.returncode, 0, result.stderr)
            text = out.read_text(encoding="utf-8")
            for needle in ("墓区与碑级", "墓园地图", "烈士碑",
                           "生平时间线", "前世今生", "陪葬品"):
                self.assertIn(needle, text)
        finally:
            out.unlink(missing_ok=True)


class TestWorship(unittest.TestCase):
    """上香/献花：只写本地文件，绝不污染 data/graves.json。"""

    def test_worship_flower_persist_and_top(self):
        with tempfile.TemporaryDirectory() as tmp:
            incense_file = str(Path(tmp) / "incense.json")
            env = {"GRAVEYARD_INCENSE_FILE": incense_file}
            for _ in range(2):
                result = run_cli("worship", "虾米音乐", env=env)
                self.assertEqual(result.returncode, 0, result.stderr)
            result = run_cli("flower", "虾米音乐", env=env)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("累计 1 朵", result.stdout)
            result = run_cli("flower", "Google Reader", env=env)
            self.assertEqual(result.returncode, 0, result.stderr)
            data = json.loads(Path(incense_file).read_text(encoding="utf-8"))
            self.assertEqual(data["incense"].get("xiami"), 2)
            self.assertEqual(data["flowers"].get("xiami"), 1)
            self.assertEqual(data["flowers"].get("google-reader"), 1)
            result = run_cli("top", env=env)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("虾米音乐", result.stdout)
            self.assertLess(result.stdout.index("虾米音乐"),
                            result.stdout.index("Google Reader"))
            # show 也能看到香火数
            result = run_cli("show", "虾米音乐", env=env)
            self.assertIn("上香 2 柱", result.stdout)
            self.assertIn("献花 1 朵", result.stdout)

    def test_top_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = {"GRAVEYARD_INCENSE_FILE": str(Path(tmp) / "incense.json")}
            result = run_cli("top", env=env)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("还没有人上过香", result.stdout)

    def test_worship_unknown_returns_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = {"GRAVEYARD_INCENSE_FILE": str(Path(tmp) / "incense.json")}
            result = run_cli("worship", "不存在的产品XYZ", env=env)
            self.assertEqual(result.returncode, 1)
            self.assertFalse(Path(tmp, "incense.json").exists())

    def test_worship_never_touches_graves_json(self):
        before = DATA_PATH.read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as tmp:
            env = {"GRAVEYARD_INCENSE_FILE": str(Path(tmp) / "incense.json")}
            run_cli("worship", "虾米音乐", env=env)
            run_cli("flower", "虾米音乐", env=env)
        after = DATA_PATH.read_text(encoding="utf-8")
        self.assertEqual(before, after, "上香/献花绝不能改动 data/graves.json")
        for grave in json.loads(after)["graves"]:
            self.assertNotIn("incense", grave)
            self.assertNotIn("flowers", grave)


if __name__ == "__main__":
    unittest.main()


class TestMultiWordNames(unittest.TestCase):
    """回归测试：带空格的产品名（如 Google Reader）不用加引号也能用。"""

    def test_show_multi_word_name_without_quotes(self):
        result = run_cli("show", "Google", "Reader")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Google Reader", result.stdout)

    def test_autopsy_multi_word_name_without_quotes(self):
        result = run_cli("autopsy", "Google", "Reader")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("验尸", result.stdout)

    def test_search_multi_word_keyword(self):
        result = run_cli("search", "Google", "Reader")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Google Reader", result.stdout)
