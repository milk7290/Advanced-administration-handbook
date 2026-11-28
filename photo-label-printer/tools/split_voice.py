#!/usr/bin/env python3
"""하나로 합쳐진 음성 안내 파일(피쉬오디오 등)을 14개 안내로 자른다.

사용법:
    python3 tools/split_voice.py 합친파일.mp3 [출력폴더]

- 문장 사이의 '긴 무음'을 찾아 가장 긴 13곳에서 자른다(안내가 14개이므로).
- 각 조각은 앞뒤 무음을 다듬고(앞 0.1초/뒤 0.2초 여백), 음량을 -16LUFS로 맞춰
  01_welcome.mp3 … 14_attract.mp3 로 저장한다.
- ffmpeg 가 필요하다.
"""
import os
import re
import subprocess
import sys

CUES = ['01_welcome', '02_smile', '03_count3', '04_count2', '05_count1', '06_printing', '07_settle',
        '08_done', '09_doneLast', '10_next', '11_cancel', '12_error', '13_noprinter', '14_attract']
# 권장 길이(초). 넘으면 경고만 한다.
LIMIT = [8, 2, .8, .8, .8, 8, 3, 8, 6, 2.5, 2, 5, 4, 4]


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def duration(path):
    r = run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'default=nw=1:nk=1', path])
    return float(r.stdout.strip())


def silences(path, noise_db, min_d):
    r = run(['ffmpeg', '-hide_banner', '-nostats', '-i', path, '-af', f'silencedetect=noise={noise_db}dB:d={min_d}', '-f', 'null', '-'])
    starts = [float(x) for x in re.findall(r'silence_start: ([\d.]+)', r.stderr)]
    ends = re.findall(r'silence_end: ([\d.]+) \| silence_duration: ([\d.]+)', r.stderr)
    out = []
    for i, (e, d) in enumerate(ends):
        s = starts[i] if i < len(starts) else float(e) - float(d)
        out.append((s, float(e), float(d)))
    return out


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    src = sys.argv[1]
    outdir = sys.argv[2] if len(sys.argv) > 2 else 'voice_out'
    os.makedirs(outdir, exist_ok=True)
    total = duration(src)
    need = len(CUES) - 1

    gaps = []
    for noise_db, min_d in [(-38, .45), (-35, .35), (-32, .3), (-30, .25)]:
        gaps = [g for g in silences(src, noise_db, min_d) if g[0] > .05 and g[1] < total - .05]
        if len(gaps) >= need:
            break
    if len(gaps) < need:
        sys.exit(f'문장 사이 무음을 {need}곳 찾지 못했어요(찾은 곳 {len(gaps)}). 문장 사이를 더 길게 띄워서 다시 만들어 주세요.')
    ranked = sorted(gaps, key=lambda g: -g[2])
    cut = sorted(ranked[:need], key=lambda g: g[0])
    nxt = ranked[need][2] if len(ranked) > need else 0
    print(f'전체 {total:.1f}초 / 자른 곳 {need}개 / 가장 짧은 경계 무음 {cut and min(g[2] for g in cut):.2f}초 / 다음으로 긴 무음 {nxt:.2f}초')
    if nxt and min(g[2] for g in cut) < nxt * 1.25:
        print('⚠ 경계 무음과 문장 안의 쉼 길이가 비슷해요. 결과를 꼭 들어 보고, 틀리면 안내 사이를 더 길게 띄워 다시 만들어 주세요.')

    bounds = [0.0] + [(g[0] + g[1]) / 2 for g in cut] + [total]
    trim = 'silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse'
    ok = True
    for i, name in enumerate(CUES):
        s, e = bounds[i], bounds[i + 1]
        out = os.path.join(outdir, name + '.mp3')
        af = f'{trim},adelay=100|100,apad=pad_dur=0.2,loudnorm=I=-16:TP=-1.5:LRA=11'
        r = run(['ffmpeg', '-y', '-hide_banner', '-loglevel', 'error', '-ss', f'{s:.3f}', '-to', f'{e:.3f}', '-i', src,
                 '-af', af, '-ar', '44100', '-ac', '1', '-b:a', '128k', out])
        if r.returncode != 0:
            print('실패:', name, r.stderr[-300:])
            ok = False
            continue
        d = duration(out)
        warn = '  ⚠ 권장 길이 초과' if d > LIMIT[i] + .6 else ''
        print(f'{name:14s} {d:5.2f}초 (권장 {LIMIT[i]}초 이내){warn}')
    print('저장 위치:', os.path.abspath(outdir))
    sys.exit(0 if ok else 2)


if __name__ == '__main__':
    main()
