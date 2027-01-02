"""把小节表和镜头变成图、变成片子。片子文件夹里的 make.py 只是叫它。

    python3 make.py next                 做到哪一步了，下一步做什么。隔了几天、换了人接着做，先跑它
    python3 make.py kit Hand             工具箱里的一样东西怎么写。不写名字就列出都有什么
    python3 make.py time                 小节表，看哪一句来不及读
    python3 make.py pace                 整条片子的松紧：最紧、最松的是哪几句。快慢没有对错，只摆出来给你看
    python3 make.py board                故事小样：还没画，先看话和节奏
    python3 make.py still watch 1.2      watch 这一镜第 1.2 秒的一张大图。加 --clean 不带字幕
    python3 make.py look watch 1.2       打不开图的，用字和数看这一格：哪里亮，每样东西在哪，手和人在哪。不写镜头名就每镜说一两行
    python3 make.py sheet [镜头 …]        每个镜头前、中、后三格，拼成一张；顺手一镜一镜量够不够看，说出最弱的几镜（也可以写 level）
    python3 make.py clip watch           单独渲一个镜头，看样子用的：半尺寸、两格画一格。加 --full 是正式的
    python3 make.py song 曲子.mp3          量一首现成的曲子：多快、第一拍在哪、哪里响哪里静
    python3 make.py sound                合成配乐和音效，定响度
    python3 make.py all                  整片：只重画改过的镜头，配上声音。加 --half 先看样子，快一倍
    python3 make.py check                交片之前查一遍
    python3 make.py strip 31.4           成片从第 31.4 秒起连着 24 格，拼成一张：东西有没有突然多了少了，动得顺不顺
    python3 make.py cover                封面：shots.py 里写一个 shot_cover，不用排进小节表

渲得久的 all 和 clip 能加 --for 90：画到 90 秒先停，画好的都留着，原样再跑一次就接着画。一条命令跑久了会被掐断的工具用得上。
"""
import ast
import functools
import hashlib
import importlib
import json
import multiprocessing
import os
import pathlib
import re
import subprocess
import sys
import time
import traceback
from concurrent.futures import ProcessPoolExecutor, as_completed
from concurrent.futures.process import BrokenProcessPool

import cv2
import numpy as np

from . import post, stage, text
from .draw import H, W, box, lin, sheet, text_width, to_array
from .tools import PY, Mistake, ffmpeg

HERE = pathlib.Path.cwd()
OUT = HERE / 'out'
START = time.time()
EACH = 0.8 if os.name != 'nt' else 1.3                                       # 一格几秒，连压片在内，拿样片量的
FAST = ['-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20']
BEST = ['-c:v', 'libx264', '-preset', 'fast', '-crf', '16', '-tune', 'grain']               # 量过：slow 只小不到一成，看不出更好，却要多花一倍的工夫
COLOR = ['-pix_fmt', 'yuv420p', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-color_range', 'tv']


def workers(most=60):
    """同时开几个进程画。一个进程连压片约占 1.4 GB 内存，再给系统留 2 GB，内存小的电脑就少开几个；想自己定，设环境变量 VV_JOBS。"""
    if os.environ.get('VV_JOBS'):
        return max(1, int(os.environ['VV_JOBS']))
    return max(1, min(most, os.cpu_count() or 2, int((memory() - 2) / 1.4)))


class Crew:
    """几个进程一起画，写得和 Pool 一样用。哪个进程半路没了（多半是内存不够，被系统掐掉的），就少开几个，把没画完的接着画完，不会干等。
    有些 AI 的沙箱不让开进程，那就自己一件一件来：慢，但照样能出片。"""

    def __init__(self, n):
        self.n = n

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def imap_unordered(self, f, xs):
        for _, y in self._run(f, xs):
            yield y

    def _run(self, f, xs):
        left = dict(enumerate(xs))
        while left and self.n > 1:
            pool = None
            try:
                pool = ProcessPoolExecutor(min(self.n, len(left)), multiprocessing.get_context('spawn'))
                jobs = {pool.submit(f, x): i for i, x in left.items()}
                for job in as_completed(jobs):
                    y = job.result()
                    del left[jobs[job]]
                    yield jobs[job], y
            except BrokenProcessPool:
                self.n //= 2
                print(f'有一个进程半路被系统停掉了，多半是内存不够。改成同时画 {self.n} 个，接着来。', flush=True)
            except (OSError, ImportError, NotImplementedError) as e:
                if pool and getattr(pool, '_processes', None):                     # 进程开起来了，是活里头出的错
                    raise
                self.n = 1
                print(f'这里不让同时开几个进程（{e}），一个一个画，会慢一些。', flush=True)
            finally:
                if pool:
                    _close(pool, wait=not left)
        for i in list(left):
            yield i, f(left.pop(i))


def _close(pool, wait):
    """收工。活没干完就要走的（出错了、按了停），手上的不等了。"""
    hands = [] if wait else list((getattr(pool, '_processes', None) or {}).values())
    pool.shutdown(wait=wait, cancel_futures=True)
    for p in hands:
        p.terminate()


def memory():
    """这台电脑一共有几 GB 内存。查不出来就当 8 GB。"""
    try:
        if os.name == 'nt':
            import ctypes

            class State(ctypes.Structure):
                _fields_ = [('size', ctypes.c_ulong), ('load', ctypes.c_ulong)] + [(n, ctypes.c_ulonglong) for n in 'abcdefg']
            s = State()
            s.size = ctypes.sizeof(s)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s))
            return s.a / 2 ** 30
        return os.sysconf('SC_PAGE_SIZE') * os.sysconf('SC_PHYS_PAGES') / 2 ** 30
    except (AttributeError, ValueError, OSError):
        return 8.0


