"""交片之前查一遍。数字能查的它查，要用眼睛看的它挑出来摆好，让你一张张看。

“改”是一定要改的，“看”是提醒，看一眼再定。
"""
import pathlib
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np

from . import render
from .sound import LUFS, PEAK
from .tools import ffmpeg


def about(path):
    """片子多宽多高、几秒、什么格式、一秒几格、有没有声音。不是人人都有 ffprobe，读 ffmpeg 自己报的那几行。"""
    said = subprocess.run([ffmpeg(), '-hide_banner', '-i', str(path)], capture_output=True).stderr.decode('utf-8', 'replace')
    v = re.search(r'Video: [^,]*, (\w+)[^\n]*?, (\d+)x(\d+)[^\n]*?, ([\d.]+) fps', said)
    t = re.search(r'Duration: (\d+):(\d+):([\d.]+)', said)
    if not v or not t:
        raise RuntimeError(f'{path} 打不开，重跑 make.py all。ffmpeg 说：{said.strip().splitlines()[-1]}')
    return dict(pix=v[1], w=int(v[2]), h=int(v[3]), fps=float(v[4]), sound='Audio:' in said,
                seconds=int(t[1]) * 3600 + int(t[2]) * 60 + float(t[3]))


def _filter(path, *args):
    p = subprocess.run([ffmpeg(), '-hide_banner', '-nostats', '-i', str(path), *args, '-f', 'null', '-'], capture_output=True)
    return p.stderr.decode('utf-8', 'replace')


def run(film, shots, out):
    bad = []
    say = lambda ok, s: (print(('  好  ' if ok else '  改  ') + s), None if ok else bad.append(s))
    path = out / 'film.mp4'
    print('一、小节表')
    wrong, late = film.table()
    say(not wrong, '每一句都放得下' if not wrong else '放不下：' + '、'.join(wrong))
    print('  好  每一句都来得及读' if not late else f'  看  照“{film.pace_name}”算，来不及读的：{"、".join(late)}。就想要这么快，把 pace 换一档')
    facts(film)
    if not path.exists():
        print('还没有 out/film.mp4，先跑 make.py all')
        return 1
    print('二、片子')
    v = about(path)
    a = v['sound']
    log = _filter(path, '-vf', 'blackdetect=d=0.3:pix_th=0.06,freezedetect=n=-62dB:d=0.7',
                  *(['-af', 'ebur128=peak=true,silencedetect=n=-50dB:d=2'] if a else ['-an']))
    sec = int(re.findall(r'frame=\s*(\d+)', log)[-1]) / v['fps']
    say(abs(sec - film.seconds) < .05, f'画面 {sec:.2f} 秒，小节表 {film.seconds:.2f} 秒' + ('' if abs(sec - film.seconds) < .05 else '。小节表改过，重跑 make.py all'))
    say((v['w'], v['h'], v['pix']) == (render.W, render.H, 'yuv420p'), f'{v["w"]}x{v["h"]} {v["pix"]}，一秒 {v["fps"]:g} 格')
    black = re.findall(r'black_start:([\d.]+) black_end:([\d.]+)', log)
    say(not black, '没有黑场' if not black else '黑场：' + '、'.join(f'{s}–{e} 秒' for s, e in black))
    ice = re.findall(r'freeze_start: ([\d.]+)', log)
    say(not ice, '没有停住不动的画面' if not ice else f'停住不动：第 {"、".join(ice)} 秒。让镜头慢慢推，或者让一样东西一直在动')
    say(a, '有声音' if a else '没有声音：先跑 make.py sound，再跑 make.py all')
    if a:
        s = log[log.rindex('Summary:'):]
        loud, peak = float(re.search(r'I:\s+(-?[\d.]+)', s)[1]), float(re.search(r'Peak:\s+(-?[\d.]+)', s)[1])
        say(abs(loud - LUFS) < .7, f'响度 {loud} LUFS（要 {LUFS}）')
        say(peak <= PEAK + .05, f'真峰值 {peak} dB（不过 {PEAK}）')
        quiet = re.findall(r'silence_start: ([\d.]+)', log)
        if quiet:
            print(f'  看  第 {"、".join(quiet)} 秒起有两秒以上没声音，是故意的吗')
    print('三、画面')
    look(film, path)
    odd = flicker(path, {s[1] for s in film.shots})
    for f, x, y, n in odd[:12]:
        print(f'  看  第 {f / film.fps:.2f} 秒（第 {f} 格）横 {x} 竖 {y} 那一块只坏了一格{f"，三秒里还有 {n - 1} 下" if n > 1 else ""}：'
              f'{shot_at(film, f)}。灯闪、说话张嘴是有意的，别的就是画法里有东西一闪')
    if not odd:
        print('  好  没有一闪而过的坏格')
    hands = [n for n in dict.fromkeys(s[0] for s in film.shots) if re.search(r'\b(Hand|Person)\(', render.code_of(shots, n))]
    if hands:
        crops(film, path, hands, out / 'check')
        print(f'  看  有手、有人的镜头：{"、".join(hands)}')
        print(f'      {out / "check"} 里每一镜三张大图，一张张看：手是谁的；胳膊从肩膀来吗；手心手背对不对；')
        print('      指头是握着还是摊在东西上；和东西之间有没有缝；三张之间有没有突然多了少了什么')
    print('四、自己看一遍 out/film.mp4，再缩到手机那么大看一遍。', '没有别的要改。' if not bad else f'上面有 {len(bad)} 处要改。')
    return 1 if bad else 0


