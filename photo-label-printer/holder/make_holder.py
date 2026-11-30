#!/usr/bin/env python3
"""PHOTO BOX 거치대 앞판 + 바닥 받침 STL 생성기 (단위 mm).

    pip install trimesh manifold3d numpy
    python3 make_holder.py            # front_panel.stl, base.stl 생성

좌표: X=좌우(오른쪽 +), Y=앞뒤(앞판 앞면이 0, 손님 쪽이 -Y, 뒤쪽 +Y), Z=위(앞판 아래 끝이 0)
"""
import os

import numpy as np
import trimesh

here = os.path.dirname(os.path.abspath(__file__))

# ---------------- 치수(여기만 고치면 됨) ----------------
TAB_W, TAB_H, TAB_T = 124.7, 212.5, 8.0      # 갤럭시 탭 A7 Lite (케이스 없음)
FIT = 0.3                                     # 태블릿 둘레 여유(한쪽)
PRN_W, PRN_D, PRN_H = 85.0, 85.0, 40.0        # 라벨 프린터 (종이는 위로 나옴)
PRN_FIT = 0.5                                 # 프린터 구멍 여유(한쪽)

PLATE_W = 220.0                               # 앞판 폭
PLATE_T = 4.0                                 # 앞판 두께
WALL = 6.0                                    # 태블릿 칸 옆 벽 두께
LIP = 6.0                                     # 앞쪽 걸림턱이 태블릿 테두리를 덮는 폭
LIP_T = 2.4                                   # 걸림턱 두께
LEDGE_T = 8.0                                 # 태블릿 아래 받침 높이
GAP_ABOVE_PRN = 22.0                          # 프린터 구멍 위 ~ 받침 사이 띠 높이
WIN_RIM = 12.0                                # 뒤쪽 타공 창 둘레 테두리
TAB_PEG_W, PEG_H = 40.0, 8.0                  # 바닥 받침에 꽂는 다리(폭, 길이)
BASE_W, BASE_L, BASE_T = 240.0, 176.0, 10.0   # 바닥 받침 크기
BASE_FIT = 0.3

# ---------------- 계산 ----------------
pk_w = TAB_W + 2 * FIT                        # 태블릿 칸 폭
pk_h = TAB_H + 2 * FIT                        # 태블릿 칸 높이
pk_d = TAB_T + 2 * FIT                        # 태블릿 칸 깊이(앞으로 튀어나오는 벽 높이)
slot_w = PRN_W + 2 * PRN_FIT
slot_h = PRN_H + PRN_FIT
z_ledge0 = slot_h + GAP_ABOVE_PRN             # 받침 아래면
z_tab0 = z_ledge0 + LEDGE_T                   # 태블릿 아래 끝
z_top = z_tab0 + pk_h                         # 앞판 윗면
hx = pk_w / 2                                 # 칸 안쪽 반폭


def box(x0, x1, y0, y1, z0, z1):
    b = trimesh.creation.box(extents=[x1 - x0, y1 - y0, z1 - z0])
    b.apply_translation([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2])
    return b


def union(parts):
    return trimesh.boolean.union(parts, engine='manifold')


def diff(a, cuts):
    return trimesh.boolean.difference([a] + cuts, engine='manifold')


# ---------------- 앞판 ----------------
parts = [box(-PLATE_W / 2, PLATE_W / 2, 0, PLATE_T, 0, z_top)]                    # 판
# 태블릿 칸 옆 벽(앞으로 튀어나옴)
for sx in (-1, 1):
    x_in, x_out = sx * hx, sx * (hx + WALL)
    x0, x1 = min(x_in, x_out), max(x_in, x_out)
    parts.append(box(x0, x1, -pk_d, 0, z_ledge0, z_top))
    # 앞쪽 걸림턱(테두리를 덮어 태블릿이 앞으로 빠지지 않게)
    lx0, lx1 = (x_in - LIP, x_in) if sx > 0 else (x_in, x_in + LIP)
    lx0, lx1 = min(lx0, x0), max(lx1, x1)
    parts.append(box(min(x0, lx0), max(x1, lx1), -pk_d - LIP_T, -pk_d, z_ledge0, z_top))
# 아래 받침(양쪽 모서리만, 가운데는 스피커·충전 케이블 자리로 비움)
CENTER_OPEN = 35.0
for sx in (-1, 1):
    xa, xb = sorted((sx * CENTER_OPEN, sx * (hx + WALL)))
    parts.append(box(xa, xb, -pk_d, 0, z_ledge0, z_tab0))
    parts.append(box(xa, xb, -pk_d - LIP_T, -pk_d, z_ledge0, z_tab0 + LIP))        # 아래 걸림턱
# 바닥 받침에 꽂는 다리(프린터 구멍 양옆)
leg_c = (slot_w / 2 + PLATE_W / 2) / 2
for sx in (-1, 1):
    parts.append(box(sx * leg_c - TAB_PEG_W / 2, sx * leg_c + TAB_PEG_W / 2, 0, PLATE_T, -PEG_H, 0.5))
panel = union(parts)

cuts = [
    box(-slot_w / 2, slot_w / 2, -1, PLATE_T + 1, -1, slot_h),                    # 프린터 구멍(반쯤 걸침)
    box(-(hx - WIN_RIM), hx - WIN_RIM, -1, PLATE_T + 1, z_tab0 + WIN_RIM, z_top - WIN_RIM),  # 뒤쪽 타공 창
    box(hx - 0.01, hx + WALL + 0.01, -pk_d - 1, 0.5, z_top - 95, z_top - 20),     # 오른쪽 벽: 전원/볼륨 버튼 구멍
]
panel = diff(panel, cuts)
panel.export(os.path.join(here, 'front_panel.stl'))

# ---------------- 바닥 받침 ----------------
y0, y1 = PLATE_T / 2 - BASE_L / 2, PLATE_T / 2 + BASE_L / 2
base = box(-BASE_W / 2, BASE_W / 2, y0, y1, -BASE_T, 0)
slots = []
for sx in (-1, 1):
    slots.append(box(sx * leg_c - TAB_PEG_W / 2 - BASE_FIT, sx * leg_c + TAB_PEG_W / 2 + BASE_FIT,
                     -BASE_FIT, PLATE_T + BASE_FIT, -PEG_H - 0.4, 1))
base = diff(base, slots)
base.export(os.path.join(here, 'base.stl'))

for name, m in (('front_panel', panel), ('base', base)):
    b = m.bounds
    print('%-12s 크기 %.1f x %.1f x %.1f mm  watertight=%s  부피 %.0f cm3' % (
        name, *(b[1] - b[0]), m.is_watertight, m.volume / 1000))
print('태블릿 칸 %.1f x %.1f x %.1f / 프린터 구멍 %.1f x %.1f / 앞판 높이 %.1f' % (pk_w, pk_h, pk_d, slot_w, slot_h, z_top))