def load():
    film, shots = importlib.import_module('film').FILM, importlib.import_module('shots')
    lost = missing(film, shots)
    if lost:
        print('shots.py 里还没有：' + '、'.join('shot_' + n for n in lost))
    return film, shots


def missing(film, shots, only=None):
    return [n for n in dict.fromkeys(s[0] for s in film.shots) if (not only or n in only) and not hasattr(shots, 'shot_' + n)]


def shot_of(shots, name):
    """小节表里写 watch，shots.py 里的函数叫 shot_watch：加个前缀，不会和工具箱里的名字撞上。"""
    if not hasattr(shots, 'shot_' + name):
        raise Mistake(f'shots.py 里还没有 shot_{name}(t, T)')
    return getattr(shots, 'shot_' + name)


def develop(st, i=0, write=None):
    """布景摆好了，写上字，过后期。i 是镜头里的第几格，管颗粒。返回 (成了的, 还没写字、没过后期的)。"""
    clean = st.frame()                                                    # 泛光只从这一张算，后写上去的字不发光
    st.pen.c.restoreToCount(1)
    for late in (st.late, write):
        if late:
            late(st.pen)
    return post.finish(st.frame(), st.look, i, clean), clean


def picture(draw, t, T, name=''):
    """单独画一个镜头的一刻，不写字幕。封面、不在小节表里的试样都走这里。"""
    stage.new_shot(name)
    return develop(draw(t, T))[0]


