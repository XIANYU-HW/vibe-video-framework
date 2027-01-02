"""够不够看。检查只查得出画坏的，查不出画得平；这里一镜一镜量：动了多少、前后变了多少、空不空、和别的镜头像不像，挑出最弱的几镜重画。

    python3 make.py sheet            拼出总览图，顺手就量了
    python3 make.py level            只看结果

线画在哪，是拿二百多个做得好的镜头量的：一镜里平均有一成半的画面在动，三秒换一个画面。安静的镜头该有，一部片子留五分之一。
"""
import json

import cv2
import numpy as np

from .tools import PY

MOVE, CHANGE, FLAT, LONG = 3.5, 22.0, 78.0, 5.2                # 一镜里：动的低于这个算没动；前后变的低于这个算没变；平板一块的高过这个算空；同一个画面长过这个算拖
GOOD, QUIET = 8.0, .2                                            # 整部片子：动的中位数要过这个；弱的最多占几成


def _gray(img):
    h, w = img.shape[:2]
    small = cv2.resize(img, (480, 270) if w > h else (270, 480), interpolation=cv2.INTER_AREA)
    return cv2.cvtColor(small[:int(small.shape[0] * (.70 if w > h else .60))], cv2.COLOR_RGB2GRAY).astype(np.float32)


