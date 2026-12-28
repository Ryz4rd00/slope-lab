"""공유 그림을 og/에 만든다. Playwright가 필요하고, 문구나 각도가 바뀔 때만 직접 돌린다."""
import html
import math

from playwright.sync_api import sync_playwright

from build import CENTERS, ROOT, angle_text, easiest_beginner, group_slopes, load

WIDTH, HEIGHT = 1200, 630
PAGE = """<!doctype html><meta charset=utf-8><link rel=stylesheet href="https://fonts.googleapis.com/css2?family=Black+Han+Sans&display=block">
<style>*{margin:0}body{width:1200px;height:630px;background:#cfdde4;color:#17212b;font-family:'Black Han Sans','Apple SD Gothic Neo';position:relative;overflow:hidden;word-break:keep-all}
svg{position:absolute;inset:0}#deg{position:absolute;right:44px;top:%(degtop)spx;font-size:%(degsize)spx;line-height:1}#top{position:absolute;left:56px;top:44px;font-size:50px;line-height:1.35}
#top b{color:#d9480f;font-weight:400}#low{position:absolute;left:56px;bottom:44px;font-size:%(lowsize)spx;line-height:1.25}#low small{display:block;font:600 30px/1.5 'Apple SD Gothic Neo';color:#4d5a63}</style>
<svg viewBox="0 0 1200 630"><path d="M0 %(y0)s L1200 %(y1)s V630 H0z" fill="#fff"/><path d="M0 %(y0)s L1200 %(y1)s" stroke="#17212b" stroke-width="9"/>%(trees)s
<g transform="translate(%(sx)s %(sy)s) rotate(%(angle)s) translate(-60 -118) scale(2.3)" fill="none" stroke="#17212b" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"><circle cx="25" cy="7" r="4.5" fill="#17212b"/><path d="M23 15l-7 13 10 8-4 12M20 20l13 6M2 50h42"/></g></svg>
<div id=top>%(top)s</div><div id=deg>%(label)s</div><div id=low>%(low)s</div>"""


def picture(top, low, angle, label, start, big=False):
    slope = math.tan(math.radians(angle))

    def at(x):
        return start + x * slope
    trees = "".join(f'<path d="M{x} {at(x) - 6:.0f}l-{s * .4:.0f} 0 {s * .4:.0f}-{s * 1.7:.0f} {s * .4:.0f} {s * 1.7:.0f}z" fill="#3d5a50"/>' for x, s in ((90, 52), (190, 38), (640, 48)))
    return PAGE % {"y0": start, "y1": f"{at(WIDTH):.0f}", "trees": trees, "sx": 430, "sy": f"{at(430):.0f}", "angle": angle, "top": top, "low": low, "label": label,
                   "degsize": 200 if big else 210, "degtop": 150 if big else 40, "lowsize": 54 if big else 72}


def main():
    (ROOT / "og").mkdir(exist_ok=True)
    groups = group_slopes(load("osm_slopes.json"), load("official.json"), load("names.json"), load("levels.json"))
    pictures = {"home": picture("AI 하나는 <b>“초보자 연습에 최적화”</b>, 다른 AI는 <b>“최상급”</b>", "폰을 기울여<br>직접 서 보세요<small>용평 레인보우1, 공식 최대 경사</small>", 29.7, "29.7°", 200, big=True)}
    for name, (slug, _, _) in CENTERS.items():
        first = easiest_beginner(groups[name])
        pictures[slug] = picture("", f"{name}<br>{html.escape(first['n'])}<small>가장 완만한 초급. 폰을 기울여 미리 서 보기</small>", first["a"], angle_text(first), 250)
    with sync_playwright() as tool:
        browser = tool.chromium.launch()
        page = browser.new_page(viewport={"width": WIDTH, "height": HEIGHT})
        for slug, source in pictures.items():
            page.set_content(source, wait_until="networkidle")
            page.evaluate("document.fonts.ready")
            page.screenshot(path=ROOT / f"og/{slug}.png")
        browser.close()


if __name__ == "__main__":
    main()
