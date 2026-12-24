"""Regenerate the original Orbit UI demo sprites beside this script."""
from pathlib import Path

from PIL import Image, ImageDraw

COLOR = {
    "blue": ("#132940", "#3a92de", "#a9eaff"),
    "mint": ("#103b36", "#57c4a0", "#ceffd9"),
    "mauve": ("#34294c", "#b487db", "#ffe4ff"),
    "gold": ("#4e341c", "#dba659", "#ffe5af"),
}
SPRITES = (
    ("cards/signal", (104, 55), "blue", "bars"),
    ("cards/radar", (73, 73), "mint", "radar"),
    ("cards/beacon", (65, 75), "mauve", "target"),
    ("cards/console", (104, 48), "gold", "grid"),
    ("bits/arrow", (44, 44), "blue", "arrow"),
    ("bits/pulse", (50, 37), "mauve", "pulse"),
    ("bits/power", (38, 38), "mint", "power"),
    ("bits/cursor", (38, 52), "gold", "cursor"),
    ("bits/cube", (46, 46), "blue", "cube"),
    ("bars/charge", (93, 26), "mint", "bar"),
    ("bars/link", (83, 24), "mauve", "bar"),
    ("bars/clock", (70, 27), "gold", "bar"),
)


def make_sprite(size, palette, symbol):
    w, h = size
    dark, accent, light = COLOR[palette]
    image = Image.new("RGBA", size)
    draw = ImageDraw.Draw(image)
    draw.polygon([(7, 1), (w - 8, 1), (w - 2, 7), (w - 2, h - 8),
                  (w - 8, h - 2), (7, h - 2), (1, h - 8), (1, 7)],
                 fill=dark, outline=accent, width=2)
    draw.line((8, 5, max(9, w // 3), 5), fill=light)
    draw.line((w - w // 3, h - 6, w - 9, h - 6), fill=accent)
    x, y = w // 2, h // 2
    if symbol in ("radar", "target"):
        for r in (8, 15, 23):
            draw.ellipse((x - r, y - r, x + r, y + r), outline=accent)
        draw.line((x - 26, y, x + 26, y), fill=accent)
        draw.line((x, y - 26, x, y + 26), fill=accent)
        draw.ellipse((x - 3, y - 3, x + 3, y + 3), fill=light)
        if symbol == "radar":
            draw.line((x, y, x + 17, y - 14), fill=light, width=2)
    elif symbol == "bars":
        for i, height in enumerate((5, 10, 7, 18, 14, 25, 16, 21, 12)):
            bx = 18 + i * 8
            draw.rectangle((bx, h - 13 - height, bx + 4, h - 13), fill=light if i == 5 else accent)
    elif symbol == "grid":
        for i in range(5):
            for j in range(3):
                bx, by = 18 + i * 15, 11 + j * 9
                draw.rectangle((bx, by, bx + 7, by + 4), outline=accent,
                               fill=light if (i * 3 + j) % 4 == 0 else None)
    elif symbol == "bar":
        draw.rounded_rectangle((10, y - 4, w - 11, y + 4), radius=4, outline=accent)
        for bx in range(12, w - 19, 9):
            draw.rectangle((bx, y - 2, bx + 4, y + 2), fill=light if bx < w / 2 else accent)
    else:
        points = {
            "arrow": [(-9, 6), (0, -7), (9, 6)],
            "pulse": [(-15, 2), (-7, 2), (-3, -6), (3, 8), (6, -2), (15, -2)],
            "power": [(-7, -7), (-8, 2), (-3, 8), (3, 8), (8, 2), (7, -7)],
            "cursor": [(-8, -11), (-8, 11), (0, 3), (9, 3), (-8, -11)],
            "cube": [(0, -12), (11, -6), (11, 6), (0, 12), (-11, 6), (-11, -6), (0, -12)],
        }[symbol]
        draw.line([(x + dx, y + dy) for dx, dy in points], fill=light, width=2, joint="curve")
        if symbol == "power":
            draw.line((x, y - 10, x, y - 1), fill=light, width=2)
    return image


def main():
    root = Path(__file__).with_name("sprites")
    for name, size, palette, symbol in SPRITES:
        path = root / (name + ".png")
        path.parent.mkdir(parents=True, exist_ok=True)
        make_sprite(size, palette, symbol).save(path)


if __name__ == "__main__":
    main()