def shot_at(film, f):
    return next((s[0] for s in film.shots if s[1] <= f < s[2]), film.shots[-1][0])


def _numbers(s):
    """一段话里的数字。千位的逗号去掉；1853.8.12、2008.9 这样的是日子，拆开算。"""
    s = re.sub(r'(?<=\d)[,，](?=\d)', '', s)
    s = re.sub(r'(?<![\d.])([12]\d{3})\.(\d{1,2})(?:\.(\d{1,2}))?(?![\d.])', r'\1 \2 \3', s)
    return re.findall(r'\d+(?:\.\d+)?', s)


def facts(film):
    """字幕和小牌里的数字，在 facts.md 里找不找得到。找不到的，要么补上出处，要么别写。"""
    p = pathlib.Path('facts.md')
    if not p.exists():
        print('  看  没有 facts.md：片子里每个数字、年份、原话的出处都该记在那里')
        return
    known = set(_numbers(p.read_text(encoding='utf-8')))
    lost = [n for n in dict.fromkeys(n for r in film.rows for n in _numbers(f'{r.text} {r.tag} {r.sub}')) if n not in known]
    print('  好  字幕里的数字都在 facts.md 里' if not lost else f'  看  字幕里的 {"、".join(lost)} 在 facts.md 里找不到。查到出处再写，查不到就别写')


