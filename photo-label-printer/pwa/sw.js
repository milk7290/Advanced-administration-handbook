// 서비스 워커: 시작 화면('/')을 기기에 저장해 두고, 부팅 직후 서버(Termux)가 아직 켜지기 전에도 앱이 바로 뜨게 한다.
// 열 때마다 서버에서 최신 파일을 백그라운드로 받아 두고(다음 실행 때 반영), 서버가 없으면 저장본을 보여 준다.
// 새 버전을 받아 두면 열려 있는 화면에 'updated' 메시지를 보내 관리자 화면에 '새 버전 적용' 버튼이 나오게 한다.
const CACHE = 'photobox-v1';
const sig = r => (r.headers.get('last-modified') || '') + '|' + (r.headers.get('content-length') || '') + '|' + (r.headers.get('etag') || '');

self.addEventListener('install', e => {
  self.skipWaiting();
  e.waitUntil(caches.open(CACHE).then(c => c.add('/')).catch(() => {}));
});

self.addEventListener('activate', e => {
  e.waitUntil(
    caches.keys().then(keys => Promise.all(keys.filter(k => k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim())
  );
});

const notifyUpdated = () => self.clients.matchAll({ type: 'window' }).then(cs => cs.forEach(c => c.postMessage({ type: 'updated' })));

self.addEventListener('fetch', e => {
  const u = new URL(e.request.url);
  if (e.request.method !== 'GET' || u.origin !== location.origin) return;
  if (e.request.mode === 'navigate' && (u.pathname === '/' || u.pathname === '/index.html')) {
    e.respondWith((async () => {
      const cache = await caches.open(CACHE);
      const cached = await cache.match('/');
      const update = fetch('/', { cache: 'no-store' })
        .then(async r => {
          if (r && r.ok) {
            const changed = !cached || sig(r) !== sig(cached);
            await cache.put('/', r.clone());
            if (cached && changed) notifyUpdated();
          }
          return r;
        })
        .catch(() => null);
      if (cached) { e.waitUntil(update); return cached; }
      return (await update) || new Response('서버가 아직 준비되지 않았어요. 잠시 후 다시 열어 주세요.', { status: 503, headers: { 'Content-Type': 'text/plain; charset=utf-8' } });
    })());
  }
});
