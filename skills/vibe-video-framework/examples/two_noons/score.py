"""配乐和音效，全部自己合成，不用任何现成的录音。

D 小调，每分钟 120 拍，怀表的滴答就是节拍。中午一到转成 D 大调。
曲子的起落跟着故事走：两车相撞那一下停住；钟摆被捏住，什么声音都没有；教堂的钟一响，全部放开。
电报房里那一串咔嗒是当年铁路用的美式摩尔斯码，拼的是 NOON。
"""
from kit.sound import *

# ---------- 这部片子自己的音效 ----------


def whistle(notes=(466, 587, 698), seconds=1.1, seed=0):
    """火车汽笛：三根管子一起吹，起音往上滑，带一层汽。"""
    t = np.arange(int(seconds * SR)) / SR
    slide = 1 - .06 * np.exp(-t * 14) - .05 * np.clip((t - seconds + .25) / .25, 0, 1)
    o = sum(np.sin(2 * math.pi * np.cumsum(f * slide * (1 + .004 * np.sin(2 * math.pi * 6 * t))) / SR) for f in notes) / len(notes)
    air = band(noise(seconds, seed), 600, 5200) * .10
    e = np.clip(t / .07, 0, 1) * np.clip((seconds - t) / .30, 0, 1)
    return ((np.tanh(o * 1.6) * .8 + air[:len(t)]) * e).astype(np.float32)


def glass(seed=0):
    """玻璃裂开：先一声脆的，再掉几粒碎渣。"""
    rs = np.random.RandomState(seed)
    o = np.zeros(int(.9 * SR), np.float32)
    for i in range(16):
        at = 0 if i < 4 else int((.02 + .55 * rs.rand() ** 1.8) * SR)
        f = 2200 + 5200 * rs.rand()
        g = ring([f, f * 1.47, f * 2.13], [60, 90, 140], .16, seed + i, .6)
        o[at:at + len(g)] += g[:len(o) - at] * (1.0 if i < 4 else .15 + .4 * rs.rand())
    return o


def wings(seconds=1.3, seed=0):
    """一群鸽子扑棱着飞走：越扇越远。"""
    t = np.arange(int(seconds * SR)) / SR
    o = np.zeros_like(t)
    rs = np.random.RandomState(seed)
    for i in range(5):
        beat = np.clip(np.sin(2 * math.pi * (9.5 + 2.5 * rs.rand()) * t + rs.rand() * 6.28), 0, 1) ** 3
        o += band(noise(seconds, seed + i), 250, 2600)[:len(t)] * beat * np.exp(-t * (1.6 + rs.rand()))
    return (o * np.clip(t / .03, 0, 1)).astype(np.float32)


def wind(seconds, seed=0):
    t = np.arange(int(seconds * SR)) / SR
    slow = .6 + .4 * np.sin(2 * math.pi * .23 * t + seed)
    edge = np.clip(t / .5, 0, 1) * np.clip((seconds - t) / .6, 0, 1)
    return (band(noise(seconds, seed), 160, 900)[:len(t)] * slow * edge).astype(np.float32)


# ---------- 曲子 ----------

CHORD = {
    'Dm': ('D3', 'A3', 'D4', 'F4'), 'Dm/C': ('C3', 'A3', 'D4', 'F4'), 'Bb': ('Bb2', 'F3', 'Bb3', 'D4'), 'Gm': ('G2', 'D3', 'Bb3', 'D4'),
    'A7': ('A2', 'E3', 'G3', 'C#4'), 'F': ('F2', 'C3', 'A3', 'F4'), 'C': ('C3', 'G3', 'C4', 'E4'), 'D': ('D3', 'A3', 'D4', 'F#4'),
    'D/F#': ('F#2', 'A3', 'D4', 'F#4'), 'G': ('G2', 'D3', 'B3', 'D4'), 'Em': ('E3', 'B3', 'E4', 'G4'), 'Bm': ('B2', 'F#3', 'B3', 'D4'),
    'Asus': ('A2', 'E3', 'A3', 'D4'), 'A': ('A2', 'E3', 'A3', 'C#4'),
}

