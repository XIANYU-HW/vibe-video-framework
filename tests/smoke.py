"""从头走一遍，看别人拿到手能不能用：建新片子，出图、出声音、出片子，再把说明页里的示范代码真的画出来。

    python3 tests/smoke.py          两三分钟，要先装好依赖（scripts/doctor.py 会查）
    python3 tests/smoke.py 目录      产物留在那个目录里，自己看
"""
import pathlib
import re
import subprocess
import sys
import tempfile
import time
import wave

import cv2
import numpy as np

for out in (sys.stdout, sys.stderr):
    if hasattr(out, 'reconfigure'):
        out.reconfigure(encoding='utf-8', errors='replace')
SKILL = pathlib.Path(__file__).resolve().parents[1] / 'skills' / 'vibe-video-framework'
sys.path.insert(0, str(SKILL))
from kit.check import about
from kit.film import Film, Row

NEW = SKILL / 'scripts' / 'new_film.py'
fail = []


def run(*args, cwd=None, ok=True):
    r = subprocess.run([sys.executable, *map(str, args)], cwd=cwd, capture_output=True, text=True, encoding='utf-8', errors='replace')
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
    expect('最紧的三句' in run('make.py', 'pace', cwd=film.parent / '样片').stdout, '整条片子的松紧')
    run('make.py', 'still', 'lamp', '1', cwd=film)
    expect(size(film / 'out/still/lamp_1.0.jpg') == (1920, 1080), '一张大图')
    run('make.py', 'cover', cwd=film)
    expect(size(film / 'out/cover.jpg') == (1920, 1080) and size(film / 'out/cover_phone.jpg') == (320, 180), '封面，和手机上那么小的一张')
    run('make.py', 'board', cwd=film)
    expect((film / 'out/board.mp4').exists(), '故事小样')
    wrong = run('make.py', 'still', 'nobody', '1', cwd=film, ok=False)
    expect(wrong.returncode and 'shot_nobody' in wrong.stderr and 'Traceback' not in wrong.stderr, '名字写错，说一句就停')


def whole_film(film):
    run('make.py', 'all', '--half', cwd=film)
    done = film / 'out/film_half.mp4'
    v = about(done) if done.exists() else {}
    expect((v.get('w'), v.get('h'), v.get('fps'), v.get('sound')) == (960, 540, 30, True) and abs(v['seconds'] - 10) < .1, f'整片，有画面有声音，10 秒：{v}')
    again = run('make.py', 'all', '--half', cwd=film).stdout
    expect('要画 0 格' in again, '再跑一次，什么都不用重画')
    p = film / 'shots.py'
    p.write_text(p.read_text(encoding='utf-8').replace('def shot_door(t, T):', 'def shot_door(t, T):\n    t = t + 0', 1), encoding='utf-8')
    again = run('make.py', 'all', '--half', cwd=film).stdout
    expect('300 格，要画 120 格' in again, '改了一镜，只重画那一镜')
    run('make.py', 'strip', '3', cwd=film)
    expect(bool(size(film / 'out/strip.jpg')), '连着二十四格，拼成一张')


def full_size(film):
    """正式尺寸只渲一部三秒的，再让它自己查一遍。"""
    text = "from kit.film import Film, Row\nFILM = Film('三秒', bpm=120, pace='快', rows=[Row(0, 1.5, 'lamp', '第一句，十来个字最好读')])\n"
    (film / 'film.py').write_text(text, encoding='utf-8')
    run('make.py', 'all', cwd=film)
    got = run('make.py', 'check', cwd=film).stdout
    print(got)
    expect('没有别的要改' in got and '没有一闪而过的坏格' in got, '交片之前的检查')


def pace():
    rows = [Row(0, 1, 'a', '十二个字的一句话要读多久呢')]
    late = {p: bool(Film('试', 120, rows, pace=p).need(rows[0])[1] > 2) for p in ('快', '适中', '慢', 'fast', 'slow', (20, .1))}
    expect(late == {'快': False, '适中': True, '慢': True, 'fast': False, 'slow': True, (20, .1): False}, f'快、适中、慢，各算各的：{late}')
    try:
        Film('试', 120, rows, pace='飞快')
        expect(False, '没有这一档，要说出来')
    except ValueError as e:
        expect('适中' in str(e), '没有这一档，会说有哪几档')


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
    pace()
    every_command(film)
    whole_film(film)
    portrait(top)
    a_song(film)
    pages(top)
    full_size(film)
    print('\n'.join(['', *fail]) if fail else f'全过，用了 {time.time() - t:.0f} 秒。')
    return 1 if fail else 0


if __name__ == '__main__':
    if len(sys.argv) > 1:
        folder = pathlib.Path(sys.argv[1]).resolve()
        folder.mkdir(parents=True, exist_ok=True)
        sys.exit(main(folder))
    with tempfile.TemporaryDirectory() as folder:
        sys.exit(main(pathlib.Path(folder)))
