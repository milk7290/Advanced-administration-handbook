#!/usr/bin/env python3
"""front_panel.stl / base.stl 에 태블릿·프린터 모형을 얹은 조립 미리보기(preview.png). z-buffer 로 직접 그린다."""
import os
import numpy as np
import trimesh
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

here = os.path.dirname(os.path.abspath(__file__))
body = trimesh.load(os.path.join(here, 'holder_body.stl'))
cover = trimesh.load(os.path.join(here, 'holder_cover.stl'))
base = trimesh.load(os.path.join(here, 'base.stl'))

def box(x0, x1, y0, y1, z0, z1):
    b = trimesh.creation.box(extents=[x1 - x0, y1 - y0, z1 - z0]); b.apply_translation([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2]); return b
z_tab0 = 40.5 + 22 + 8
tablet = box(-62.35, 62.35, 3.15, 11.15, z_tab0 + 0.3, z_tab0 + 0.3 + 212.5)
printer = box(-42.5, 42.5, 7.8 - 42.5, 7.8 + 42.5, 0, 40)
BASE_C, BODY_C, COVER_C, TAB_C, PRN_C = (0.62, 0.66, 0.72), (0.85, 0.64, 0.25), (0.95, 0.80, 0.45), (0.17, 0.24, 0.31), (0.91, 0.30, 0.24)
SCENE = [(base, BASE_C), (body, BODY_C), (cover, COVER_C), (tablet, TAB_C), (printer, PRN_C)]
SCENE_NOCOVER = [(base, BASE_C), (body, BODY_C), (tablet, TAB_C), (printer, PRN_C)]

def render(azim, elev, W=560, H=640, scale=1.55, scene=None):
    scene = scene or SCENE
    a, e = np.radians(azim), np.radians(elev)
    # 카메라: 앞(-Y)에서 보는 것을 azim=0 으로
    Rz = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
    Rx = np.array([[1, 0, 0], [0, np.cos(e), -np.sin(e)], [0, np.sin(e), np.cos(e)]])
    R = Rx @ Rz
    img = np.ones((H, W, 3)); zb = np.full((H, W), -1e9)
    L = np.array([-0.4, -0.7, 0.6]); L /= np.linalg.norm(L)
    for m, col in scene:
        v = (m.vertices - [0, 0, 140]) @ R.T            # x'=가로, y'=깊이(+가 뒤), z'=세로
        n = m.face_normals @ R.T
        for f, nn in zip(m.faces, n):
            t = v[f]
            if nn[1] > 0.0 and False: continue
            sh = 0.5 + 0.5 * max(0.0, float(m.face_normals[list(map(tuple, m.faces)).index(tuple(f))] @ L)) if False else 0.5 + 0.5 * max(0.0, float(np.linalg.solve(R.T, nn) @ L)) if False else None
            fn = np.linalg.inv(R) @ nn
            sh = 0.55 + 0.45 * max(0.0, float(fn @ L))
            px = W / 2 + t[:, 0] * scale; py = H / 2 - t[:, 2] * scale; pz = -t[:, 1]
            x0, x1 = int(max(0, np.floor(px.min()))), int(min(W - 1, np.ceil(px.max())))
            y0, y1 = int(max(0, np.floor(py.min()))), int(min(H - 1, np.ceil(py.max())))
            if x1 < x0 or y1 < y0: continue
            xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            d = (py[1] - py[2]) * (px[0] - px[2]) + (px[2] - px[1]) * (py[0] - py[2])
            if abs(d) < 1e-9: continue
            l1 = ((py[1] - py[2]) * (xs - px[2]) + (px[2] - px[1]) * (ys - py[2])) / d
            l2 = ((py[2] - py[0]) * (xs - px[2]) + (px[0] - px[2]) * (ys - py[2])) / d
            l3 = 1 - l1 - l2
            ins = (l1 >= -1e-6) & (l2 >= -1e-6) & (l3 >= -1e-6)
            z = l1 * pz[0] + l2 * pz[1] + l3 * pz[2]
            sub = zb[y0:y1 + 1, x0:x1 + 1]; im = img[y0:y1 + 1, x0:x1 + 1]
            upd = ins & (z > sub)
            sub[upd] = z[upd]; im[upd] = np.array(col) * sh
    return img

fig, axs = plt.subplots(1, 5, figsize=(22, 6.4), dpi=100)
views = [('Front', 0, 0, None), ('Front 3/4', 35, 18, None), ('Cover removed', 20, 12, SCENE_NOCOVER), ('Side', 90, 0, None), ('Back 3/4', 215, 18, None)]
for ax, (t, az, el, sc) in zip(axs, views):
    ax.imshow(render(az, el, scene=sc)); ax.set_title(t); ax.axis('off')
plt.tight_layout(); plt.savefig(os.path.join(here, 'preview.png')); print('saved')
