"""把小节表和镜头变成图、变成片子。片子文件夹里的 make.py 只是叫它。

    python3 make.py time                 小节表，看哪一句来不及读
    python3 make.py board                故事小样：还没画，先看话和节奏
    python3 make.py still watch 1.2      watch 这一镜第 1.2 秒的一张大图。加 --clean 不带字幕
    python3 make.py still cover          封面：shots.py 里写一个 shot_cover，不用排进小节表
    python3 make.py sheet [镜头 …]        每个镜头前、中、后三格，拼成一张
    python3 make.py clip watch           单独渲一个镜头，半尺寸，很快
    python3 make.py song 曲子.mp3          量一首现成的曲子：多快、第一拍在哪、哪里响哪里静
    python3 make.py sound                合成配乐和音效，定响度
    python3 make.py all                  整片：只重画改过的镜头，配上声音。加 --half 是半尺寸，快
    python3 make.py check                交片之前查一遍
"""
import hashlib
import importlib
import inspect
import multiprocessing
import os
import pathlib
import shutil
import subprocess
import sys
import time
import types

import cv2
import numpy as np

from . import post, stage, text
from .draw import H, W, box, lin, sheet, text_width, to_array

HERE = pathlib.Path.cwd()
OUT = HERE / 'out'
FAST = ['-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20']
BEST = ['-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-tune', 'grain']
COLOR = ['-pix_fmt', 'yuv420p', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-color_range', 'tv']


def load():
    film = importlib.import_module('film').FILM
    shots = importlib.import_module('shots')
    missing = [name for name, *_ in film.shots if not hasattr(shots, 'shot_' + name)]
    if missing:
        print('shots.py 里还没有：' + '、'.join('shot_' + n for n in missing))
    return film, shots


def shot_of(shots, name):
    """小节表里写 watch，shots.py 里的函数叫 shot_watch：加个前缀，不会和工具箱里的名字撞上。"""
    return getattr(shots, 'shot_' + name)


def frame(film, shots, f, words=True):
    """整片的第 f 格，画完、过完后期、写好字。"""
    name, a, b, _ = next(s for s in film.shots if s[1] <= f < s[2] or s is film.shots[-1])
    stage.new_shot(name)
    t, T = (f - a) / film.fps, (b - a) / film.fps
    st = shot_of(shots, name)(t, T)
    clean = st.frame()                                                    # 泛光只从这一张算，后写上去的字不发光
    st.pen.c.restoreToCount(1)
    if st.late:
        st.late(st.pen)
    if not words:
        return post.finish(st.frame(), st.look, f, clean)
    row, s, S = film.row_at(f)
    if row.kind == 'line' and row.text:
        text.subtitle(st.pen, row.text, s, S, row.hot)
    elif row.kind == 'title':
        text.title(st.pen, row.text, row.sub, s)
    elif row.kind == 'quote':
        text.quote(st.pen, row.text, row.sub, s)
    if row.tag:
        first = next(r for r in film.rows if r.shot == row.shot and r.tag == row.tag)
        text.tag(st.pen, row.tag, f / film.fps - first.start * film.bar)
    o = post.finish(st.frame(), st.look, f, clean)
    k = 1.0
    if row.fade[0]:
        k *= min(1, s / row.fade[0])
    if row.fade[1]:
        k *= min(1, max(0, (S - s - 1 / film.fps) / row.fade[1]))
    return o if k >= 1 else (o * (k * k * (3 - 2 * k))).astype(np.uint8)


# ---------- 只重画改过的 ----------


def _uses(fn, seen):
    """这个函数，连同它用到的片子里自己写的函数和常数，源码拼在一起。改了哪个道具，就只有用到它的镜头重画。"""
    if fn in seen:
        return ''
    seen.add(fn)
    text_ = inspect.getsource(fn)
    names, todo = set(), [fn.__code__]
    while todo:
        c = todo.pop()
        names |= set(c.co_names)
        todo += [k for k in c.co_consts if isinstance(k, types.CodeType)]
    for n in sorted(names):
        v = fn.__globals__.get(n)
        if inspect.isfunction(v) or inspect.isclass(v):
            f = inspect.getsourcefile(v) or ''
            if str(HERE) in f and f'{os.sep}kit{os.sep}' not in f:
                text_ += _uses(v, seen) if inspect.isfunction(v) else inspect.getsource(v)
        elif isinstance(v, (int, float, str, tuple, list, dict)) or type(v).__module__.startswith('kit'):
            text_ += f'{n}={v!r}'
    return text_


def fingerprint(shots, item):
    h = hashlib.sha1()
    for p in sorted(pathlib.Path(__file__).parent.glob('*.py')):
        if p.name not in ('render.py', 'check.py', 'sound.py', 'film.py'):
            h.update(p.read_bytes())
    h.update((_uses(shot_of(shots, item[0]), set()) + repr(item)).encode())
    return h.hexdigest()[:12]


def encoder(path, fps, size, quality):
    cmd = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{size[0]}x{size[1]}', '-r', str(fps), '-i', '-',
           '-vf', 'scale=out_color_matrix=bt709:out_range=tv', *quality, *COLOR, '-g', str(fps * 2), '-an', str(path)]
    return subprocess.Popen(cmd, stdin=subprocess.PIPE)


