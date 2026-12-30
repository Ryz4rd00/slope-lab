"""슬로프 자료와 AI 답 집계를 묶어 정적 페이지를 만든다. 실행: python3 src/build.py"""
import html
import json
import math
import os
import re
import shutil
import statistics
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE_URL = os.environ.get("SITE_URL", "http://localhost:8765").rstrip("/")
GENRANK = "https://www.genrank.com/ko-kr"
QUESTION_URL = f"{GENRANK}/q/sports-best-general-7"
# 질문 페이지에서 스키장 이름을 누르면 열리는 주소. 에덴밸리는 GenRank에 페이지가 없다(2026-12-28 확인)
BRAND_PAGES = {"곤지암": "곤지암", "비발디파크": "비발디파크", "하이원": "하이원", "엘리시안 강촌": "엘리시안-강촌", "휘닉스": "휘닉스-파크",
               "용평": "용평", "알펜시아": "알펜시아", "무주": "무주-덕유산-리조트", "오크밸리": "오크밸리"}
RULER_MAX = 40
CENTERS = {
    "곤지암": ("konjiam", 37.337, 127.294), "비발디파크": ("vivaldi", 37.645, 127.68),
    "하이원": ("high1", 37.205, 128.83), "엘리시안 강촌": ("elysian", 37.817, 127.588),
    "휘닉스": ("phoenix", 37.58, 128.32), "용평": ("yongpyong", 37.635, 128.685),
    "알펜시아": ("alpensia", 37.657, 128.672), "무주": ("muju", 35.885, 127.74),
    "오크밸리": ("oakvalley", 37.41, 127.815), "에덴밸리": ("edenvalley", 35.427, 128.985),
}
LEVELS = {"novice": "초급", "easy": "초급", "intermediate": "중급", "advanced": "상급", "expert": "최상급"}
MAX_DISTANCE_DEG = 0.05
SKIP_WORDS = ("파이프", "파크", "크로스", "썰매", "슬로프스타일", "강습")


def load(name):
    return json.loads((ROOT / "data" / name).read_text())


def nearest_resort(lat, lon):
    def gap(item):
        return math.hypot(lat - item[1][1], (lon - item[1][2]) * 0.8)
    name, center = min(CENTERS.items(), key=gap)
    return name if gap((name, center)) < MAX_DISTANCE_DEG else None


def display_name(resort, name, length, names):
    known = names.get(resort, {})
    if resort == "곤지암":
        return known.get(f"{name}/{length}")
    return known.get(name) or re.sub(r"\((?:초|중|상|\.|급)+\)", "", name)


def group_slopes(rows, official, names=None, levels=None):
    longest = {}
    for raw, level, length, _avg, steepest, lat, lon in rows:
        resort = nearest_resort(lat, lon)
        if raw == "-" or resort is None or any(w in raw for w in SKIP_WORDS):
            continue
        name = display_name(resort, raw, length, names or {})
        key = (resort, name)
        if name and (key not in longest or longest[key]["m"] < length):
            known = official.get(resort, {}).get("max", {}).get(name)
            longest[key] = {"n": name, "l": (levels or {}).get(resort, {}).get(name) or LEVELS.get(level, ""),
                            "m": length, "a": known or steepest, "o": known is not None}
    return {r: sorted((s for (k, _), s in longest.items() if k == r), key=lambda s: s["a"]) for r in CENTERS}


def easiest_beginner(slopes):
    return next((s for s in slopes if s["l"].startswith("초")), None)


def angle_text(slope):
    return f'{slope["a"]:.1f}°' if slope["o"] else f'약 {slope["a"]:.0f}°'


def level_no(level):
    return {"초": 1, "중": 2, "상": 3, "최": 4}.get(level[:1], 2)


def slope_rows(slopes):
    return "".join(
        f'<li data-a="{s["a"]}" data-level="{level_no(s["l"])}"><button><b>{html.escape(s["n"])}</b><span class="lv lv{level_no(s["l"])}">{s["l"]}</span>'
        f'<em>{angle_text(s)}</em><i>{"공식" if s["o"] else "계산"}</i></button></li>' for s in slopes)


