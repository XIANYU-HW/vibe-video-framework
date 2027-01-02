"""搭景件：几行就能搭出一个有纵深、有人、在动的大场面。画面简陋，多半是因为从白纸画起；从这里拼起，再画只有这个故事才有的那一样。

    def shot_warehouse(t, T):                                              # 仓库里货越堆越高，他一个人往里走
        st = Stage(sway(t, .004), look=NIGHT)
        r = Room(wide=10, high=5, deep=40, go=1.1 * t)                     # 一个四十米深的地方，镜头一秒往里走一米一
        st.live(lambda pen: r.shell(pen, floor='#4a3c30', wall='#39424a', roof='#15191d'))
        st.live(lambda pen: r.each(pen, 'left', 2.2, lambda pen, i, w, h: shelf(pen, w, h, i)))
        st.live(lambda pen: r.each(pen, 'right', 2.2, lambda pen, i, w, h: shelf(pen, w, h, i + 50)))
        st.live(lambda pen: r.lamps(pen, every=6))
        st.live(lambda pen: crowd(pen, t, [r.stand(0, 9 + 1.1 * t)], walk=1))
        st.over(lambda pen: flying(pen, t, 'dust'))
        return st

一个地方：Room 有纵深的屋子、街、走廊，city 一座城，wet 会反光的湿地。一群人：crowd 站着的、走着的、举手的，audience 台下的后脑勺。
一样东西变很多：field 一大片排到天边，其中一个不一样；flying 满天飞的纸、钱、雪、火星；burst 炸开。
看得见的字和数：screen 屏幕、sign 灯牌、writing 一笔一笔写出来、roll 滚动的数字、graph 爬上去掉下来的线。
换一只眼睛看：lens 透过镜片、孔、舷窗看，cast 墙上比人大的影子。镜头：sway 手持的微晃，shake 震一下。
"""
import contextlib
import math

import numpy as np
import skia

from .draw import H, W, blob, box, clamp, dim, ease, lerp, lin, mix, noise, oval, poly, rad, smooth, text_path, text_width
from .figure import Person
from .hand import FLAT, OPEN, REST
from .light import glow, pool, silhouette
from .stage import keep

MID = H * (.46 if W > H else .43)                       # 平视的时候，地平线在画面多高


def _cam(*some):
    """几样镜头的动作加在一起。"""
    return sum(s[0] for s in some), sum(s[1] for s in some), math.prod(s[2] for s in some)


def sway(t, zoom=0.0, much=5.0, x=0.0, y=0.0):
    """手里拿着机器那种极轻的晃，再加匀速的推（zoom 是一秒推几成，.01 上下）和横移（x、y 是一秒几像素）。Stage(sway(t, .01))。"""
    return (x * t + much * noise(t * .5, 1), y * t + much * .6 * noise(t * .45, 2), 1 + .012 + zoom * t)


def shake(cam, t, at, much=22.0, last=.5):
    """第 at 秒砸了一下，镜头跟着一震，很快停住。cam 是原来的镜头：Stage(shake(sway(t), t, 1.2))。"""
    u = (t - at) / last
    k = much * (1 - u) ** 2 if 0 <= u < 1 else 0.0
    return _cam(cam, (k * math.sin(t * 71), k * .7 * math.sin(t * 93 + 1), 1 + k * .0006))


# ---------- 一个有纵深的地方 ----------