def measure(now, soon):
    """now 是一镜的前、中、后三格，soon 是各过六分之一秒的那三格。"""
    a, b = [_gray(x) for x in now], [_gray(x) for x in soon]
    mid, s = a[1], 15
    h, w = mid.shape[0] // s * s, mid.shape[1] // s * s
    blocks = mid[:h, :w].reshape(h // s, s, w // s, s).transpose(0, 2, 1, 3).reshape(-1, s * s)
    tiny = cv2.resize(mid, (16, 9), interpolation=cv2.INTER_AREA)
    return dict(move=float(np.mean([(np.abs(x - y) > 10).mean() for x, y in zip(a, b)]) * 100), change=float((np.abs(a[2] - a[0]) > 14).mean() * 100),
                flat=float((blocks.std(1) < 3.5).mean() * 100), tiny=[round(float(v), 1) for v in tiny.ravel()])


def _alike(a, b):
    a, b = np.asarray(a), np.asarray(b)
    if a.std() < 2 or b.std() < 2:
        return 0.0
    return float(np.corrcoef(a, b)[0, 1]) - abs(a.mean() - b.mean()) / 120


def judge(film, got):
    """got 是 {镜头名: measure 的结果}。返回 [(弱到几分, 镜头名, [哪里弱])] 从弱到强，和整部片子的几句话。"""
    shots = [(name, (b - a) / film.fps, rows) for name, a, b, rows in film.shots if name in got]
    out, seen = [], []
    for name, T, rows in shots:
        m, why = got[name], []
        if m['move'] < MOVE and m['change'] < CHANGE:
            why.append(f'几乎没动（在动的只有 {m["move"]:.0f}%）')
        elif m['move'] < MOVE:
            why.append(f'动得少（{m["move"]:.0f}%）')
        if m['flat'] > FLAT:
            why.append(f'空（{m["flat"]:.0f}% 是平的一块）')
        if T > LONG and len(rows) < 3 and m['change'] < 45:
            why.append(f'一个画面停了 {T:.1f} 秒')
        twin = next((n for n in seen if _alike(got[n]['tiny'], m['tiny']) > .93), None)
        if twin:
            why.append(f'和 {twin} 长得像')
        if not any(r.plan.strip() for r in rows):
            why.append('没写 plan，多半没想过这一镜为什么画它')
        seen.append(name)
        score = min(m['move'] / 15, 1.3) + min(m['change'] / 50, 1.2) * .7 + (1 - m['flat'] / 100) * .6 - .25 * len(why)
        out.append((score, name, why))
        part = dict(move=min(m['move'] / 15, 1.3) / 1.3, change=min(m['change'] / 50, 1.2) / 1.2, flat=1 - m['flat'] / 100)
        LOW[name] = min(part, key=part.get)
    out.sort(key=lambda x: x[0])
    each, move = film.seconds / max(len(film.shots), 1), float(np.median([got[n]['move'] for n, *_ in shots]))
    most = 3.8 if film.settle < .5 else 4.8
    weak = [x for x in out if [w for w in x[2] if not w.startswith('动得少') and '没写 plan' not in w]]
    said = []
    if move < GOOD:
        said.append(f'整部片子动得少：一镜里在动的画面，中位数 {move:.0f}%，够看的片子在 {GOOD:.0f}% 以上')
    if each > most:
        said.append(f'换画面慢：平均 {each:.1f} 秒一个，够看的片子约 3 秒一个。一句话拆成两个画面，或者一镜里换一个东西看')
    if len(weak) > max(1, round(len(shots) * QUIET)):
        said.append(f'{len(shots)} 镜里有 {len(weak)} 镜弱，安静的镜头留 {max(1, round(len(shots) * QUIET))} 个就够')
    return out, weak, said


LOW = {}                                                       # 每一镜哪一样最低
MORE = dict(move='没有大毛病，就是动得比别的少：再加一样跟故事有关的在动', change='没有大毛病，就是从头到尾差不多：中途让一件事发生，或者镜头往里走', flat='没有大毛病，就是比别的空：近处压一样虚的，远处加一层')
WAYS = {'几乎没动': '让事情当着我们的面发生：东西倒下、人群涌过去、灯一排排亮、纸飞起来、镜头穿进去（Room 的 go）', '动得少': '加一样跟故事有关的在动：人群、雨、飞的纸、滚动的数、爬上去的线',
        '空': '给它一个地方和前后三层：近处压一排后脑勺或者一样虚的东西，远处有城、有墙、有窗', '一个画面停': '拆成两个画面，或者中途变一下：灯灭、东西换掉、镜头拉开',
        '和 ': '换一种配法：换机位（从上往下、贴着地、从那样东西里往外看），或者换一个点子', '没写 plan': '先写一句：这句话最要紧的是什么，画成看得见的哪一样'}


def tell(film, got, out, keep=True):
    """说给人听，并且记下来。返回够不够看。"""
    order, weak, said = judge(film, got)
    path = out / 'level.txt'
    before = json.loads(path.read_text(encoding='utf-8').splitlines()[-1]) if path.exists() else {}
    marks = {n: round(s, 3) for s, n, _ in order}
    turn = before.get('turn', 0) + (1 if before.get('marks') != marks and len(marks) > 5 else 0)
    good = not said
    lines = [f'够不够看：{"够看" if good else "还差一截"}（第 {max(turn, 1)} 遍）'] + ['  ' + s for s in said]
    pick = (weak if weak and not good else order)[:max(3, round(len(order) * QUIET))]
    lines.append('最弱的几镜，' + ('想再好一点就从这里改：' if good else '先重画它们：'))
    for _, name, why in pick:
        text = next(r.text for r in film.rows if r.shot == name)
        lines.append(f'  {name}　“{text}”　{"；".join(why) or MORE[LOW[name]]}')
    ways = [w for k, w in WAYS.items() if any(x.startswith(k) for _, _, why in pick for x in why)]
    lines += ['怎么改：'] + [f'  {w}' for w in ways] if ways else []
    lines.append('数量不出来的，自己看总览：主角和字有没有叠在一起；人是不是一排木偶，个个一个姿势；手里的东西是拿着的还是浮着的；最亮的是不是要人看的那样。')
    lines.append('每改一镜先问：这张画换到别人的故事里还成立吗？成立，就是没画到点子上，去 references/ideas.md 换一个点子，别只是加东西。')
    print('\n'.join(lines))
    if keep:
        path.write_text('\n'.join(lines) + '\n' + json.dumps(dict(good=good, turn=turn, marks=marks, weak=[n for _, n, _ in pick]), ensure_ascii=False) + '\n', encoding='utf-8')
    return good


def state(out):
    """(量过没有, 够不够看, 第几遍, 最弱的几镜)。"""
    path = out / 'level.txt'
    if not path.exists():
        return False, False, 0, []
    last = json.loads(path.read_text(encoding='utf-8').splitlines()[-1])
    return True, last['good'], last['turn'], last.get('weak', [])
