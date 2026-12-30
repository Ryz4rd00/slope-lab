import math
import os
import tempfile
import unittest
from pathlib import Path
from claims import ANGLE, NAMES, beginner_line, weekly
from genrank import is_fresh
from build import CENTERS, ai_ranks, brand_link, contrast, everyday_note, resort_facts, group_slopes, load, nearest_resort, out_of_reach, quiz_items, resort_rows, ridden_picker


class BuildTest(unittest.TestCase):
    def test_far_place_has_no_resort(self):
        self.assertIsNone(nearest_resort(33.4, 126.5))

    def test_official_angle_wins_and_longest_line_is_kept(self):
        rows = [["핑크", "easy", 300, 5, 20.0, 37.63, 128.68], ["핑크", "easy", 600, 8, 15.2, 37.63, 128.68]]
        got = group_slopes(rows, {"용평": {"max": {"핑크": 13.0}}})["용평"]
        self.assertEqual([(s["m"], s["a"], s["o"]) for s in got], [(600, 13.0, True)])

    def test_unnamed_and_park_lines_are_skipped(self):
        rows = [["-", "easy", 300, 5, 9, 37.63, 128.68], ["하프파이프", "easy", 300, 5, 9, 37.63, 128.68]]
        self.assertEqual(group_slopes(rows, {})["용평"], [])


class NameTest(unittest.TestCase):
    def test_konjiam_uses_only_matched_official_names(self):
        rows = [["Gaori", None, 380, 15, 19.5, 37.33, 127.28], ["Imyeonsu", None, 600, 18, 29.2, 37.33, 127.28]]
        got = group_slopes(rows, {}, {"곤지암": {"Gaori/380": "홈봇1·2"}}, {"곤지암": {"홈봇1·2": "중상급"}})["곤지암"]
        self.assertEqual([(s["n"], s["l"]) for s in got], [("홈봇1·2", "중상급")])


class ClaimTest(unittest.TestCase):
    def test_line_naming_two_resorts_is_not_counted(self):
        self.assertIsNone(beginner_line("초보는 곤지암이나 지산이 좋아요.", "곤지암"))

    def test_line_for_all_levels_is_not_counted(self):
        self.assertIsNone(beginner_line("하이원은 초급부터 상급까지 있습니다.", "하이원"))

    def test_plain_beginner_line_is_counted(self):
        self.assertEqual(beginner_line("- **오크밸리**: 초보에게 좋아요.", "오크밸리"), "오크밸리: 초보에게 좋아요.")

    def test_angle_pattern_needs_a_number(self):
        self.assertIsNone(ANGLE.search("경사가 완만합니다. 28면 100%"))
        self.assertTrue(ANGLE.search("평균 경사 12도 정도"))

    def test_weekly_puts_latest_first(self):
        got = weekly([("2026-12-13", "a", "용평"), ("2026-12-20", "a", "오크밸리는 초보에게 좋아요."), ("2026-12-20", "b", "용평")])
        self.assertEqual([(w["week"], w["answers"]) for w in got], [("2026-12-20", 2), ("2026-12-13", 1)])
        self.assertEqual((got[0]["beginner"]["오크밸리"], got[0]["named"]["용평"]), (1, 1))


class RankTest(unittest.TestCase):
    def claims(self, **told):
        return {"answers": 6, "with_angle": 0, "first_week": "w", "week": "w", "resorts": {r: {"beginner": told.get(r, 0)} for r in NAMES}}

    def test_same_count_shares_a_rank(self):
        ranks = ai_ranks(self.claims(하이원=8, 오크밸리=8, 용평=1))
        self.assertEqual((ranks["하이원"], ranks["오크밸리"], ranks["용평"]), (1, 1, 3))

    def test_contrast_is_hidden_when_ai_pick_is_gentler(self):
        flat, steep = [{"n": "a", "a": 5.0, "o": True, "l": "초급"}], [{"n": "b", "a": 12.0, "o": True, "l": "초급"}]
        self.assertEqual(contrast({r: flat if r == "하이원" else steep for r in CENTERS}, self.claims(하이원=8), {}), "")

    def test_out_of_reach_counts_answers_for_resorts_without_a_slope_under_the_angle(self):
        flat, steep = [{"n": "a", "a": 5.0, "o": True, "l": "초급"}], [{"n": "b", "a": 12.0, "o": True, "l": "초급"}]
        groups = {r: flat if r == "오크밸리" else steep for r in CENTERS}
        self.assertEqual(out_of_reach(groups, self.claims(하이원=8, 오크밸리=8, 곤지암=3), {}, 10), (11, 19, ["하이원", "곤지암"]))

    def test_resort_with_a_beginner_slope_missing_from_the_map_is_not_counted(self):
        groups = {r: [{"n": "b", "a": 12.0, "o": True, "l": "초급"}] for r in CENTERS}
        self.assertEqual(out_of_reach(groups, self.claims(하이원=8, 곤지암=3), {"곤지암": {}}, 10), (8, 8, ["하이원"]))


class LinkTest(unittest.TestCase):
    def test_resort_links_to_its_genrank_page(self):
        self.assertIn('href="https://www.genrank.com/ko-kr/e/%EC%9A%A9%ED%8F%89"', brand_link("용평", "x"))

    def test_resort_without_a_genrank_page_links_to_the_question(self):
        self.assertIn("/ko-kr/q/sports-best-general-7", brand_link("에덴밸리", "x"))

    def test_row_keeps_names_in_the_same_order_as_angles(self):
        slopes = [{"n": "가&나", "a": 5.0, "o": True, "l": "초급"}, {"n": "다", "a": 12.0, "o": True, "l": "중급"}]
        row = resort_rows({r: slopes for r in CENTERS}, {"resorts": {r: {"beginner": 0} for r in NAMES}}, {})
        self.assertIn('data-all="5.0,12.0"', row)
        self.assertIn('data-names="가&amp;나|다"', row)


