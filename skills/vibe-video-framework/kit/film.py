"""小节表：一部片子的骨架。每一行是一句话、一个画面、走几小节。配乐、画面、字幕都照它对时间。

    FILM = Film('有两个中午的一天', bpm=120, pace='适中', rows=[
        Row(0, 1.5, 'watch', '1853 年，一块怀表慢了两分钟', hot='慢了两分钟', tag='罗得岛 · 1853.8.12'),
        …
    ])

相邻两行写同一个镜头名，就是一个镜头里换两句字幕：t 接着走，不重新开始。
"""
import re
from dataclasses import dataclass

from .skin import PLAIN, Skin, wear
from .text import fits
from .tools import Mistake

# 快慢是口味，挑一档，或者自己写两个数：(字幕一秒读几个字, 换了画面眼睛先花几秒看明白)
PACES = {'快': (9, .3), '适中': (7.5, .4), '慢': (6, .6)}
ALSO = {'fast': '快', 'medium': '适中', 'slow': '慢'}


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
    def __init__(self, title, bpm, rows, beats=4, fps=30, pace='适中', skin=None):
        self.title, self.bpm, self.fps, self.rows = title, bpm, fps, rows
        self.skin = wear(skin)                            # 字和后期的样子。用户有自己的画风才写，见 kit/skin.py
        self.bar = 60 / bpm * beats
        for a, b in zip(rows, rows[1:]):
            if abs(a.end - b.start) > 1e-6:
                raise Mistake(f'小节没接上：{a.shot} 到 {a.end}，{b.shot} 从 {b.start} 起')
        pace = ALSO.get(pace, pace) if isinstance(pace, str) else pace
        try:
            self.read, self.settle = map(float, PACES[pace] if isinstance(pace, str) else pace)
            assert self.read > 0 <= self.settle
        except (KeyError, TypeError, ValueError, AssertionError):
            raise Mistake(f'pace={pace!r} 看不懂。写 {"、".join(PACES)} 里的一个，或者自己写两个数：pace=(一秒读几个字, 换画面先看几秒)，像 (8, .3)') from None
        self.pace_name = f'{pace if isinstance(pace, str) else "自己定的"}（一秒读 {self.read:g} 个字，换了画面先看 {self.settle:g} 秒）'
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

    def need(self, r):
        """这一行有几秒，照选的快慢算，看明白加上读完要几秒。"""
        look = 4 * self.settle if r.kind == 'title' else self.settle + _count(r.text) / self.read
        return (r.end - r.start) * self.bar, look + r.busy

    def table(self):
        """一行一行看够不够读。返回（一定要改的, 照选的快慢算来不及读的）。"""
        wrong, late = [], []
        print(f'《{self.title}》 {self.bpm} 拍/分，一小节 {self.bar:.2f} 秒，全长 {self.seconds:.1f} 秒。快慢：{self.pace_name}')
        for i, r in enumerate(self.rows):
            T, need = self.need(r)
            mark = ''
            if T < need - .05:
                mark += f'  ← 差 {need - T:.1f} 秒'
                late.append(r.shot)
            if _count(r.text) > 18:
                mark += '  ← 太长，拆成两句好读'
            if r.kind == 'line' and not fits(r.text):
                mark += '  ← 一行放不下，改短，或者在中间加个逗号'
                wrong.append(r.shot)
            print(f'{i + 1:3d} {r.start:6.2f}–{r.end:<6.2f}{T:5.1f} 秒 {r.shot:14s}{r.text}{mark}')
        words = sum(_count(r.text) for r in self.rows)
        print(f'每分钟 {words / self.seconds * 60:.0f} 字（快的短视频在 290–390 之间；画面里事情多就该慢）')
        return wrong, late

    def crowded(self, drawn=()):
        """从头到尾都是人，就提几句：那样画出来，张张是同一个人换个地方站着。只提醒，不拦。drawn 是代码里画了人的那几镜。"""
        out = []
        said = [i for i, r in enumerate(self.rows, 1) if r.kind == 'line' and r.text]
        him = [i for i in said if re.match(r'(.{1,8}[，、\s])?[他她我]', self.rows[i - 1].text)]
        if len(said) > 5 and len(him) > len(said) * .4:
            out.append(f'{len(said)} 句里有 {len(him)} 句从“他”说起，照着画就张张是他。改几句，从那样东西、那个数、那个地方、别人说起')
        near = [any(re.search('[他她]|主角', r.plan) for r in rows) or name in drawn for name, *_, rows in self.shots]
        near = [yes and not any(re.search('特写|只有.{0,4}手|背影|背对|远处|剪影|小小', r.plan) for r in s[3]) for yes, s in zip(near, self.shots)]
        if len(near) > 5 and sum(near) > len(near) * .6:
            out.append(f'{len(near)} 个镜头里有 {sum(near)} 个画的是人。三镜里最多一镜是人的近景，别的换成他的东西、手、数字、那个地方、一个大场面')
        for some in _runs(list(zip(near, self.shots)), lambda x: x[0]):
            if len(some) > 3 and len(near) > 5:
                out.append(f'{some[0][1][0]} 到 {some[-1][1][0]}，连着 {len(some)} 镜都是人，中间换掉一两镜')
        return out + ['怎么换，看说明 story.md 里的“同一段话，两种配法”。有意一直拍人的，不用管'] * bool(out)

    def pace(self):
        """整条片子的松紧。快慢没有对错，这里只摆出来，改不改自己定。"""
        rows = [(i + 1, r, *self.need(r)) for i, r in enumerate(self.rows)]
        print(f'《{self.title}》 全长 {self.seconds:.1f} 秒。快慢：{self.pace_name}')
        print('█ 看明白、读完要花的　░ 余下的　! 不够的　~ 画面里还有别的要看，或者有大的推拉')
        for i, r, T, need in rows:
            full, all_ = round(min(need, T) / .2), round(T / .2)
            bar = '█' * full + '░' * (all_ - full) + '!' * round(max(0, need - T) / .2)
            print(f'{i:3d} {"~" if r.busy else " "} {T:4.1f} 秒 {bar}  {r.text}')
        room = {i: T - need for i, _, T, need in rows}
        said = [(i, r) for i, r, *_ in rows if r.kind == 'line' and r.text]
        order = [i for i, _ in sorted(said, key=lambda x: room[x[0]])]
        show = lambda some: '、'.join(f'第 {i} 句（{"余" if room[i] >= 0 else "差"} {abs(room[i]):.1f} 秒）' for i in some)
        if len(order) > 5:
            print(f'最紧的三句：{show(order[:3])}。嫌快，先只放长这几句，别的不动')
            print(f'最松的三句：{show(order[:-4:-1])}。嫌拖，先从这几句收')
        print(f'嫌整条都快、都慢，改 bpm：{self.bpm} 改成 {round(self.bpm * 1.05)}，画面、字幕、配乐一起快 5%，对好的点不会乱（用现成曲子的，曲子也要跟着变速）')
        worth = list(self._worth(rows, room))
        if worth:
            print('下面几处可以看一眼，有意这么排的不用管：')
        for s in worth:
            print('  看  ' + s)

    def _worth(self, rows, room):
        """值得看一眼的地方。都是提醒，不拦着。"""
        runs = lambda ok, n: [(g[0][0], g[-1][0]) for g in _runs(rows, ok) if len(g) >= n]
        for a, b in runs(lambda x: x[1].text and room[x[0]] < .35, 3):
            yield f'第 {a}–{b} 句连着都刚够读，看的人会一直在赶。中间放一个静的、字少的，或者给其中一句多半小节'
        for a, b in runs(lambda x: x[1].busy, 4):
            yield f'第 {a}–{b} 句画面都在动，眼睛没得歇。中间放一个静的'
        for a, b in runs(lambda x: x[2] < 1.5, 5):
            yield f'第 {a}–{b} 句每个画面都不到一秒半，连着切容易花'
        for x, y in list(zip(rows, rows[1:])) + list(zip(rows[1:], rows)):
            if x[1].busy and not y[1].busy and y[1].kind == 'line' and room[x[0]] + .6 < room[y[0]]:
                yield f'第 {x[0]} 句画面在动，反倒比旁边静的第 {y[0]} 句紧 {room[y[0]] - room[x[0]]:.1f} 秒，匀一点过来'
        same = _runs(list(zip(rows, rows[1:])), lambda p: abs(p[0][2] - p[1][2]) < .05)
        for a, b in [(g[0][0][0], g[-1][1][0]) for g in same if len(g) >= 7]:
            yield f'第 {a}–{b} 句一样长。跟着曲子走就该这样；要是觉得平，要紧的那句给长一点，过场的给短一点'
        name, a, b, _ = self.shots[0]
        if (b - a) / self.fps > 4.6:
            yield f'开头第一个画面停了 {(b - a) / self.fps:.1f} 秒。想让开头快一点，把第一句写短，或者中间换一个画面'
        for i, r, T, _ in rows:
            if r.kind == 'title' and T > 4.2:
                yield f'片名停了 {T:.1f} 秒，认清楚大约只要 {4 * self.settle:.1f} 秒'
        if len(rows) > 7 and not any(r.busy for _, r, *_ in rows):
            yield '没有一行写了 busy。画面里另外有东西要看、有大的推拉，就写上，这里才算得准'


def _count(s):
    """几个字要读。标点不算，英文字母两个算一个。"""
    return sum(.5 if ch.isascii() and ch.isalpha() else ch.isalnum() for ch in s)


def _runs(some, ok):
    """连着都合条件的，一段一段。"""
    out = [[]]
    for x in some:
        if ok(x):
            out[-1].append(x)
        elif out[-1]:
            out.append([])
    return [g for g in out if g]
