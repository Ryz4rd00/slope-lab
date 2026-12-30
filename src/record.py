"""시연 영상을 찍는다. 배포 주소로 site/를 먼저 만들고(SITE_URL=... python3 src/build.py) 실행: python3 src/record.py (Playwright, ffmpeg 필요)
기울기 센서 값은 여기서 흉내 내어 넣는다. 화면은 배포하는 페이지 그대로다."""
import datetime
import functools
import http.server
import subprocess
import tempfile
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
# 카메라에 비칠 에스컬레이터. 실제 촬영이 아니라 30도로 그린 그림이다
ESCALATOR = '''<body style="margin:0"><svg width="720" height="1280" viewBox="0 0 720 1280"><path fill="#d9dcdb" d="M0 0h720v1280H0z"/><path fill="#c6cbca" d="M0 0h720v250H0z"/><path fill="#b0b6b5" d="M0 1130h720v150H0z"/>
<path stroke="#c9cdcc" stroke-width="3" d="M120 250v880M300 250v880M480 250v880M660 250v880"/><g transform="translate(360 700) rotate(30)"><path fill="#a9c3c9" opacity=".75" d="M-600 -190h1200v150H-600z"/><path stroke="#23282b" stroke-width="22" stroke-linecap="round" d="M-600 -196h1200"/><path fill="#7f8788" d="M-600 0h1200v120H-600z"/><path fill="#5d6566" d="M-600 92h1200v28H-600z"/></g>
<path fill="#4a5254" d="M-60 457.5STEPSz"/></svg>'''.replace("STEPS", "".join("h42v24.25" for _ in range(20)))
FPS, WIDTH, HEIGHT, BAR = 12, 540, 960, 170
STAGE = f"""<!doctype html><meta charset=utf-8><style>*{{box-sizing:border-box}}body{{margin:0;background:#17212b;color:#fff;font-family:'Apple SD Gothic Neo',sans-serif;overflow:hidden}}
#bar{{height:{BAR}px;padding:26px 28px;position:relative}}#cap{{font-size:27px;line-height:1.4;font-weight:700;white-space:pre-line}}small{{position:absolute;left:28px;bottom:14px;font-size:14px;color:#c3cbce}}
#phone{{position:absolute;right:30px;top:62px;width:84px;height:15px;border-radius:4px;background:#fff;border-bottom:4px solid #d9480f}}iframe{{border:0;width:{WIDTH}px;height:{HEIGHT - BAR}px;display:block}}
#shot{{position:absolute;left:60px;top:300px;width:420px;border:6px solid #17212b;display:none}}</style>
<div id=bar><div id=cap></div><div id=phone></div><small>기울기와 카메라 장면은 컴퓨터에서 재현했습니다 · 출처 GenRank.com</small></div><iframe src=/index.html></iframe><img id=shot>"""


class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        if self.path != "/stage":
            return super().do_GET()
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(STAGE.encode())


class Film:
    def __init__(self, page, folder):
        self.page, self.folder, self.count = page, folder, 0

    @property
    def app(self):
        return self.page.frames[1]

    def tilt(self, angle):
        self.app.evaluate("a => dispatchEvent(new DeviceOrientationEvent('deviceorientation', {beta: a, gamma: 0}))", angle)
        self.page.evaluate("a => document.getElementById('phone').style.transform = `rotate(${a}deg)`", angle)

    def upright(self, roll):
        """세워 든 폰을 옆으로 roll도 기울인다."""
        self.app.evaluate("r => dispatchEvent(new DeviceOrientationEvent('deviceorientation', {beta: 90 - Math.abs(r), gamma: r ? -90 * Math.sign(r) : 0}))", roll)

    def say(self, text):
        self.page.evaluate("t => document.getElementById('cap').textContent = t", text)

    def hold(self, seconds, each=None):
        total = round(seconds * FPS)
        for i in range(total):
            if each:
                each(i / max(1, total - 1))
            self.page.screenshot(path=f"{self.folder}/{self.count:04}.jpg", type="jpeg", quality=92)
            self.count += 1

    def sweep(self, seconds, start, end):
        self.hold(seconds, lambda t: self.tilt(start + (end - start) * t * t * (3 - 2 * t)))

    def scroll(self, seconds, selector, gap=20):
        start, end = self.app.evaluate("([s, g]) => [scrollY, document.querySelector(s).getBoundingClientRect().top + scrollY - g]", [selector, gap])
        self.hold(seconds, lambda t: self.app.evaluate("y => scrollTo({top: y, behavior: 'instant'})", start + (end - start) * t * t * (3 - 2 * t)))

    def go(self, path):
        self.app.goto(path)
        self.page.wait_for_timeout(500)


