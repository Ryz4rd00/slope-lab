"""슬로프 자료와 AI 답 집계를 묶어 정적 페이지를 만든다. 실행: python3 src/build.py"""
import html
import json
import math
import os
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE_URL = os.environ.get("SITE_URL", "http://localhost:8765").rstrip("/")
QUESTION_URL = "https://www.genrank.com/ko-kr/q/sports-best-general-7"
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


def slope_rows(slopes):
    return "".join(
        f'<li data-a="{s["a"]}"><button><b>{html.escape(s["n"])}</b><span>{s["l"]}</span>'
        f'<em>{angle_text(s)}</em><i>{"공식" if s["o"] else "계산"}</i></button></li>' for s in slopes)


def resort_rows(groups, claims):
    ordered = sorted(CENTERS, key=lambda r: -claims["resorts"][r]["beginner"])
    return "".join(
        f'<li data-all="{",".join(str(s["a"]) for s in groups[r])}"><a href="{CENTERS[r][0]}/"><b>{r}</b>'
        f'<span>초보에게 권한 답 {claims["resorts"][r]["beginner"]}개</span><em class="can"></em></a></li>' for r in ordered)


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
    return (f'<section><h2>AI가 {resort}에 대해 한 말</h2>'
            f'<p>답 {claims["answers"]}개 중 {claim["named"]}개가 {particle(resort)} 언급했고, {claim["beginner"]}개는 초보에게 맞다고 했습니다. 각도를 숫자로 말한 답은 {claims["with_angle"]}개입니다.</p>'
            f'{said}{fact}<p class="src">{source_line(claims)}.{src}</p></section>')


def home_note(groups, claims):
    return (f'<section><h2>AI는 “완만하다”고만 합니다</h2><p>AI 답 {claims["answers"]}개 중 슬로프 각도를 숫자로 말한 답은 {claims["with_angle"]}개였습니다.</p>'
            '<blockquote>“용평의 레인보우 슬로프도 초보자 연습에 최적화되어 있다고 알려져 있습니다.”<cite>Claude Haiku 5.5, 2026-11-08 주</cite></blockquote>'
            '<p>용평이 밝힌 최대 경사는 레인보우1이 29.7°, 레인보우4가 24.7°이고 난이도는 상급과 최상급입니다. 중급인 레인보우파라다이스만 14.6°입니다. '
            '<a href="./#24.7" class="try">레인보우4 기울기로 서 보기</a></p>'
            f'<p class="src">{source_line(claims)}. <a href="https://yongpyong.co.kr/kor/skiNboard/introduce.do">용평 공식 제원</a></p></section>')


def nav(prefix, current=None):
    return f'<a href="{prefix or "./"}"{"" if current else " aria-current=page"}>전체</a>' + "".join(
        f'<a href="{prefix}{slug}/"{" aria-current=page" if name == current else ""}>{name}</a>' for name, (slug, _, _) in CENTERS.items())


def render(template, values):
    return re.sub(r"\{\{(\w+)\}\}", lambda m: str(values[m.group(1)]), template)


def write_page(path, template, **values):
    path.mkdir(parents=True, exist_ok=True)
    (path / "index.html").write_text(render(template, values))


def main():
    official, claims, template = load("official.json"), load("claims.json"), (ROOT / "src/page.html").read_text()
    groups = group_slopes(load("osm_slopes.json"), official, load("names.json"), load("levels.json"))
    total = sum(map(len, groups.values()))
    site = ROOT / "site"
    write_page(site, template, title="그 슬로프 몇 도야? 폰을 기울여 미리 서 보기", h1="폰을 기울이면, 그만큼 가파른 스키 슬로프가 나옵니다",
               desc=f"AI가 추천한 스키장 {len(groups)}곳, 슬로프 {total}개의 가장 가파른 100m를 휴대폰 기울기로 느껴 봅니다.",
               url=f"{SITE_URL}/", og=f"{SITE_URL}/og/home.png", nav=nav(""), rows=resort_rows(groups, claims), src=source_line(claims), note=home_note(groups, claims), week=claims["week"])
    for name, (slug, _, _) in CENTERS.items():
        write_page(site / slug, template, title=f"{name} 슬로프 몇 도야? 폰을 기울여 미리 서 보기", h1=f"폰을 기울이면, 그만큼 가파른 {name} 슬로프가 나옵니다",
                   desc=f"{name} 슬로프 {len(groups[name])}개의 가장 가파른 100m와, AI가 {particle(name)} 초보에게 권한 답을 나란히 봅니다.",
                   url=f"{SITE_URL}/{slug}/", og=f"{SITE_URL}/og/{slug}.png", nav=nav("../", name), rows=slope_rows(groups[name]),
                   src=source_line(claims), note=resort_note(name, groups[name], claims, official, load("missing.json")), week=claims["week"])
    if (ROOT / "og").exists():
        shutil.copytree(ROOT / "og", site / "og", dirs_exist_ok=True)
    shutil.copytree(ROOT / "demo", site / "demo", dirs_exist_ok=True)
    urls = [f"{SITE_URL}/"] + [f"{SITE_URL}/{c[0]}/" for c in CENTERS.values()]
    (site / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                                      + "".join(f"<url><loc>{u}</loc></url>" for u in urls) + "</urlset>")
    (site / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n")
    print(total, {k: len(v) for k, v in groups.items()})


if __name__ == "__main__":
    main()