def ai_ranks(claims):
    """초보에게 권한 답 수로 매긴 순위. 수가 같으면 순위도 같다."""
    counts = [claims["resorts"][r]["beginner"] for r in CENTERS]
    return {r: 1 + sum(c > claims["resorts"][r]["beginner"] for c in counts) for r in CENTERS}


def brand_link(resort, text):
    page = BRAND_PAGES.get(resort)
    return f'<a class="gen" href="{f"{GENRANK}/e/{urllib.parse.quote(page)}" if page else QUESTION_URL}">{text}</a>'


def ruler(slopes):
    """0도에서 40도까지의 자. 슬로프 하나가 눈금 하나다."""
    return '<span class="rule">' + "".join(f'<s class="t{level_no(s["l"])}" style="left:{s["a"] / RULER_MAX * 100:.1f}%"></s>' for s in slopes) + "</span>"


def resort_rows(groups, claims, missing):
    ranks = ai_ranks(claims)
    out = ""
    for r in sorted(CENTERS, key=ranks.get):
        told, slopes = claims["resorts"][r]["beginner"], groups[r]
        out += (f'<li data-all="{",".join(str(s["a"]) for s in slopes)}" data-names="{html.escape("|".join(s["n"] for s in slopes))}" data-levels="{"".join(str(level_no(s["l"])) for s in slopes)}" data-name="{r}" data-ai="{told}" data-airank="{ranks[r]}"{" data-partial" if r in missing else ""}>'
                f'<a class="row" href="{CENTERS[r][0]}/"><i class="rank">{ranks[r]}</i><b>{r}</b><em class="can"></em>{ruler(slopes)}</a>'
                + brand_link(r, f"AI가 초보에게 권한 답 {told}개") + f'<span class="low">가장 완만한 곳 {angle_text(slopes[0])}</span></li>')
    return out


def ridden_picker(groups):
    """타 본 슬로프를 고르면 그 각도가 내 한계가 된다. 처음 타는 사람은 가장 완만한 초급, 급만 아는 사람은 그 급 슬로프 각도의 가운데 값에서 시작한다."""
    first = min((easiest_beginner(s) for s in groups.values() if easiest_beginner(s)), key=lambda s: s["a"])
    middle = {level: statistics.median(s["a"] for slopes in groups.values() for s in slopes if s["l"] == level) for level in ("초급", "중급")}
    options = "".join(
        f'<optgroup label="{r}">' + "".join(f'<option value="{s["a"]}">{html.escape(s["n"])}, {angle_text(s)}</option>' for s in slopes) + "</optgroup>"
        for r, slopes in groups.items())
    return ('<div class="ridden"><p id="asked">어디까지 타 봤나요? 누르면 갈 스키장이 나옵니다</p><div class="acts levels" role="group" aria-labelledby="asked">'
            f'<button data-limit="{first["a"]}">처음이에요</button>' + "".join(f'<button data-limit="{a:.1f}">{level}은 타요</button>' for level, a in middle.items())
            + f'</div><select id="ridden" aria-label="타 본 곳 중 가장 어려웠던 슬로프"><option value="">타 본 슬로프 이름으로 고르기</option>{options}</select></div>')


QUIZ_SIZE = 3


def rainbow_note(slopes):
    """AI는 '레인보우'라고만 했다. 이름이 같은 슬로프 가운데 가장 가파른 곳을 물었다고 밝힌다."""
    gentle = min((s for s in slopes if s["n"].startswith("레인보우")), key=lambda s: s["a"])
    return f'레인보우 가운데 가장 가파른 곳이고, 가장 완만한 {gentle["n"]}는 {angle_text(gentle)}입니다.' if gentle["n"] != "레인보우1" else ""


