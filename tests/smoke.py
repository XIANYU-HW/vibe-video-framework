"""从头走一遍，看别人拿到手能不能用：建新片子，出图、出声音、出片子，再把说明页里的示范代码真的画出来。

    python3 tests/smoke.py          两三分钟，要先装好依赖（scripts/doctor.py 会查）
    python3 tests/smoke.py 目录      产物留在那个目录里，自己看
"""
import json
import os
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


def run(*args, cwd=None, ok=True, **env):
    r = subprocess.run([sys.executable, *map(str, args)], cwd=cwd, capture_output=True, text=True, encoding='utf-8', errors='replace', env={**os.environ, **env})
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
    expect('facts.md 还空着' in run(film / 'make.py', 'next', cwd=top).stdout, '在别的文件夹里跑也行，说得出下一步做什么')
    expect('都齐了' in run(film / 'guide' / 'scripts' / 'doctor.py').stdout and (film / 'AGENTS.md').exists() and (film / 'GEMINI.md').exists(), '片子自己带着说明，换一个 AI 也能接着做')
    expect(run(NEW, film, ok=False).returncode != 0, '文件夹里已经有东西，就不往里写')
    run(NEW, top / '样片', '--example')
    expect((top / '样片' / 'props.py').exists() and not (top / '样片' / 'out').exists(), '拷样片')
    return film


def every_command(film):
    expect('全长 10.0 秒' in run('make.py', 'time', cwd=film).stdout, '小节表')
    expect('最紧的三句' in run('make.py', 'pace', cwd=film.parent / '样片').stdout, '整条片子的松紧')
    run('make.py', 'still', 'street', '1', cwd=film)
    expect(size(film / 'out/still/street_1.0.jpg') == (1920, 1080), '一张大图')
    run('make.py', 'cover', cwd=film)
    expect(size(film / 'out/cover.jpg') == (1920, 1080) and size(film / 'out/cover_phone.jpg') == (320, 180), '封面，和手机上那么小的一张')
    run('make.py', 'board', cwd=film)
    expect((film / 'out/board.mp4').exists(), '故事小样')
    wrong = run('make.py', 'still', 'nobody', '1', cwd=film, ok=False)
    expect(wrong.returncode and 'shot_nobody' in wrong.stderr and 'Traceback' not in wrong.stderr, '名字写错，说一句就停')
    expect('shoulder' in run('make.py', 'kit', 'Hand', cwd=film).stdout, '工具箱里一样东西怎么写')
    expect('crowd(' in run('make.py', 'kit', 'scene', cwd=film).stdout, '搭景件有哪些')


def without_eyes(film):
    """看不了图的模型靠它看画面：故意画坏一镜，看它说不说得出来。"""
    code = (film / 'shots.py').read_text(encoding='utf-8')
    (film / 'shots.py').write_text(code + '''


def shot_bad(t, T):
    st = Stage()
    st.still('墙', lambda pen: pen.fill(box(-200, -200, W + 400, H + 400), '#3d2e22'))

    def cup(pen, x, y):
        with pen.at(x, y):
            thing(pen)

    st.live(lambda pen: cup(pen, 960, 500))
    st.still('挡板', lambda pen: pen.fill(box(700, 300, 520, 300), '#8a7a5a'))
    st.live(lambda pen: cup(pen, 2600, 500))
    st.live(lambda pen: Hand(REST, look=(180, 0, 90), at=(700, 700), shoulder=(-900, 200, 0), size=300).draw(pen))
    return st


def shot_wrong(t, T):
    st = Stage()
    st.live(lambda pen: glow(pen, 960, 500, 300, colour='#ffffff'))
    return st
''', encoding='utf-8')
    said = run('make.py', 'look', 'bad', '1', cwd=film).stdout
    expect('让后面画的盖住了' in said and '这一刻没画出东西' in said, '用字看画面：谁被挡住了，谁画到外面去了')
    expect('右手，看见手心，指尖朝右' in said and '胳膊从左边过来' in said, '用字看画面：手心手背，指尖朝哪，胳膊从哪来')
    said = run('make.py', 'look', cwd=film).stdout
    expect(all(f'{n} 第 ' in said for n in ('street', 'square', 'many', 'wall')), '用字看画面：每一镜说一两行')
    wrong = run('make.py', 'still', 'wrong', '1', cwd=film, ok=False).stderr
    expect('shot_wrong' in wrong and '对的写法：glow(' in wrong and 'Traceback' not in wrong, '参数写错：说是哪一行，对的怎么写')
    (film / 'shots.py').write_text(code, encoding='utf-8')


