#!/usr/bin/env python3
"""앱 파일을 다시 만들고, 배경음악(audio/bgm.mp3)을 넣은 최종 파일을 dist/ 에 만든다.

    python3 tools/build_dist.py

- index.html → (make_public.py) index.public.html, (make_test.py) index.test.html 를 만든 뒤
- audio/bgm.mp3 가 있으면 두 파일에 base64 로 넣어 dist/index.public.html, dist/index.test.html 로 저장한다.
- audio/ 와 dist/ 는 저장소에 올리지 않는다(.gitignore). 음악 파일은 라이선스를 확인한 것만 쓰세요.
"""
import base64
import os
import re
import subprocess
import sys

here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for script in ('make_public.py', 'make_test.py'):
    subprocess.run([sys.executable, os.path.join(here, script)], check=True)

bgm_path = os.path.join(here, 'audio', 'bgm.mp3')
bgm = ''
if os.path.exists(bgm_path):
    with open(bgm_path, 'rb') as f:
        bgm = 'data:audio/mpeg;base64,' + base64.b64encode(f.read()).decode()

out = os.path.join(here, 'dist')
os.makedirs(out, exist_ok=True)
for name in ('index.public.html', 'index.test.html'):
    s = open(os.path.join(here, name), encoding='utf-8').read()
    s, n = re.subn(r"const DEFAULT_BGM = '[^']*';", lambda m: "const DEFAULT_BGM = '" + bgm + "';", s, count=1)
    assert n == 1, 'DEFAULT_BGM 자리를 찾지 못했어요'
    open(os.path.join(out, name), 'w', encoding='utf-8').write(s)
    print('dist/%s  %d KB  (배경음악 %s)' % (name, len(s) // 1024, '포함' if bgm else '없음'))

# --- 설치형(PWA) 파일 + 한 번에 복사하는 zip ---
import shutil
import zipfile
pwa = os.path.join(here, 'pwa')
for name in sorted(os.listdir(pwa)):
    shutil.copy(os.path.join(pwa, name), os.path.join(out, name))
zpath = os.path.join(out, 'photobox-app.zip')
with zipfile.ZipFile(zpath, 'w', zipfile.ZIP_DEFLATED) as z:
    z.write(os.path.join(out, 'index.public.html'), 'index.html')      # 실제용 → index.html
    z.write(os.path.join(out, 'index.test.html'), 'test.html')         # 시험용 → test.html
    for name in sorted(os.listdir(pwa)):
        z.write(os.path.join(pwa, name), name)
print('dist/photobox-app.zip  %d KB  (index.html, test.html, manifest, sw.js, 아이콘)' % (os.path.getsize(zpath) // 1024))