class Room:
    """一个方方正正往里收的地方：走廊、车间、仓库、街、教室、剧场。单位是米，人 1.7 米，所以里头什么都不会大小不对。

    wide 宽，high 高，deep 深，eye 镜头离地多高（1.5 平视，.6 贴着地，4 从上往下）。go 镜头往里走了几米，x 往右挪了几米。
    lens 大是长焦（压扁），小是广角（夸张）。四个面都能在上面照平常那样画，一米是 100：

        with r.on(pen, 'left') as (w, h): …        # left right floor roof end。左上角 (0, 0)
        r.each(pen, 'left', 2.5, 画一格)           # 沿着墙每 2.5 米画一格：画一格(pen, 第几格, 宽, 高)
        x, y, tall = r.stand(1.2, 8)               # 往右 1.2 米、往里 8 米的地方站个人：脚在哪，多高
    """

    def __init__(self, wide=8.0, high=3.6, deep=30.0, eye=1.5, go=0.0, x=0.0, lens=.62, mid=None):
        self.wide, self.high, self.deep, self.eye, self.go, self.x = wide, high, deep, eye, go, x
        self.f, self.mid = lens * max(W, H * .9), MID if mid is None else mid

    def p(self, x, y, z):
        """屋里的一点落在画面上哪儿：x 往右（0 是正中），y 离地，z 往里。还回 (横, 竖, 一米是几像素)。"""
        k = self.f / max(z - self.go, .05)
        return W / 2 + (x - self.x) * k, self.mid + (self.eye - y) * k, k

    def stand(self, x, z, tall=1.7):
        px, py, k = self.p(x, 0, z)
        return px, py, tall * k

    def _plane(self, side):
        """这一面的左上角在哪，横着、竖着各朝哪边，多宽多高。"""
        w, h, d = self.wide / 2, self.high, self.deep
        return dict(left=((-w, h, 0), (0, 0, 1), (0, -1, 0), d, h), right=((w, h, d), (0, 0, -1), (0, -1, 0), d, h), end=((-w, h, d), (1, 0, 0), (0, -1, 0), 2 * w, h),
                    floor=((-w, 0, d), (1, 0, 0), (0, 0, -1), 2 * w, d), roof=((-w, h, d), (1, 0, 0), (0, 0, -1), 2 * w, d))[side]

    @contextlib.contextmanager
    def on(self, pen, side):
        """在一面墙、地、顶上画，平着画，它自己斜过去。坐标一米是 100。"""
        o, u, v, w, h = self._plane(side)
        row = lambda f: [f(u) / 100, f(v) / 100, 0]
        zx, zy, _ = row(lambda q: q[2])
        zo = o[2] - self.go
        xx, xy, _ = row(lambda q: q[0])
        yx, yy, _ = row(lambda q: q[1])
        cx, cy, f = W / 2, self.mid, self.f
        m = skia.Matrix.MakeAll(f * xx + cx * zx, f * xy + cx * zy, f * (o[0] - self.x) + cx * zo,
                                -f * yx + cy * zx, -f * yy + cy * zy, -f * (o[1] - self.eye) + cy * zo, zx, zy, zo)
        pen.c.save()
        pen.c.concat(m)
        near = (self.go + .25) * 100                                     # 镜头身后的不画
        W100, H100 = w * 100, h * 100
        see = dict(left=(near, 0, W100, H100), right=(0, 0, W100 - near, H100), end=(0, 0, W100, H100)).get(side, (0, 0, W100, H100 - near))
        pen.c.clipRect(skia.Rect.MakeLTRB(*see), skia.ClipOp.kIntersect, True)
        try:
            yield W100, H100
        finally:
            pen.c.restore()

    def each(self, pen, side, step, draw, high=None):
        """沿着左墙、右墙一格一格排过去：货架、机器、窗、店面、柜子。从远到近画，近的盖住远的。"""
        n = int(self.deep / step)
        with self.on(pen, side) as (w, h):
            for i in range(n - 1, -1, -1):
                if (i + 1) * step < self.go + .25:
                    break
                x = i * step * 100 if side == 'left' else w - (i + 1) * step * 100
                with pen.at(x, 0):
                    draw(pen, i, step * 100, h)

    def shell(self, pen, floor='#5a4636', wall='#3c4650', roof='#171b20', end=None, glow_end='', lines=2.0, time='', t=0.0):
        """先把这个地方立起来：地、两面墙、顶、尽头。越往里越融进暗里，地上有一道一道的缝。

        露天的街写 time='夜'（黄昏、清晨、白天、阴），顶上和尽头就是天和远处的城，不盖顶。
        """
        far = mix(wall, '#0b0e12', .45)
        pen.fill(box(-200, -200, W + 400, H + 400), '#0b0e12')
        if time:
            sky(pen, t, time, line=self.mid + 2)
            city(pen, t, time, line=self.mid + 4, tall=.42, lit=.5)
        for side, c, k in (('roof', roof, .8), ('left', wall, .78), ('right', wall, .94), ('floor', floor, 1.0))[bool(time):]:
            with self.on(pen, side) as (w, h):
                flat = side in ('floor', 'roof')
                a, b = ((0, 0), (0, h)) if flat else ((w, 0), (0, 0)) if side == 'left' else ((0, 0), (w, 0))
                pen.fill(box(0, 0, w, h), lin(a, b, [(0, mix(far, dim(c, k), .25)), (.45, dim(c, k * .8)), (1, dim(c, k))]))
                if flat:
                    for i in range(int(self.deep / lines) + 1):
                        pen.fill(box(0, h - i * lines * 100, w, 3), '#000000', .35)
                    for i in range(1, int(self.wide / lines) + 1):
                        pen.fill(box(i * lines * 100, 0, 3, h), '#000000', .22)
                else:
                    pen.fill(box(0, 0, w, h), lin((0, 0), (0, h), [(0, '#000000', .45), (.35, '#000000', 0), (.86, '#000000', 0), (1, '#000000', .42)]))
        if not time:
            with self.on(pen, 'end') as (w, h):
                pen.fill(box(0, 0, w, h), end or far)
        if glow_end:
            x, y, k = self.p(0, self.high * .5, self.deep)
            glow(pen, x, y, max(260, self.wide * k * 1.5), glow_end, .8)

    def lamps(self, pen, every=5.0, color='#ffe0a8', x=0.0, wide=1.2, on=None):
        """顶上一排灯，一盏盏往里排，每盏在地上照出一摊。on(i) 说第几盏亮几成，可以一盏一盏亮过去。"""
        for i in range(int(self.deep / every), -1, -1):
            z = (i + .6) * every
            a = clamp(on(i)) if on else 1.0
            if z < self.go + .6 or a <= 0:
                continue
            (px, py, k), (_, gy, _) = self.p(x, self.high - .06, z), self.p(x, 0, z)
            fade = clamp(1.25 - (z - self.go) / self.deep, .25, 1) * a
            pool(pen, px, gy, 2.6 * k, .62 * k * self.eye / 1.5, color, .42 * fade)
            pen.fill(box(px - wide * k / 2, py - .035 * k, wide * k, .09 * k, .04 * k), mix('#3a3a38', color, a), .95)
            glow(pen, px, py, 1.5 * k, color, .5 * fade, .8 * k)

    def haze(self, pen, color='#8fa3b0', a=.35):
        """远处浮着的一层雾气，纵深立刻出来。"""
        pen.fill(box(0, 0, W, H), rad((W / 2, self.mid), W * .5, [(0, color, a), (.35, color, a * .5), (1, color, 0)]))


def shelf(pen, w, h, i=0, goods=('#a97b4a', '#8d6238', '#c39a63', '#6d7f86', '#9a5b45'), levels=4):
    """Room.each 用的一格：货架，几层箱子，高矮不一。"""
    rs = np.random.RandomState(i * 7 + 3)
    top = h * .10
    pen.fill(box(0, top, w, h - top), '#0c0f12', .72)
    gap = (h - top) / levels
    for r in range(levels):
        y, x = top + (r + 1) * gap, w * .05
        while x < w * .90:
            bw, bh = rs.uniform(.16, .30) * w, rs.uniform(.45, .84) * gap
            bw = min(bw, w * .96 - x)
            c = goods[rs.randint(len(goods))]
            pen.fill(box(x, y - 8 - bh, bw - 4, bh), lin((0, y - bh), (0, y), [(0, c), (1, dim(c, .55))]))
            pen.fill(box(x + bw * .42, y - 8 - bh, bw * .12, bh), '#e8cf9a', .28)
            x += bw
        pen.fill(box(0, y - 8, w, 9), lin((0, y - 8), (0, y), [(0, '#8d959a'), (1, '#2c3338')]))
    for x in (0, w - 7):
        pen.fill(box(x, top, 7, h - top), '#59636a')