def _piece(job):
    path, f0, f1, half = job
    cv2.setNumThreads(1)
    sys.path[:0] = [str(HERE)]
    film, shots = load()
    size = (W // 2, H // 2) if half else (W, H)
    tmp = path.with_suffix('.part.mp4')
    enc = encoder(tmp, film.fps, size, FAST if half else BEST)
    t0 = time.time()
    for f in range(f0, f1):
        o = frame(film, shots, f)
        enc.stdin.write((cv2.resize(o, size, interpolation=cv2.INTER_AREA) if half else o).tobytes())
    enc.stdin.close()
    if enc.wait():
        raise RuntimeError(f'ffmpeg 没写成 {path}')
    tmp.replace(path)
    return path.name, f1 - f0, time.time() - t0


def film_all(half=False, only=None):
    film, shots = load()
    store = OUT / ('half' if half else 'full')
    store.mkdir(parents=True, exist_ok=True)
    order, jobs = [], []
    for item in film.shots:
        if only and item[0] not in only:
            continue
        mark = fingerprint(shots, item)
        n = max(1, round((item[2] - item[1]) / 75))                       # 长的镜头拆开，几个核一起画
        cuts = [round(item[1] + (item[2] - item[1]) * i / n) for i in range(n + 1)]
        for i, (a, b) in enumerate(zip(cuts, cuts[1:])):
            p = store / f'{item[0]}_{mark}_{i}.mp4'
            order.append(p)
            if not p.exists():
                jobs.append((p, a, b, half))
    print(f'{len(order)} 段，要画 {len(jobs)} 段')
    if jobs:
        jobs.sort(key=lambda j: j[1] - j[2])
        with multiprocessing.get_context('spawn').Pool(min(len(jobs), max(1, os.cpu_count() or 2))) as pool:
            for name, n, s in pool.imap_unordered(_piece, jobs):
                print(f'  {name}  {n} 格，每格 {s / n:.2f} 秒', flush=True)
    if not only:
        for old in store.glob('*.mp4'):
            if old not in order:
                old.unlink()
    lst = store / 'list.txt'
    lst.write_text(''.join(f"file '{p.name}'\n" for p in order), encoding='utf-8')
    name = 'film' if not only else '_'.join(only)
    path = OUT / f'{name}{"_half" if half else ""}.mp4'
    wav = OUT / 'sound.wav'
    voice = ['-i', str(wav), '-c:a', 'aac', '-b:a', '256k', '-ar', '48000'] if wav.exists() and not only else []
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', str(lst), *voice, '-c:v', 'copy',
                    '-movflags', '+faststart', str(path)], check=True)
    print(path, f'{path.stat().st_size / 1e6:.0f} MB', '' if voice or only else '（还没有声音：先跑 make.py sound）')
    return path


# ---------- 看样子 ----------


def save(path, img, quality=92):
    path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(path), img[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, quality])
    print(path)