def whole_film(film):
    said = ['时间到了']
    while '时间到了' in said[-1] and len(said) < 13:                               # 一个进程，一次只给几秒，一口气画不完，看它接不接得上
        code = f"from kit.render import film_all; film_all(True, ['many', 'wall'], {6 + 2 * len(said)})"
        said.append(run('-c', code, cwd=film, VV_JOBS='1', PYTHONUTF8='1').stdout)
    left = [int(m[1]) for s in said if (m := re.search(r'要画 (\d+) 格', s))]
    expect(len(left) == len(said) - 1 and left == sorted(left, reverse=True) and '时间到了' not in said[-1], f'到点就停，再跑接着画：每次开头还剩 {left} 格')
    run('make.py', 'all', '--half', cwd=film)
    done = film / 'out/film_half.mp4'
    v = about(done) if done.exists() else {}
    expect((v.get('w'), v.get('h'), v.get('fps'), v.get('sound')) == (960, 540, 30, True) and abs(v['seconds'] - 10) < .1, f'整片，有画面有声音，10 秒：{v}')
    again = run('make.py', 'all', '--half', cwd=film).stdout
    expect('要画 0 格' in again, '再跑一次，什么都不用重画')
    p = film / 'shots.py'
    p.write_text(p.read_text(encoding='utf-8').replace('def shot_many(t, T):', 'def shot_many(t, T):\n    t = t + 0', 1), encoding='utf-8')
    again = run('make.py', 'all', '--half', cwd=film).stdout
    expect('300 格，要画 60 格' in again, '改了一镜，只重画那一镜')
    run('make.py', 'strip', '3', cwd=film)
    expect(bool(size(film / 'out/strip.jpg')), '连着二十四格，拼成一张')


def full_size(film):
    """正式尺寸只渲一部三秒的，再让它自己查一遍。"""
    text = "from kit.film import Film, Row\nFILM = Film('三秒', bpm=120, pace='快', rows=[Row(0, 1.5, 'street', '第一句，十来个字最好读')])\n"
    (film / 'film.py').write_text(text, encoding='utf-8')
    run('make.py', 'all', cwd=film)
    got = run('make.py', 'check', cwd=film).stdout
    print(got)
    expect('没有别的要改' in got and '没有一闪而过的坏格' in got, '交片之前的检查')


