"""这部片子自己的道具：圆键、打字机、铅字杆、步枪、厂房。全片的样子靠它们统一。"""
from kit import *

ROWS = ('QWERTYUIOP', 'ASDFGHJKL', 'ZXCVBNM')
BRASS, INK, OIL = '#c9a15a', '#12181d', '#24424a'
METAL = [(0, '#7d898d'), (.3, '#e4ebea'), (.55, '#8e9a9e'), (1, '#39444a')]


def cap(pen, ch, x, y, r, lit=1.0, glow_=0.0, hot=False):
    """一个圆键：黄铜圈、黑底、白字。lit 亮几成，glow_ 往外发多少光。"""
    ring = '#ff8a52' if hot else BRASS
    if glow_ > 0:
        glow(pen, x, y, r * 2.6, '#ffcf7a' if not hot else '#ff7a42', .75 * glow_)
    pen.fill(oval(x + r * .10, y + r * .16, r * 1.02), '#000000', .5, blur=r * .12)
    pen.fill(oval(x, y, r), lin((x - r, y - r), (x + r, y + r), [(0, mix(INK, '#fff0c8', .95 * lit)), (.4, mix(INK, ring, lit)), (1, mix(INK, dim(ring, .35), lit))]))
    pen.fill(oval(x, y, r * .82), rad((x - r * .25, y - r * .3), r * 1.3, [(0, mix('#232b30', '#ffe7ae' if glow_ > 0 else '#39444a', .30 + .6 * glow_)), (1, mix('#0a0e11', '#8a5a22', glow_ * .8))]))
    pen.text(ch, x, y + r * .36, r * 1.02, mix('#3c4448', '#fff8e6' if glow_ < .5 else '#2a1a0c', lit), 'serif', 900)


def three_rows(r, gap=2.3):
    """今天这三排键，每个字母在哪：{字母: (横, 竖)}，正中是 (0, 0)，r 是键的大小。"""
    out = {}
    for j, row in enumerate(ROWS):
        for i, ch in enumerate(row):
            out[ch] = ((i - 4.5 + (.25, .75)[j - 1] * (j > 0)) * r * gap, (j - 1) * r * gap * .98)
    return out


def typewriter(pen, x, y, k=1.0, t=0.0, busy=0.0, paper=True):
    """一台老打字机，底边中心在 (x, y)，宽约 520×k。busy 是它打得多起劲：滚筒在走，铅字杆在跳。"""
    slide = 26 * ((t * 1.7) % 1 - .5) * (busy > 0)
    with pen.at(x, y, sx=k):
        pen.fill(oval(0, 2, 290, 22), '#000000', .55, blur=14)
        if paper:
            pen.fill(box(-120 + slide, -430, 240, 190, 3), lin((0, -430), (0, -240), [(0, '#f6eedb'), (1, '#b9ab8c')]))
            for q in range(5):
                pen.fill(box(-92 + slide, -406 + q * 26, (184, 170, 184, 150, 96)[q], 4), '#4a4438', .7)
        pen.fill(box(-226 + slide, -262, 452, 46, 22), lin((0, -262), (0, -216), [(0, '#596469'), (.3, '#1b2226'), (1, '#07090b')]))
        for s in (-1, 1):
            pen.fill(oval(s * 236 + slide, -239, 17, 27), lin((0, -266), (0, -212), METAL))
        pen.fill(blob([(-205, -214, 0), (205, -214, 0), (232, -96), (262, -14), (250, 0, 0), (-250, 0, 0), (-262, -14), (-232, -96)]),
                 lin((0, -214), (0, 0), [(0, '#2d383e'), (.5, '#151c20'), (1, '#0a0e10')]))
        pen.brush([(-204, -208), (0, -213), (204, -208)], '#9fb0b2', 4, .7, (.3, .3))
        for i in range(21):                                                     # 一圈铅字杆
            a = math.pi * (.13 + .74 * i / 20)
            up = busy * max(0, math.sin(t * 19 + i * 2.4)) ** 9
            x0, y0, x1, y1 = -math.cos(a) * 150, -118 - math.sin(a) * 30, -math.cos(a) * lerp(74, 8, up), -130 - math.sin(a) * lerp(44, 92, up)
            pen.brush([(x0, y0), (x1, y1)], '#aab4b4', 4, .9, (.9, .7))
        pen.fill(box(-70, -112, 140, 15, 3), BRASS, .9)
        for j in range(3):
            n = 10 - j
            for i in range(n):
                down = 5 * busy * (math.sin(t * 23 + i * 1.9 + j * 4) > .93)
                cx, cy = (i - (n - 1) / 2) * 43, -78 + j * 31 + down
                pen.fill(oval(cx, cy, 15.5, 12), lin((0, cy - 12), (0, cy + 12), [(0, '#ffe7b0'), (1, '#7d5a24')]))
                pen.fill(oval(cx, cy - .5, 11.5, 8.6), '#11171a')
                pen.fill(box(cx - 3, cy - 3, 6, 5), '#e8ddc2', .8)


