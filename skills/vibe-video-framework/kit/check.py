"""交片之前查一遍。数字能查的它查，要用眼睛看的它挑出来摆好，让你一张张看。"""
import json
import re
import subprocess

import cv2
import numpy as np

from . import render
from .sound import LUFS, PEAK


def _probe(path):
    s = subprocess.run(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', str(path)], capture_output=True,
                       check=True).stdout
    return json.loads(s)


def _filter(path, *args):
    p = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', str(path), *args, '-f', 'null', '-'], capture_output=True)
    return p.stderr.decode('utf-8', 'replace')


def run(film, shots, out):
    bad = []
    say = lambda ok, s: (print(('  好  ' if ok else '  改  ') + s), None if ok else bad.append(s))
    path = out / 'film.mp4'
    print('一、小节表')
    late = film.table()
    say(not late, '每一句都来得及读' if not late else '来不及读：' + '、'.join(late))
    if not path.exists():
        print('还没有 out/film.mp4，先跑 make.py all')
        return 1
    print('二、片子')
    j = _probe(path)
    v = next(s for s in j['streams'] if s['codec_type'] == 'video')
    a = next((s for s in j['streams'] if s['codec_type'] == 'audio'), None)
    sec = float(v['duration'])
    say(abs(sec - film.seconds) < .05, f'画面 {sec:.2f} 秒，小节表 {film.seconds:.2f} 秒')
    say((v['width'], v['height'], v['pix_fmt']) == (render.W, render.H, 'yuv420p'),
        f'{v["width"]}x{v["height"]} {v["pix_fmt"]} {v["r_frame_rate"]}')
    log = _filter(path, '-vf', 'blackdetect=d=0.3:pix_th=0.06,freezedetect=n=-62dB:d=0.7',
                  *(['-af', 'ebur128=peak=true,silencedetect=n=-50dB:d=2'] if a else ['-an']))
    black = re.findall(r'black_start:([\d.]+) black_end:([\d.]+)', log)
    say(not black, '没有黑场' if not black else f'黑场：{black}')
    ice = re.findall(r'freeze_start: ([\d.]+)', log)
    say(not ice, '没有停住不动的画面' if not ice else f'停住不动：第 {"、".join(ice)} 秒')
    say(a is not None, '有声音' if a else '没有声音')
    if a:
        s = log[log.rindex('Summary:'):]
        loud, peak = float(re.search(r'I:\s+(-?[\d.]+)', s)[1]), float(re.search(r'Peak:\s+(-?[\d.]+)', s)[1])
        say(abs(loud - LUFS) < .7, f'响度 {loud} LUFS（要 {LUFS}）')
        say(peak <= PEAK + .05, f'真峰值 {peak} dB（不过 {PEAK}）')
        quiet = re.findall(r'silence_start: ([\d.]+)', log)
        if quiet:
            print(f'  看  第 {"、".join(quiet)} 秒起有两秒以上没声音，是故意的吗')
    print('三、画面')
    _look(film, path)
    hands = [n for n, *_ in film.shots if re.search(r'\b(Hand|Person)\(', render._uses(render.shot_of(shots, n), set()))]
    if hands:
        crops(film, path, hands, out / 'check')
        print(f'  看  有手、有人的镜头：{"、".join(hands)}')
        print(f'      {out / "check"} 里每一镜三张大图，一张张看：手是谁的；胳膊从肩膀来吗；手心手背对不对；')
        print('      指头是握着还是摊在东西上；和东西之间有没有缝；三张之间有没有突然多了少了什么')
    print('四、自己看一遍 out/film.mp4，再缩到手机那么大看一遍。', '没有别的要改。' if not bad else f'上面有 {len(bad)} 处要改。')
    return 1 if bad else 0


def _look(film, path):
    """每个镜头中间一格：亮度的重心落在哪、底下是不是死黑、有没有一大片蓝。"""
    w, h = render.W // 10, render.H // 10
    cap = cv2.VideoCapture(str(path))
    for name, a, b, _ in film.shots:
        cap.set(cv2.CAP_PROP_POS_FRAMES, (a + b) // 2)
        ok, f = cap.read()
        if not ok:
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
        blue = ((s[..., 0] > s[..., 2] * 1.7) & (s[..., 0] > .30)).mean()
        if blue > .25:
            notes.append(f'大片的蓝占了 {blue:.0%}，收一收')
        if notes:
            print(f'  看  {name}：' + '；'.join(notes))
    cap.release()


def crops(film, path, names, folder):
    folder.mkdir(parents=True, exist_ok=True)
    cap = cv2.VideoCapture(str(path))
    for name, a, b, _ in film.shots:
        if name not in names:
            continue
        for i, u in enumerate((.1, .5, .92)):
            cap.set(cv2.CAP_PROP_POS_FRAMES, a + int((b - a) * u))
            ok, f = cap.read()
            if ok:
                cv2.imwrite(str(folder / f'{name}_{i + 1}.jpg'), f, [cv2.IMWRITE_JPEG_QUALITY, 90])
    cap.release()
