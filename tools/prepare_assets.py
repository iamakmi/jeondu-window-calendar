#!/usr/bin/env python3
"""공식 3D 클레이 PNG 원본에서 웹·윈도우 앱용 캐릭터 에셋과 아이콘을 만듭니다.

원본: downloads/adobe_stock_brain/0N_*_3d_clay.png (전두 유니버스 공식 3D 클레이 7종)
출력: assets/characters/{id}.png, windows_app/assets/characters/{id}.png,
      favicon.png, apple-touch-icon.png, windows_app/assets/icon.ico
"""
from __future__ import annotations

import os
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(os.path.dirname(ROOT))
SRC_DIR = os.path.join(WS, "downloads", "adobe_stock_brain")
SOURCES = {
    "jeondu": "01_jeondu_3d_clay.png",
    "pyeoni": "02_pyeoni_3d_clay.png",
    "haemi": "03_haemi_3d_clay.png",
    "gangi": "04_gangi_3d_clay.png",
    "somi": "05_somi_3d_clay.png",
    "sion": "06_sion_3d_clay.png",
    "gani": "07_gani_3d_clay.png",
}


def square_trim(path: str, size: int, pad_ratio: float = 0.06) -> Image.Image:
    im = Image.open(path).convert("RGBA")
    bbox = im.getbbox()
    im = im.crop(bbox)
    side = int(max(im.width, im.height) * (1 + pad_ratio * 2))
    canvas = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    canvas.paste(im, ((side - im.width) // 2, (side - im.height) // 2), im)
    return canvas.resize((size, size), Image.LANCZOS)


def make_icon(char: Image.Image, size: int = 256) -> Image.Image:
    s = size * 4  # 고해상도로 그린 뒤 축소해 가장자리를 부드럽게
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    shadow = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.rounded_rectangle([s * 0.05, s * 0.08, s * 0.95, s * 0.98], radius=s * 0.23, fill=(80, 50, 0, 70))
    shadow = shadow.filter(ImageFilter.GaussianBlur(s * 0.02))
    img.alpha_composite(shadow)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([s * 0.04, s * 0.04, s * 0.96, s * 0.94], radius=s * 0.22, fill=(255, 249, 234, 255))
    d.rounded_rectangle([s * 0.04, s * 0.04, s * 0.96, s * 0.94], radius=s * 0.22, outline=(245, 184, 65, 255), width=int(s * 0.045))
    inner = char.resize((int(s * 0.80), int(s * 0.80)), Image.LANCZOS)
    img.alpha_composite(inner, (int(s * 0.10), int(s * 0.095)))
    return img.resize((size, size), Image.LANCZOS)


def main():
    out_web = os.path.join(ROOT, "assets", "characters")
    out_win = os.path.join(ROOT, "windows_app", "assets", "characters")
    os.makedirs(out_web, exist_ok=True)
    os.makedirs(out_win, exist_ok=True)
    chars = {}
    for cid, fn in SOURCES.items():
        src = os.path.join(SRC_DIR, fn)
        big = square_trim(src, 420)
        big.save(os.path.join(out_web, f"{cid}.png"), optimize=True)
        small = big.resize((256, 256), Image.LANCZOS)
        small.save(os.path.join(out_win, f"{cid}.png"), optimize=True)
        chars[cid] = big
        print(cid, os.path.getsize(os.path.join(out_web, f"{cid}.png")) // 1024, "KB")

    icon = make_icon(chars["jeondu"], 256)
    icon.save(os.path.join(ROOT, "favicon.png"), optimize=True)
    icon.resize((180, 180), Image.LANCZOS).save(os.path.join(ROOT, "apple-touch-icon.png"), optimize=True)
    ico_path = os.path.join(ROOT, "windows_app", "assets", "icon.ico")
    icon.save(ico_path, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    icon.save(os.path.join(ROOT, "windows_app", "assets", "icon.png"), optimize=True)
    print("icon.ico", os.path.getsize(ico_path) // 1024, "KB")


if __name__ == "__main__":
    main()