def shopfront(pen, w, h, i=0, lit=.7, name='', colors=('#7a3b2c', '#2f5d57', '#8a6a2f', '#3a4c6e', '#6b3550')):
    """Room.each 用的一格：一间临街的铺子，亮着灯的橱窗、雨棚、楼上两排窗。把两排铺子一左一右排开，中间就是一条街。"""
    rs = np.random.RandomState(i * 13 + 5)
    c, on = colors[i % len(colors)], rs.rand() < lit
    ground = min(h * .42, 380)
    y = h - ground
    pen.fill(box(0, 0, w, h), lin((0, 0), (0, h), [(0, dim(c, .36)), (1, dim(c, .60))]))
    cols, rows = max(2, int(w / 130)), max(1, int(y / 190))
    for r in range(rows):
        for k in range(cols):
            x0, y0 = w * (k + .5) / cols - 34, 40 + r * (y - 40) / rows
            lit_ = rs.rand() < lit * .55
            pen.fill(box(x0 - 6, y0 - 6, 80, 122), dim(c, .9))
            pen.fill(box(x0, y0, 68, 110), lin((0, y0), (0, y0 + 110), [(0, '#ffdf9e'), (1, '#d9893f')]) if lit_ else '#141b22')
            pen.fill(box(x0 + 32, y0, 4, 110), dim(c, .5))
    warm = lin((0, y), (0, h), [(0, '#ffe6b0'), (.7, '#eda552'), (1, '#8a5426')]) if on else lin((0, y), (0, h), [(0, '#1c242c'), (1, '#0e1318')])
    pen.fill(box(w * .07, y + 74, w * .58, ground - 110), warm)
    pen.fill(box(w * .72, y + 74, w * .20, ground - 74), warm if on else '#12181d')
    if on:
        for k in range(4):                                               # 橱窗里摆着的东西
            bw = w * .09
            pen.fill(box(w * (.11 + .135 * k), h - 52 - rs.uniform(50, 130), bw, 140, 6), dim(colors[(i + k + 1) % len(colors)], .8), .9)
    for k in range(9):                                                   # 雨棚，一条深一条浅
        pen.fill(box(w * (.03 + .104 * k), y + 30, w * .104, 62), c if k % 2 else '#e6d8bb', .95 if on else .45)
    pen.fill(box(w * .03, y + 30, w * .94, 62), lin((0, y + 30), (0, y + 92), [(0, '#000000', 0), (1, '#000000', .45)]))
    if name:
        pen.text(name, w * .5, y + 16, 66, '#ffe2a6' if on else '#8d8878', 'serif', 900)
    pen.fill(box(0, 0, 8, h), '#000000', .5)


# ---------- 一座城、湿的地 ----------

TIMES = dict(夜=('#0a1220', '#1b2b3e', '#4a4f58', '#101a26', '#ffcf86'), 黄昏=('#2b3552', '#a5626a', '#f2a65e', '#33303f', '#ffd08a'),
             清晨=('#7f9db3', '#c9cdbd', '#f4dcae', '#64737c', '#ffe0a0'), 白天=('#5d8fb5', '#9cbfd0', '#e6e6d6', '#71818a', '#fff2cc'),
             阴=('#525c66', '#77828a', '#a2a8a6', '#454f56', '#ffdca0'))


def sky(pen, t=0.0, time='夜', line=None, stars=90, clouds=5):
    """天：夜、黄昏、清晨、白天、阴。line 是地平线。夜里有星，别的时候有云，云慢慢地走。"""
    a, b, c, *_ = TIMES[time]
    line = MID + H * .12 if line is None else line
    pen.fill(box(-200, -200, W + 400, H + 400), lin((0, 0), (0, line), [(0, a), (.62, b), (1, c)]))
    rs = np.random.RandomState(8)
    if time == '夜':
        for i in range(stars):
            x, y, r = rs.uniform(-60, W + 60), rs.uniform(0, 1) ** 1.5 * line * .85, rs.uniform(.7, 2.2)
            pen.fill(oval(x, y, r), '#e9f0ff', .35 + .45 * math.sin(t * rs.uniform(.6, 2) + i) ** 2)
    for i in range(clouds):
        x = (rs.uniform(0, W + 900) + t * rs.uniform(8, 20)) % (W + 900) - 450
        y, w = line * rs.uniform(.12, .68), rs.uniform(260, 520)
        hue = mix(b, '#ffffff', .05 if time == '夜' else .45)
        for k in range(6):
            dx = (k - 2.5) / 3
            pen.fill(oval(x + dx * w * .62, y - (1 - dx * dx) * w * .045, w * .25, w * .068 * (1.15 - .5 * abs(dx))), hue, .16 if time == '夜' else .30, blur=w * .035)


def city(pen, t=0.0, time='夜', line=None, lit=.45, seed=1, tall=1.0, layers=3, night_on=None):
    """地平线上的一座城，远近三层，窗亮着，隔一会儿有一扇亮起来、暗下去。不动的楼自己会存着，可以放心每格叫。

    night_on 是 0–1：窗跟着它一扇扇亮起来，配 ease(t / T) 就是天黑下来、满城亮灯。
    """
    *_, far, warm = TIMES[time]
    line = MID + H * .12 if line is None else line

    def plan():
        rs, out = np.random.RandomState(seed), []
        for k in range(layers):
            near, x, some = (k + 1) / layers, -120.0, []
            while x < W + 120:
                w = rs.uniform(70, 170) * (.55 + .6 * near)
                h = H * rs.uniform(.10, .34) * tall * (1.25 - .55 * near) * (1.5 if rs.rand() < .12 else 1)
                some.append((x, w, h, rs.randint(4), rs.randint(1 << 30)))
                x += w + rs.uniform(-4, 14)
            out.append((near, some))
        return out
    for near, some in keep(('城', seed, time, line, tall, layers), plan):
        body = mix(far, '#05080c', .22 + .45 * near)
        for x, w, h, top, s in some:
            y = line - h
            pen.fill(box(x, y, w, h + H), lin((0, y), (0, line + 30), [(0, body), (1, mix(body, far, .5))]))
            if top == 1:
                pen.fill(poly([(x + w * .2, y), (x + w * .5, y - w * .42), (x + w * .8, y)]), body)
            elif top == 2:
                pen.fill(box(x + w * .28, y - w * .20, w * .44, w * .22), body)
                pen.fill(box(x + w * .48, y - w * .62, 3, w * .45), body)
            pen.fill(box(x + w - 3, y, 3, h), warm, .07 + .10 * near)
            rs, step = np.random.RandomState(s), 15 + 9 * near
            cols, rows = int((w - 12) / step), int(min(h, H * .5) / (step * 1.35))
            on = rs.rand(rows, cols) if rows > 0 and cols > 0 else np.zeros((0, 0))
            want = lit * (1 if night_on is None else clamp(night_on * 1.05)) * (1 if time in ('夜', '黄昏') else .25)
            for r, c in zip(*np.nonzero(on < want)):
                flick = 1.0 if (r * 7 + c * 13 + s) % 29 else float(noise(t * .5, s % 97 + r) > -.1)
                pen.fill(box(x + 8 + c * step, y + 10 + r * step * 1.35, step * .50, step * .66), warm, (.35 + .5 * near) * flick * (.55 + .45 * (on[r, c] / max(want, 1e-3))))


