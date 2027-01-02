"""这部片子的声音。曲子让 tune 自己编：悬、暖、燃、静 挑一种，peak 写最要紧的那一镜从第几小节开始。用户给了曲子，看 guide/references/sound.md 开头那一段。"""
from kit.sound import *
from kit.tune import drum, tune


def score(film):
    m, at = tune(film, '悬', peak=3), film.at                                              # 占位的曲子：换 mood、peak；不喜欢旋律就换 seed=

    # 音效：谁动谁响，对准动的那一格。at(第几小节) 是第几秒
    for i in range(6):
        m.hit('街上的脚步', boom(90, .3, i), at(0) + .2 + i * .46, -17)
    m.hit('人群', band(noise(3.0, 2), 250, 1400) * np.hanning(int(3.0 * SR)), at(1.5), -15)
    for i in range(12):
        m.hit('一盏盏亮起来', ring([1500 + 110 * i, 3100], [50, 80], .15), at(3) + .06 + i * .1, -16, -.6 + .1 * i)
    m.hit('夜里的风', band(noise(2.0, 4), 200, 1100) * np.hanning(int(2.0 * SR)), at(4), -13)
    return m
