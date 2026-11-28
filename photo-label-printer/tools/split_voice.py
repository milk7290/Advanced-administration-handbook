#!/usr/bin/env python3
"""합쳐진 음성 안내 파일(피쉬오디오 등)을 안내별 mp3 로 자른다.

사용법
    python3 tools/split_voice.py [-o 출력폴더] [-b 64k] 파일[:처음-마지막] [파일[:처음-마지막] ...]

    예) 한 파일에 14개가 다 들어 있을 때   : split_voice.py all.mp3
        두 파일로 나눠 만들었을 때           : split_voice.py part1.mp3:1-7 part2.mp3:8-14

방법: 파일 안의 무음 구간을 찾고, 각 안내의 '글자 수'에 비례한 말하기 시간에 가장 잘 맞도록
      경계를 고른다(무음 길이만으로는 문장 사이 쉼과 안내 사이 쉼을 구분할 수 없어서).
      각 조각은 앞뒤 무음을 다듬고 음량을 -16LUFS로 맞춰 01_welcome.mp3 … 14_attract.mp3 로 저장한다.
ffmpeg 가 필요하다.
"""
import argparse
import os
import re
import subprocess
import sys

CUES = [
    ('01_welcome', '어서 오세요! 사진 인쇄 부스예요. 인쇄할 장수를 고르고, 사진 찍기 버튼을 눌러 주세요.', 8),
    ('02_smile', '자, 웃어 보세요!', 2),
    ('03_count3', '셋!', .8),
    ('04_count2', '둘!', .8),
    ('05_count1', '하나!', .8),
    ('06_printing', '사진을 인쇄하고 있어요. 출력 완료 메시지가 나올 때까지, 사진을 뜯지 말고 기다려 주세요.', 8),
    ('07_settle', '용지가 다 나올 때까지 잠깐만요. 아직 뜯지 마세요!', 3),
    ('08_done', '출력 완료! 이제 사진을 뜯어 주세요. 뜯으셨으면 확인 버튼을 눌러 주세요.', 8),
    ('09_doneLast', '사진이 모두 나왔어요. 뜯어서 가져가 주세요. 감사합니다, 또 오세요!', 6),
    ('10_next', '다음 장을 인쇄할게요.', 2.5),
    ('11_cancel', '인쇄를 취소했어요.', 2),
    ('12_error', '죄송해요, 인쇄에 문제가 생겼어요. 직원을 불러 주세요.', 5),
    ('13_noprinter', '프린터가 준비되지 않았어요. 직원에게 알려 주세요.', 4),
    ('14_attract', '사진을 찍고 싶으시면 화면을 터치해 주세요!', 4),
]


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def duration(path):
    r = run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'default=nw=1:nk=1', path])
    return float(r.stdout.strip())


def find_silences(path, noise_db, min_d):
    r = run(['ffmpeg', '-hide_banner', '-nostats', '-i', path, '-af', f'silencedetect=noise={noise_db}dB:d={min_d}', '-f', 'null', '-'])
    starts = [float(x) for x in re.findall(r'silence_start: ([\d.]+)', r.stderr)]
    ends = re.findall(r'silence_end: ([\d.]+) \| silence_duration: ([\d.]+)', r.stderr)
    out = []
    for i, (e, d) in enumerate(ends):
        s = starts[i] if i < len(starts) else float(e) - float(d)
        out.append((s, float(e)))
    return out


def chars(text):
    return len(re.findall(r'[가-힣A-Za-z0-9]', text))