def next_step(top):
    """照着 next 从头走到尾，看它每一步说得对不对。它只看有哪些文件、哪个新，所以摆几个空文件就能试。"""
    film, clock, said = top / '下一步', time.time(), []
    run(NEW, film)
    (film / 'facts.md').write_text('1883 年 11 月 18 日，铁路统一对表。\n', encoding='utf-8')
    plan = 'plan="街上的人往里走，招牌一排排亮过去"'
    rows = f"[Row(0, 2, 'street', '一句话', {plan}), Row(2, 4, 'many', '又一句话', {plan})]"
    (film / 'film.py').write_text(f"from kit.film import Film, Row\nFILM = Film('试', bpm=120, rows={rows})\n", encoding='utf-8')
    (film / 'out' / 'full').mkdir(parents=True)
    drawn = ('from kit import render as r; film, shots = r.load(); '
             "[(r.OUT / 'full' / f'{s[0]}_{r.fingerprint(film, shots, s)}_0-{s[2] - s[1]}.mp4').touch() for s in film.shots]")
    code = (film / 'shots.py').read_text(encoding='utf-8').replace('占位的杯子', '怀表')
    (film / 'shots.py').write_text(code, encoding='utf-8')
    os.utime(film / 'shots.py', (clock, clock))
    run('-c', drawn, cwd=film)                                                 # 当作两镜都渲好了
    code = code.replace("['封面', '大字']", "['两个', '中午']")
    level = lambda good, turn: '够不够看\n' + json.dumps(dict(good=good, turn=turn, marks={}, weak=['many'])) + '\n'
    steps = [('out/sheet.jpg', ''), ('out/level.txt', level(False, 1)), ('out/level.txt', level(True, 2)), ('score.py', '写好了'), ('out/sound.wav', ''), ('out/film_half.mp4', ''), ('out/checked.txt', '有 0 处要改'), ('out/film.mp4', ''),
             ('out/checked.txt', '有 2 处要改'), ('out/checked.txt', '有 0 处要改'), ('shots.py', code), ('out/cover.jpg', ''),
             ('shots.py', code.replace('t * 15 - i', 't * 14 - i'))]
    for name, words in [('', ''), *steps]:
        clock += 10
        if name:
            (film / name).write_text(words, encoding='utf-8')
            os.utime(film / name, (clock, clock))
        got = re.search(r'命令：\S+ make\.py (.+)', run('make.py', 'next', cwd=film).stdout)
        said.append(got[1] if got else '完')
    want = ['sheet', 'sound', 'sheet', 'sound', 'sound', 'all --half', 'check', 'all', 'check', 'all', 'cover', 'cover', '完', 'all']
    expect(said == want, f'照着“下一步”走到头，改了封面不用重渲，改了镜头才要：{said}')


def crowded():
    """从头到尾都是人，会提一句；换着来的不说。"""
    film = lambda some: Film('试', 120, [Row(i, i + 1, f's{i}', text, plan=plan) for i, (text, plan) in enumerate(some)])
    him = [('二十三岁，他大学毕业', '他站在校园里')] * 3 + [('他想回家', '他站在窗前')] * 3
    mixed = [('他想回家', '他坐在窗前写信'), ('一条消息上了头版', '报纸落在桌上'), ('船开了', '一条大船'), ('他回头看', '他的背影'), ('十二年过去', '日历翻过去'), ('信到了', '桌上一封信')]
    expect(len(film(him).crowded()) == 4, '张张都是他，会说；说清楚哪几镜、怎么换')
    expect(film(mixed).crowded() == [] and film([(t, '') for t, _ in mixed]).crowded({f's{i}' for i in range(5)}), '换着来的不说；还没写 plan 的，看代码里画没画人')
    sample = run(SKILL / 'examples/two_noons/make.py', 'time').stdout
    expect('画的是人' not in sample and '从“他”说起' not in sample, '样片不会误报')


def pace():
    rows = [Row(0, 1, 'a', '十二个字的一句话要读多久呢')]
    late = {p: bool(Film('试', 120, rows, pace=p).need(rows[0])[1] > 2) for p in ('快', '适中', '慢', 'fast', 'slow', (20, .1))}
    expect(late == {'快': False, '适中': True, '慢': True, 'fast': False, 'slow': True, (20, .1): False}, f'快、适中、慢，各算各的：{late}')
    try:
        Film('试', 120, rows, pace='飞快')
        expect(False, '没有这一档，要说出来')
    except ValueError as e:
        expect('适中' in str(e), '没有这一档，会说有哪几档')