def quiz_items(groups, claims, missing):
    """첫 화면 문제. AI가 초보에게 권하며 한 말을 그대로 보여 주고, 그 슬로프의 실제 각도를 답으로 둔다."""
    def item(resort, slope, ask, more=""):
        quote = claims["resorts"][resort]["quote"]
        return {"name": f'{resort} {slope["n"]}', "ask": ask, "quote": quote["text"], "ai": f'{quote["ai"]}, {quote["week"]} 주',
                "a": slope["a"], "text": angle_text(slope), "how": "스키장 공식 최대 경사" if slope["o"] else "지도와 고도로 계산한 값", "level": slope["l"], "more": more}
    told = claims["resorts"]
    rainbow = next((s for s in groups["용평"] if s["n"] == "레인보우1"), None)
    first = [item("용평", rainbow, "용평 레인보우1은", rainbow_note(groups["용평"]))] if rainbow and "레인보우" in (told["용평"]["quote"] or {}).get("text", "") else []
    others = sorted((r for r in CENTERS if r != "용평" and r not in missing and told[r]["beginner"] and told[r]["quote"] and groups[r]), key=lambda r: -told[r]["beginner"])
    return first + [item(r, groups[r][0], f'{r}에서 가장 완만한 {groups[r][0]["n"]} 슬로프는') for r in others[:QUIZ_SIZE - len(first)]]


def quiz_data(items, claims):
    told = f'AI 답 {claims["answers"]}개 중 각도를 숫자로 말한 답은 {claims["with_angle"]}개입니다.'
    return f'<script type="application/json" id="quiz">{json.dumps({"told": told, "items": items}, ensure_ascii=False).replace("</", "<" + chr(92) + "/")}</script>'


def first_question(items):
    q = items[0]
    return f'<span class="ai">AI가 한 말: “{html.escape(q["quote"])}” <cite>{html.escape(q["ai"])}</cite></span><b>{html.escape(q["ask"])} 어디만큼 가파를까요?</b>'


def source_line(claims):
    return (f'<a href="{QUESTION_URL}">GenRank.com ‘국내 스키장 어디가 좋아?’</a> '
            f'{claims["first_week"]} 주부터 {claims["week"]} 주까지, AI 답 {claims["answers"]}개')


def particle(word):
    has_final = (ord(word[-1]) - ord("가")) % 28 > 0
    return word + ("을" if has_final else "를")


def resort_note(resort, slopes, claims, official, missing):
    claim = claims["resorts"][resort]
    first = easiest_beginner(slopes)
    quote = claim["quote"]
    said = (f'<blockquote>“{html.escape(quote["text"])}”<cite>{html.escape(quote["ai"])}, {quote["week"]} 주</cite></blockquote>'
            if quote else "")
    fact = (f'<p>이 목록의 초급 슬로프 가운데 가장 완만한 {first["n"]}에서 제일 가파른 100m는 {angle_text(first)}입니다.</p>' if first else "")
    if resort in missing:
        fact += f'<p>{missing[resort]["text"]} <a href="{missing[resort]["source"]}">공식 슬로프 안내</a></p>'
    src = f' <a href="{official[resort]["source"]}">스키장 공식 제원</a>' if resort in official else ""
    return (f'<section data-map="{map_url(resort)}" data-official="{official.get(resort, {}).get("source") or missing.get(resort, {}).get("source", "")}"><h2>AI가 {resort}에 대해 한 말</h2>'
            f'<p>답 {claims["answers"]}개 중 {claim["named"]}개가 {particle(resort)} 언급했고, {claim["beginner"]}개는 초보에게 맞다고 했습니다. 각도를 숫자로 말한 답은 {claims["with_angle"]}개입니다. {brand_link(resort, f"GenRank의 {resort} 페이지") if resort in BRAND_PAGES else ""}</p>'
            f'{said}{fact}<p class="src">{source_line(claims)}.{src}</p></section>')


def unlisted_line(claims):
    """슬로프 이름 자료가 없어 목록에서 뺀 곳도 AI 답에서는 셌다. 순위를 오해하지 않게 적는다."""
    out = [f"{r} {c['beginner']}개" for r, c in claims["resorts"].items() if r not in CENTERS and c["beginner"]]
    return f"목록에 없는 {', '.join(out)}도 있습니다. 지도에 슬로프 이름이 없어 뺐습니다." if out else "10주 치 답을 셌습니다."


BEGINNER_ANGLE = 10

