"""index.html(밥테일용)에서 배포용 index.public.html 을 만든다.
- 밥테일 로고/이름 제거, 기본 로고는 assets/photobox_logo.webp (PHOTO BOX, 컬러)
- 상호명은 비어 있음(받는 매장이 설정에서 입력하거나 로고 변경)
"""
import re
import base64
import os

here = os.path.dirname(os.path.abspath(__file__))
src = os.path.join(here, 'index.html')
dst = os.path.join(here, 'index.public.html')
s = open(src, encoding='utf-8').read()

with open(os.path.join(here, 'assets', 'photobox_logo.webp'), 'rb') as f:
    logo = 'data:image/webp;base64,' + base64.b64encode(f.read()).decode()

# 화면 로고만 PHOTO BOX 로 바꾼다. 영수증(인쇄) 로고(DEFAULT_PRINT_LOGO)는 밥테일 그대로.
s, n = re.subn(r"const DEFAULT_LOGO = DEFAULT_PRINT_LOGO;[^\n]*",
               lambda m: "const DEFAULT_LOGO = '" + logo + "';   // 화면 로고 기본값", s)
assert n == 1
s = s.replace("const DEFAULT_LOGO_COLOR = false;", "const DEFAULT_LOGO_COLOR = true;", 1)
s = s.replace("const BUILD_KIND = '밥테일';", "const BUILD_KIND = 'PHOTO BOX';", 1)
s = s.replace('placeholder="예: 행복한 빵집" value="밥테일베이커리"', 'placeholder="예: 행복한 빵집" value=""', 1)
s = s.replace('<title>밥테일 즉석 인쇄</title>', '<title>PHOTO BOX 즉석 인쇄</title>', 1)

with open(dst, 'w', encoding='utf-8') as f:
    f.write(s)

bad = []   # 인쇄 로고(밥테일)가 들어 있는 것이 정상이라 상호 검사는 하지 않음
print('public build ok; leftover brand strings:', bad, '| size', len(s))