class PickerTest(unittest.TestCase):
    slopes = [{"n": "가&나", "a": 6.4, "o": False, "l": "초급"}, {"n": "다", "a": 12.0, "o": True, "l": "중급"}]

    def test_every_slope_can_be_picked_with_its_angle(self):
        picker = ridden_picker({r: self.slopes for r in CENTERS})
        self.assertEqual(picker.count("<optgroup"), len(CENTERS))
        self.assertIn('<option value="6.4">가&amp;나, 약 6°</option><option value="12.0">다, 12.0°</option>', picker)

    def test_first_timer_starts_at_the_gentlest_beginner_slope(self):
        groups = {r: [{"n": "중", "a": 3.0, "o": True, "l": "중급"}, *self.slopes] for r in CENTERS}
        self.assertIn('<button data-limit="6.4">처음이에요</button>', ridden_picker(groups))

    def test_level_buttons_use_the_middle_angle_of_that_level(self):
        slopes = [{"n": str(a), "a": a, "o": True, "l": level} for a, level in ((6.0, "초급"), (10.0, "초급"), (14.0, "초급"), (16.0, "중급"), (20.0, "중급"), (30.0, "중급"))]
        picker = ridden_picker({r: slopes for r in CENTERS})
        self.assertIn('<button data-limit="10.0">초급은 타요</button><button data-limit="20.0">중급은 타요</button>', picker)

    def test_row_tells_the_gentlest_slope_next_to_the_ai_count(self):
        row = resort_rows({r: self.slopes for r in CENTERS}, {"resorts": {r: {"beginner": 0} for r in NAMES}}, {})
        self.assertIn("가장 완만한 곳 약 6°", row)


class QuizTest(unittest.TestCase):
    def quote(self, text):
        return {"text": text, "ai": "A", "week": "w"}

    def setup_data(self):
        groups = {r: [{"n": f"{r}1", "a": 7.0, "o": False, "l": "초급"}] for r in CENTERS}
        groups["용평"].append({"n": "레인보우1", "a": 29.7, "o": True, "l": "최상급"})
        told = {r: {"beginner": 0, "quote": None} for r in NAMES}
        told["용평"] = {"beginner": 1, "quote": self.quote("레인보우는 초보용")}
        told["오크밸리"] = {"beginner": 8, "quote": self.quote("넓다")}
        told["하이원"] = {"beginner": 5, "quote": self.quote("완만하다")}
        told["무주"] = {"beginner": 9, "quote": None}
        told["곤지암"] = {"beginner": 9, "quote": self.quote("가깝다")}
        return groups, {"resorts": told}

    def test_questions_come_from_real_quotes_and_skip_unmapped_resorts(self):
        groups, claims = self.setup_data()
        self.assertEqual([q["name"] for q in quiz_items(groups, claims, {"곤지암": {}})], ["용평 레인보우1", "오크밸리 오크밸리1", "하이원 하이원1"])

    def test_rainbow_question_is_dropped_when_the_quote_no_longer_names_it(self):
        groups, claims = self.setup_data()
        claims["resorts"]["용평"]["quote"] = self.quote("용평은 크다")
        self.assertNotIn("용평 레인보우1", [q["name"] for q in quiz_items(groups, claims, {})])


class EverydayTest(unittest.TestCase):
    def test_slopes_are_counted_against_each_legal_limit(self):
        groups = {r: [] for r in CENTERS}
        groups["무주"] = [{"n": "완만", "a": 9.0}, {"n": "같음", "a": 30.0}, {"n": "가파름", "a": 31.0}]
        note = everyday_note(groups, load("everyday.json"))
        self.assertIn("3개 중 2개는 에스컬레이터보다", note)
        self.assertIn("더 가파른 곳은 무주 가파름뿐", note)

    def test_each_resort_gets_its_own_description(self):
        slopes = [{"n": "낮은", "a": 8.0, "o": True}, {"n": "높은", "a": 31.0, "o": False}]
        self.assertEqual(resort_facts(slopes, load("everyday.json")), "2개 중 1개는 에스컬레이터(30°)보다 가파릅니다. 가장 완만한 낮은 8.0°, 가장 가파른 높은 약 31°.")
        self.assertIn("가파른 곳은 없습니다", resort_facts(slopes[:1], load("everyday.json")))

    def test_limits_match_the_law(self):
        limits = {e["id"]: e["a"] for e in load("everyday.json")}
        for name, slope in (("ramp", 1 / 12), ("parking", .17), ("stairs", 18 / 26)):
            self.assertAlmostEqual(limits[name], math.degrees(math.atan(slope)), delta=.06)

    def test_slope_open_to_all_levels_is_not_called_beginner_only(self):
        groups = group_slopes(load("osm_slopes.json"), {}, {}, load("levels.json"))
        self.assertEqual(next(s["l"] for s in groups["휘닉스"] if s["n"] == "파노라마"), "초중급")


class CacheTest(unittest.TestCase):
    def test_old_latest_answer_is_read_again_but_past_weeks_are_kept(self):
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "x.json"
            file.write_text("{}")
            os.utime(file, (0, 0))
            self.assertFalse(is_fresh(file, 3600))
            self.assertTrue(is_fresh(file, None))


unittest.main()
