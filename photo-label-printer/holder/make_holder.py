#!/usr/bin/env python3
"""PHOTO BOX 거치대 STL 생성기 (단위 mm): 본체 + 앞 덮개(베젤 가림판) + 바닥 받침.

    pip install trimesh manifold3d numpy
    python3 make_holder.py            # holder_body.stl, holder_cover.stl, base.stl 생성

- 본체: 태블릿이 앞판 '안쪽'(뒤쪽)에 들어가는 칸이 있는 두꺼운 판. 위로 열려 있어 태블릿을 위에서 밀어 넣는다.
- 앞 덮개: 3mm 얇은 판. 태블릿 베젤만 가리고 화면 창 + 카메라 홈 + 프린터 구멍이 뚫려 있다. 본체 앞에 붙인다.
- 두 부품 모두 서포트 없이 눕혀서 출력(본체=뒷면이 바닥, 덮개=앞면이 바닥).

좌표: X=좌우(오른쪽 +), Y=앞뒤(덮개 앞면이 0, 손님 쪽이 -Y, 뒤쪽 +Y), Z=위(앞판 아래 끝이 0)
"""
import os

import trimesh

here = os.path.dirname(os.path.abspath(__file__))

# ---------------- 치수(여기만 고치면 됨) ----------------
TAB_W, TAB_H, TAB_T = 124.7, 212.5, 8.0      # 갤럭시 탭 A7 Lite (케이스 없음)
FIT = 0.3                                     # 태블릿 둘레 여유(한쪽)
PRN_W, PRN_D, PRN_H = 85.0, 85.0, 40.0        # 라벨 프린터 (종이는 위로 나옴)
PRN_FIT = 0.5                                 # 프린터 구멍 여유(한쪽)

PLATE_W = 220.0                               # 앞판 폭
COV_T = 3.0                                   # 앞 덮개 두께
BACK_T = 4.0                                  # 본체 뒤판 두께
LIP_S, LIP_TB = 6.0, 11.5                     # 덮개가 가리는 베젤 폭(좌우 / 위아래)
TOP_EXTRA = 15.0                              # 태블릿 윗끝 위로 더 올린 판 높이(위쪽을 튼튼하게)
CAM_R, CAM_DZ = 5.0, 7.5                      # 카메라 홈 반지름, 태블릿 윗끝에서 중심까지 거리
GAP_ABOVE_PRN = 22.0                          # 프린터 구멍 위 ~ 태블릿 칸 아래 사이 띠 높이
LEDGE_T = 8.0                                 # 태블릿 아래 받침 높이
CENTER_OPEN = 35.0                            # 태블릿 아래 가운데(스피커·충전 케이블) 열림 반폭
WIN_RIM = 12.0                                # 뒤쪽 타공 창 둘레 테두리
PEG_W, PEG_H = 40.0, 8.0                      # 바닥 받침에 꽂는 다리(폭, 길이)
PIN_R, PIN_H = 1.5, 3.0                       # 덮개↔본체 위치 맞춤 핀
BASE_W, BASE_L, BASE_T = 240.0, 176.0, 10.0   # 바닥 받침 크기
BASE_FIT = 0.3

# ---------------- 계산 ----------------
pk_w, pk_h, pk_d = TAB_W + 2 * FIT, TAB_H + 2 * FIT, TAB_T + 2 * FIT   # 태블릿 칸
slot_w, slot_h = PRN_W + 2 * PRN_FIT, PRN_H + PRN_FIT
z_ledge0 = slot_h + GAP_ABOVE_PRN
z_tab0 = z_ledge0 + LEDGE_T                   # 태블릿 아래 끝
z_tab_top = z_tab0 + pk_h                     # 태블릿 윗끝
z_top = z_tab_top + TOP_EXTRA                 # 앞판 윗면
hx = pk_w / 2
Y_BODY0, Y_BODY1 = COV_T, COV_T + pk_d + BACK_T     # 본체 앞면 ~ 뒷면
Y_POCKET1 = COV_T + pk_d                            # 칸 뒷면
Y_MID = Y_BODY1 / 2                                 # 앞판 전체 두께의 가운데(프린터 중심)
leg_c = (slot_w / 2 + PLATE_W / 2) / 2
PINS = [(sx * 90.0, z) for sx in (-1, 1) for z in (100.0, 170.0)]


