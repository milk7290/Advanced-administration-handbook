"""index.public.html 에서 테스트 모드 파일 index.test.html 을 만든다.

- 가상 프린터(자동 연결, 받은 인쇄 데이터를 화면의 '가상 용지'에 그림), 연결 끊김/인쇄 실패 흉내
- 카메라가 없으면 가상 카메라
- 실제 프린터/카메라가 없어도 앱 전체 흐름을 시험할 수 있음

사용: python3 make_public.py && python3 make_test.py
"""
import os

here = os.path.dirname(os.path.abspath(__file__))
s = open(os.path.join(here, 'index.public.html'), encoding='utf-8').read()
snippet = open(os.path.join(here, 'tools', 'testmode_snippet.html'), encoding='utf-8').read()

marker = "<script>\n'use strict';"
assert s.count(marker) == 1, '앱 스크립트 시작 위치를 찾지 못했어요'
s = s.replace(marker, snippet + marker, 1)

tail = "</script>\n</body>"
assert s.endswith("</script>\n</body>\n</html>\n"), '파일 끝 모양이 달라요'
auto = ("</script>\n<script>\n"
        "// 테스트 모드: 앱이 준비되면 가상 프린터에 자동 연결 + 관리자 화면에 테스트 도구 추가\n"
        "setTimeout(() => { try { window.__tmBuildPanel(); } catch (e) { console.error(e); } try { connect(); } catch (e) { console.error(e); } }, 500);\n"
        "</script>\n</body>")
i = s.rindex(tail)
s = s[:i] + auto + s[i + len(tail):]

s = s.replace("const BUILD_KIND = 'PHOTO BOX';", "const BUILD_KIND = 'PHOTO BOX · 테스트 모드';", 1)
s = s.replace('<title>PHOTO BOX 즉석 인쇄</title>', '<title>[테스트] PHOTO BOX 즉석 인쇄</title>', 1)
open(os.path.join(here, 'index.test.html'), 'w', encoding='utf-8').write(s)
print('test build ok | size', len(s))