def film_escalator(tool, folder):
    """그린 에스컬레이터를 가짜 카메라 영상으로 만든다."""
    browser = tool.chromium.launch()
    page = browser.new_page(viewport={"width": 720, "height": 1280})
    page.set_content(ESCALATOR); page.screenshot(path=f"{folder}/escalator.png"); browser.close()
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-i", f"{folder}/escalator.png", "-t", "1", "-r", "10", "-pix_fmt", "yuvj420p", "-q:v", "3", f"{folder}/escalator.mjpeg"], check=True)
    return [f"--use-file-for-fake-video-capture={folder}/escalator.mjpeg", "--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"]


def play(film, base):
    film.say("AI가 “초보자 연습에 최적화”라고 한\n용평 레인보우1, 어디만큼 가파를까요?"); film.hold(3)
    film.app.click("text=지하주차장 내리막")
    film.say("주차장 내리막이 아니라\n에스컬레이터만큼 가파릅니다"); film.hold(3.4)
    film.app.click("#lensopen"); film.app.wait_for_selector("#lens[open]"); film.app.wait_for_timeout(600)
    film.say("카메라로 에스컬레이터를 비추면\n그 위에 슬로프가 겹칩니다")
    film.hold(3.2, lambda t: film.upright(9 * (1 - t))); film.page.screenshot(path=str(ROOT / "docs/lens.jpg"), type="jpeg", quality=86, clip={"x": 0, "y": BAR, "width": WIDTH, "height": HEIGHT - BAR})
    film.app.click("#lens .acts button:last-child"); film.hold(.5)
    with film.page.expect_download() as told:
        film.app.click("text=그림으로 보내기")
    told.value.save_as(f"{film.folder}/told.png")
    film.say("이 결과를 그림 한 장으로\n친구에게 보냅니다")
    film.page.route("**/told.png", lambda route, _request: route.fulfill(path=f"{film.folder}/told.png"))
    film.page.evaluate("() => { const s = document.getElementById('shot'); s.src = '/told.png'; s.style.display = 'block' }")
    film.page.wait_for_timeout(300); film.hold(2.8)
    film.page.evaluate("document.getElementById('shot').style.display = 'none'")
    film.app.click("#tilt"); film.say("폰을 기울이면\n그 각도로 서 볼 수 있습니다"); film.sweep(2.2, 8, 29.7); film.hold(1)
    film.app.click("#quizacts .main"); film.hold(1); film.app.click(".pick:nth-child(3)"); film.hold(2)
    film.app.click("#quizacts .main"); film.hold(1); film.app.click("text=휠체어 경사로")
    film.say("AI 답 72개 중 각도를 말한 답은\n하나도 없습니다"); film.hold(2.8)
    film.app.click("#quizacts .main")
    film.say("몇 도인지 몰라도\n한 번 누르면 갈 곳이 나옵니다")
    film.app.click("text=초급은 타요")
    film.app.wait_for_timeout(700); film.app.evaluate("scrollTo({top: 0, behavior: 'instant'})"); film.hold(2)
    film.scroll(1.2, "#next", 30); film.hold(2)
    film.say("슬로프 128개 중 123개는\n에스컬레이터보다 완만합니다")
    film.scroll(1.2, "#everyday", 30); film.hold(3)
    film.say("초보에게 권한 32번 중 15번은\n10° 안에 탈 곳이 없습니다")
    film.scroll(1.2, "#reach", 30); film.hold(3)
    film.go(base + "yongpyong/index.html")
    film.say("완만한 곳부터\n탈 순서를 짜 줍니다")
    film.scroll(1, "#next"); film.hold(2.5)
    film.app.click("#next li:last-child button:nth-child(2)")
    film.say("타 보고 적으면\n다음 슬로프로 넘어갑니다"); film.hold(3)
    film.say("가는 날을 고르면\n전날 저녁 8시에 알려 줍니다")
    film.scroll(.8, ".trip", 200)
    film.app.fill("#tripday", (datetime.date.today() + datetime.timedelta(5)).isoformat()); film.hold(.6)
    with film.page.expect_download():
        film.app.click(".trip button")
    film.hold(1.8)
    film.go(base + "index.html"); film.hold(1.5)
    film.say("동네 언덕에 폰을 대면\n같은 기울기의 슬로프를 찾습니다")
    film.scroll(1, "#hillcard", 40)
    film.app.click("#measure")
    film.hold(3.5, lambda t: film.tilt(6.4))
    while not film.app.is_visible("#place"):  # 찍는 속도와 상관없이 실제로 3초가 지나야 결과가 나온다
        film.tilt(6.4); film.app.wait_for_timeout(100)
    film.hold(1)
    film.app.fill("#place", "학교 앞 언덕"); film.hold(1)
    with film.page.expect_download() as got:
        film.app.click("#card")
    got.value.save_as(f"{film.folder}/card.png")
    film.say("그림으로 친구에게 보냅니다")
    film.page.route("**/card.png", lambda route, _request: route.fulfill(path=f"{film.folder}/card.png"))
    film.page.evaluate("() => { const s = document.getElementById('shot'); s.src = '/card.png'; s.style.display = 'block' }")
    film.page.wait_for_timeout(300); film.hold(2.5)
    film.page.evaluate("document.getElementById('shot').style.display = 'none'")
    film.app.evaluate("localStorage.setItem('slope-seen', '\"2026-12-13\"')")
    film.go(base + "index.html")
    film.say("다시 오면 그사이 바뀐\nAI 답을 알려 줍니다")
    film.scroll(1, "#ai", 60); film.hold(3)
    film.app.evaluate("scrollTo({top: 0, behavior: 'instant'})")
    film.app.click("#tilt"); film.say("그 슬로프 몇 도야?\nryz4rd00.github.io/slope-lab")
    film.sweep(3, 8, 19); film.hold(1)


def main():
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Handler, directory=ROOT / "site"))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}/"
    with tempfile.TemporaryDirectory() as folder, sync_playwright() as tool:
        browser = tool.chromium.launch(args=film_escalator(tool, folder))
        page = browser.new_page(viewport={"width": WIDTH, "height": HEIGHT}, device_scale_factor=2, has_touch=True)
        page.set_default_timeout(8000)
        page.add_init_script("if (window.DeviceOrientationEvent) DeviceOrientationEvent.requestPermission = async () => 'granted'")
        page.goto(base + "stage"); page.wait_for_timeout(800)
        film = Film(page, folder)
        play(film, base)
        browser.close()
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS), "-i", f"{folder}/%04d.jpg", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                        "-crf", "20", "-r", "24", "-movflags", "+faststart", str(ROOT / "demo/demo.mp4")], check=True)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", "5", "-i", str(ROOT / "demo/demo.mp4"), "-frames:v", "1", "-q:v", "3", str(ROOT / "demo/poster.jpg")], check=True)
        print(film.count / FPS, "초")


if __name__ == "__main__":
    main()
