"""배포 전에 화면을 잰다. 폭 320, 390, 768, 1280에서 가로 넘침, 눌리는 칸 높이, 콘솔 오류를 본다. 실행: python3 src/check_screen.py"""
import functools
import http.server
import sys
import threading

from playwright.sync_api import sync_playwright

from build import CENTERS, ROOT

WIDTHS, TOUCH = (320, 390, 768, 1280), 44
SMALL = f"""() => [...document.querySelectorAll('button, input, select, .go')].filter(e => e.offsetParent && e.getBoundingClientRect().height < {TOUCH}).map(e => e.textContent || e.id)"""


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def main():
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=ROOT / "site"))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    problems = []
    with sync_playwright() as tool:
        browser = tool.chromium.launch()
        for width in WIDTHS:
            page = browser.new_page(viewport={"width": width, "height": 800})
            page.on("pageerror", lambda error: problems.append(f"오류 {error}"))
            for path in [""] + [c[0] + "/" for c in CENTERS.values()]:
                page.goto(f"http://127.0.0.1:{server.server_port}/{path}", wait_until="load")
                for press in ("#mark",) if path else (None, "#guess", "[data-limit]"):  # 첫 화면은 문제, 답, 내 한계를 정한 뒤를 모두 잰다
                    if press:
                        page.locator(press).first.click()
                    over = page.evaluate("document.documentElement.scrollWidth") - width
                    small = page.evaluate(SMALL)
                    if over > 0 or small:
                        problems.append(f"{width} /{path} {press} 넘침 {over} 작은 칸 {small[:4]}")
            page.close()
        browser.close()
    print("\n".join(problems) or f"폭 {WIDTHS}에서 {len(CENTERS) + 1}쪽 모두 통과")
    sys.exit(bool(problems))


if __name__ == "__main__":
    main()