# (第几小节, 和弦, 几拍, 弦乐多响：分贝，None 就是没有弦乐)
HARMONY = [
    (0, 'Dm', 4, None), (1, 'Dm/C', 2, None), (1.5, 'Bb', 2, -15), (2, 'Gm', 2, -12), (2.5, 'A7', 2, -9),
    (4.5, 'Dm', 4, -8), (5.5, 'Bb', 4, -8), (6.5, 'F', 4, -9), (7.5, 'C', 2, -9),
    (8, 'Gm', 4, -11), (9, 'Dm', 4, -11), (10, 'Bb', 2, -13), (10.5, 'Gm', 2, -13), (11, 'A7', 2, -12),
    (11.5, 'Dm', 4, -12), (12.5, 'Dm/C', 4, -10), (13.5, 'Asus', 1, -8), (13.75, 'A', 2, -11),
    (14.25, 'Bb', 2, -7), (14.75, 'C', 3, -5), (15.5, 'Dm', 2, -6),
    (18, 'D', 2, -3), (18.5, 'D/F#', 2, -4), (19, 'G', 2, -4), (19.5, 'Em', 2, -7), (20, 'D/F#', 2, -7), (20.5, 'A', 2, -7),
    (21, 'Bm', 2, -7), (21.5, 'G', 2, -7), (22, 'Asus', 1, -7), (22.25, 'A7', 1, -8), (22.5, 'D', 6, -8),
]

# 右手的旋律：(第几小节, [(音, 几拍), …], 弹得多重)。None 是休止
MELODY = [
    (3.5, [('F5', 1), ('E5', 1), ('D5', 1.5)], .30),
    (4.5, [('A4', 1), ('D5', 1), ('E5', 1), ('F5', 1), ('D5', 1.5), ('C5', .5), ('Bb4', 1), ('A4', 1)], .62),
    (6.5, [('C5', 1.5), ('A4', .5), ('F5', 2), ('E5', 1), ('G5', 1)], .52),
    (8, [('D5', 2), ('Bb4', 1), ('G4', 1), ('A4', 2), ('F4', 2)], .46),
    (10, [('D5', 1), (None, 1), ('Bb4', 1), (None, 1), ('C#5', 2)], .36),
    (12.5, [('D5', 1), ('E5', 1), ('F5', 1), ('G5', 1)], .50),
    (15.5, [('A5', 1), ('G5', .5), ('E5', .5)], .80),
    (18, [('A4', 1), ('D5', 1), ('E5', 1), ('F#5', 1), ('G5', 1), ('B5', 1)], .85),
    (19.5, [('B4', 1), ('C#5', 1), ('D5', 1.5), ('F#5', .5), ('E5', 2)], .56),
    (21, [('D5', 1), ('F#5', 1), ('B5', 1.5), ('A5', .5), ('D5', 1), ('C#5', 1), ('D5', 4)], .60),
]

QUIET = [(3, 4.5), (10, 11.5), (13.5, 14.25), (15.5, 18), (22.5, 24)]   # 这几段左手不走：要么该静，要么得让人听见钟


