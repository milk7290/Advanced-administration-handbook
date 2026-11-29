#!/usr/bin/env python3
"""pwa/ 폴더의 앱 아이콘(192, 512, 512 maskable)을 PHOTO BOX 로고로 만든다."""
import os
from PIL import Image

here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
logo = Image.open(os.path.join(here, 'assets', 'photobox_logo.webp')).convert('RGBA')
out = os.path.join(here, 'pwa')
os.makedirs(out, exist_ok=True)


def make(size, fill, name):
    bg = Image.new('RGBA', (size, size), (17, 17, 17, 255))
    w = int(size * fill)
    h = int(logo.height * w / logo.width)
    lg = logo.resize((w, h), Image.LANCZOS)
    # 로고의 무게 중심이 왼쪽으로 치우쳐 있어서 살짝 오른쪽으로 보정
    bg.alpha_composite(lg, ((size - w) // 2 + int(w * 0.04), (size - h) // 2))
    bg.convert('RGB').save(os.path.join(out, name), optimize=True)
    print(name, size)


make(192, .84, 'icon-192.png')
make(512, .84, 'icon-512.png')
make(512, .62, 'icon-512-maskable.png')     # 마스크(둥근 모양)에 잘리지 않게 안쪽 안전 영역에만
