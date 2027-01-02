"""自己会编的曲子：不用写谱，照小节表的长短编出一首，有开头、铺开、压住、高潮、收尾，都落在小节线上。

    m = tune(film, '悬', peak=14)          # peak 是故事最高的那一处在第几小节。不写就放在八成的地方
    m.hit('门推开', …)                     # 再照常配音效

mood：悬（小调，脉搏，心里没底）、暖（大调，钢琴和弦乐，好人好事）、燃（小调走到大调，鼓推着往上）、静（稀疏的钢琴，讲难过的事）。
seed 换一个数，旋律就换一首。要更贴故事的，照 references/sound.md 自己写，或者用用户给的曲子。
"""
import numpy as np

from .sound import SR, Mix, _t, band, bass, boom, hz, noise, piano, ring, rush, strings

# 每种四小节一圈：和弦的根音和高低。m 小三和弦，'' 大三和弦
LOOPS = {'悬': (['Dm', 'Bb', 'F', 'C'], ['Dm', 'Gm', 'Bb', 'A']), '暖': (['C', 'G', 'Am', 'F'], ['F', 'G', 'C', 'Am']),
         '燃': (['Am', 'F', 'C', 'G'], ['F', 'G', 'Am', 'C']), '静': (['Am', 'Em', 'F', 'C'], ['F', 'C', 'Dm', 'E'])}
SAME = {'suspense': '悬', 'warm': '暖', 'drive': '燃', 'calm': '静', '悬疑': '悬', '温暖': '暖', '热血': '燃', '安静': '静'}


def chord(name):
    """'Bb'、'Dm' 是哪三个音，给半音数（C 是 0）。"""
    root = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}[name[0]] + (name[1:2] == '#') - (name[1:2] == 'b')
    return [root, root + (3 if name.endswith('m') else 4), root + 7]


def _f(semi):
    return float(hz('C4') * 2 ** (semi / 12))


def pulse(f, seconds=.22, bright=.5):
    """低低的一下一下，像心跳、像表：撑着往前走。"""
    t = _t(seconds)
    o = sum(np.sin(2 * np.pi * f * k * t) * k ** (-1.5 + bright * .6) for k in range(1, 8)) * np.exp(-t * 15)
    return (o * .22 * np.clip(t / .003, 0, 1)).astype(np.float32)


def drum(kind, seed=0):
    """kick 底鼓、snap 军鼓那一下、hat 沙沙的碎拍、tom 大鼓。"""
    if kind == 'kick':
        t = _t(.34)
        return (np.sin(2 * np.pi * np.cumsum(48 + 110 * np.exp(-t * 42)) / SR) * np.exp(-t * 10) * .9).astype(np.float32)
    if kind == 'tom':
        t = _t(.9)
        return (np.sin(2 * np.pi * np.cumsum(74 + 50 * np.exp(-t * 20)) / SR) * np.exp(-t * 4.6) * .8 + band(noise(.9, seed), 100, 1200) * np.exp(-t * 20) * .2).astype(np.float32)
    if kind == 'snap':
        t = _t(.22)
        return (band(noise(.22, seed), 900, 7500) * np.exp(-t * 24) * .34 + np.sin(2 * np.pi * 190 * t) * np.exp(-t * 30) * .3).astype(np.float32)
    t = _t(.06)
    return (band(noise(.06, seed), 6000, 15000) * np.exp(-t * 70) * .20).astype(np.float32)


def shape(film, peak=None):
    """每一小节有多满，0 到 1：开头有东西，往上铺，高潮前压住一小节，最后两小节放下来。片名那一格自己会停一下。"""
    n = int(np.ceil(film.rows[-1].end - 1e-6))
    top = min(n - 1, int(peak) if peak is not None else max(2, int(n * .78)))
    at = np.maximum.accumulate([0, top * .25, top * .8, top, n - 2, n]) + np.arange(6) * 1e-3          # 片子很短也排得下
    full = np.interp(np.arange(n), at, [.34, .42, .72, 1.0, .9, .25])
    if top >= 3:
        full[top - 1] = .18
    for r in film.rows:
        if r.kind == 'title':
            full[int(r.start)] = min(full[int(r.start)], .30)
    full[-1] = .22
    return full, top


