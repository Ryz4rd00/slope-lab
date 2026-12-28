import os
import tempfile
import unittest
from pathlib import Path
from claims import ANGLE, NAMES, beginner_line, weekly
from genrank import is_fresh
from build import CENTERS, ai_ranks, brand_link, contrast, group_slopes, nearest_resort, resort_rows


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
        self.assertEqual(contrast({r: flat if r == "하이원" else steep for r in CENTERS}, self.claims(하이원=8)), "")


class LinkTest(unittest.TestCase):
    def test_resort_links_to_its_genrank_page(self):
        self.assertIn('href="https://www.genrank.com/ko-kr/e/%EC%9A%A9%ED%8F%89"', brand_link("용평", "x"))

    def test_resort_without_a_genrank_page_links_to_the_question(self):
        self.assertIn("/ko-kr/q/sports-best-general-7", brand_link("에덴밸리", "x"))

    def test_row_keeps_names_in_the_same_order_as_angles(self):
        slopes = [{"n": "가&나", "a": 5.0, "o": True, "l": "초급"}, {"n": "다", "a": 12.0, "o": True, "l": "중급"}]
        row = resort_rows({r: slopes for r in CENTERS}, {"resorts": {r: {"beginner": 0} for r in NAMES}})
        self.assertIn('data-all="5.0,12.0"', row)
        self.assertIn('data-names="가&amp;나|다"', row)


class CacheTest(unittest.TestCase):
    def test_old_latest_answer_is_read_again_but_past_weeks_are_kept(self):
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "x.json"
            file.write_text("{}")
            os.utime(file, (0, 0))
            self.assertFalse(is_fresh(file, 3600))
            self.assertTrue(is_fresh(file, None))


unittest.main()
