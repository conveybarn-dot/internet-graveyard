"""v1.2.0 丰富化测试：守墓人/夜游/招魂/验尸/遗物/成就/转世/节日/墓碑 DIY/HTML 导出。

仅用标准库 unittest，运行：python -m unittest discover -s tests -v
"""

import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "graves.json"
CLI = ROOT / "graveyard.py"


def run_cli(*args, env=None):
    merged = dict(os.environ)
    if env:
        merged.update(env)
    return subprocess.run(
        [sys.executable, str(CLI), *args],
        capture_output=True, text=True, cwd=ROOT, timeout=30, env=merged,
    )


sys.path.insert(0, str(ROOT))
import graveyard


class TestEnrichmentV12(unittest.TestCase):
    """v1.2.0 新字段：rival / what_if / autopsy / wayback。"""

    @classmethod
    def setUpClass(cls):
        cls.graves = json.loads(DATA_PATH.read_text(encoding="utf-8"))["graves"]
        cls.by_id = {g["id"]: g for g in cls.graves}

    def test_new_field_counts(self):
        self.assertGreaterEqual(sum(1 for g in self.graves if g.get("rival")), 20)
        self.assertGreaterEqual(sum(1 for g in self.graves if g.get("what_if")), 12)
        self.assertGreaterEqual(sum(1 for g in self.graves if g.get("autopsy")), 1)
        self.assertGreaterEqual(sum(1 for g in self.graves if g.get("wayback")), 1)

    def test_rival_shape(self):
        for grave in self.graves:
            rival = grave.get("rival")
            if not rival:
                continue
            self.assertTrue(rival["name"].strip())
            self.assertTrue(rival["note"].strip())
        self.assertEqual(self.by_id["xiami"]["rival"]["name"], "网易云音乐")

    def test_wayback_shape(self):
        for grave in self.graves:
            url = grave.get("wayback")
            if not url:
                continue
            self.assertTrue(url.startswith("https://web.archive.org/web/"),
                            f"{grave['id']}：时光机链接不是 web.archive.org 快照：{url}")
        self.assertNotIn("wayback", self.by_id["google-reader"],
                         "Google Reader 没有可验证的快照，应省略而不是编一个")

    def test_autopsy_shape(self):
        for grave in self.graves:
            autopsy = grave.get("autopsy")
            if not autopsy:
                continue
            self.assertTrue(autopsy["fatal_wound"].strip())
            self.assertTrue(autopsy["doctor"].strip())
            self.assertTrue(autopsy["verdict"].strip())
        self.assertIn("请愿", self.by_id["google-reader"]["autopsy"]["rescue"])

    def test_what_if_present_for_xiami(self):
        self.assertIn("2026", self.by_id["xiami"]["what_if"])


