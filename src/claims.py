"""AI 답 원문에서 '이 스키장은 초보에게 맞다'는 줄을 센다. 한 줄에 스키장이 하나만 나온 경우만 센다."""
import datetime
import json
import re
from pathlib import Path

from genrank import get

ROOT = Path(__file__).resolve().parent.parent
SLUG = "sports-best-general-7"
WEEKS = 10
LATEST_MAX_AGE = 6 * 3600  # 새 주가 나왔는지 6시간마다 다시 읽는다
QUOTE_MAX = 90
SENTENCE_END = re.compile(r"[다요]\.?$")
NAMES = {"곤지암": "곤지암", "비발디파크": "비발디", "하이원": "하이원", "엘리시안 강촌": "엘리시안|강촌",
         "휘닉스": "휘닉스", "용평": "용평", "알펜시아": "알펜시아", "무주": "무주|덕유산", "오크밸리": "오크밸리",
         "에덴밸리": "에덴밸리", "지산": "지산", "웰리힐리": "웰리힐리", "오투": "오투"}
BEGINNER = re.compile(r"초보|초급|입문|처음 (?:타|배|스키)")
MIXED = re.compile(r"상급|중급|고급|실력|다양한")
ANGLE = re.compile(r"\d+(?:\.\d+)?\s*(?:°|도(?![가-힣]))|경사[도각]?\s*\d|\d+\s*%\s*경사")


def named(line):
    return [k for k, p in NAMES.items() if re.search(p, line)]


def beginner_line(text, resort):
    for line in re.split(r"\n|(?<=다\.)\s|(?<=요\.)\s", text):
        if named(line) == [resort] and BEGINNER.search(line) and not MIXED.search(line):
            return re.sub(r"\s+", " ", re.sub(r"[*#|]+", " ", line)).strip(" -").replace(" :", ":")
    return None


def collect():
    latest = get(f"/questions/{SLUG}/results", max_age=LATEST_MAX_AGE)
    first = datetime.date.fromisoformat(latest["week_start"])
    answers = []
    for i in range(WEEKS):
        week = (first - datetime.timedelta(7 * i)).isoformat()
        names = get(f"/questions/{SLUG}/results", week=week)
        labels = {m["model_id"]: m["name"] for m in names["models"]}
        answers += [(week, labels.get(r["model_id"], r["model_id"]), r["response_text"] or "")
                    for r in names["responses"] if r["status"] == "ok"]
    return first.isoformat(), answers


def weekly(answers):
    """주마다 스키장 이름을 댄 답과 초보에게 권한 답을 센다. 최근 주가 먼저 온다."""
    out = []
    for week in sorted({w for w, _, _ in answers}, reverse=True):
        texts = [t for w, _, t in answers if w == week]
        out.append({"week": week, "answers": len(texts), "named": {r: sum(r in named(t) for t in texts) for r in NAMES},
                    "beginner": {r: sum(beginner_line(t, r) is not None for t in texts) for r in NAMES}})
    return out


def main():
    week, answers = collect()
    resorts = {}
    for resort in NAMES:
        lines = [(w, m, beginner_line(t, resort)) for w, m, t in answers]
        hits = [x for x in lines if x[2]]
        quotable = [x for x in hits if len(x[2]) <= QUOTE_MAX and SENTENCE_END.search(x[2])]
        resorts[resort] = {"named": sum(resort in named(t) for _, _, t in answers), "beginner": len(hits),
                           "quote": {"week": quotable[0][0], "ai": quotable[0][1], "text": quotable[0][2]} if quotable else None}
    angles = [m.group(0) for _, _, t in answers for m in ANGLE.finditer(t)]
    out = {"week": week, "first_week": min(a[0] for a in answers), "answers": len(answers),
           "with_angle": len(angles), "resorts": resorts, "weekly": weekly(answers)}
    (ROOT / "data/claims.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
    print(week, len(answers), "angles", angles)
    for k, v in sorted(resorts.items(), key=lambda t: -t[1]["beginner"]):
        print(k, v["named"], v["beginner"], v["quote"] and v["quote"]["text"][:60])


if __name__ == "__main__":
    main()