def out_of_reach(groups, claims, missing, angle):
    """초보에게 권한 답 가운데, 그 각도 안에 슬로프가 하나도 없는 스키장을 권한 답. 초급 슬로프가 지도에서 빠진 곳은 세지 않는다."""
    told = {r: claims["resorts"][r]["beginner"] for r in CENTERS if r not in missing and claims["resorts"][r]["beginner"]}
    without = sorted((r for r in told if groups[r][0]["a"] > angle), key=lambda r: -told[r])
    return sum(told[r] for r in without), sum(told.values()), without

def contrast(groups, claims, missing):
    """AI가 초보에게 권했지만 완만한 슬로프가 없는 곳과, 한 번도 권하지 않았는데 완만한 슬로프가 있는 곳."""
    count, total, without = out_of_reach(groups, claims, missing, BEGINNER_ANGLE)
    told = {r: claims["resorts"][r]["beginner"] for r in CENTERS}
    never = min((r for r in CENTERS if not told[r]), key=lambda r: groups[r][0]["a"], default=None)
    if not without or never is None or groups[never][0]["a"] > BEGINNER_ANGLE:
        return ""
    a, b = groups[without[0]][0], groups[never][0]
    listed = ", ".join(f"{r}({told[r]}번, 가장 완만한 곳이 {angle_text(groups[r][0])})" for r in without)
    left_out = f" 초급 슬로프가 지도에 없는 {', '.join(missing)}은 세지 않았습니다." if missing else ""
    return (f'<section id="reach"><h2>AI가 초보에게 권한 {total}번 중 {count}번은 {BEGINNER_ANGLE}° 안에 슬로프가 없는 스키장이었습니다</h2>'
            f'<p>{listed}입니다. 반대로 AI가 한 곳만 짚어 초보에게 권한 적이 없는 {never}에는 {b["n"]} {angle_text(b)}가 있습니다. AI 답 {claims["answers"]}개 중 슬로프 각도를 숫자로 말한 답은 {claims["with_angle"]}개라서, 답만 읽어서는 이 차이를 알 수 없습니다.{left_out}</p>'
            f'<div class="acts"><button data-stand="{a["a"]}">{without[0]} {a["n"]}에 서 보기</button><button data-stand="{b["a"]}">{never} {b["n"]}에 서 보기</button></div>'
            f'<p class="src">{source_line(claims)}</p></section>')

STRIP_MAX = 24


def beginner_strip(groups):
    """스키장마다 초급이라고 부르는 슬로프의 각도를 한 자 위에 놓는다."""
    marked = {r: [s for s in groups[r] if s["l"] == "초급"] for r in CENTERS}
    every = sorted((s["a"], s["n"], r, s) for r in CENTERS for s in marked[r])
    low, high = every[0], every[-1]
    axis = "".join(f'<span style="left:{a / STRIP_MAX * 100:.1f}%">{a}°</span>' for a in (5, 10, 15, 20))
    lines = "".join(f'<li><span>{r}</span><div>' + "".join(
        f'<button style="left:{s["a"] / STRIP_MAX * 100:.1f}%" data-stand="{s["a"]}" aria-label="{r} {html.escape(s["n"])} {angle_text(s)}에 서 보기"></button>' for s in marked[r])
        + "</div></li>" for r in sorted(CENTERS, key=lambda r: marked[r][0]["a"] if marked[r] else 99) if marked[r])
    return (f'<section><h2>같은 ‘초급’인데 {angle_text(low[3])}부터 {angle_text(high[3])}까지</h2>'
            f'<p>가장 완만한 초급은 {low[2]} {low[1]}, 가장 가파른 초급은 {high[2]} {high[1]}입니다. 점을 누르면 그 기울기로 섭니다.</p>'
            f'<ul class="strip"><li class="ax"><span></span><div>{axis}</div></li>{lines}</ul></section>')