def slug(pen, x0, y0, x1, y1, ch, w=26.0, light=1.0):
    """一根铅字杆，从 (x0, y0) 伸到 (x1, y1)，头上是铅字。"""
    ang = math.degrees(math.atan2(y1 - y0, x1 - x0)) + 90
    long = math.hypot(x1 - x0, y1 - y0)
    steel = [(0, dim('#55636a', light)), (.28, dim('#dfe8e6', light)), (.5, dim('#7e8c90', light)), (1, dim('#1f282d', light))]
    with pen.at(x1, y1, ang):
        pen.fill(poly([(-w * .30, 0), (w * .30, 0), (w * .62, long), (-w * .62, long)]), lin((-w * .6, 0), (w * .6, 0), steel))
        pen.fill(box(-w, -w * 1.5, w * 2, w * 1.9, w * .18), lin((-w, 0), (w, 0), steel))
        pen.fill(box(-w * .8, -w * 1.32, w * 1.6, w * 1.3, w * .1), dim('#1d2529', max(light, .5)))
        pen.text(ch, 0, -w * .24, w * 1.35, mix('#566066', '#ffe9bd', light), 'serif', 900)


def rifle(pen, x, y, long):
    """靠墙竖着的一支步枪，枪托在下，(x, y) 是枪托底。"""
    pen.fill(blob([(x - 15, y, .1), (x + 15, y, .1), (x + 11, y - long * .18), (x + 5, y - long * .34), (x + 5, y - long * .80, 0), (x - 5, y - long * .80, 0), (x - 6, y - long * .32), (x - 9, y - long * .18)]),
             lin((x - 14, 0), (x + 14, 0), [(0, '#3d2312'), (.4, '#b5733a'), (1, '#3b2010')]))
    pen.fill(box(x - 3, y - long, 6, long * .66), lin((x - 3, 0), (x + 3, 0), [(0, '#5c676c'), (.4, '#dfe6e6'), (1, '#2a3338')]))
    pen.fill(box(x - 8, y - long * .42, 16, long * .07, 2), '#8a969a')


def works(pen, x, y, w, h, seed=0, t=0.0, on=1.0):
    """一座厂房，锯齿屋顶，一根冒烟的烟囱，窗里亮着。(x, y) 是底边中心。"""
    rs = np.random.RandomState(seed)
    body = ('#2b2026', '#27242c', '#2e2422', '#232730', '#2f2620')[seed % 5]
    cx = x + w * (.30 if seed % 2 else -.30)
    for i in range(9):                                                          # 烟往上滚，越高越散
        u = (t * .34 + i / 9) % 1
        pen.fill(oval(cx + 60 * u * u + 12 * math.sin(i * 2 + t), y - h * 1.9 - 190 * u, 18 + 62 * u, 15 + 48 * u), '#c98f78', .34 * (1 - u) * min(1, u * 6), blur=12)
    pen.fill(poly([(cx - 17, y), (cx - 12, y - h * 1.9), (cx + 12, y - h * 1.9), (cx + 17, y)]), lin((cx - 16, 0), (cx + 16, 0), [(0, '#8d5547'), (.35, '#5a3630'), (1, '#1d1517')]))
    n = max(2, round(w / 92))
    roof = [(x - w / 2, y)]
    for i in range(n):
        a = x - w / 2 + w * i / n
        roof += [(a, y - h), (a, y - h * 1.34), (a + w / n, y - h)]
    pen.fill(poly(roof + [(x + w / 2, y)]), lin((0, y - h * 1.3), (0, y), [(0, mix(body, '#c9705a', .30)), (1, body)]))
    for i in range(n * 2):
        for j in range(2):
            lit = rs.rand() < .8
            px, py = x - w / 2 + (i + .5) * w / n / 2 - 13, y - h * (.82 - .42 * j)
            pen.fill(box(px, py, 26, h * .26), lin((0, py), (0, py + h * .26), [(0, '#ffe2a0'), (1, '#e08d3c')]) if lit else '#171418', .25 + .75 * on if lit else 1)
            pen.fill(box(px + 12, py, 2, h * .26), body)
