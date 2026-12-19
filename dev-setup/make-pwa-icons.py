"""Generate WhatsApp Hub PWA icons (green rounded square + white chat bubble).

Run with the bench env python (Pillow is a Frappe/ERPNext dependency):
  ~/frappe-bench/env/bin/python "/mnt/d/Opencode Projects/Whatsapp Chat app in ERPNext16/dev-setup/make-pwa-icons.py"
Outputs into whatsapp_hub/public/images/ (icon-192.png, icon-512.png, icon-180.png).
"""

import os

from PIL import Image, ImageDraw

OUT = "/mnt/d/Opencode Projects/Whatsapp Chat app in ERPNext16/whatsapp_hub/public/images"
GREEN = (0, 168, 132, 255)
WHITE = (255, 255, 255, 255)
DARK = (0, 128, 105, 255)


def draw_icon(size):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    radius = int(size * 0.22)
    d.rounded_rectangle([0, 0, size - 1, size - 1], radius=radius, fill=GREEN)
    # speech bubble
    m = int(size * 0.18)
    bubble = [m, int(size * 0.20), size - m, int(size * 0.72)]
    d.rounded_rectangle(bubble, radius=int(size * 0.10), fill=WHITE)
    tail_x = int(size * 0.28)
    tail_y = int(size * 0.70)
    d.polygon(
        [(tail_x, tail_y - int(size * 0.02)), (tail_x + int(size * 0.16), tail_y - int(size * 0.02)), (tail_x, int(size * 0.86))],
        fill=WHITE,
    )
    # three typing dots
    cy = int(size * 0.46)
    r = int(size * 0.045)
    for cx in (0.38, 0.50, 0.62):
        x = int(size * cx)
        d.ellipse([x - r, cy - r, x + r, cy + r], fill=DARK)
    return img


def main():
    os.makedirs(OUT, exist_ok=True)
    for size, name in [(192, "icon-192.png"), (512, "icon-512.png"), (180, "icon-180.png")]:
        path = os.path.join(OUT, name)
        draw_icon(size).save(path)
        print("wrote", path, size)


if __name__ == "__main__":
    main()
