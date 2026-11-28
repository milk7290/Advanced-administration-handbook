#!/usr/bin/env python3
"""voices/ 폴더의 mp3 14개를 index.html 안에 '기본 내장 음성'으로 넣는다(base64).

    python3 tools/embed_voices.py          # index.html 갱신 후 make_public.py 로 배포용을 다시 만드세요

파일 이름은 01_welcome.mp3 … 14_attract.mp3 (이름의 뒷부분이 안내 id).
"""
import base64
import glob
import os
import re

here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
html = os.path.join(here, 'index.html')
s = open(html, encoding='utf-8').read()

items = []
for path in sorted(glob.glob(os.path.join(here, 'voices', '*.mp3'))):
    name = os.path.splitext(os.path.basename(path))[0]
    cue = name.split('_', 1)[1]
    b64 = base64.b64encode(open(path, 'rb').read()).decode()
    items.append("'%s':'data:audio/mpeg;base64,%s'" % (cue, b64))
assert len(items) == 14, '음성 파일이 14개가 아니에요: %d' % len(items)

new = 'const DEFAULT_VOICES = {' + ','.join(items) + '};'
s, n = re.subn(r"const DEFAULT_VOICES = \{[^\n]*\};", lambda m: new, s, count=1)
assert n == 1, 'index.html 에서 DEFAULT_VOICES 자리를 찾지 못했어요'
open(html, 'w', encoding='utf-8').write(s)
print('내장 완료:', len(items), '개,', round(len(new) / 1024), 'KB')
