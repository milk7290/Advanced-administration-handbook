#!/usr/bin/env python3
"""PHOTO BOX 로컬 서버 (Termux 용).

    cd ~/app && python server.py          # 또는  python ~/app/server.py

- 이 폴더(~/app)의 파일을 http://localhost:8080/ 으로 보여 줍니다(python -m http.server 와 같음).
- 추가 기능: 앱의 ⚙ 설정 → '다운로드 폴더의 새 파일로 업데이트' 버튼이 이 서버에 요청하면,
  다운로드 폴더에서 가장 최근의 photobox-app*.zip 을 찾아 이 폴더에 풀어 덮어씁니다.
  (같은 기기의 localhost 에서 온 요청만 받고, 정해진 파일 이름만 풀며, 그 밖의 파일은 건드리지 않습니다.)
"""
import glob
import http.server
import json
import os
import re
import socket
import zipfile

APP = os.path.dirname(os.path.abspath(__file__))
PORT = int(os.environ.get('PHOTOBOX_PORT', '8080'))
HOME = os.path.expanduser('~')
DL_DIRS = [os.environ['PHOTOBOX_DL']] if os.environ.get('PHOTOBOX_DL') else [
    os.path.join(HOME, 'storage', 'downloads'),
    os.path.join(HOME, 'storage', 'shared', 'Download'),
    '/sdcard/Download',
]
ALLOWED = {'index.html', 'test.html', 'sw.js', 'manifest.webmanifest',
           'icon-192.png', 'icon-512.png', 'icon-512-maskable.png', 'server.py'}
LOOPBACK = ('127.0.0.1', '::1', '::ffff:127.0.0.1')


def latest_zip():
    found = []
    for d in DL_DIRS:
        found += glob.glob(os.path.join(d, 'photobox-app*.zip'))
    return max(found, key=os.path.getmtime) if found else None


def apply_update():
    path = latest_zip()
    if not path:
        return {'ok': False, 'msg': '다운로드 폴더에서 photobox-app*.zip 을 찾지 못했어요. 새 zip을 먼저 받아 주세요.'}
    try:
        with zipfile.ZipFile(path) as z:
            names = {n for n in z.namelist() if n in ALLOWED}
            if 'index.html' not in names:
                return {'ok': False, 'msg': '이 zip에는 index.html 이 없어요: ' + os.path.basename(path)}
            for n in sorted(names):
                data = z.read(n)
                tmp = os.path.join(APP, '.' + n + '.tmp')
                with open(tmp, 'wb') as f:
                    f.write(data)
                os.replace(tmp, os.path.join(APP, n))
    except zipfile.BadZipFile:
        return {'ok': False, 'msg': 'zip 파일이 손상됐어요(다운로드가 덜 끝났을 수 있어요): ' + os.path.basename(path)}
    build = ''
    try:
        s = open(os.path.join(APP, 'index.html'), encoding='utf-8').read()
        m = re.search(r"const BUILD = '([^']*)'", s)
        build = m.group(1) if m else ''
    except OSError:
        pass
    return {'ok': True, 'file': os.path.basename(path), 'build': build, 'files': sorted(names)}


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=APP, **k)

    def do_POST(self):
        if self.path.split('?')[0] != '/__update':
            self.send_error(404)
            return
        if self.client_address[0] not in LOOPBACK:
            self.send_error(403)
            return
        origin = self.headers.get('Origin')
        if origin and not re.match(r'^https?://(localhost|127\.0\.0\.1|\[::1\])(:\d+)?$', origin):
            self.send_error(403)
            return
        body = json.dumps(apply_update(), ensure_ascii=False).encode('utf-8')
        self.send_response(200)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(body)


class Server(http.server.ThreadingHTTPServer):
    address_family = socket.AF_INET6
    allow_reuse_address = True

    def server_bind(self):
        try:
            self.socket.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 0)
        except (AttributeError, OSError):
            pass
        super().server_bind()


if __name__ == '__main__':
    print('PHOTO BOX 서버: http://localhost:%d/  (폴더: %s)' % (PORT, APP))
    try:
        try:
            srv = Server(('::', PORT), Handler)
        except OSError:                      # IPv6 를 못 쓰는 기기는 IPv4 로
            class Server4(Server):
                address_family = socket.AF_INET
            srv = Server4(('0.0.0.0', PORT), Handler)
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