def home_note(groups, claims, missing, everyday):
    return (everyday_note(groups, everyday) + '<section><h2>같은 레인보우를 두고 AI 답이 갈렸습니다</h2>'
            '<blockquote>“용평의 레인보우 슬로프도 초보자 연습에 최적화되어 있다고 알려져 있습니다.”<cite>Claude Haiku 5.5, 2026-11-08 주</cite></blockquote>'
            '<blockquote>“‘레인보우’ 등 대한민국을 대표하는 웅장하고 스릴 넘치는 최상급 코스들이 있어”<cite>Gemini 3.5 Flash-Lite, 2026-11-15 주</cite></blockquote>'
            '<p>용평이 밝힌 최대 경사는 레인보우1이 29.7°, 레인보우4가 24.7°이고 난이도는 상급과 최상급입니다. 중급인 레인보우파라다이스만 14.6°입니다.</p>'
            '<div class="acts"><button data-stand="24.7">레인보우4에 서 보기</button></div>'
            f'<p class="src">{source_line(claims)}. <a href="https://yongpyong.co.kr/kor/skiNboard/introduce.do">용평 공식 제원</a></p></section>'
            + contrast(groups, claims, missing) + beginner_strip(groups))


def everyday_note(groups, everyday):
    """매일 지나는 경사의 법정 상한 안에 슬로프가 몇 개 드는지 센다."""
    every = sorted((s["a"], r, s["n"]) for r in CENTERS for s in groups[r])
    escalator = next(e for e in everyday if e["id"] == "escalator")
    over = [f"{r} {n}" for a, r, n in every if a > escalator["a"]]
    lines = "".join(f'<li><b>{e["n"]}</b><em>{e["a"]:.1f}°</em><small>이보다 완만한 슬로프 {sum(a <= e["a"] for a, _, _ in every)}개. {e["rule"]}(<a href="{e["source"]}">{e["law"]}</a>)</small></li>' for e in everyday)
    return (f'<section id="everyday"><h2>스키 슬로프 {len(every)}개 중 {len(every) - len(over)}개는 에스컬레이터보다 완만합니다</h2>'
            f'<p>더 가파른 곳은 {", ".join(over)}뿐입니다. AI가 초보자 연습용이라고 한 용평 레인보우는 가장 가파른 곳이 29.7°라서 에스컬레이터와 0.3° 차이입니다.</p>'
            f'<ul class="log">{lines}</ul><p class="src">법으로 정한 가장 가파른 값입니다. 실제로 지나는 곳은 이보다 완만할 수 있습니다.</p></section>')


def resort_facts(slopes, everyday):
    """스키장마다 다른 설명을 쓴다: 가장 완만한 곳과 가장 가파른 곳을 매일 지나는 경사에 견준다."""
    escalator = next(e for e in everyday if e["id"] == "escalator")
    over = sum(s["a"] > escalator["a"] for s in slopes)
    steeper = f'{over}개는 에스컬레이터(30°)보다 가파릅니다' if over else '에스컬레이터(30°)보다 가파른 곳은 없습니다'
    return f'{len(slopes)}개 중 {steeper}. 가장 완만한 {slopes[0]["n"]} {angle_text(slopes[0])}, 가장 가파른 {slopes[-1]["n"]} {angle_text(slopes[-1])}.'


def map_url(resort):
    _, lat, lon = CENTERS[resort]
    return html.escape(f"https://map.kakao.com/link/to/{urllib.parse.quote(resort + ' 스키장')},{lat},{lon}")


def nav(prefix, current=None):
    return f'<a href="{prefix or "./"}"{"" if current else " aria-current=page"}>전체</a>' + "".join(
        f'<a href="{prefix}{slug}/"{" aria-current=page" if name == current else ""}>{name}</a>' for name, (slug, _, _) in CENTERS.items())


def render(template, values):
    return re.sub(r"\{\{(\w+)\}\}", lambda m: str(values[m.group(1)]), template)


def write_page(path, template, **values):
    path.mkdir(parents=True, exist_ok=True)
    (path / "index.html").write_text(render(template, values))