class TestNewCommandsV12(unittest.TestCase):
    def test_keeper_tells_a_grave_story(self):
        result = run_cli("keeper")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("老钟", result.stdout)
        self.assertIn("墓志铭", result.stdout)
        graves = json.loads(DATA_PATH.read_text(encoding="utf-8"))["graves"]
        self.assertTrue(any(g["name"] in result.stdout for g in graves),
                        "守墓人讲的故事里应出现一座墓的名字")

    def test_night_is_labeled_fiction(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = {"GRAVEYARD_STATE_FILE": str(Path(tmp) / "state.json")}
            result = run_cli("night", env=env)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("氛围彩蛋", result.stdout)
        self.assertIn("虚构", result.stdout)
        self.assertIn("今晚墓场什么也没真的发生", result.stdout)

    def test_summon_shows_fiction_label(self):
        result = run_cli("summon", "虾米音乐")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("以下纯属虚构，如有雷同，纯属巧合", result.stdout)
        self.assertIn("如果虾米活到 2026", result.stdout)

    def test_summon_no_script(self):
        result = run_cli("summon", "多米音乐")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("没有招魂剧本", result.stdout)

    def test_autopsy_with_data(self):
        result = run_cli("autopsy", "Google Reader")
        self.assertEqual(result.returncode, 0, result.stderr)
        for needle in ("验尸报告", "致命伤", "抢救记录", "请愿",
                       "主治医师：Google", "验尸官结论"):
            self.assertIn(needle, result.stdout)

    def test_autopsy_without_data_falls_back(self):
        result = run_cli("autopsy", "ofo小黄车")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("验尸报告", result.stdout)
        self.assertIn("抢救记录不详", result.stdout)
        self.assertIn("致命伤", result.stdout)

    def test_relics_lists_all(self):
        result = run_cli("relics")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("遗物陈列馆", result.stdout)
        self.assertIn("30 首歌告别歌单", result.stdout)
        self.assertIn("虾米音乐", result.stdout)

    def test_show_rival_and_wayback(self):
        result = run_cli("show", "虾米音乐")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("扎心对照", result.stdout)
        self.assertIn("网易云音乐", result.stdout)
        self.assertIn("遗体瞻仰（时光机）", result.stdout)
        self.assertIn("web.archive.org", result.stdout)

    def test_lineage_contains_known_link(self):
        result = run_cli("lineage")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("转世图谱", result.stdout)
        self.assertIn("摩拜单车 → 美团单车", result.stdout)
        self.assertIn("共 12 条", result.stdout)

    def test_tombstone_diy_disclaimer(self):
        result = run_cli("tombstone", "--name", "某App", "--born", "2019",
                         "--died", "2026", "--cause", "死于内卷")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("玩笑而已，诅咒无效，请勿当真", result.stdout)
        self.assertIn("某App", result.stdout)
        graves = json.loads(DATA_PATH.read_text(encoding="utf-8"))["graves"]
        self.assertEqual(len(graves), 36)
        self.assertNotIn("某App", [g["name"] for g in graves])

    def test_export_md_has_lineage_mermaid(self):
        out = Path(__file__).resolve().parent / "tmp-graveyard3.md"
        try:
            result = run_cli("export", "--output", str(out))
            self.assertEqual(result.returncode, 0, result.stderr)
            text = out.read_text(encoding="utf-8")
            self.assertIn("转世图谱", text)
            self.assertIn("```mermaid", text)
            self.assertIn("flowchart TD", text)
            self.assertIn("摩拜单车", text)
        finally:
            out.unlink(missing_ok=True)


class TestAchievements(unittest.TestCase):
    """扫墓成就：只写本地状态文件，绝不污染 graves.json。"""

    def test_achievements_progress_in_temp_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            state_file = str(Path(tmp) / "state.json")
            env = {"GRAVEYARD_STATE_FILE": state_file}
            result = run_cli("achievements", env=env)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("0/6", result.stdout)
            self.assertIn("第一炷香", result.stdout)
            self.assertIn("未获得", result.stdout)
            run_cli("worship", "虾米音乐", env=env)
            result = run_cli("achievements", env=env)
            self.assertIn("[已获得] 第一炷香", result.stdout)
            for name in ("人人网", "开心网", "腾讯朋友", "腾讯微博", "雅虎中国",
                         "Google+", "Orkut", "Google Buzz", "MSN 中国", "米聊"):
                run_cli("show", name, env=env)
            result = run_cli("achievements", env=env)
            self.assertIn("[已获得] 初级守墓人", result.stdout)
            run_cli("show", "聊天宝", env=env)
            result = run_cli("achievements", env=env)
            self.assertIn("[已获得] 夭折区集齐", result.stdout)
            self.assertIn("[已获得] 一区扫遍", result.stdout)
            run_cli("night", env=env)
            result = run_cli("achievements", env=env)
            self.assertIn("[已获得] 夜游者", result.stdout)
            self.assertIn("全墓扫遍", result.stdout)
            before = DATA_PATH.read_text(encoding="utf-8")
            self.assertEqual(len(json.loads(before)["graves"]), 36)

    def test_achievements_state_file_uses_env_override(self):
        with tempfile.TemporaryDirectory() as tmp:
            state_file = Path(tmp) / "custom-state.json"
            env = {"GRAVEYARD_STATE_FILE": str(state_file)}
            run_cli("worship", "虾米音乐", env=env)
            self.assertTrue(state_file.exists())
            data = json.loads(state_file.read_text(encoding="utf-8"))
            self.assertEqual(data["incense"].get("xiami"), 1)
            self.assertIn("xiami", data.get("visits", {}))


class TestFestivals(unittest.TestCase):
    """节日特别版：纯函数，注入假日期可测，不依赖真实今天。"""

    @classmethod
    def setUpClass(cls):
        cls.graves = json.loads(DATA_PATH.read_text(encoding="utf-8"))["graves"]

    def test_qingming_dates(self):
        self.assertEqual(graveyard.festival_on(date(2026, 4, 5)), "清明节")
        self.assertEqual(graveyard.festival_on(date(2027, 4, 5)), "清明节")
        self.assertEqual(graveyard.festival_on(date(2028, 4, 4)), "清明节")
        self.assertIsNone(graveyard.festival_on(date(2026, 4, 4)))
        self.assertIsNone(graveyard.festival_on(date(2029, 4, 5)),
                         "只覆盖 2026-2028 年，2029 年无特别版")

    def test_zhongyuan_dates(self):
        self.assertEqual(graveyard.festival_on(date(2026, 8, 27)), "中元节")
        self.assertEqual(graveyard.festival_on(date(2027, 8, 16)), "中元节")
        self.assertEqual(graveyard.festival_on(date(2028, 9, 3)), "中元节")
        self.assertIsNone(graveyard.festival_on(date(2026, 8, 28)))

    def test_death_anniversary_years(self):
        result = graveyard.death_anniversaries_on(self.graves, date(2026, 2, 5))
        self.assertEqual([(g["name"], n) for g, n in result], [("虾米音乐", 5)])
        result = graveyard.death_anniversaries_on(self.graves, date(2027, 7, 1))
        self.assertEqual([(g["name"], n) for g, n in result], [("Google Reader", 14)])

    def test_daily_qingming_special_edition(self):
        text = graveyard.daily_markdown(self.graves, date(2026, 4, 5))
        self.assertIn("清明节特别版", text)

    def test_daily_zhongyuan_special_edition(self):
        text = graveyard.daily_markdown(self.graves, date(2027, 8, 16))
        self.assertIn("中元节特别版", text)

    def test_daily_anniversary_announcement(self):
        text = graveyard.daily_markdown(self.graves, date(2026, 2, 5))
        self.assertIn("今年是虾米音乐去世5周年", text)

    def test_keeper_festival_greeting(self):
        grave = next(g for g in self.graves if g["id"] == "xiami")
        text = graveyard.keeper_text(grave, date(2026, 4, 5))
        self.assertIn("清明", text)
        self.assertIn("虾米音乐", text)




class TestHtmlExport(unittest.TestCase):
    def test_html_export_all_graves_and_effects(self):
        out = Path(__file__).resolve().parent / "tmp-graveyard.html"
        try:
            result = run_cli("export", "--html", "--output", str(out))
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue(out.exists())
            text = out.read_text(encoding="utf-8")
            graves = json.loads(DATA_PATH.read_text(encoding="utf-8"))["graves"]
            for grave in graves:
                self.assertIn(grave["name"], text, "HTML 缺了 " + grave["name"])
            for needle in ('class="seal"', 'class="grave"', "epitaph",
                           "filter-btn", 'id="search"', "today-banner", "data-zone",
                           'id="register"', 'id="empty"',
                           'id="sky"', 'class="stone"', 'id="sheet"',
                           'class="zone-plot"', 'id="keeper-line"',
                           'class="moon"', 'id="sheet-body"',
                           'class="overview"', 'class="year-btn"',
                           'id="achievements"', 'id="ach-grid"',
                           'id="calendar-table"', 'id="diy-result"',
                           'id="keeper-chat"', 'id="keeper-btn"',
                           'id="share-canvas"', 'id="wall-comments"',
                           'id="grave-comments"', 'class="timeline"',
                           'R_kgDOWBW8iw', 'graveyard-web-v1',
                           'id="petals"', 'GRAVEYARD_DATA'):
                self.assertIn(needle, text, "HTML 缺动效/交互标记：" + needle)
            self.assertEqual(text.count('class="grave"'), 36, "HTML 应正好有 36 座墓")
            self.assertEqual(text.count('class="zone-plot"'), 4, "HTML 应有 4 个墓区山丘")
            urls = set(re.findall(r"https?://[^\s\"'<>]+", text))
            self.assertTrue(urls, "HTML 应至少包含时光机链接")
            for url in urls:
                self.assertTrue(
                    url.startswith("https://web.archive.org/")
                    or url == "https://giscus.app/client.js",
                    "HTML 有非 Wayback、非 giscus 外部链接：" + url)
            self.assertIn("https://giscus.app/client.js", urls,
                          "应引用 giscus 评论脚本（未配置时不加载）")
            self.assertNotIn("<link", text)
            self.assertNotIn("src=\"http", text)
        finally:
            out.unlink(missing_ok=True)

    def test_no_fullwidth_brackets_in_code(self):
        code = (ROOT / "graveyard.py").read_text(encoding="utf-8")
        self.assertNotIn("\u3010", code)
        self.assertNotIn("\u3011", code)
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertNotIn("\u3010", readme)
        self.assertNotIn("\u3011", readme)


class TestHtmlUpgrades(unittest.TestCase):
    """大升级：鸟瞰图/年份筛选/成就/日历/DIY/老钟/午夜/节日/giscus。"""

    @classmethod
    def setUpClass(cls):
        cls.out = Path(__file__).resolve().parent / "tmp-graveyard-upgrades.html"
        result = run_cli("export", "--html", "--output", str(cls.out))
        assert result.returncode == 0, result.stderr
        cls.html = cls.out.read_text(encoding="utf-8")
        cls.graves = json.loads(DATA_PATH.read_text(encoding="utf-8"))["graves"]

    @classmethod
    def tearDownClass(cls):
        cls.out.unlink(missing_ok=True)

    def test_year_filter_buttons(self):
        self.assertIn('data-year="2019"', self.html)
        self.assertIn("2019 年·7", self.html)
        self.assertIn('data-year="2011"', self.html)
        self.assertIn('class="year-btn active" data-year=""', self.html)

    def test_achievements_six_names(self):
        for name in ("第一炷香", "初级守墓人", "一区扫遍", "夭折区集齐", "夜游者", "全墓扫遍"):
            self.assertIn(name, self.html)

    def test_giscus_config_in_one_place(self):
        self.assertEqual(self.html.count("R_kgDOWBW8iw"), 1,
                         "giscus repoId 应只出现在配置处")
        self.assertEqual(self.html.count("DIC_kwDOWBW8i84DMXDr"), 1)
        self.assertNotIn("GISCUS_REPO_ID", self.html)
        self.assertNotIn("GISCUS_CATEGORY_ID", self.html)
        self.assertIn("conveybarn-dot/internet-graveyard", self.html)
        self.assertIn("留言功能正在接入中", self.html)
        self.assertIn("祭拜留言", self.html)
        self.assertIn("墓园留言墙", self.html)

    def test_festival_dates_embedded(self):
        for needle in ('"2026-04-05": "清明节"', '"2027-04-05": "清明节"',
                       '"2028-04-04": "清明节"', '"2026-08-27": "中元节"',
                       '"2027-08-16": "中元节"', '"2028-09-03": "中元节"'):
            self.assertIn(needle, self.html)

    def test_midnight_last_words_all_verified(self):
        verified = [g for g in self.graves if g.get("last_words")]
        self.assertEqual(len(verified), 11)
        for grave in verified:
            self.assertIn(grave["last_words"][:20], self.html,
                          "午夜彩蛋缺遗言：" + grave["name"])

    def test_diy_disclaimer_and_templates(self):
        self.assertIn("玩笑而已，诅咒无效，请勿当真", self.html)
        self.assertIn("它来过，红过一阵", self.html)

    def test_timeline_is_vertical_list(self):
        self.assertIn('<ol class="timeline">', self.html)
        self.assertIn("tl-date", self.html)

    def test_incense_persisted_in_local_storage(self):
        self.assertIn("localStorage", self.html)
        self.assertIn("graveyard-web-v1", self.html)
        self.assertNotIn("incenseMemory", self.html)


if __name__ == "__main__":
    unittest.main()