def wet(pen, draw, y, a=.5, color='#0d1318', t=0.0):
    """会反光的湿地、水面：draw(pen) 是地平线以上画的那些，倒过来再画一遍，糊一点、碎一点。y 是水边。"""
    with pen.clip(box(-200, y, W + 400, H)):
        pen.fill(box(-200, y, W + 400, H), color)
        with pen.group(a, blur=5), pen.at(0, 2 * y, sx=1, sy=-1):
            draw(pen)
        rs = np.random.RandomState(4)
        for i in range(60):                                              # 横着的碎光，越近越粗
            u = rs.uniform(0, 1) ** 1.4
            q, k = y + 6 + u * (H - y), .5 + 3.2 * u
            x = rs.uniform(-100, W + 100) + 22 * math.sin(t * rs.uniform(.6, 1.4) + i)
            pen.brush([(x - 60 * k, q), (x, q + rs.uniform(-1, 1) * k), (x + 60 * k, q)], color if i % 3 else '#c9d6da', 1.5 * k, .42 if i % 3 else .10)
        pen.fill(box(-200, y, W + 400, H), lin((0, y), (0, H), [(0, '#000000', .0), (1, '#000000', .55)]))


# ---------- 一群人 ----------

LOOKS = (dict(outfit='coat', hat='bowler', girth=1.12), dict(outfit='jacket', hat='cap'), dict(outfit='coat', hair='#17120f', girth=1.0), dict(outfit='vest', hat='none', girth=1.16),
         dict(outfit='dress', head=dict(hair='long')), dict(outfit='jacket', hat='none', head=dict(hair='short'), girth=1.22), dict(outfit='dress', head=dict(hair='bun')), dict(outfit='jacket', hat='none', head=dict(hair='bob')))
POSES = ('stand', 'up', 'both', 'point', 'phone')
_folk = {}                                              # 画过的旁人，换了镜头也留着
WHITE, REED = '#e9e2d4', '#a88f5c'
EARLY = (dict(outfit='coat', hat='wide', ruff=WHITE, tie=None), dict(outfit='vest', hat='wide', ruff=WHITE, tie=None, girth=1.2), dict(outfit='dress', head=dict(hair='bun'), ruff=WHITE, tie=None), dict(outfit='coat', hat='wide', ruff=WHITE, tie=None, head=dict(beard='full'), girth=1.14),
         dict(outfit='vest', hat='none', ruff=WHITE, tie=None, head=dict(hair='bob')))
RURAL = (dict(outfit='vest', hat='wide', hat_color=REED, tie=None), dict(outfit='vest', hat='cone', hat_color=REED, tie=None), dict(outfit='dress', head=dict(hair='bun')), dict(outfit='vest', hat='none', tie=None, girth=1.0),
         dict(outfit='dress', hat='cone', hat_color=REED, head=dict(hair='long')), dict(outfit='jacket', hat='cap', tie=None))
NOW = (dict(outfit='jacket', hat='none'), dict(outfit='jacket', hat='none', girth=1.2), dict(outfit='jacket', hat='none', head=dict(hair='bob')), dict(outfit='jacket', hat='cap'), dict(outfit='jacket', hat='none', head=dict(hair='long'), girth=1.02), dict(outfit='coat', hat='none', girth=1.06))


WEAR = {'一百年前': LOOKS, '今天': NOW, '十七世纪': EARLY, '乡下': RURAL}            # crowd 的 wear=


def _one(i, pose, turn, lamp, face, looks, colors, step=None, size=300):
    """第 i 个旁人，这个姿势的一张图。存着，同样的只算一次。人画得素：旁人越素，主角越显。"""

    def make():
        o = dict(looks[i % len(looks)])
        c = colors[i % len(colors)]
        p = Person(**(dict(cloth=c, pants=dim(c, .62), hat_color=dim(c, .7), hair='#1d1713') | o))
        if step is not None:
            p.walk(step, 62)
            p.turn = turn
        else:
            p.stand(turn=turn, look=((i * 37) % 17 - 8, 0, 0))
        side = 'right' if i % 3 else 'left'
        sx = -1 if side == 'right' else 1
        if pose in ('up', 'both'):
            p.reach(side, (sx * 76, 200, 18), OPEN if i % 4 else FLAT, (0, 0, 1))             # 手心朝台上，五个指头张开。一攥拳，远看就是个小肉球
        if pose == 'both':
            p.reach('left' if side == 'right' else 'right', (-sx * 80, 190, 14), OPEN, (0, 0, 1))
        elif pose == 'point':
            p.reach(side, (sx * 30, 8, 108), FLAT)
        elif pose == 'phone':
            p.reach(side, (sx * 22, 34, 56), REST)
        return p.image(size, lamp, 2, face=face)
    key = (i, pose, turn, lamp, face, repr(looks), colors, step, size)
    if key not in _folk:
        if len(_folk) > 240:
            _folk.clear()
        _folk[key] = make()
    return _folk[key]


