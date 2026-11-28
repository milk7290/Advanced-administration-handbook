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

s, n = re.subn(r"const DEFAULT_LOGO = 'data:image/[a-z]+;base64,[A-Za-z0-9+/=]+';",
               lambda m: "const DEFAULT_LOGO = '" + logo + "';", s)
assert n == 1
s = s.replace("const DEFAULT_LOGO_COLOR = false;", "const DEFAULT_LOGO_COLOR = true;", 1)
s = s.replace("const BUILD_KIND = '밥테일용';", "const BUILD_KIND = 'PHOTO BOX 배포용';", 1)
s = s.replace('placeholder="예: 행복한 빵집" value="밥테일베이커리"', 'placeholder="예: 행복한 빵집" value=""', 1)
s = s.replace('id="logoPct" type="range" min="20" max="80" value="42"', 'id="logoPct" type="range" min="20" max="80" value="46"', 1)
s = s.replace('<title>밥테일 즉석 인쇄</title>', '<title>PHOTO BOX 즉석 인쇄</title>', 1)

with open(dst, 'w', encoding='utf-8') as f:
    f.write(s)

bad = [k for k in ['BOBTAIL', '밥테일', 'Bobtail', 'bobtail'] if k in s]   # '우리 가게'는 예전 저장값 정리 코드에 필요해서 검사에서 제외
print('public build ok; leftover brand strings:', bad, '| size', len(s))