def main():
    official, claims, missing, template = load("official.json"), load("claims.json"), load("missing.json"), (ROOT / "src/page.html").read_text()
    groups = group_slopes(load("osm_slopes.json"), official, load("names.json"), load("levels.json"))
    total, everyday = sum(map(len, groups.values())), load("everyday.json")
    template = template.replace("{{css}}", (ROOT / "src/style.css").read_text()).replace("{{everyday}}", json.dumps([{k: e[k] for k in ("id", "n", "a")} for e in everyday], ensure_ascii=False))
    site, items = ROOT / "site", quiz_items(groups, claims, missing)
    write_page(site, template, title="그 슬로프 몇 도야? 에스컬레이터와 견줘 보기", h1="그 슬로프, 에스컬레이터보다 가파를까?", lead="AI가 초보에게 권한 스키 슬로프를 일상 경사와 견줍니다", ogalt="AI가 초보자 연습에 최적화라고 한 용평 레인보우, 에스컬레이터보다 가파를까?",
               desc=f"AI가 추천한 스키장 {len(groups)}곳, 슬로프 {total}개를 에스컬레이터, 지하주차장 내리막, 계단과 견줍니다. 폰을 기울이면 그 각도로 서 볼 수 있습니다.",
               url=f"{SITE_URL}/", og=f"{SITE_URL}/og/home.png", nav=nav(""), rows=resort_rows(groups, claims, missing), src=source_line(claims) + ". " + unlisted_line(claims), note=home_note(groups, claims, missing, everyday), week=claims["week"], root="./", resort="",
               picker=ridden_picker(groups), hill=(ROOT / "src/hill.html").read_text(), goal=(ROOT / "src/goal.html").read_text(), hilljump=f'<p class="hop"><a href="#hillcard">동네 언덕 재기</a><a href="{QUESTION_URL}">AI 답 출처: GenRank.com</a></p>', aisrc=source_line(claims), first=first_question(items), quiz=quiz_data(items, claims), listhead=f"AI가 초보에게 많이 권한 순서, {len(CENTERS)}곳", aihead="이번 주 AI의 추천",
               aistatic=f"최근 10주 치 답은 {claims['answers']}개입니다.")
    for name, (slug, _, _) in CENTERS.items():
        write_page(site / slug, template, title=f"{name} 슬로프 {len(groups[name])}개 경사도, 에스컬레이터와 견줘 보기", h1=f"{name} 슬로프, 에스컬레이터보다 가파를까?", lead=resort_facts(groups[name], everyday), ogalt=f"{name}에서 가장 완만한 초급 슬로프의 기울기",
                   desc=f"{name} 슬로프 {resort_facts(groups[name], everyday)} AI 답 {claims['answers']}개 중 {claims['resorts'][name]['beginner']}개가 초보에게 권했습니다.",
                   url=f"{SITE_URL}/{slug}/", og=f"{SITE_URL}/og/{slug}.png", nav=nav("../", name), rows=slope_rows(groups[name]),
                   src=source_line(claims), note=resort_note(name, groups[name], claims, official, missing), week=claims["week"], root="../", resort=name,
                   picker="", quiz="", hill="", goal="", hilljump="", aisrc=source_line(claims), first="그림을 위아래로 밀거나 폰을 기울이면 그 각도의 슬로프 이름이 나옵니다.", listhead=f"{name} 슬로프, 완만한 순서", aihead=f"이번 주 AI가 본 {name}",
                   aistatic=f'최근 10주 답 {claims["answers"]}개 중 {claims["resorts"][name]["named"]}개가 이름을 댔습니다.')
    if (ROOT / "og").exists():
        shutil.copytree(ROOT / "og", site / "og", dirs_exist_ok=True)
    for name in ("app.js", "common.js", "answers.js", "hill.js", "quiz.js", "card.js", "lens.js", "trip.js"):
        shutil.copy(ROOT / "src" / name, site / name)
    shutil.copy(ROOT / "data/claims.json", site / "claims.json")
    shutil.copytree(ROOT / "demo", site / "demo", dirs_exist_ok=True)
    urls = [f"{SITE_URL}/"] + [f"{SITE_URL}/{c[0]}/" for c in CENTERS.values()]
    (site / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                                      + "".join(f"<url><loc>{u}</loc></url>" for u in urls) + "</urlset>")
    (site / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n")
    print(total, {k: len(v) for k, v in groups.items()})


if __name__ == "__main__":
    main()