def crowd(pen, t, spots, pose='stand', turn=180, lamp=None, face=False, old=True, colors=('#3a4250', '#4a3f38', '#2f3c3f', '#50463a', '#3d3546'), walk=0.0, seed=0, busy=1.0, tone='#2c3440', wear=None):
    """一群人。spots 是每个人站哪：(横, 脚底竖, 多高)，用 Room.stand 算，或者 line_up、scatter 排。自己会分前后，会轻轻晃，不会整齐得像棋子。

    pose 是 stand up both point phone，写一串就轮着来；turn 是朝哪：180 背对我们，90 朝右，-90 朝左，0 朝我们，也可以写函数 turn(横)。
    walk 是一秒走几圈（.9 正常走，人往哪走由 spots 里的横说了算）。旁人不画五官，要画写 face=True。
    wear 是哪个年代的打扮：'一百年前'（不写就是它）、'今天'、'十七世纪'（高筒宽檐帽、大白领子）、'乡下'（草帽、斗笠、粗布衣裳）。别的年代自己写一串，
    一样人一个 dict，里头是 Person 的那些参数：wear=(dict(outfit='coat', hat='top'), dict(outfit='dress', head=dict(hair='bun')))。old=False 就是 '今天'。
    tone 是这群人融进去的那个暗色，照画面的底色给：夜里偏蓝，灯下偏褐。
    """
    lamp = lamp or silhouette(dx=.5, dy=-.8, top=dim(tone, .82), bottom=dim(tone, .34), keep=.28, rim='#ffd9a0', ra=.75, rw=4)
    poses = (pose,) if isinstance(pose, str) else tuple(pose)
    if isinstance(wear, str) and wear not in WEAR:
        raise ValueError(f'wear 写 {"、".join(WEAR)} 里的一个，或者自己写一串 dict')
    looks = WEAR[wear] if isinstance(wear, str) else tuple(wear) if wear else LOOKS if old else NOW
    for i, (x, foot, tall) in sorted(enumerate(spots), key=lambda s: s[1][1]):
        if x < -tall or x > W + tall or tall < 6:
            continue
        j = i + seed
        who = (j * 5 + j // 11) % 12                                     # 一共十二个人，换着站，画一遍就够
        way = turn(x) if callable(turn) else turn + ((who * 53) % 41 - 20 if walk == 0 else 0)
        step = round(((t * walk + j * .37) % 1) * 12) / 12 % 1 if walk else None
        p = poses[who % len(poses)]
        size = 300 if tall < 340 else 640                                 # 站得近的画细一点，别拿小图放大
        m = _one(who, p, int(round(way / 20)) * 20, lamp, face, looks, colors, step, size)
        k = tall / size
        hop = (abs(math.sin(t * (4.2 + j % 3 * .5) + j)) * .035 * tall if p in ('up', 'both') else 0) * busy
        lean = (.9 * noise(t * .5, j) if not walk else 0) * busy
        pen.fill(oval(x, foot, tall * .17, tall * .030), '#000000', .45, blur=tall * .018)
        with pen.at(x, foot - hop, rot=lean, sx=k):
            pen.image(m['img'], m['left'], m['top'])


def line_up(n, x0, x1, foot, tall, seed=0, loose=.12):
    """从 x0 到 x1 排一队人，脚在 foot，高 tall，不那么齐。给 crowd 用。"""
    rs = np.random.RandomState(seed)
    gap = (x1 - x0) / max(n - 1, 1)
    return [(x0 + gap * i + rs.uniform(-1, 1) * gap * loose, foot + rs.uniform(-1, 1) * tall * loose * .25, tall * rs.uniform(.92, 1.06)) for i in range(n)]


def scatter(n=120, near=1.5, far=.60, line=None, seed=0, wide=(-.05, 1.05)):
    """一大片散开的人：near、far 是最近、最远的脚踩在画面几成高（near 过了 1，最前排就只露上半身）。平视，所以头顶都在地平线 line 上，越近越大。给 crowd 用。"""
    line = MID if line is None else line
    rs, out = np.random.RandomState(seed), []
    for i in range(n):
        v = 1 / lerp(1 / (near * H - line), 1 / max(far * H - line, 4), ((i + .5) / n) ** .8)        # 照真的远近匀，远处才不会空
        out.append((lerp(wide[0], wide[1], rs.rand()) * W, line + v, v * rs.uniform(.90, 1.08)))
    return out


def audience(pen, t, top=None, rows=4, color='#0c1118', rim='#ffcf8c', hands=0.0, phones=0.0, seed=2, sway_=1.0):
    """台下的后脑勺：压在画面底下，一排比一排近、大、暗。拿它当前景，台上哪怕只有一样东西，也是一个大场面。

    top 是最远那排的头顶在哪。hands 举着手的占几成，phones 举着手机的占几成。
    """
    top = H * .70 if top is None else top
    rs = np.random.RandomState(seed)
    for r in range(rows):
        u = (r + 1) / rows
        size, y = lerp(W * .016, W * .050, u ** 1.5), lerp(top + W * .016, H * 1.02, u ** 1.25)
        c, x = mix(color, '#2a3440', (1 - u) * .5), -size + rs.uniform(0, size)
        while x < W + size:
            i = rs.randint(1 << 20)
            k, dx, dy = rs.uniform(.9, 1.12), sway_ * size * .10 * noise(t * .6, i % 211), sway_ * size * .06 * noise(t * .8, i % 173)
            s, what = size * k, rs.rand()
            head = blob([(x + dx - s * .40, y + dy - s * .15), (x + dx - s * .36, y + dy - s * .75), (x + dx, y + dy - s * 1.02), (x + dx + s * .36, y + dy - s * .75), (x + dx + s * .40, y + dy - s * .15), (x + dx, y + dy + s * .25)])
            body = blob([(x + dx - s * .22, y + dy), (x + dx - s * .95, y + dy + s * .48), (x + dx - s * 1.08, y + s * 3, 0), (x + dx + s * 1.08, y + s * 3, 0), (x + dx + s * .95, y + dy + s * .48), (x + dx + s * .22, y + dy)])
            if what < hands + phones:
                hx, hy = x + dx + s * .74, y + dy - s * (1.5 + .16 * math.sin(t * 5 + i))
                pen.brush([(x + dx + s * .84, y + s * .9), (hx + s * .10, lerp(hy, y, .45)), (hx, hy)], c, s * .36)
                if what < phones:
                    pen.fill(box(hx - s * .22, hy - s * .72, s * .44, s * .80, s * .06), '#0a0d12')
                    pen.fill(box(hx - s * .18, hy - s * .67, s * .36, s * .68, s * .04), '#bfe0ff')
                    glow(pen, hx, hy - s * .35, s * 1.1, '#9fd0ff', .35)
                else:
                    pen.fill(oval(hx, hy - s * .14, s * .20, s * .27), c)
            pen.fill(body, c)
            pen.fill(head, c)
            pen.rim(head, rim, 0, -max(1.2, s * .035), blur=1.0, a=.75 * (1 - .55 * u))
            pen.rim(body, rim, 0, -max(1.0, s * .030), blur=1.2, a=.50 * (1 - .55 * u))
            x += size * rs.uniform(1.75, 2.35)


# ---------- 一样东西变很多 ----------

def field(pen, t, draw, cols=13, rows=9, room=None, hot=None, every=1.5, wave=None):
    """一大片一样的东西，整整齐齐排到天边，其中一个不一样。讲“很多很多”“几万个”“只有他”。

    draw(pen, 第几行, 第几列, 亮几成, 是不是那一个)：画一个，底座中心在 (0, 0)，一米是 100。hot=(行, 列) 是那一个，行 0 最近。
    wave(行, 列) 说它亮几成，写 smooth(t * 6 - 行 - 1, 0, 1) 就是从近到远一排排亮过去。room 是 Room，不写就是从高处看下去的一大片。
    """
    r = room or Room(wide=cols * every, high=20, deep=rows * every + 6, eye=3.4, mid=H * .30)
    for i in range(rows - 1, -1, -1):
        for j in range(cols):
            z = 3.2 + i * every
            if z < r.go + .8:
                continue
            x, y, k = r.p((j - (cols - 1) / 2) * every, 0, z)
            if -k < x < W + k:
                with pen.at(x, y, sx=k / 100):
                    draw(pen, i, j, 1.0 if wave is None else clamp(wave(i, j)), hot == (i, j))


SPEED = dict(paper=(70, 90), cash=(60, 120), snow=(18, 95), rain=(-60, 1900), confetti=(30, 190), ember=(26, -150), leaf=(90, 80), dust=(10, -7), petal=(70, 70))


def flying(pen, t, what='paper', n=None, area=None, color=None, seed=1, wind=1.0, speed=1.0):
    """满天飞的：paper 纸、cash 钞票、snow 雪、rain 雨、confetti 彩纸、ember 火星、leaf 叶子、petal 花瓣、dust 灰。

    每一片自己翻、自己飘，飞出去从另一边回来。最近的几片又大又虚，画面就有了前后。area 是 (x, y, 宽, 高)，不写就是满屏。
    color 写一个颜色，或者一串轮着来。要飞别的东西（花、键、信），照这里的走法自己画，别拿纸片凑数。
    """
    n = n or dict(rain=130, snow=110, dust=60, ember=70, confetti=90).get(what, 34)
    x0, y0, w, h = area or (-120, -160, W + 240, H + 320)
    vx, vy = SPEED[what]
    rs = np.random.RandomState(seed)
    hues = dict(paper=('#f3ecdc', '#d9cfba'), cash=('#9fb88c', '#7d9a70'), confetti=('#e2574c', '#f2b84b', '#5fa8a0', '#f3ecdc'), leaf=('#c9762e', '#a8502a', '#d9a441'), petal=('#f0b8c0', '#e59aa8'))
    some = color if isinstance(color, (list, tuple)) else None                # 写一串颜色，就轮着来
    for i in range(n):
        color = some[i % len(some)] if some else color
        z = rs.uniform(.35, 1) if i % 9 else rs.uniform(1.5, 2.3)          # 九片里有一片离镜头很近
        px, py, spin, lean, sz = rs.rand(), rs.rand(), rs.uniform(1.2, 3.4), rs.uniform(-40, 40), rs.uniform(.8, 1.2)
        x = x0 + (px * w + wind * vx * speed * t * z + 46 * z * math.sin(t * spin * .5 + i)) % w
        y = y0 + (py * h + vy * speed * t * z) % h
        soft = max(0, z - 1.3) * 7
        if what == 'rain':
            long = 46 * z
            pen.brush([(x, y), (x - wind * vx / vy * long * -1, y + long)], color or '#bcd0da', 1.5 * z, .22 + .2 * z, ends=(1, .2))
        elif what in ('snow', 'dust'):
            r = (3.4 if what == 'snow' else 1.8) * z * sz
            pen.fill(oval(x, y, r), color or ('#f4f7fa' if what == 'snow' else '#ffe9c4'), .75 if what == 'snow' else .30 + .25 * math.sin(t + i), blur=.5 + soft)
        elif what == 'ember':
            a = .5 + .5 * math.sin(t * 7 + i * 2)
            pen.fill(oval(x, y, 2.5 * z * sz), color or '#ffb04a', .5 + .5 * a, blur=.5)
            pen.fill(oval(x, y, 9 * z), '#ff7a2a', .20 * a, blur=6, mode='Screen')
        else:
            c = color or hues[what][i % len(hues[what])]
            bw, bh = dict(paper=(40, 54), cash=(64, 29), confetti=(11, 17), leaf=(24, 15), petal=(16, 12))[what]
            flip = math.cos(t * spin + i)                                     # 一面翻到另一面
            face = c if flip > 0 else dim(c, .72)
            with pen.at(x, y, rot=lean + 30 * math.sin(t * spin * .6 + i), sx=z * sz):
                shape = box(-bw / 2, -bh / 2 * abs(flip), bw, max(1.5, bh * abs(flip))) if what in ('paper', 'cash', 'confetti') else \
                    blob([(-bw / 2, 0, .1), (0, -bh / 2 * abs(flip) - .6), (bw / 2, 0, .1), (0, bh / 2 * abs(flip) + .6)])
                pen.fill(shape, face, .96, blur=soft)
                if what == 'paper' and abs(flip) > .35 and not soft:
                    for q in range(4):
                        pen.fill(box(-bw * .34, (-.28 + .17 * q) * bh * abs(flip), bw * (.68 if q < 3 else .4), 2), '#8a8272', .55)
                elif what == 'cash' and abs(flip) > .35 and not soft:
                    pen.line(box(-bw * .44, -bh * .36 * abs(flip), bw * .88, bh * .72 * abs(flip)), dim(c, .6), 1.5, .8)
                    pen.fill(oval(0, 0, bh * .24, bh * .24 * abs(flip)), dim(c, .6), .8)


def burst(pen, t, at, x, y, n=46, color=('#ffd27a', '#ff9a45', '#fff2cf'), far=420.0, last=1.3, smoke='#8b8378', seed=3):
    """第 at 秒在 (x, y) 炸开：一闪、碎片往外飞、往下掉、烟散开。爆、碎、撞、亏光、一下全没了。别的时候什么都不画。"""
    u = (t - at) / last
    if not 0 <= u < 1:
        return
    rs = np.random.RandomState(seed)
    o = 1 - (1 - u) ** 3
    if smoke:
        for i in range(14):
            a, r = rs.uniform(0, 2 * math.pi), rs.uniform(.15, .60) * far
            pen.fill(oval(x + math.cos(a) * r * o, y + math.sin(a) * r * o * .7 - 50 * u, 46 + 90 * o), smoke, .36 * (1 - u) ** 1.5, blur=26)
    for i in range(n):
        a, r, s = rs.uniform(0, 2 * math.pi), rs.uniform(.25, 1) * far, rs.uniform(4, 15)
        px, py = x + math.cos(a) * r * o, y + math.sin(a) * r * o * .8 + 300 * u * u
        with pen.at(px, py, rot=rs.uniform(0, 360) + 500 * u * rs.uniform(-1, 1)):
            pen.fill(poly([(-s, -s * .4), (s * .7, -s * .6), (s * .4, s * .7)]), color[i % len(color)], clamp(1.5 * (1 - u)))
    if u < .25:
        glow(pen, x, y, far * (.6 + 2.4 * u), '#fff2d0', .95 * (1 - u / .25))


# ---------- 看得见的字和数 ----------

def screen(pen, x, y, w, h, draw=None, kind='crt', color='#9fd0e8', on=1.0, t=0.0):
    """一块屏，中心在 (x, y)。draw(pen, w, h) 画里头的东西，左上角是 (0, 0)。kind：crt 老电视老电脑，flat 薄屏，phone 手机，board 大屏、广告牌。屏的光会照出来。"""
    l, top = x - w / 2, y - h / 2
    edge = dict(crt=.10, flat=.022, phone=.045, board=.03)[kind] * min(w, h) + (4 if kind != 'crt' else 10)
    r = dict(crt=.09, flat=.02, phone=.13, board=.01)[kind] * min(w, h)
    glow(pen, x, y, max(w, h) * 1.15, color, .42 * on, h * 1.1)
    shell = dict(crt='#b9ab8e', flat='#1a1d21', phone='#15181c', board='#262b31')[kind]
    pen.fill(box(l - edge + 8, top - edge + 12, w + 2 * edge, h + 2 * edge, r + edge), '#000000', .5, blur=16)
    pen.fill(box(l - edge, top - edge, w + 2 * edge, h + 2 * edge, r + edge * .8), lin((l, top - edge), (l, top + h + edge), [(0, mix(shell, '#ffffff', .18)), (.2, shell), (1, dim(shell, .45))]))
    glass = box(l, top, w, h, r)
    with pen.clip(glass):
        pen.fill(box(l, top, w, h), mix('#07090c', color, .16 * on))
        if on > 0:
            pen.c.save()
            pen.c.translate(l, top)
            if on < 1:
                with pen.group(on):
                    draw and draw(pen, w, h)
            else:
                draw and draw(pen, w, h)
            pen.c.restore()
        if kind == 'crt':
            for q in range(int(h / 6)):
                pen.fill(box(l, top + q * 6, w, 2), '#000000', .20)
            pen.fill(box(l, top + (t * 90) % (h + 80) - 80, w, 70), '#ffffff', .035)
            pen.fill(box(l, top, w, h), rad((x, y), max(w, h) * .62, [(0, '#000000', 0), (.7, '#000000', .05), (1, '#000000', .55)]))
        pen.fill(poly([(l + w * .60, top), (l + w * .92, top), (l + w * .42, top + h), (l + w * .10, top + h)]), '#ffffff', .035)
    pen.line(glass, '#000000', 3, .6)


def sign(pen, s, x, y, size=90, color='#ff5a4a', t=0.0, on=1.0, kind='neon', plate='#14181d'):
    """一块招牌，字的中心线在 (x, y)。neon 霓虹灯管，会滋滋闪一下；bulbs 一圈灯泡跑马灯；plain 搪瓷牌。on 是亮几成，0 就是灭了。"""
    w, h = text_width(s, size, 'sans', 900) + size * .9, size * 1.55
    if kind == 'neon':
        on *= 1.0 if noise(t * 2.3, 9) > -.62 else .45 + .4 * (noise(t * 30, 4) > 0)
    if plate:
        pen.fill(box(x - w / 2, y - h / 2, w, h, size * .12), lin((0, y - h / 2), (0, y + h / 2), [(0, mix(plate, '#ffffff', .12)), (1, dim(plate, .7))]))
        pen.line(box(x - w / 2, y - h / 2, w, h, size * .12), mix(plate, color, .35 * on), 3, .9)
    base = y + size * .36
    if kind == 'plain':
        pen.text(s, x, base, size, color, 'sans', 900)
        return
    path = text_path(s, x, base, size, 'sans', 800)
    glow(pen, x, y, w * .95, color, .55 * on, h * 1.5)
    pen.fill(path, mix('#2a2d31', color, .25 + .75 * on), 1)
    if on > .02:
        pen.fill(path, color, .85 * on, blur=size * .10, mode='Screen')
        pen.fill(path, '#ffffff', .62 * on, blur=size * .012)
    if kind == 'bulbs':
        n, m = max(4, int(w / (size * .34))), max(2, int(h / (size * .34)))
        ring = [(x - w / 2 + w * i / n, y - h / 2) for i in range(n)] + [(x + w / 2, y - h / 2 + h * i / m) for i in range(m)] \
            + [(x + w / 2 - w * i / n, y + h / 2) for i in range(n)] + [(x - w / 2, y + h / 2 - h * i / m) for i in range(m)]
        for i, (bx, by) in enumerate(ring):
            a = on * (1 if (i + int(t * 7)) % 3 else .25)
            pen.fill(oval(bx, by, size * .070), mix('#4a4238', '#ffe7a8', a))
            glow(pen, bx, by, size * .30, '#ffd27a', .5 * a)


def writing(pen, s, x, y, size, u, color='#f3efe2', kind='hand', weight=700, a=.94, anchor='start', rough=True):
    """字一个一个写出来，u 从 0 到 1。黑板上的粉笔字、纸上的笔迹、屏幕上打出来的字。(x, y) 是这一行的左边和底线。还回笔尖现在在哪，好把手放上去。"""
    face = 'serif' if kind == 'hand' else kind
    x = x - text_width(s, size, face, weight) * dict(start=0, middle=.5, end=1)[anchor]
    done, tip = clamp(u) * len(s), (x, y)
    for i, ch in enumerate(s):
        v = clamp(done - i)
        w = text_width(ch, size, face, weight) if ch.strip() else size * .32
        if v > 0 and ch.strip():
            with pen.clip(box(x - 4, y - size * 1.1, (w + 8) * v, size * 1.5)):
                pen.text(ch, x, y + (size * .03 * noise(i * 1.7, 5) if rough else 0), size, color, face, weight, 'start', a=a)
            tip = (x + w * v, y - size * (.35 + .3 * math.sin(v * 9)))
        x += w
    return tip


def roll(pen, value, x, y, size, color='#ffe2a0', digits=None, unit='', before='', kind='mono', weight=900):
    """滚动的数字，像里程表：value 一变，每一位自己往上滚。配 lerp(3, 8600, ease(t / 1.6))。中心在 (x, y)。"""
    value = max(0.0, float(value))
    n = digits or len(str(int(value)))
    w, h = text_width('0', size, kind, weight) * 1.06, size * 1.10
    commas = [k for k in range(1, n) if (n - k) % 3 == 0] if n > 4 else []
    lead, tail = (text_width(s, size * .62, 'sans', weight) if s else 0 for s in (before, unit))
    left = x - (n * w + len(commas) * w * .42 + lead + tail) / 2
    base = y + size * .36
    if before:
        pen.text(before, left, base, size * .62, color, 'sans', weight, 'start')
    q = left + lead
    for k in range(n):
        if k in commas:
            pen.text(',', q, base, size, color, kind, weight, 'start')
            q += w * .42
        place = 10 ** (n - 1 - k)
        d = value / place
        turn = d - math.floor(d)
        turn = smooth(turn, 1 - 1 / max(place, 1) * 1.0, 1) if place > 1 else turn        # 低一位快转满了，这一位才动
        with pen.clip(box(q - 2, y - h / 2, w + 4, h)):
            pen.text(str(int(d) % 10), q + w / 2, base - h * turn, size, color, kind, weight)
            if turn > 0:
                pen.text(str((int(d) + 1) % 10), q + w / 2, base + h * (1 - turn), size, color, kind, weight)
        q += w
    if unit:
        pen.text(unit, q + size * .06, base, size * .62, color, 'sans', weight, 'start')


def graph(pen, values, rect, u, color='#ffb84d', width=9.0, ground=True, grid=True):
    """一条线爬上去、掉下来，u 从 0 到 1 画完。rect 是 (x, y, 宽, 高)。还回线头的 (横, 竖, 往上斜几度)：让人站在上头、让车沿着它开、让它撞穿屋顶。"""
    x, y, w, h = rect
    v = np.asarray(values, float)
    lo, hi = float(v.min()), float(v.max())
    xs = np.linspace(0, len(v) - 1, 220)
    pts = [(x + w * q / (len(v) - 1), y + h * (1 - (val - lo) / max(hi - lo, 1e-9))) for q, val in zip(xs, np.interp(xs, np.arange(len(v)), v))]
    if grid:
        for i in range(5):
            pen.fill(box(x, y + h * i / 4, w, 1.5), '#ffffff', .07)
    k = max(2, int(round(clamp(u) * len(pts))))
    some = pts[:k]
    if ground:
        pen.fill(poly(some + [(some[-1][0], y + h * 1.06), (x, y + h * 1.06)]), lin((0, y), (0, y + h * 1.06), [(0, color, .38), (1, color, .02)]))
    pen.line(poly(some, False), color, width * 2.6, .30, blur=width * 1.6, mode='Screen')
    pen.line(poly(some, False), color, width)
    pen.line(poly(some, False), '#ffffff', width * .28, .7)
    (ax, ay), (bx, by) = some[max(0, k - 7)], some[-1]
    glow(pen, bx, by, width * 13, color, .8)
    pen.fill(oval(bx, by, width * 1.1), '#ffffff')
    return bx, by, math.degrees(math.atan2(ay - by, max(bx - ax, 1e-6)))


# ---------- 换一只眼睛看 ----------

def lens(pen, x, y, r, draw, frame='#8a7448', rim=.07, tint='#ffffff', shape=None):
    """从一个圆孔里看：放大镜、望远镜、相机镜头、舷窗、猫眼。draw(pen) 画孔里看见的，坐标还是整张画面的。shape 换一个形状就是钥匙孔、门缝、一只眼睛。"""
    hole = shape or oval(x, y, r)
    with pen.clip(hole):
        draw(pen)
        pen.fill(box(0, 0, W, H), rad((x, y), r, [(0, tint, 0), (.72, '#000000', .04), (1, '#000000', .62)]))
        pen.fill(oval(x - r * .34, y - r * .42, r * .44, r * .20, -35), '#ffffff', .10, blur=r * .05)
    if frame and shape is None:
        k = r * rim
        pen.line(oval(x, y, r + k / 2), lin((x - r, y - r), (x + r, y + r), [(0, mix(frame, '#ffffff', .6)), (.35, frame), (.6, dim(frame, .35)), (1, mix(frame, '#ffffff', .15))]), k)
        pen.line(oval(x, y, r + k), '#000000', 2, .6)
        pen.line(oval(x, y, r), '#000000', 3, .7)


def cast(pen, draw, x, y, big=2.0, blur=10.0, color='#0a0d12', a=.72, skew=0.0):
    """墙上的影子：draw(pen) 画影子的样子，底在 (0, 0)，落在 (x, y)，放大 big 倍。人小影子大，或者影子跟人不一样，一句话不用说就懂。"""
    with pen.group(a, blur=blur), pen.at(x, y, sx=big):
        if skew:
            pen.c.skew(skew, 0)
        layer = skia.Paint()
        layer.setColorFilter(skia.ColorFilters.Blend(skia.Color4f(*_rgb(color), 1).toColor(), skia.BlendMode.kSrcIn))
        pen.c.saveLayer(None, layer)
        draw(pen)
        pen.c.restore()


def _rgb(c):
    from .draw import rgb
    return rgb(c)