def still(name, sec=None, words=True):
    film, shots = load()
    found = [s for s in film.shots if s[0] == name]
    if not found:                                                         # 小节表里没有的，比如封面：就画一张
        stage.new_shot(name)
        t = float(sec or 0)
        st = shot_of(shots, name)(t, max(t, 1.0))
        clean = st.frame()
        if st.late:
            st.late(st.pen)
        return save(OUT / 'still' / f'{name}.jpg', post.finish(st.frame(), st.look, 0, clean), 95)
    _, a, b, _ = found[0]
    f = a + (int(float(sec) * film.fps) if sec is not None else (b - a) * 2 // 3)
    save(OUT / 'still' / f'{name}_{(f - a) / film.fps:.1f}.jpg', frame(film, shots, min(f, b - 1), words))


def _thumb(f):
    cv2.setNumThreads(1)
    sys.path[:0] = [str(HERE)]
    film, shots = load()
    return cv2.resize(frame(film, shots, f), (W // 3, H // 3), interpolation=cv2.INTER_AREA)


def contact(only=()):
    film, shots = load()
    fs = []
    for name, a, b, _ in film.shots:
        if not only or name in only:
            fs += [a + int((b - a) * u) for u in (.12, .5, .94)]
    with multiprocessing.get_context('spawn').Pool(min(4, os.cpu_count() or 2)) as pool:
        ims = pool.map(_thumb, fs, chunksize=3)
    cols = 3 if len(ims) <= 12 else 6
    ims += [np.zeros_like(ims[0])] * (-len(ims) % cols)
    save(OUT / 'sheet.jpg', np.vstack([np.hstack(ims[i:i + cols]) for i in range(0, len(ims), cols)]), 88)


def board():
    """故事小样：素底、这一镜打算画什么、字幕，按小节表的时间走，配上现在的声音。话不顺、节奏不对，在这一步改。"""
    film = importlib.import_module('film').FILM
    store = OUT / 'board'
    store.mkdir(parents=True, exist_ok=True)
    lines, shown = [], []
    for i, r in enumerate(film.rows):
        sf, pen = sheet(bg='#12161e')
        pen.fill(box(0, 0, W, H), lin((0, 0), (0, H), [(0, '#232a36'), (1, '#0d1016')]))
        T = (r.end - r.start) * film.bar
        pen.text(f'{i + 1}   {r.shot}   {T:.1f} 秒', 120, 120, 34, '#ffbd5c', 'mono', 500, 'start')
        words, y = r.plan or '（这一镜还没想好画什么）', 330
        while words:
            n = len(words)
            while text_width(words[:n], 46, weight=500) > W - 420:
                n -= 1
            pen.text(words[:n], 210, y, 46, '#c9ced8', weight=500, anchor='start')
            words, y = words[n:], y + 74
        if r.kind == 'title':
            text.title(pen, r.text, r.sub, 9)
        elif r.kind == 'quote':
            text.quote(pen, r.text, r.sub, 9)
        elif r.text:
            text.subtitle(pen, r.text, T - .05, T, r.hot)
        text.tag(pen, r.tag, 9)
        img = to_array(sf)[..., :3]
        cv2.imwrite(str(store / f'{i:03d}.png'), img[..., ::-1])
        shown.append(cv2.resize(img, (W // 3, H // 3), interpolation=cv2.INTER_AREA))
        lines.append(f"file '{i:03d}.png'\nduration {T:.4f}\n")
    (store / 'list.txt').write_text(''.join(lines) + f"file '{len(film.rows) - 1:03d}.png'\n", encoding='utf-8')
    wav = OUT / 'sound.wav'
    voice = ['-i', str(wav), '-c:a', 'aac', '-b:a', '192k', '-shortest'] if wav.exists() else []
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', str(store / 'list.txt'), *voice, '-vf',
                    f'fps=30,scale={W * 2 // 3}:{H * 2 // 3}', *FAST, *COLOR, '-movflags', '+faststart', str(OUT / 'board.mp4')], check=True)
    shown += [np.zeros_like(shown[0])] * (-len(shown) % 4)
    save(OUT / 'board.jpg', np.vstack([np.hstack(shown[i:i + 4]) for i in range(0, len(shown), 4)]))
    print(OUT / 'board.mp4')


def mix():
    from . import sound
    sound.build(importlib.import_module('film').FILM, importlib.import_module('score'), OUT)


def main():
    if not shutil.which('ffmpeg'):
        sys.exit('没有 ffmpeg，先装一个。')
    what, *rest = sys.argv[1:] or ['help']
    if what == 'time':
        sys.exit(1 if importlib.import_module('film').FILM.table() else 0)
    elif what == 'board':
        board()
    elif what == 'still':
        still(*[r for r in rest if r != '--clean'][:2], words='--clean' not in rest)
    elif what == 'sheet':
        contact(rest)
    elif what == 'clip':
        film_all(half='--full' not in rest, only=[r for r in rest if r != '--full'])
    elif what == 'song':
        from . import song
        song.study(rest[0], OUT)
    elif what == 'sound':
        mix()
    elif what == 'all':
        wav, src = OUT / 'sound.wav', [HERE / 'score.py', HERE / 'film.py']
        if src[0].exists() and (not wav.exists() or wav.stat().st_mtime < max(p.stat().st_mtime for p in src)):
            mix()
        film_all(half='--half' in rest)
    elif what == 'check':
        from . import check
        sys.exit(check.run(*load(), OUT))
    else:
        print(__doc__)
