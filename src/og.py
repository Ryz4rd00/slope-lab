"""공유 그림을 og/에 만든다. 맥의 한글 글꼴을 쓰므로 바뀔 때만 직접 돌린다."""
import math

from PIL import Image, ImageDraw, ImageFont

from build import CENTERS, ROOT, angle_text, easiest_beginner, group_slopes, load

FONT = "/System/Library/Fonts/AppleSDGothicNeo.ttc"
SIZE = (1200, 630)


def draw(path, line1, line2, angle, label):
    image = Image.new("RGB", SIZE, "#dbe5ea")
    pen = ImageDraw.Draw(image)
    drop = math.tan(math.radians(angle)) * SIZE[0] / 2
    left, right = (0, 440 - drop), (SIZE[0], 440 + drop)
    pen.polygon([left, right, (SIZE[0], 2000), (0, 2000)], fill="#ffffff")
    pen.line([left, right], fill="#17212b", width=8)
    pen.text((60, 470), line1, font=ImageFont.truetype(FONT, 52, index=6), fill="#17212b")
    pen.text((60, 540), line2, font=ImageFont.truetype(FONT, 38), fill="#17212b")
    pen.text((SIZE[0] - 60, 50), label, font=ImageFont.truetype(FONT, 190, index=6), fill="#17212b", anchor="ra")
    image.save(path)


def main():
    (ROOT / "og").mkdir(exist_ok=True)
    groups = group_slopes(load("osm_slopes.json"), load("official.json"), load("names.json"), load("levels.json"))
    draw(ROOT / "og/home.png", "그 슬로프 몇 도야?", "폰을 기울여 미리 서 보기", 24.7, "24.7°")
    for name, (slug, _, _) in CENTERS.items():
        first = easiest_beginner(groups[name])
        draw(ROOT / f"og/{slug}.png", f"{name} {first['n']}", "폰을 기울여 미리 서 보기", first["a"], angle_text(first))


if __name__ == "__main__":
    main()