def own_style(top):
    """用户自己的画风：字的颜色、不过后期、一张画停两格，都照 Skin 里写的；例子里的五种画风都画得出来。"""
    film = top / '自己的画风'
    run(NEW, film)
    expect((film / 'style.md').exists() and '电影光' in (film / 'style.md').read_text(encoding='utf-8'), '片子里带着画风卡，先填好了我们的')
    (film / 'facts.md').write_text('1883 年。\n', encoding='utf-8')
    skin = "Skin(ink='#204080', hot='#d04020', under='', shadow=0, look=PLAIN, hold=2, pure=True)"
    (film / 'film.py').write_text(f"from kit.film import PLAIN, Film, Row, Skin\nFILM = Film('试', bpm=240, skin={skin}, rows=[Row(0, 1, 'ball', '一只球滚过去', '一只球')])\n", encoding='utf-8')
    (film / 'shots.py').write_text('''from kit import *


def shot_ball(t, T):
    st = Stage(bg='#f0e8d8')
    st.live(lambda pen: pen.fill(oval(400 + 400 * t, 400, 90, 90), '#6a2f8a'))
    st.live(lambda pen: Person.paste(pen, keep('人', lambda: Person('coat', '#c8553d').stand(turn=30).image(400, Lamp(cel=True, ink='#24211d', inkw=3))), 1500, 800))
    return st
''', encoding='utf-8')
    run('make.py', 'still', 'ball', '.5', cwd=film)
    img = cv2.imdecode(np.fromfile(film / 'out/still/ball_0.5.jpg', np.uint8), 1)[..., ::-1].astype(int)
    share = {c: float((abs(img - [int(c[i:i + 2], 16) for i in (0, 2, 4)]).max(2) < 14).mean()) for c in ('f0e8d8', '6a2f8a', 'c8553d', '204080', 'd04020')}
    expect(share['f0e8d8'] > .7 and min(share.values()) > .0005, f'写什么颜色就是什么颜色，底子、球、人、字都是：{ {k: round(v, 4) for k, v in share.items()} }')
    run('make.py', 'clip', 'ball', cwd=film)
    (top / 'ball.mp4').write_bytes((film / 'out/ball_half.mp4').read_bytes())          # OpenCV 在 Windows 上打不开带中文的路径
    took, step, last = cv2.VideoCapture(str(top / 'ball.mp4')), [], None
    while (got := took.read())[0]:
        step += [float(cv2.absdiff(got[1], last).mean())] if last is not None else []
        last = got[1]
    took.release()
    expect(len(step) > 12 and max(step[0:12:2]) < min(step[1:12:2]) / 3, f'一张画停两格：前后两格差多少 {[round(v, 2) for v in step[:8]]}')
    run(film / 'guide/examples/one_scene.py', PYTHONIOENCODING='cp1252')                    # 装成不是中文的 Windows
    sheet = cv2.imdecode(np.fromfile(film / 'guide/examples/one_scene.jpg', np.uint8), 1)
    cells = [sheet[y:y + 450, x:x + 800].astype(int) for y in (0, 450) for x in (0, 800, 1600)]
    apart = min(float(abs(a - b).mean()) for i, a in enumerate(cells) for b in cells[:i])
    expect(sheet.shape == (900, 2400, 3) and apart > 8, f'同一个场面，五种画风：最像的两格也差 {apart:.0f}')


def portrait(top):
    film = top / '竖屏'
    run(NEW, film, '--portrait')
    run('make.py', 'still', 'square', '1', cwd=film)
    expect(size(film / 'out/still/square_1.0.jpg') == (1080, 1920), '竖屏')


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
    expect(not re.search('够不着|太远|折了|拐到背后|穿过去', r.stdout), '示范里的手，胳膊都够得着，手腕没有折过头')
    drawn = {p: p.stat().st_mtime_ns for p in (film / 'out/thumbs').glob('*.png')}
    run('make.py', 'sheet', cwd=film)
    expect(len(drawn) == len(names) and all(p.exists() and p.stat().st_mtime_ns == t for p, t in drawn.items()), '再拼一次总览，没改过的不重画')


def main(top):
    t = time.time()
    film = new_film(top)
    pace()
    crowded()
    every_command(film)
    without_eyes(film)
    whole_film(film)
    portrait(top)
    own_style(top)
    a_song(film)
    pages(top)
    next_step(top)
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