def score(film):
    beat = film.bar / 4
    at = film.at
    m = Mix(film.seconds)

    # 左手：八分音符的分解和弦，跟怀表的滴答咬在一起
    for bar, name, beats, bow in HARMONY:
        low, *rest = CHORD[name]
        t0, long = at(bar), beats * beat
        loud = bar >= 18 or 14.25 <= bar < 16
        if not any(a <= bar < b for a, b in QUIET):
            figure = [low, rest[0], rest[1], rest[2], rest[1], rest[2], rest[0], rest[1]]
            step = beat / 4 if 14.25 <= bar < 15.5 else beat / 2          # 电报传出去那几秒，走快一倍
            for i in range(int(round(long / step))):
                note = figure[i % 8]
                if step < beat / 2:
                    note = hz(rest[i % 3]) * 2 ** (i // 3 % 3)            # 一路往上爬
                m.play(piano(note, 1.7, .52 if loud else .40), t0 + i * step, -9 if i % 4 else -6.5, pan=-.18 + .05 * (i % 8))
            m.play(bass(hz(low) if hz(low) < 90 else hz(low) / 2, max(1.2, long)), t0, -5 if loud else -8)
        if bow is not None:
            for i, note in enumerate(CHORD[name]):
                m.play(strings(note, long, .55 if loud else .40, .18 if loud else .42), t0 - (.02 if loud else .12), bow,
                       pan=(-.5, -.2, .2, .5)[i])

    for bar, notes, touch in MELODY:
        t0 = at(bar)
        for note, beats in notes:
            if note:
                m.play(piano(note, max(1.6, beats * beat + 1.2), touch), t0, -2.5 if touch > .7 else -4, pan=.10)
                if touch > .7:                                            # 最亮的地方，低八度跟一条弦乐
                    m.play(strings(note, beats * beat, .6, .10), t0, -6, pan=.25)
                    m.play(piano(hz(note) / 2, beats * beat + 1.2, touch), t0, -8, pan=-.05)
            t0 += beats * beat

    # 停住以后只剩一个低音；放开之前，弦乐从没有慢慢推上来
    m.play(piano('D2', 4.5, .35), at(3), -6)
    for note, p in (('A2', -.3), ('A3', -.1), ('E4', .1), ('A4', .3)):
        m.play(strings(note, 1.5, .6, 1.35, .10), at(17.2), -4, pan=p)
    for note in ('D3', 'A3', 'D4', 'F#4', 'A4', 'D5'):                    # 最后一个和弦，跟表盖扣上同一下
        m.play(piano(note, 3.0, .62), at(22.5), -8)

    # 该停的地方真的停：相撞、捏住钟摆。钟摆走的那两下，曲子先让一让
    m.level([(0, -9), (1.0, -4), (at(3) - .02, -1), (at(3), -3), (at(15.5) - .06, -3), (at(15.5), -7.5), (at(16), -7.5),
             (at(16) + .05, -60), (at(17.2) - .1, -60), (at(17.2) - .05, -3), (at(18), -2), (at(23.4), -4), (at(24), -40)])
    effects(film, m)
    return m


# ---------- 音效：画面上动的那一下是第几秒，声音就在第几秒 ----------

MORSE_NOON = '-. / . . / . . / -.'                                       # 美式摩尔斯码：N 是长短，O 是两个分开的短


def effects(film, m):
    beat = film.bar / 4
    start = {name: a / film.fps for name, a, _, _ in film.shots}

    def ticking(a, b, peak, pan=.12):                                    # 怀表：每半拍一下，单双声不一样
        for i in range(int(round((b - a) / (beat / 2)))):
            m.hit('怀表', tick(i % 2 == 0, i % 5), a + i * beat / 2, peak - (0 if i % 2 == 0 else 4), pan)

    # 一到三：怀表、两列火车、摔碎
    ticking(0, start['stopped'], -13)
    s = start['rails']
    m.hit('左边的车', steam(3.0, 3.6, 2) * np.linspace(.35, 1, 3 * SR), s, -13, -.6)
    m.hit('右边的车', steam(3.0, 4.1, 5) * np.linspace(.35, 1, 3 * SR), s + .11, -13, .6)
    m.hit('汽笛', whistle(), s + 1.0, -13, -.5)
    m.hit('回一声汽笛', whistle((415, 523, 659), .95, 3), s + 2.0, -12, .5)
    s = start['stopped']
    m.hit('相撞', boom(46, 2.4), s, -4)
    m.hit('玻璃碎了', glass(3), s + .02, -9, .08)
    for i, d in enumerate((.28, .43, .52)):
        m.hit('链子落定', ring([3100 + 500 * i, 5200, 7400], [70, 90, 130], .12, i), s + d, -20 - 2 * i, -.35)
    m.hit('风', wind(3.2, 4), s + .1, -16)

    # 四：太阳走到十二点，响一声；针退回去；再响一声
    s = start['title']
    m.hit('片名', rush(.9, 200, 2600, 3), s - .25, -9)
    m.hit('正午', bell('D5', 3.0, .7), s + .5, -8)
    for i in range(8):
        m.hit('针往回退', tick(False, i), s + 1.78 + i * .09, -11, .05)
    m.hit('又一个正午', bell('D5', 3.0, .7), s + 3.5, -7)
    m.hit('远处的火车', steam(3.4, 4.0, 8), s + .4, -21, -.2)

    # 五：太阳走过三座城，一座一声
    s = start['beam']
    m.hit('光扫过去', rush(2.6, 180, 1500, 6, .6), s, -13, .2)
    for d, note, pan in ((.5, 'F5', .5), (1.25, 'A5', 0), (2.0, 'C6', -.5)):
        m.hit('钟楼亮了', bell(note, 2.4, .5), s + d, -9, pan)

    # 六、七：两只钟差一点点；金色那一块正好十二下；六只钟各走各的
    s = start['two_clocks']
    for i in range(8):
        m.hit('纽约的钟', tock(1), s + i * beat, -9, .5)
        m.hit('华盛顿的钟', tick(False, 2), s + i * beat + .09, -10, -.5)
    for i in range(12):
        m.hit('差的十二分', tick(True, i % 4), s + 1.18 + i * .07, -15 + i * .25, -.35)
    s = start['six']
    for i, every in enumerate((.50, .47, .55, .41, .62, .36)):
        for j in range(int((2.95 - i * .05) / every)):
            m.hit(f'第 {i + 1} 只钟', tick(i % 2 == 0, i) if i % 3 else tock(i), s + i * .05 + j * every, -12, -.75 + i * .3)

    # 八：等正午。墙上的钟，和电报机收到的一串字
    s = start['operator']
    for i in range(4):
        m.hit('墙上的钟', tock(4), s + i * 2 * beat, -9, .4)
    x, unit_ = s + 1.0, .074
    for ch in MORSE_NOON:
        if ch in '.-':
            held = unit_ * (3 if ch == '-' else 1)
            m.hit('电报机', click(1750, 2), x, -15, -.1)
            m.hit('电报机', click(1300, 3), x + held, -19, -.1)
            x += held + unit_
        else:
            x += unit_ * .66

    # 九、十：按下去；光顺着电线跑到天边
    s = start['key'] + .5
    m.hit('按下电键', click(900, 6), s, -5, -.1)
    m.hit('按下电键的分量', boom(70, .7, 4), s, -11)
    m.hit('触点', band(noise(.22, 9), 2600, 9000) * np.exp(-np.arange(int(.22 * SR)) / SR * 22), s, -17)
    s = start['wires']
    m.hit('电流跑过去', rush(1.7, 500, 6000, 12, .35), s, -16, -.3)
    m.hit('麦田里的风', wind(2.6, 7), s, -23)
    for d, note in ((1.5, 'F6'), (1.75, 'A6'), (2.0, 'C7')):
        m.hit('送到了', ring([hz(note), hz(note) * 2.01, hz(note) * 3.02], [5, 9, 14], .9, 2, .15), s + d, -15, .25)

    # 十一：钟摆走两下，被捏住。后面三秒什么都没有
    s = start['stop']
    m.hit('钟摆', tock(7), s, -4, -.1)
    m.hit('钟摆', tock(8), s + .5, -5, -.1)
    for d in (0, .5):
        m.hit('钟摆那一声里的脆', tick(False, 3), s + d, -5, -.1)
    m.hit('捏住', ring([820, 1330, 2050], [46, 60, 90], .22, 3, .35), s + 1.0, -10, -.1)

    # 十二：当、当
    s = start['bell']
    for d in (0.0, 2.0):
        m.hit('大钟', bell('D3', 5.5, 1.1), s + d, -4)
        m.hit('大钟的分量', boom(58, 1.3, 2), s + d, -11)
    m.hit('鸽子', wings(1.5, 4), s + .08, -9, -.15)

    # 十三：火车进站，越喷越慢；放汽；合上表盖
    s, t, gap = start['platform'], .05, .17
    while t < 2.9:
        m.hit('进站', steam(.34, 2.5, int(t * 50)), s + t, -7 - 2 * (gap < .25), .55 - .12 * t)
        t, gap = t + gap, gap * 1.13
    m.hit('放汽', band(noise(2.6, 14), 500, 7000) * np.exp(-np.arange(int(2.6 * SR)) / SR * 1.7), s + 3.0, -16, .3)
    ticking(s + 4.0, s + 6.0, -19)
    m.hit('合上表盖', click(1900, 5), s + 6.0, -3, -.15)
