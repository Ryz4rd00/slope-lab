import unittest
from claims import ANGLE, beginner_line
from build import group_slopes, nearest_resort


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


unittest.main()