def assign(gaps, total, idxs):
    """gaps: 파일 가장자리를 뺀 무음 구간 [(시작,끝)]. idxs: 이 파일에 들어 있는 안내 번호들.
    글자 수에 비례한 말하기 시간과 가장 비슷해지도록 경계(gaps 의 인덱스) len(idxs)-1 개를 고른다."""
    K = len(idxs)
    w = [chars(CUES[i][1]) for i in idxs]
    speech = total - sum(e - s for s, e in gaps)            # 대략의 순수 말하기 시간
    rate = speech / sum(w)                                  # 글자당 초
    m = len(gaps)
    INF = float('inf')

    def active(a, b):
        """a번째 경계 뒤부터 b번째 경계 앞까지의 말하는 시간(안의 쉼 제외). a=-1: 파일 처음, b=m: 파일 끝."""
        start = 0.0 if a < 0 else gaps[a][1]
        end = total if b >= m else gaps[b][0]
        inner = sum(gaps[g][1] - gaps[g][0] for g in range(a + 1, b))
        return end - start - inner

    # dp[j][i] : j번째 안내까지 끝내고 i번째 무음에서 끊었을 때의 최소 비용
    dp = [[INF] * m for _ in range(K)]
    prev = [[-2] * m for _ in range(K)]
    for i in range(m):
        exp = rate * w[0]
        dp[0][i] = ((active(-1, i) - exp) / exp) ** 2
        prev[0][i] = -1
    for j in range(1, K - 1):
        for i in range(m):
            for p in range(i):
                if dp[j - 1][p] == INF:
                    continue
                exp = rate * w[j]
                c = dp[j - 1][p] + ((active(p, i) - exp) / exp) ** 2
                if c < dp[j][i]:
                    dp[j][i] = c
                    prev[j][i] = p
    best, bi = INF, -1
    for i in range(m):
        if K == 1:
            break
        if dp[K - 2][i] == INF:
            continue
        exp = rate * w[K - 1]
        c = dp[K - 2][i] + ((active(i, m) - exp) / exp) ** 2
        if c < best:
            best, bi = c, i
    cuts = []
    j, i = K - 2, bi
    while j >= 0 and i >= 0:
        cuts.append(i)
        i = prev[j][i]
        j -= 1
    return sorted(cuts), best / K


def process(src, first, last, outdir, bitrate):
    idxs = list(range(first - 1, last))
    total = duration(src)
    need = len(idxs) - 1
    gaps = []
    for noise_db, min_d in [(-38, .3), (-35, .25), (-32, .2), (-30, .15)]:
        gaps = [g for g in find_silences(src, noise_db, min_d) if g[0] > .05 and g[1] < total - .05]
        if len(gaps) >= need:
            break
    if len(gaps) < need:
        sys.exit(f'{src}: 무음을 {need}곳 이상 찾지 못했어요(찾은 곳 {len(gaps)}).')
    cuts, cost = assign(gaps, total, idxs) if need > 0 else ([], 0.0)
    print(f'\n[{os.path.basename(src)}] {total:.1f}초 · 안내 {first}~{last}번 · 무음 {len(gaps)}곳 중 {need}곳에서 자름 (맞춤 오차 {cost:.3f})')
    bounds = [0.0] + [(gaps[c][0] + gaps[c][1]) / 2 for c in cuts] + [total]
    trim = 'silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse'
    results = []
    for n, ci in enumerate(idxs):
        name, _, limit = CUES[ci]
        s, e = bounds[n], bounds[n + 1]
        out = os.path.join(outdir, name + '.mp3')
        af = f'{trim},adelay=100|100,apad=pad_dur=0.2,loudnorm=I=-16:TP=-1.5:LRA=11'
        r = run(['ffmpeg', '-y', '-hide_banner', '-loglevel', 'error', '-ss', f'{s:.3f}', '-to', f'{e:.3f}', '-i', src,
                 '-af', af, '-ar', '44100', '-ac', '1', '-b:a', bitrate, out])
        if r.returncode != 0:
            print('  실패:', name, r.stderr[-300:])
            continue
        d = duration(out)
        warn = '  ⚠ 권장 길이 초과' if d > limit + .6 else ''
        print(f'  {name:14s} {s:6.2f}~{e:6.2f}초 → {d:5.2f}초 (권장 {limit}초 이내){warn}')
        results.append((name, d))
    return results


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('files', nargs='+', help='파일[:처음-마지막]')
    ap.add_argument('-o', '--out', default='voice_out')
    ap.add_argument('-b', '--bitrate', default='64k')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    spec = []
    for f in a.files:
        m = re.match(r'^(.*?)(?::(\d+)-(\d+))?$', f)
        path, x, y = m.group(1), m.group(2), m.group(3)
        spec.append((path, int(x) if x else 1, int(y) if y else len(CUES)))
    for path, x, y in spec:
        process(path, x, y, a.out, a.bitrate)
    print('\n저장 위치:', os.path.abspath(a.out))


if __name__ == '__main__':
    main()
