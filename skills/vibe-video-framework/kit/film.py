"""小节表：一部片子的骨架。每一行是一句话、一个画面、走几小节。配乐、画面、字幕都照它对时间。

    FILM = Film('有两个中午的一天', bpm=120, rows=[
        Row(0, 1.5, 'watch', '1853 年，一块怀表慢了两分钟', hot='慢了两分钟', tag='罗得岛 · 1853.8.12'),
        …
    ])

相邻两行写同一个镜头名，就是一个镜头里换两句字幕：t 接着走，不重新开始。
"""
from dataclasses import dataclass

READ = 7.5          # 字幕一秒读几个字
SETTLE = .4         # 换了画面，眼睛先花多久看明白


@dataclass
class Row:
    start: float                # 从第几小节开始
    end: float                  # 到第几小节
    shot: str                   # 哪个镜头：shots.py 里的 shot_名字(t, T)
    text: str = ''              # 字幕
    hot: str = ''               # 字幕里变成暖金色的几个字，一句最多一处
    tag: str = ''               # 右上角的小牌：哪里、哪一年
    kind: str = 'line'          # line 字幕、title 片名、quote 金句
    sub: str = ''               # 片名底下的小字，金句的出处
    plan: str = ''              # 这一镜画什么：看见什么、光从哪来、什么在动。故事小样上会写出来
    busy: float = 0.0           # 画面里另外要看的东西多就加：多一样东西加 .5，一次大的推拉加 .3
    fade: tuple = (0.0, 0.0)    # 从黑里出来几秒、最后暗下去几秒。平时都是硬切


class Film:
    def __init__(self, title, bpm, rows, beats=4, fps=30):
        self.title, self.bpm, self.fps, self.rows = title, bpm, fps, rows
        self.bar = 60 / bpm * beats
        for a, b in zip(rows, rows[1:]):
            if abs(a.end - b.start) > 1e-6:
                raise ValueError(f'小节没接上：{a.shot} 到 {a.end}，{b.shot} 从 {b.start} 起')
        self.frames = round(rows[-1].end * self.bar * fps)
        self.seconds = self.frames / fps
        self.shots = []                                   # [(镜头名, 起始格, 结束格, [行…])]，同名的连在一起
        for r in rows:
            f0, f1 = round(r.start * self.bar * fps), round(r.end * self.bar * fps)
            if self.shots and self.shots[-1][0] == r.shot:
                name, a, _, some = self.shots[-1]
                self.shots[-1] = (name, a, f1, some + [r])
            else:
                self.shots.append((r.shot, f0, f1, [r]))

    def at(self, bar):
        """第几小节是第几秒。"""
        return bar * self.bar

    def row_at(self, f):
        """第 f 格是哪一行，在这一行里走了几秒，这一行一共几秒。"""
        t = f / self.fps
        for r in self.rows:
            if t < r.end * self.bar - 1e-6 or r is self.rows[-1]:
                return r, t - r.start * self.bar, (r.end - r.start) * self.bar

    def table(self):
        """一行一行看够不够读。返回要改的行。"""
        short, words = [], 0
        print(f'《{self.title}》 {self.bpm} 拍/分，一小节 {self.bar:.2f} 秒，全长 {self.seconds:.1f} 秒')
        for i, r in enumerate(self.rows):
            n = sum(ch.isalnum() for ch in r.text)
            T, need = (r.end - r.start) * self.bar, (SETTLE + n / READ if r.kind != 'title' else 1.6) + r.busy
            words += n
            mark = '' if T >= need - .05 else f'  ← 差 {need - T:.1f} 秒'
            if n > 18:
                mark += '  ← 太长，拆成两句'
            if mark:
                short.append(r.shot)
            print(f'{i + 1:3d} {r.start:6.2f}–{r.end:<6.2f}{T:5.1f} 秒 {r.shot:14s}{r.text}{mark}')
        print(f'每分钟 {words / self.seconds * 60:.0f} 字（快的短视频在 290–390 之间；画面里事情多就该慢）')
        return short