def look(film, path):
    """每个镜头中间一格：亮度的重心落在哪、底下是不是死黑、有没有一大片蓝。"""
    w, h = render.W // 10, render.H // 10
    for (name, *_), f in zip(film.shots, grab(path, [(a + b) // 2 for _, a, b, _ in film.shots], film.fps)):
        if f is None:
            continue
        s = cv2.resize(f, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
        g = s.max(2)
        n = int(h * .70)                                       # 字幕以上的部分
        top = g[:n] ** 2
        cx, cy = (top.sum(0) @ np.arange(w)) / top.sum() / w, (top.sum(1) @ np.arange(n)) / top.sum() / h
        notes = []
        if not .27 < cx < .73:
            notes.append(f'亮的东西偏在{"左" if cx < .5 else "右"}边，离字幕远')
        if cy < .23:
            notes.append('亮的东西太靠上，看完画面再看字要来回跑')
        if g[int(h * .89):].mean() < .022:
            notes.append('底下死黑，抬一点')
        if g.mean() < .07:
            notes.append('整张太暗，手机上看不清')
        blue = ((s[..., 2] > s[..., 0] * 1.7) & (s[..., 2] > .30)).mean()
        if blue > .25:
            notes.append(f'大片的蓝占了 {blue:.0%}，收一收')
        if notes:
            print(f'  看  {name}：' + '；'.join(notes))


def flicker(path, cuts):
    """只坏一格的地方：这一格和前后两格都不一样，前后两格自己却一样。东西闪一下、胳膊少一块，正常放的时候只觉得哪儿晃了一下，说不出来。"""
    v = about(path)
    w, h = (640, round(v['h'] * 640 / v['w'] / 2) * 2) if v['w'] >= v['h'] else (360, round(v['h'] * 360 / v['w'] / 2) * 2)
    k, area = v['w'] / w, w * h / 230400
    cmd = [ffmpeg(), '-v', 'error', '-i', str(path), '-an', '-vf', f'scale={w}:{h}:flags=area', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-']
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)

    def apart(a, b):
        d = cv2.absdiff(a, b)
        return cv2.max(cv2.max(d[..., 0], d[..., 1]), d[..., 2])

    a = b = d1 = None
    n, seen = 0, {}
    while len(raw := p.stdout.read(w * h * 3)) == w * h * 3:
        c = np.frombuffer(raw, np.uint8).reshape(h, w, 3)
        d2 = apart(b, c) if b is not None else None
        if a is not None:
            m = ((cv2.min(d1, d2) > 22) & (cv2.dilate(apart(a, c), np.ones((3, 3), np.uint8)) < 12)).astype(np.uint8)
            total = int(m.sum())
            if total >= 12:
                _, _, st, mid = cv2.connectedComponentsWithStats(m, connectivity=8)
                i = 1 + int(st[1:, 4].argmax())
                seen[n - 1] = (total, int(st[i, 4]), int(mid[i][0] * k), int(mid[i][1] * k))
        a, b, d1 = b, c, d2
        n += 1
    p.wait()
    found = []
    for i, (total, most, x, y) in sorted(seen.items()):
        near = any(seen.get(i + d, (0,))[0] >= total / 6 for d in (-3, -2, -1, 1, 2, 3))      # 前后几格也在变的是动作快，不是坏
        if most < 90 * area or total > w * h * .3 or near or i in cuts or i + 1 in cuts:       # 整幅一起变的是闪光
            continue
        same = [q for q in found if i - q[0] < 90 and abs(x - q[1]) < 120 and abs(y - q[2]) < 120]
        if same:
            same[-1][3] += 1
        else:
            found.append([i, x, y, 1])
    return found


def grab(path, frames, fps):
    """从片子里取出这几格，RGB。用 ffmpeg 取：文件名带中文，Windows 上也不会出错。"""
    def one(f):
        got = subprocess.run([ffmpeg(), '-v', 'error', '-ss', f'{max(0, f - .5) / fps:.5f}', '-i', str(path), '-frames:v', '1', '-f', 'rawvideo',
                              '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
        return np.frombuffer(got, np.uint8).reshape(render.H, render.W, 3) if len(got) == render.H * render.W * 3 else None

    with ThreadPoolExecutor(4) as pool:
        return list(pool.map(one, frames))


def crops(film, path, names, folder):
    want = [(name, i, a + int((b - a) * u)) for name, a, b, _ in film.shots if name in names for i, u in enumerate((.1, .5, .92))]
    for (name, i, _), f in zip(want, grab(path, [w[2] for w in want], film.fps)):
        if f is not None:
            render.write(folder / f'{name}_{i + 1}.jpg', f, 90)


def strip(out, second, n=24):
    """成片里从这一秒起连着的 24 格，拼成一张，每格左下角写着第几秒。"""
    path = next((p for p in (out / 'film.mp4', out / 'film_half.mp4') if p.exists()), None)
    if not path:
        raise SystemExit('还没有片子，先跑 make.py all，或者 make.py all --half')
    fps = about(path)['fps']
    w, h, across = (480, 270, 6) if render.W > render.H else (270, 480, 8)
    raw = subprocess.run([ffmpeg(), '-v', 'error', '-ss', str(second), '-i', str(path), '-frames:v', str(n), '-vf', f'scale={w}:{h}:flags=area',
                          '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    shown = [f.copy() for f in np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3)]
    if not shown:
        raise SystemExit(f'片子没有第 {second:g} 秒')
    for i, f in enumerate(shown):
        for ink, thick in (((0, 0, 0), 4), ((255, 255, 255), 1)):
            cv2.putText(f, f'{second + i / fps:.2f}', (8, h - 10), cv2.FONT_HERSHEY_SIMPLEX, .6, ink, thick, cv2.LINE_AA)
    shown += [np.zeros_like(shown[0])] * (-len(shown) % across)
    render.save(out / 'strip.jpg', np.vstack([np.hstack(shown[i:i + across]) for i in range(0, len(shown), across)]))