def stand(film, shots, f):
    """整片第 f 格的布景，还没写字、没过后期。返回 (Stage, 镜头里的第几格)。"""
    name, a, b, _ = next(s for s in film.shots if s[1] <= f < s[2] or s is film.shots[-1])
    stage.new_shot(name)
    try:
        return shot_of(shots, name)((f - a) // film.skin.hold * film.skin.hold / film.fps, (b - a) / film.fps), f - a
    except Mistake as e:
        raise Mistake(f'镜头 {name}：{e}') from None


def frame(film, shots, f, words=True):
    """整片的第 f 格，画完、写好字、过完后期。"""
    st, i = stand(film, shots, f)
    if not words:
        return develop(st, i)[0]
    row, s, S = film.row_at(f)

    def write(pen):
        if row.kind == 'line' and row.text:
            text.subtitle(pen, row.text, s, S, row.hot)
        elif row.kind == 'title':
            text.title(pen, row.text, row.sub, s)
        elif row.kind == 'quote':
            text.quote(pen, row.text, row.sub, s)
        if row.tag:
            first = next(r for r in film.rows if r.shot == row.shot and r.tag == row.tag)
            text.tag(pen, row.tag, f / film.fps - first.start * film.bar)

    o = develop(st, i, write)[0]
    k = 1.0
    if row.fade[0]:
        k *= min(1, s / row.fade[0])
    if row.fade[1]:
        k *= min(1, max(0, (S - s - 1 / film.fps) / row.fade[1]))
    return o if k >= 1 else (o * (k * k * (3 - 2 * k))).astype(np.uint8)


# ---------- 只重画改过的 ----------

DRAWS = ('draw', 'blit', 'light', 'post', 'stage', 'solid', 'hand', 'figure', 'text', 'skin', 'scene')     # 工具箱里管画面的几份。改了它们，全片重画


@functools.lru_cache(None)
def _kit():
    here = pathlib.Path(__file__).parent
    return hashlib.sha1(b''.join((here / f'{n}.py').read_bytes() for n in DRAWS)).hexdigest()


@functools.lru_cache(None)
def _top(file):
    """一份代码里，最外层的每个名字是哪几段写出来的：{名字: [(这一段, 里头提到的名字, 里头的字, 从哪份代码拿来的), …]}。"""
    found = {}
    for node in ast.parse(pathlib.Path(file).read_text(encoding='utf-8')).body:
        inside = list(ast.walk(node))
        names = {n.id for n in inside if isinstance(n, ast.Name)}
        words = {n.value for n in inside if isinstance(n, ast.Constant) and isinstance(n.value, str) and 3 < len(n.value) < 200}
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            made = {node.name: None}
        else:
            made = {}
            for n in inside:
                if isinstance(n, ast.ImportFrom) and not n.level:
                    made |= {a.asname or a.name: (n.module, a.name) for a in n.names}
                elif isinstance(n, ast.Import):
                    made |= {a.asname or a.name.split('.')[0]: (a.name, '*') for a in n.names}
                elif isinstance(n, (ast.FunctionDef, ast.ClassDef)):
                    made[n.name] = None
                elif isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
                    made[n.id] = None
                elif isinstance(n, (ast.Attribute, ast.Subscript)) and (isinstance(n.ctx, ast.Store) or isinstance(node, ast.Expr)):
                    while isinstance(n, (ast.Attribute, ast.Subscript)):             # COLORS['灯'] = …、COLORS.update(…)，都算改了 COLORS
                        n = n.value
                    if isinstance(n, ast.Name):
                        made.setdefault(n.id, None)
        for name, origin in made.items():
            found.setdefault(name, []).append((ast.unparse(node), names, words, origin))
    return found


def _own(file):
    """片子文件夹里自己写的代码。工具箱和装的库不算。"""
    p = pathlib.Path(file).resolve()
    return p.is_relative_to(HERE.resolve()) and 'kit' not in p.relative_to(HERE.resolve()).parts


def _mine(module):
    """这个模块要是片子里自己写的，它在哪。"""
    f = getattr(sys.modules.get(module), '__file__', None)
    return str(pathlib.Path(f).resolve()) if f and _own(f) else None


def _uses(name, file, seen):
    """一个镜头，连同它用到的、片子里自己写的函数、常数和图片，一层层找下去全拼在一起。改了哪个道具，就只有用到它的镜头重画。"""
    if not file or (name, file) in seen:
        return ''
    seen.add((name, file))
    top = _top(file)
    if name == '*':                                                       # 整份都算
        return ''.join(_uses(n, file, seen) for n in top if n != '*')
    if name not in top:                                                   # 也许是 from 别的一份 import * 带进来的
        return ''.join(_uses(name, _mine(origin[0]), seen) for *_, origin in top.get('*', ()))
    said = ''
    for code, names, words, origin in top[name]:
        if origin:
            said += _uses(origin[1], _mine(origin[0]), seen)
            continue
        said += code + ''.join(_uses(n, file, seen) for n in sorted(names))
        for w in sorted(words):
            if '.' in w[-6:] and '\0' not in w and (HERE / w).is_file():
                said += hashlib.sha1((HERE / w).read_bytes()).hexdigest()
    return said


def code_of(shots, name):
    file = str(pathlib.Path(shots.__file__).resolve())
    return _uses('shot_' + name, file, set()) or _uses('*', file, set())


def crowded(film):
    """从头到尾都是人，就提一句。还没画的看 plan=，画了的看代码。"""
    try:
        drawn = {n for n, *_ in film.shots if 'Person(' in _uses('shot_' + n, str((HERE / 'shots.py').resolve()), set())}
    except (OSError, SyntaxError):
        drawn = set()
    for s in film.crowded(drawn):
        print('  看  ' + s)


def fingerprint(film, shots, item):
    """这一镜的指纹：画法、字幕、长短，哪一样改了都会变。它前面的镜头加了减了，不影响它。"""
    name, a, b, rows = item
    first = rows[0].start
    when = [(round(r.start - first, 4), round(r.end - first, 4), r.text, r.hot, r.tag, r.kind, r.sub, r.fade) for r in rows]
    return hashlib.sha1((_kit() + code_of(shots, name) + repr((name, b - a, film.bar, film.fps, when, film.skin))).encode()).hexdigest()[:12]


def encoder(path, fps, size, quality):
    cmd = [ffmpeg(), '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{size[0]}x{size[1]}', '-r', str(fps), '-i', '-',
           '-vf', 'scale=out_color_matrix=bt709:out_range=tv', *quality, *COLOR, '-g', str(fps * 2), '-an', str(path)]
    return subprocess.Popen(cmd, stdin=subprocess.PIPE)


def _piece(job):
    """画连着的一段，压成一小条。stop 是 (几点以后不再开新的, 几点停)：到点了画到哪算到哪，文件名照实写，下次从那里接着。"""
    path, f0, f1, half, stop = job
    if stop and time.time() > stop[0]:
        return path.name, 0, 0
    cv2.setNumThreads(1)
    sys.path[:0] = [str(HERE)]
    film, shots = load()
    size = (W // 2, H // 2) if half else (W, H)
    tmp = path.with_suffix('.part.mp4')
    enc = encoder(tmp, film.fps, size, FAST if half else BEST)
    t0, n = time.time(), 0
    for f in range(f0, f1):
        if not half or n % 2 == 0:                                            # 看样子用的：半尺寸，两格画一格
            if stop and n and time.time() > stop[1]:
                break
            o = frame(film, shots, f)
            o = cv2.resize(o, size, interpolation=cv2.INTER_AREA) if half else o
        enc.stdin.write(o.tobytes())
        n += 1
    enc.stdin.close()
    if enc.wait():
        raise RuntimeError(f'ffmpeg 没写成 {path}')
    head, span = path.stem.rsplit('_', 1)
    u = int(span.split('-')[0])
    path = path.with_name(f'{head}_{u}-{u + n}.mp4')
    tmp.replace(path)
    return path.name, n, time.time() - t0


def _plan(store, name, mark, n, piece):
    """这一镜分成哪几段：以前画好的直接用，空着的再切开画。文件名最后两个数是第几格到第几格。返回 [(文件, 从, 到, 画好了没有)]。"""
    have = {}
    for p in store.glob(f'{name}_{mark}_*-*.mp4'):
        if not p.name.endswith('.part.mp4'):
            a, b = map(int, p.stem.rsplit('_', 1)[1].split('-'))
            have[a] = max(have.get(a, (0, p)), (b, p))
    got, at = [], 0
    while at < n:
        if at in have:
            end, p = have[at]
            got.append((p, at, end, True))
        else:
            end = min([a for a in have if a > at] + [n])
            k = max(1, round((end - at) / piece))
            cuts = [at + round((end - at) * i / k) for i in range(k + 1)]
            got += [(store / f'{name}_{mark}_{u}-{v}.mp4', u, v, False) for u, v in zip(cuts, cuts[1:])]
        at = end
    return got


def undrawn(film, shots, half=False, only=None):
    """还有几格没画。画好以后画法又改了的也算；只改了注释、封面的不算。"""
    store = OUT / ('half' if half else 'full')
    return sum(v - u for item in film.shots if not only or item[0] in only
               for _, u, v, done in _plan(store, item[0], fingerprint(film, shots, item), item[2] - item[1], 1e9) if not done)


def _long(seconds):
    return f'{round(seconds / 60)} 分钟' if seconds > 80 else f'{max(5, round(seconds / 5) * 5)} 秒'


def film_all(half=False, only=None, limit=0):
    """画完、拼好、配上声音。limit 是这一次最多画几秒，到点先停；画完了才返回片子在哪。"""
    film, shots = load()
    if only and not {s[0] for s in film.shots} & set(only):
        sys.exit(f'小节表里没有 {"、".join(only)}。有的是：{_names(film)}')
    if missing(film, shots, only):
        sys.exit('先把上面这几镜补上，再渲。')
    store = OUT / ('half' if half else 'full')
    store.mkdir(parents=True, exist_ok=True)
    todo = [(item, fingerprint(film, shots, item)) for item in film.shots if not only or item[0] in only]
    stop = (START + limit * .8, START + limit) if limit else None
    plan = lambda piece: [(p, item[1] + u, item[1] + v, half, stop, done) for item, mark in todo
                          for p, u, v, done in _plan(store, item[0], mark, item[2] - item[1], piece)]
    left = undrawn(film, shots, half, only)
    parts = plan(min(75, max(20, left / workers())))                      # 一段多少格。要画的少，就切碎一点，几个核一起上
    order = [p for p, *_ in parts]
    jobs = sorted({p: (p, *rest) for p, *rest, done in parts if not done}.values(), key=lambda j: j[1] - j[2])
    guess = lambda: left * EACH * (.5 if half else 1) / workers()
    print(f'{len(todo)} 镜 {sum(b - a for _, a, b, *_ in parts)} 格，要画 {left} 格' + (f'，分成 {len(jobs)} 段，大约 {_long(guess())}' if jobs else ''), flush=True)
    if jobs and not limit and guess() > 100:
        print('  （命令跑久了会被掐断的工具，加上 --for 90：到 90 秒先停，画好的都留着，原样再跑一次就接着画）', flush=True)
    if jobs:
        with Crew(min(len(jobs), workers())) as pool:
            for name, n, s in pool.imap_unordered(_piece, jobs):
                left -= n
                if n:
                    print(f'  {name}  {n} 格，每格 {s / n:.2f} 秒，还剩 {left} 格', flush=True)
        if left:
            print(f'时间到了，先停在这里。还剩 {left} 格，大约 {_long(guess())}。画好的都留着：原样再跑一次，接着画。')
            return None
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
    subprocess.run([ffmpeg(), '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', str(lst), *voice, '-c:v', 'copy',
                    '-movflags', '+faststart', str(path)], check=True)
    print(path, f'{path.stat().st_size / 1e6:.1f} MB', '' if voice or only else '（还没有声音：先跑 make.py sound）')
    return path


# ---------- 看样子 ----------


def write(path, img, quality=92):
    """存一张图。先压好再自己写文件：Windows 上 OpenCV 直接写带中文的路径会悄悄失败。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    ext = path.suffix.lower()
    ok, data = cv2.imencode(ext, img[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, quality] if ext == '.jpg' else [])
    if not ok:
        raise OSError(f'{path} 没存成')
    path.write_bytes(data.tobytes())


def save(path, img, quality=92):
    write(path, img, quality)
    print(path)


def when(film, name, sec=None):
    """这个镜头第几秒是整片的第几格。不写秒就取三分之二的地方。小节表里没有的，返回 None。"""
    for n, a, b, _ in film.shots:
        if n == name:
            return min(a + (int(float(sec) * film.fps) if sec is not None else (b - a) * 2 // 3), b - 1)


def still(name, sec=None, words=True):
    film, shots = load()
    f = when(film, name, sec)
    if f is None:                                                         # 小节表里没有的，就单独画一张
        t = float(sec or 0)
        return save(OUT / 'still' / f'{name}.jpg', picture(shot_of(shots, name), t, max(t, 1.0), name), 95)
    a = next(s[1] for s in film.shots if s[0] == name)
    save(OUT / 'still' / f'{name}_{(f - a) / film.fps:.1f}.jpg', frame(film, shots, f, words))


def cover():
    """封面，再出一张手机列表里那么大的：大字在小图上也要一眼读得出来。"""
    img = picture(shot_of(load()[1], 'cover'), 0, 1, 'cover')
    save(OUT / 'cover.jpg', img, 96)
    small = 320
    save(OUT / 'cover_phone.jpg', cv2.resize(img, (small, round(small * H / W)), interpolation=cv2.INTER_AREA))


def _three(job):
    """一镜的前、中、后三格，横着拼成一条存好。"""
    from . import level
    path, frames, last = job
    cv2.setNumThreads(1)
    sys.path[:0] = [str(HERE)]
    film, shots = load()
    full = [frame(film, shots, f) for f in frames]
    soon = [frame(film, shots, min(f + film.fps // 6, last)) for f in frames]               # 过六分之一秒再看一眼，量它动了多少
    path.with_suffix('.json').write_text(json.dumps(level.measure(full, soon)), encoding='utf-8')
    tmp = path.with_name('半_' + path.name)
    write(tmp, np.hstack([cv2.resize(x, (W // 3, H // 3), interpolation=cv2.INTER_AREA) for x in full]))
    tmp.replace(path)


def contact(only=()):
    """每个镜头三格，拼成一张。没改过的用存着的，只画改过的，所以半路停了也不白画。"""
    film, shots = load()
    if missing(film, shots, only):
        sys.exit('先把上面这几镜补上，再看。')
    store, jobs, names = OUT / 'thumbs', {}, {}
    store.mkdir(parents=True, exist_ok=True)
    for name, a, b, rows in film.shots:                                   # 淡进来、淡出去的那一截不取，不然是一格黑
        if not only or name in only:
            u, v = round(rows[0].fade[0] * film.fps), round(rows[-1].fade[1] * film.fps)
            path = store / f'{name}_{fingerprint(film, shots, (name, a, b, rows))}.png'
            jobs[path] = [a + u + int((b - a - u - v) * k) for k in (.12, .5, .90)], b - v - 1
            names[path] = name
    if not jobs:
        sys.exit(f'小节表里没有 {"、".join(only)}。有的是：{_names(film)}')
    with Crew(workers(6)) as pool:
        for _ in pool.imap_unordered(_three, [(p, *fs) for p, fs in jobs.items() if not (p.exists() and p.with_suffix('.json').exists())]):
            pass
    if not only:
        for old in store.glob('*.*'):
            if old.with_suffix('.png') not in jobs:
                old.unlink()
    ims = [im for p in jobs for im in np.hsplit(cv2.cvtColor(cv2.imdecode(np.fromfile(p, np.uint8), 1), cv2.COLOR_BGR2RGB), 3)]
    cols = 3 if len(ims) <= 12 else 6
    ims += [np.zeros_like(ims[0])] * (-len(ims) % cols)
    save(OUT / 'sheet.jpg', np.vstack([np.hstack(ims[i:i + cols]) for i in range(0, len(ims), cols)]), 88)
    from . import level
    level.tell(film, {names[p]: json.loads(p.with_suffix('.json').read_text(encoding='utf-8')) for p in jobs}, OUT, keep=not only)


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
        write(store / f'{i:03d}.png', img)
        shown.append(cv2.resize(img, (W // 3, H // 3), interpolation=cv2.INTER_AREA))
        lines.append(f"file '{i:03d}.png'\nduration {T:.4f}\n")
    (store / 'list.txt').write_text(''.join(lines) + f"file '{len(film.rows) - 1:03d}.png'\n", encoding='utf-8')
    wav = OUT / 'sound.wav'
    voice = ['-i', str(wav), '-c:a', 'aac', '-b:a', '192k', '-shortest'] if wav.exists() else []
    subprocess.run([ffmpeg(), '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', str(store / 'list.txt'), *voice, '-vf',
                    f'fps=30,scale={W * 2 // 3}:{H * 2 // 3}', *FAST, *COLOR, '-movflags', '+faststart', str(OUT / 'board.mp4')], check=True)
    shown += [np.zeros_like(shown[0])] * (-len(shown) % 4)
    save(OUT / 'board.jpg', np.vstack([np.hstack(shown[i:i + 4]) for i in range(0, len(shown), 4)]))
    print(OUT / 'board.mp4')


def mix():
    from . import sound
    sound.build(importlib.import_module('film').FILM, importlib.import_module('score'), OUT)


def main():
    try:
        _main()
    except Mistake as e:                                                  # 小节表、镜头里写错了：一句话说清楚
        sys.exit(f'写错了一处：{e}')
    except Exception as e:
        if os.environ.get('VV_DEBUG'):
            raise
        sys.exit(_where(e))


def _where(e):
    """出错了，只说是片子里的哪一行、为什么。一屏的报错，有用的多半就这几句。"""
    if isinstance(e, SyntaxError) and e.filename:
        return f'{pathlib.Path(e.filename).name} 第 {e.lineno} 行写得不对（{e.msg}）：{(e.text or "").strip()}'
    far = e.__cause__
    said = str(far) if type(far).__name__ == '_RemoteTraceback' else ''.join(traceback.format_exception(type(e), e, e.__traceback__))
    spots = list({s[:2]: s for s in re.findall(r'File "([^"<]+)", line (\d+), in (.+)\n +(.+)', said)[::-1]}.values())[::-1]
    mine = [s for s in spots if _own(s[0]) and pathlib.Path(s[0]).name != 'make.py']
    show = mine[-3:] + [s for s in spots[-1:] if s not in mine]
    from .manual import right_way
    return '\n'.join([f'出错了：{type(e).__name__}：{e}'] + [f'  {pathlib.Path(f).name} 第 {n} 行，{who}：{code}' for f, n, who, code in show]
                     + [f'  {way}' for way in (right_way(e),) if way] + ['  （想看全部的报错，先设环境变量 VV_DEBUG=1）'])


def _names(film):
    return '、'.join(dict.fromkeys(s[0] for s in film.shots))


def _main():
    from . import steps
    what, *rest = sys.argv[1:] or ['help']
    if what not in ('help', 'next', 'kit', 'time', 'pace', 'look'):
        ffmpeg()                                                          # 没有的话，一开始就说，别画完了才发现
    limit = 0
    if '--for' in rest:
        i = rest.index('--for')
        limit = float(rest[i + 1]) if rest[i + 1:] and rest[i + 1].replace('.', '', 1).isdigit() else 0
        if limit < 20 or what not in ('all', 'clip'):
            sys.exit(f'--for 用在 all 和 clip 后面，写上最多画几秒，至少 20：{PY} make.py all --for 90')
        rest[i:i + 2] = []
    given = [r for r in rest if not r.startswith('--')]
    if what in ('still', 'clip') and not given:
        sys.exit(f'后面写上镜头名：{PY} make.py {what} 镜头名' + (' 第几秒' if what == 'still' else '')
                 + f'。这部片子有：{_names(importlib.import_module("film").FILM)}')
    if what == 'strip' and not (given and given[0].replace('.', '', 1).isdigit()):
        sys.exit(f'后面写上第几秒：{PY} make.py strip 31.4')
    if what == 'song' and not (given and pathlib.Path(given[0]).is_file()):
        sys.exit(f'没有找到这个文件：{given[0]}' if given else f'后面写上曲子在哪：{PY} make.py song 曲子.mp3')
    done = True
    if what == 'next':
        steps.show()
    elif what == 'kit':
        from . import manual
        manual.show(rest)
    elif what == 'time':
        film = importlib.import_module('film').FILM
        done = not film.table()[0]
        crowded(film)
    elif what == 'pace':
        importlib.import_module('film').FILM.pace()
    elif what == 'board':
        board()
    elif what == 'still':
        still(*given[:2], words='--clean' not in rest)
    elif what == 'look':
        from . import look
        film, shots = load()
        if given and (len(given) == 1 or given[1].replace('.', '', 1).isdigit()):
            look.one(film, shots, *given[:2])
        else:
            look.every(film, given)
    elif what == 'cover':
        cover()
    elif what in ('sheet', 'level'):
        contact(given)
        crowded(importlib.import_module('film').FILM)
    elif what == 'clip':
        film_all(half='--full' not in rest, only=given, limit=limit)
    elif what == 'song':
        from . import song
        song.study(given[0], OUT)
    elif what == 'sound':
        mix()
    elif what == 'all':
        wav, src = OUT / 'sound.wav', [HERE / 'score.py', HERE / 'film.py']
        if src[0].exists() and (not wav.exists() or wav.stat().st_mtime < max(p.stat().st_mtime for p in src)):
            mix()
        done = film_all(half='--half' in rest, limit=limit)
    elif what == 'check':
        from . import check
        done = not check.run(*load(), OUT)
    elif what == 'strip':
        from . import check
        check.strip(OUT, float(given[0]))
    else:
        print(__doc__.replace('python3', PY))
    if done and what in ('time', 'board', 'sheet', 'level', 'sound', 'all', 'check', 'cover'):
        steps.hint()
    sys.exit(0 if done or what == 'all' else 1)