def box(x0, x1, y0, y1, z0, z1):
    b = trimesh.creation.box(extents=[x1 - x0, y1 - y0, z1 - z0])
    b.apply_translation([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2])
    return b


def cyl(x, z, r, y0, y1):
    c = trimesh.creation.cylinder(radius=r, height=y1 - y0, sections=32)
    c.apply_transform(trimesh.transformations.rotation_matrix(1.5707963, [1, 0, 0]))   # 축을 Y 로
    c.apply_translation([x, (y0 + y1) / 2, z])
    return c


def union(parts):
    return trimesh.boolean.union(parts, engine='manifold')


def diff(a, cuts):
    return trimesh.boolean.difference([a] + cuts, engine='manifold')


SLOT = box(-slot_w / 2, slot_w / 2, -1, Y_BODY1 + 1, -1, slot_h)                       # 프린터 구멍(반쯤 걸침)

# ---------------- 본체 ----------------
body = union([box(-PLATE_W / 2, PLATE_W / 2, Y_BODY0, Y_BODY1, 0, z_top)]
             + [box(sx * leg_c - PEG_W / 2, sx * leg_c + PEG_W / 2, Y_BODY0, Y_BODY1, -PEG_H, 0.5) for sx in (-1, 1)])
body = diff(body, [
    SLOT,
    box(-hx, hx, Y_BODY0 - 1, Y_POCKET1, z_tab0, z_top + 1),                           # 태블릿 칸(앞·위로 열림)
    box(-CENTER_OPEN, CENTER_OPEN, Y_BODY0 - 1, Y_BODY1 + 1, z_ledge0, z_tab0 + WIN_RIM),   # 아래 가운데: 스피커·충전 케이블 통로(뒤로 열림)
    box(-(hx - WIN_RIM), hx - WIN_RIM, Y_POCKET1 - 1, Y_BODY1 + 1, z_tab0 + WIN_RIM, z_tab_top - WIN_RIM),  # 뒤쪽 타공 창
] + [cyl(x, z, PIN_R + 0.2, Y_BODY0 - 1, Y_BODY0 + PIN_H + 0.5) for x, z in PINS])      # 핀 구멍
body.export(os.path.join(here, 'holder_body.stl'))

# ---------------- 앞 덮개 ----------------
cover = union([box(-PLATE_W / 2, PLATE_W / 2, 0, COV_T, 0, z_top)]
              + [cyl(x, z, PIN_R, COV_T - 0.1, COV_T + PIN_H) for x, z in PINS])
cover = diff(cover, [
    SLOT,
    box(-(hx - LIP_S), hx - LIP_S, -1, COV_T + 1, z_tab0 + LIP_TB, z_tab_top - LIP_TB),     # 화면 창
    cyl(0, z_tab_top - CAM_DZ, CAM_R, -1, COV_T + 1),                                       # 카메라 홈(화면 창과 이어짐)
])
cover.export(os.path.join(here, 'holder_cover.stl'))

# ---------------- 바닥 받침 ----------------
y0, y1 = Y_MID - BASE_L / 2, Y_MID + BASE_L / 2
base = box(-BASE_W / 2, BASE_W / 2, y0, y1, -BASE_T, 0)
base = diff(base, [box(sx * leg_c - PEG_W / 2 - BASE_FIT, sx * leg_c + PEG_W / 2 + BASE_FIT,
                       Y_BODY0 - BASE_FIT, Y_BODY1 + BASE_FIT, -PEG_H - 0.4, 1) for sx in (-1, 1)])
base.export(os.path.join(here, 'base.stl'))

for name, m in (('holder_body', body), ('holder_cover', cover), ('base', base)):
    b = m.bounds
    print('%-13s 크기 %.1f x %.1f x %.1f mm  watertight=%s  부피 %.0f cm3' % (name, *(b[1] - b[0]), m.is_watertight, m.volume / 1000))
print('태블릿 칸 %.1f x %.1f x %.1f / 프린터 구멍 %.1f x %.1f / 앞판 높이 %.1f / 전체 두께 %.1f' % (pk_w, pk_h, pk_d, slot_w, slot_h, z_top, Y_BODY1))
