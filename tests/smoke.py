"""从头走一遍，看别人拿到手能不能用：建新片子，出图、出声音、出片子，再把说明页里的示范代码真的画出来。

    python3 tests/smoke.py          两三分钟，要先装好依赖（scripts/doctor.py 会查）
    python3 tests/smoke.py 目录      产物留在那个目录里，自己看
"""
import json
import pathlib
import re
import subprocess
import sys
import tempfile
import time
import wave

import cv2
import numpy as np

SKILL = pathlib.Path(__file__).resolve().parents[1] / 'skills' / 'vibe-video-framework'
NEW = SKILL / 'scripts' / 'new_film.py'
fail = []


def run(*args, cwd=None, ok=True):
    r = subprocess.run([sys.executable, *map(str, args)], cwd=cwd, capture_output=True, text=True)
    if ok and r.returncode:
        fail.append(f'{" ".join(map(str, args))} 出错：\n{(r.stderr or r.stdout)[-1500:]}')
    return r


def expect(good, words):
    print(('  好  ' if good else '  错  ') + words, flush=True)
    if not good:
        fail.append(words)


def size(path):
    img = cv2.imdecode(np.fromfile(path, np.uint8), 1) if path.exists() else None
    return None if img is None else (img.shape[1], img.shape[0])


def new_film(top):
    film = top / '横屏'
    run(NEW, film)
    expect((film / 'kit' / 'draw.py').exists(), '建新片子')
    expect(run(NEW, film, ok=False).returncode != 0, '文件夹里已经有东西，就不往里写')
    run(NEW, top / '样片', '--example')
    expect((top / '样片' / 'props.py').exists() and not (top / '样片' / 'out').exists(), '拷样片')
    return film


def every_command(film):
    expect('全长 10.0 秒' in run('make.py', 'time', cwd=film).stdout, '小节表')
    run('make.py', 'still', 'lamp', '1', cwd=film)
    run('make.py', 'still', 'cover', cwd=film)
    expect(size(film / 'out/still/lamp_1.0.jpg') == (1920, 1080), '一张大图')
    expect(size(film / 'out/still/cover.jpg') == (1920, 1080), '封面')
    run('make.py', 'board', cwd=film)
    expect((film / 'out/board.mp4').exists(), '故事小样')
    run('make.py', 'all', '--half', cwd=film)
    probe = ['ffprobe', '-v', 'error', '-of', 'json', '-show_entries', 'format=duration:stream=codec_type,width', film / 'out/film_half.mp4']
    got = json.loads(subprocess.run(probe, capture_output=True, text=True).stdout or '{}')
    kinds = {s['codec_type'] for s in got.get('streams', [])}
    expect(kinds == {'video', 'audio'} and abs(float(got['format']['duration']) - 10) < .1, '整片，有画面有声音，10 秒')


def portrait(top):
    film = top / '竖屏'
    run(NEW, film, '--portrait')
    run('make.py', 'still', 'door', '1', cwd=film)
    expect(size(film / 'out/still/door_1.0.jpg') == (1080, 1920), '竖屏')


def a_song(film):
    """自己敲一段每分钟 100 拍的鼓，第一拍在第 0.7 秒，看量得准不准。"""
    sr, bpm, first = 44100, 100, .7
    x = np.zeros(sr * 40)
    kick = np.sin(2 * np.pi * 60 * np.arange(6000) / sr) * np.exp(-np.arange(6000) / 1200)
    hat = np.random.RandomState(1).randn(1500) * np.exp(-np.arange(1500) / 300) * .3
    for i in range(int((40 - first) * bpm / 60 * 2) - 1):
        at, y = int((first + i * 30 / bpm) * sr), hat if i % 2 else kick * (1 if i % 8 == 0 else .55)
        x[at:at + len(y)] += y
    with wave.open(str(film / '鼓.wav'), 'wb') as w:
        w.setparams((1, 2, sr, 0, 'NONE', ''))
        w.writeframes((x / abs(x).max() * 30000).astype('<i2').tobytes())
    code = 'from kit.song import tempo; print(*tempo("鼓.wav"))'
    got = [float(v) for v in run('-c', code, cwd=film).stdout.split()[-2:]]
    bar = 240 / bpm
    off = (got[1] - first + bar / 2) % bar - bar / 2 if len(got) == 2 else 9
    expect(len(got) == 2 and abs(got[0] - bpm) < .05 and abs(off) < .03, f'量曲子的拍子：{got}')
    run('make.py', 'song', '鼓.wav', cwd=film)
    expect((film / 'out/song_click.mp3').exists(), '曲子上叠着拍子声，拿给人听')


def pages(top):
    """说明页里的示范代码：抽出来，当成一部片子画一遍。"""
    film = top / '说明页里的代码'
    run(NEW, film)
    page = (SKILL / 'references' / 'people-and-hands.md').read_text(encoding='utf-8')
    code = '\n\n'.join(b for b in re.findall(r'```python\n(.*?)```', page, re.S) if 'def ' in b)
    names = re.findall(r'def shot_(\w+)', code)
    rows = ', '.join(f"Row({i * 2}, {i * 2 + 2}, '{n}', '示范')" for i, n in enumerate(names))
    (film / 'shots.py').write_text('from kit import *\n\n' + code, encoding='utf-8')
    (film / 'film.py').write_text(f"from kit.film import Film, Row\nFILM = Film('示范', bpm=120, rows=[{rows}])\n", encoding='utf-8')
    r = run('make.py', 'sheet', cwd=film)
    expect(len(names) >= 4 and bool(size(film / 'out/sheet.jpg')), f'说明页里的示范代码：{"、".join(names)}')
    expect(not re.search('够不着|太远|折了|拐到背后', r.stdout), '示范里的手，胳膊都够得着，手腕没有折过头')


def main(top):
    t = time.time()
    film = new_film(top)
    every_command(film)
    portrait(top)
    a_song(film)
    pages(top)
    print('\n'.join(['', *fail]) if fail else f'全过，用了 {time.time() - t:.0f} 秒。')
    return 1 if fail else 0


if __name__ == '__main__':
    if len(sys.argv) > 1:
        folder = pathlib.Path(sys.argv[1]).resolve()
        folder.mkdir(parents=True, exist_ok=True)
        sys.exit(main(folder))
    with tempfile.TemporaryDirectory() as folder:
        sys.exit(main(pathlib.Path(folder)))
