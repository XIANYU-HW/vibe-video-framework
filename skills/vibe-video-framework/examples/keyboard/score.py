"""曲子用 tune 自己编，高潮落在“十万台”那一镜。音效一样一样对着画面上动的那一下。"""
from kit.sound import *
from kit.tune import drum, tune


def score(film):
    m, at = tune(film, '悬', peak=13, seed=4), film.at
    for i in range(10):
        m.hit('琴键', piano(('C5', 'D5', 'E5', 'G5', 'A5')[i * 3 % 5], .8, .7), at(0) + .15 + i * .29, -15, .2 * (-1) ** i)
    for i in range(13):
        m.hit('键亮了', ring([2100 + 90 * i, 3900], [70, 90], .12), at(1.5) + .06 + i * .125, -17, -.6 + .1 * i)
    m.hit('风卷起来', rush(2.0, 200, 3800), at(4), -8)
    for i in range(26):
        m.hit('落回去', click(1400 + 40 * i, i), at(4) + 1.45 + i * .056, -14)
    m.hit('厂房里的脚步', sum(np.pad(boom(90, .3, i), (int(i * .46 * SR), int((6 - i) * .46 * SR)))[:int(3 * SR)] for i in range(6)), at(5.5), -7)
    m.hit('门铃', ring([1760, 2637, 3520], [5, 6, 9], 1.2), at(7) + .1, -15)
    hit = at(8.5) + (at(10) - at(8.5)) * .42
    m.hit('铅字杆相撞', ring([620, 1480, 2900, 4700], [9, 14, 22, 40], 1.1, 2, 1.0), hit, -4)
    m.hit('撞的闷响', boom(64, 1.0, 3), hit, -7)
    for i, c in enumerate('..-..-.-..-.'):
        m.hit('电报', ring([820, 1640], [3, 9], .09 if c == '.' else .24), at(10) + .1 + i * .22, -9, .4)
    for i in range(7):
        m.hit('两边在喊', band(noise(.34, i), 300, 1500) * np.hanning(int(.34 * SR)), at(11.5) + i * .42, -7, .6 * (-1) ** i)
    for i in range(26):
        m.hit('打字', click(1700 + 300 * (i % 5), i), at(13) + .1 + i * .11 + .02 * (i % 3), -1, .7 * ((i * 7 % 5) / 2 - 1))
    m.hit('厂房挤到一起', boom(48, 1.6, 4), at(14.5) + (at(16) - at(14.5)) * .55, -6)
    for i in range(3):
        m.hit('冲床', boom(70, .6, 5 + i) + .5 * np.pad(ring([540, 1270, 2600], [16, 24, 40], .5, i, 1), (0, int(.1 * SR)))[:int(.6 * SR)], at(16) + (i + .30) * film.bar / 3, -5)
    for i in range(8):
        m.hit('粉笔', band(noise(.10, i), 1800, 7000) * np.hanning(int(.10 * SR)), at(17) + .1 + i * .26, -7)
    m.hit('灯灭了', click(700, 8), at(18.5) - .05, 5)
    for i in range(4):
        m.hit('指尖亮了', ring([1320 + 220 * i, 2640], [6, 9], .8), at(19.5) + .31 + i * .16, -14)
        m.hit('换一代机器', drum('tom', i) + .4 * np.pad(click(1100, i), (0, int(.77 * SR)))[:int(.9 * SR)], at(21) + i * film.bar / 2, 0)
    for i in range(5):
        m.hit('屏幕上打字', click(2600, i), at(23) + .3 + i * .3, -14)
    for i in range(13):
        m.hit('窗亮了', ring([1500 + 120 * i, 3100], [50, 80], .15), at(24.5) + .08 + i * .09, -9)
    return m
