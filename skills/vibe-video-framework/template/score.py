"""这部片子的声音：先写和弦，再写旋律，最后一样一样配音效。有现成的曲子就看 references/sound.md 开头那一段。"""
from kit.sound import *

CHORD = {'Am': ('A2', 'E3', 'A3', 'C4'), 'F': ('F2', 'C3', 'F3', 'A3'), 'C': ('C3', 'G3', 'C4', 'E4'), 'G': ('G2', 'D3', 'G3', 'B3')}
HARMONY = [(0, 'Am'), (1, 'F'), (2, 'C'), (3, 'G'), (4, 'Am')]                             # 第几小节，什么和弦
MELODY = [(.5, 'E5'), (1.5, 'C5'), (2.5, 'G5'), (3, 'D5'), (4, 'C5')]


def score(film):
    m, beat = Mix(film.seconds), film.bar / 4
    for bar, name in HARMONY:
        for i, k in enumerate((0, 1, 2, 3, 2, 3, 1, 2)):                                   # 左手：和弦拆开弹
            m.play(piano(CHORD[name][k], 1.8, .4), film.at(bar) + i * beat / 2, -9, pan=-.15)
        for i, note in enumerate(CHORD[name]):
            m.play(strings(note, film.bar, .4, .3), film.at(bar), -14, pan=-.4 + .25 * i)
    for bar, note in MELODY:
        m.play(piano(note, 2.6, .6), film.at(bar), -4, pan=.1)
    m.level([(0, -6), (1, 0), (film.seconds - 1.2, 0), (film.seconds, -40)])

    # 音效：谁动谁响，对准动的那一格
    m.hit('杯子放下', ring([1900, 3100, 4700], [40, 60, 90], .3), film.at(0) + .1, -12, .05)
    m.hit('门推开', boom(60, .9, 2), film.at(3), -7)
    m.hit('夜里的风', band(noise(3.2, 4), 200, 1100) * np.hanning(int(3.2 * SR)), film.at(3), -13)
    return m