def tune(film, mood='悬', peak=None, seed=1, db=0.0):
    """编一首，返回 Mix。之后照常 m.hit(…) 配音效。"""
    mood = SAME.get(mood, mood)
    if mood not in LOOPS:
        raise ValueError(f'mood 写 {"、".join(LOOPS)} 里的一个')
    m, rs = Mix(film.seconds), np.random.RandomState(seed)
    full, top = shape(film, peak)
    beats = round(film.bar / (60 / film.bpm))
    beat, n = film.bar / beats, len(full)
    low, high = LOOPS[mood]
    line = None
    motif = rs.randint(0, 3, 4)                                                   # 一句四个音的样子，全曲就靠它认出来
    for b in range(n):
        v, at = full[b], film.at(b)
        names = high if b >= top else low
        tri = chord(names[b % 4])
        if b == n - 1:
            tri = chord({'悬': 'Dm', '暖': 'C', '燃': 'Am', '静': 'Am'}[mood])
        last = b == n - 1
        # 左手：分解和弦，越满拆得越细
        steps = beats if v < .4 or mood == '静' else beats * 2
        order = [0, 2, 1, 2] if steps == beats else [0, 1, 2, 1, 2, 1, 2, 1]
        for i in range(1 if last else steps):
            semi = tri[order[i % len(order)]] - 12 + (12 if i % 4 == 3 else 0)
            m.play(piano(_f(semi), 3.5 if last else 1.6, .28 + .3 * v), at + i * film.bar / steps, -11 + 3 * v, pan=-.2)
        # 弦乐铺底
        if v > .24 or last:
            for i, q in enumerate(tri):
                m.play(strings(_f(q - 12 * (i == 0)), film.bar * (1.0 if not last else .8), .25 + .5 * v, .35, .5), at, -20 + 8 * v, pan=(-.45, 0, .45)[i])
        # 低音和脉搏
        if v > .38:
            m.play(bass(_f(tri[0] - 24), film.bar), at, -10 + 4 * v)
        if mood in ('悬', '燃') and v > .30:
            for i in range(beats * 2):
                m.play(pulse(_f(tri[0] - 24), .2, .3 + .5 * v), at + i * beat / 2, -13 + 6 * v - (2 if i % 2 else 0))
        # 鼓：过半以后才进，高潮敲满
        if mood in ('悬', '燃') and v > .58:
            for i in range(beats):
                m.play(drum('kick' if i % 2 == 0 else 'snap', b), at + i * beat, (-9 if mood == '悬' else -6) + 4 * v)
                for h in (0, .5):
                    m.play(drum('hat', i), at + (i + h) * beat, -12 + 4 * v, pan=.3)
        if b + 1 == top and not last:                                            # 压住的那一小节，最后两拍大鼓推进去
            for i in range(4):
                m.play(drum('tom', i), at + film.bar - (4 - i) * beat / 2, -14 + 3 * i)
            m.play(rush(film.bar, 200, 4200, b, .95), at, -14)
        if b == top:
            m.play(boom(46, 2.6), at, -7)
        # 右手：一句唱四小节，第四小节空着喘气；字幕正多的时候只唱半句
        if last:
            m.play(piano(_f(tri[0] + 12), 4, .4), at, -6, pan=.15)
        elif b % 4 != 3 and v > .25:
            for i, k in enumerate(motif[:2 if v < .55 else 4]):
                semi = tri[(k + b) % 3] + 12
                if line is not None and abs(semi - line) > 7:                     # 别跳得太远，像人唱的
                    semi -= 12 * np.sign(semi - line)
                line = semi
                when = at + (i * beat if v >= .55 else i * beat * 1.5) * (beats / 4)
                m.play(piano(_f(semi), 2.2, .45 + .4 * v), when, -7 + 3 * v, pan=.15)
                if b >= top:
                    m.play(strings(_f(semi), beat * 1.1, .7, .12, .3), when, -12, pan=.25)
    for r in film.rows:
        if r.kind == 'title':
            m.hit('片名', boom(50, 2.2) + .25 * ring([880, 1320, 2637], [3, 4, 6], 2.2), film.at(r.start), -6)
    return m.level([(0, db - 2), (.6, db), (film.seconds - 1.6, db), (film.seconds, db - 36)])
