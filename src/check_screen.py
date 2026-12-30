"""배포 전에 화면을 잰다. 여섯 크기에서 가로 넘침, 눌리는 칸 높이, 첫 화면의 답 단추가 화면 안에 있는지, 콘솔 오류를 본다. 실행: python3 src/check_screen.py"""
import functools
import http.server
import sys
import threading

from playwright.sync_api import sync_playwright

from build import CENTERS, ROOT

SIZES, TOUCH = ((320, 800), (360, 640), (390, 844), (844, 390), (768, 1024), (1280, 800)), 44
SMALL = f"""() => [...document.querySelectorAll('button, input, select, .go')].filter(e => e.offsetParent && e.getBoundingClientRect().height < {TOUCH}).map(e => e.textContent || e.id)"""


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


# 세워 든 폰을 0도, 옆으로 90도 돌렸을 때와 비스듬히(위쪽이 화면 오른쪽으로 20도) 들었을 때
HOLDS = ((90, 0, 0), (80, 0, 0), (0, -90, 90), (70, -90, 20))


def check_lens(browser, port):
    """휴대폰에서 카메라를 열어 수평 보정, 화면 안에 드는지, 닫은 뒤 카메라가 꺼지는지 본다."""
    problems = []
    for width, height in ((320, 568), (390, 844), (844, 390)):
        page = browser.new_context(viewport={"width": width, "height": height}, has_touch=True, is_mobile=True).new_page()
        page.on("pageerror", lambda error: problems.append(f"카메라 오류 {error}"))
        page.add_init_script("if (window.DeviceOrientationEvent) DeviceOrientationEvent.requestPermission = async () => 'granted'")
        page.goto(f"http://127.0.0.1:{port}/", wait_until="load")
        page.locator(".pick").first.click()
        page.locator("#lensopen").click()
        page.wait_for_selector("#lens[open]")
        turned = page.evaluate("screen.orientation.angle")  # 가로 화면은 화면이 이미 돌아간 만큼 뺀다
        for beta, gamma, want in HOLDS:
            roll = page.evaluate("([beta, gamma]) => { for (let i = 0; i < 60; i++) dispatchEvent(new DeviceOrientationEvent('deviceorientation', {beta, gamma})); return +document.getElementById('lens').dataset.roll }", [beta, gamma])
            if abs((roll - want + turned + 180) % 360 - 180) > .5:
                problems.append(f"{width} 카메라 수평 {roll}, 맞는 값 {want - turned}")
        out = page.evaluate("[...document.querySelectorAll('#lens button')].filter(b => { const r = b.getBoundingClientRect(); return r.bottom > innerHeight || r.right > innerWidth || r.height < 44 }).length")
        track = page.evaluate_handle("document.querySelector('#lens video').srcObject.getTracks()[0]")
        page.locator("#lens button").last.click()
        page.wait_for_timeout(200)
        if out or track.evaluate("t => t.readyState") != "ended" or page.locator("#lens").count():
            problems.append(f"{width} 카메라 단추 {out}개가 밖이거나 닫히지 않음")
        page.context.close()
    return problems


def main():
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=ROOT / "site"))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    problems = []
    with sync_playwright() as tool:
        browser = tool.chromium.launch(args=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"])
        problems += check_lens(browser, server.server_port)
        for width, height in SIZES:
            page = browser.new_page(viewport={"width": width, "height": height})
            page.on("pageerror", lambda error: problems.append(f"오류 {error}"))
            for path in [""] + [c[0] + "/" for c in CENTERS.values()]:
                page.goto(f"http://127.0.0.1:{server.server_port}/{path}", wait_until="load")
                hidden = page.evaluate("[...document.querySelectorAll('.pick')].filter(e => e.getBoundingClientRect().bottom > innerHeight).length")
                if hidden:
                    problems.append(f"{width}x{height} 답 단추 {hidden}개가 화면 밖")
                for press in ("#mark",) if path else (None, ".pick", "[data-limit]"):  # 첫 화면은 문제, 답, 내 한계를 정한 뒤를 모두 잰다
                    if press:
                        page.locator(press).first.click()
                    over = page.evaluate("document.documentElement.scrollWidth") - width
                    small = page.evaluate(SMALL)
                    if over > 0 or small:
                        problems.append(f"{width} /{path} {press} 넘침 {over} 작은 칸 {small[:4]}")
            page.close()
        browser.close()
    print("\n".join(problems) or f"크기 {SIZES}에서 {len(CENTERS) + 1}쪽 모두 통과")
    sys.exit(bool(problems))


if __name__ == "__main__":
    main()
