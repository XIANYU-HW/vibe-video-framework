"""一个复杂的场面，从头到尾自己画：雨夜码头，吊车把最后一只箱子吊上船。先看图，再读代码。

    python3 examples/night_dock.py            画出 night_dock.jpg：走到四个时刻各是什么样

那句字幕是“最后一只箱子，吊上了船”。怎么从一句话想到这张画，看说明里的“把一镜画复杂”。
照着画你自己的：先换那件正在发生的事，再换地方，灯、人、雨这几段多半能留着用。横屏、竖屏都能画。
只用到工具箱 kit/，搬到哪部片子里都能跑。
"""
import contextlib
import pathlib
import sys

sys.path[:0] = map(str, pathlib.Path(__file__).resolve().parents[1:3])         # 工具箱 kit/ 在上一层；拷进片子的 guide/ 以后，在上两层

import cv2
import skia

from kit import *
from kit import render


def at(wide, tall):                                                            # 横屏放在宽的几成，竖屏放在几成
    return W * (wide if W > H else tall)


SKY = H * (.463 if W > H else .44)                                             # 地平线。镜头和人眼一样高，所以站在平地上的人，头顶都在这条线上
EDGE = SKY + 122                                                               # 码头的边。再过去就是水，水上是船
LIFT = at(.535, .615)                                                           # 箱子在这条竖线上往上走
TIP = SKY - (440 if W > H else 600)                                            # 吊臂的尖，钢绳从这里垂下来
LAMP_AT = at(.098, .115), SKY - 262                                            # 全场只有这一盏大灯，挂在吊车腿上
WARM, COLD = '#ffd9a0', '#3d5060'


def tall(foot):
    """脚踩在 foot 这么低的地方，人有多高。踩得越低，离我们越近，人越大。全场的人都这么量，大小就不会乱。"""
    return foot - SKY


def deck(x):                                                                   # 船舷的边线：船头翘起来，往后平下去
    return float(np.interp(x, [LIFT - 370, LIFT - 60, LIFT + 280, W + 400], [SKY - 318, SKY - 268, SKY - 246, SKY - 244]))


# ---------- 零、三样工具：方箱子、雨、涟漪 ----------

class Crate:
    """一只方箱子，转 yaw 度，从上面看下来 pitch 度。看得见的三个面各当一张平的纸，在上头照平常那样画：

        for name in c.faces:                      # 从后往前
            with c.on(pen, name) as (w, h):       # 坐标变成这一面自己的：左上角 (0, 0)，右下角 (w, h)
                pen.fill(box(0, 0, w, h), c.shade(name, '#b98246'))

    底面的中心在 (0, 0)，往上是负的。
    """

    def __init__(self, w, h, d, yaw, pitch):
        self.w, self.h, self.d, self.a, self.b = w, h, d, math.radians(yaw), math.radians(pitch)
        self.faces = ['top', 'right' if yaw < 0 else 'left', 'front']

    def p(self, x, y, z):
        """箱子里的一点落在画面上哪儿。z 往我们这边。"""
        ca, sa = math.cos(self.a), math.sin(self.a)
        return x * ca + z * sa, y * math.cos(self.b) + (z * ca - x * sa) * math.sin(self.b)

    def corners(self, face):
        """这一面的左上、右上、左下三个角。"""
        w, h, d = self.w / 2, self.h, self.d / 2
        return [self.p(*q) for q in dict(front=((-w, -h, d), (w, -h, d), (-w, 0, d)), top=((-w, -h, -d), (w, -h, -d), (-w, -h, d)),
                                         right=((w, -h, d), (w, -h, -d), (w, 0, d)), left=((-w, -h, -d), (-w, -h, d), (-w, 0, -d)))[face]]

    def size(self, face):
        return (self.d if face in ('left', 'right') else self.w), (self.d if face == 'top' else self.h)

    def quad(self, face):
        o, u, v = self.corners(face)
        return [o, u, (u[0] + v[0] - o[0], u[1] + v[1] - o[1]), v]

    @contextlib.contextmanager
    def on(self, pen, face):
        (o, u, v), (w, h) = self.corners(face), self.size(face)
        pen.c.save()
        pen.c.concat(skia.Matrix().setAll((u[0] - o[0]) / w, (v[0] - o[0]) / h, o[0], (u[1] - o[1]) / w, (v[1] - o[1]) / h, o[1], 0, 0, 1))
        try:
            yield w, h
        finally:
            pen.c.restore()

    def shade(self, face, color, k=1.0):
        """这一面该有多亮：顶上最亮，背光那一侧最暗，每一面里再有一点渐变，才不像纸板。"""
        (w, h), t = self.size(face), dict(top=1.16, front=.86, left=1.02, right=.56)[face] * k
        c = lambda q: mix(tuple(clamp(v * t * q) for v in rgb(color)), '#fff2d8', clamp((t * q - 1) * .55))
        return lin((0, 0), (w, h), [(0, c(1.10)), (.6, c(1.0)), (1, c(.92))]) if face == 'top' else lin((0, 0), (w * .25, h), [(0, c(1.10)), (.5, c(.96)), (1, c(.74))])

    def edges(self, pen, color, width=2.0, a=.75):
        """顶面靠我们的两条棱、中间那条立棱，各一道细亮边。"""
        w, h, d = self.w / 2 * (1 if self.a < 0 else -1), self.h, self.d / 2
        for p, q in (((-w, -h, d), (w, -h, d)), ((w, -h, d), (w, -h, -d)), ((w, -h, d), (w, 0, d))):
            pen.line(poly([self.p(*p), self.p(*q)], False), color, width, a)


def rain(pen, t, n, a, slant=.13):
    """雨：一根根斜线，远的淡而短，近的长。每一根从哪儿开始是定死的，走多远只看时间，所以连着看是在落。"""
    rs, w, h = np.random.RandomState(5), W + 120, H + 160
    for _ in range(n):
        k = rs.uniform(.5, 1.3)
        y = (rs.rand() * h + 1750 * (.7 + .4 * k) * t) % h
        x = (rs.rand() * w - slant * y) % w
        pen.line(poly([(x - 60, y - 120), (x - 60 - slant * 78 * k, y - 120 + 78 * k)], False), '#dbe7f6', 1.1 + 1.3 * k, a * (.45 + .55 * k))


def ripples(pen, t, n=34, y0=EDGE + 40, y1=H * .97, color='#e2d6bd'):
    """雨点落在湿地上，一圈一圈散开。散完一圈，换个地方再落。"""
    rs = np.random.RandomState(9)
    for i in range(n):
        u = (t + rs.rand() * 9) / rs.uniform(.5, .9)
        q = np.random.RandomState(1000 + i * 131 + int(u))
        y, u = q.uniform(y0, y1), u % 1
        z = .35 + .9 * (y - y0) / (y1 - y0)
        pen.line(oval(q.rand() * W, y, (6 + 46 * u) * z, (2 + 10 * u) * z), color, 2.2 * z, .55 * (1 - u) ** 1.4)


# ---------- 一、远处：天、对岸、水。淡，虚，只给个意思 ----------

def far(pen):
    rs = np.random.RandomState(4)
    pen.fill(box(-200, -200, W + 400, H), lin((0, 0), (0, SKY), [(0, '#0a1520'), (.55, '#1a3040'), (1, '#46616e')]))
    for _ in range(12):                                                        # 低低的云
        pen.fill(oval(rs.uniform(-100, W + 100), SKY * rs.uniform(.08, .85), rs.uniform(240, 520), rs.uniform(24, 66)), mix('#1f3442', '#4f6974', rs.rand()), .26, blur=36)
    glow(pen, at(.27, .10), SKY, 640, '#d9924e', .34)                           # 对岸的灯把天边熏亮了一片
    pen.fill(box(-200, SKY, W + 400, 300), lin((0, SKY), (0, SKY + 170), [(0, '#53636a'), (.2, '#2a3a45'), (1, '#0e1820')]))
    x = -140
    while x < W + 100:                                                         # 对岸一排仓库，几点灯，灯在水里拖长
        w, h = rs.uniform(90, 210), rs.uniform(22, 58)
        pen.fill(poly([(x, SKY + 5), (x, SKY - h), (x + w * .5, SKY - h - rs.uniform(6, 24)), (x + w, SKY - h), (x + w, SKY + 5)]), '#141f29')
        for _ in range(int(w // 38)):
            lx, c = x + rs.uniform(.1, .9) * w, ('#ffcf8a', '#ffb765', '#dfe6d8')[rs.randint(3)]
            pen.fill(oval(lx, SKY - h * rs.uniform(.2, .7), 3.2, 3.2), c, .9)
            pen.fill(oval(lx, SKY + 30, 3.4, rs.uniform(12, 30)), c, .34, blur=2)
        x += w + rs.uniform(-6, 46)


# ---------- 二、船：全场最大的一块暗，衬着被灯照亮的箱子 ----------

def ship(pen):
    rs = np.random.RandomState(8)
    bow, end = LIFT - 370, W + 300
    for x, w, up, c in ((at(.83, .80), 330, 210, '#6d7a7d'), (at(.86, .86), 280, 330, '#5d6a6e')):             # 后头的驾驶台，一层一层，窗里有灯
        y = deck(x) - up
        pen.fill(box(x, y, w, up + 20), lin((x, 0), (x + w, 0), [(0, mix(c, WARM, .22)), (.2, c), (1, dim(c, .45))]))
        pen.fill(box(x - 12, y - 9, w + 24, 12), dim(c, 1.15), .9)
        for r in range(int(up // 78)):
            for i in range(6):
                on = rs.rand() < .7
                pen.fill(box(x + 22 + i * 50, y + 26 + r * 74, 30, 24, 4), lin((0, y), (0, y + 50 + r * 74), [(0, '#ffe7b4'), (1, '#e9a95a')]) if on else '#1a252d', .95)
    mast = at(.70, .74)
    pen.fill(box(mast, deck(mast) - 420, 13, 430), lin((mast, 0), (mast + 13, 0), [(0, '#9aa39a'), (1, '#2c3639')]))
    for dx in (-190, 210):                                                     # 桅杆上的拉索
        pen.line(poly([(mast + 6, deck(mast) - 400), (mast + dx, deck(mast + dx))], False), '#8b989b', 2, .45)
    for x in np.arange(bow + 330, end, 46):                                    # 栏杆
        pen.fill(box(x, deck(x) - 40, 3.4, 44), '#93a2a5', .75)
    for up in (39, 21):
        pen.line(curve([(x, deck(x) - up) for x in np.linspace(bow + 330, end, 9)]), '#93a2a5', 2.6, .7)

    side = [(x, deck(x)) for x in np.linspace(bow + 330, end, 7)]
    hull = blob([(bow - 16, deck(bow) - 40, .1), (bow + 326, deck(bow + 326) - 34, 0), (bow + 330, deck(bow + 330), 0)] + [(x, y, .3) for x, y in side[1:-1]]
                + [(end, deck(end), 0), (end, EDGE + 80, 0), (bow + 176, EDGE + 80, 0), (bow + 96, SKY - 60, .5)])
    pen.fill(hull, lin((0, SKY - 330), (0, EDGE + 40), [(0, '#2f3e49'), (.55, '#1c2932'), (1, '#0c141a')]))
    with pen.clip(hull):
        glow(pen, LIFT - 20, SKY - 60, 560, '#eaa04e', .74)                    # 那盏灯照在船身上，中间一片暖
        for j in range(1, 5):                                                  # 一块一块铆起来的钢板：一条暗缝，底下贴着一条亮
            line = [(x, deck(x) + j * 86) for x in np.linspace(bow - 30, end, 9)]
            pen.line(curve(line), '#070c10', 2.6, .55)
            pen.line(curve([(x, y + 3) for x, y in line]), '#a7b6b8', 1.4, .16)
            for x in np.arange(bow + 60 + (j * 137) % 290, end, 290):
                pen.fill(box(x, deck(x) + j * 86, 2, 86), '#070c10', .30)
        for _ in range(26):                                                    # 锈水往下淌，长短深浅都不一样
            x = rs.uniform(bow + 60, end)
            y = deck(x) + rs.choice((8, 86, 172)) + rs.uniform(0, 6)
            pen.brush([(x, y), (x + rs.uniform(-3, 3), y + rs.uniform(50, 190))], '#80492a', rs.uniform(4, 13), rs.uniform(.12, .34), ends=(1, 0), blur=2)
        pen.line(curve([(x, deck(x) + 14) for x in np.linspace(bow - 30, end, 9)]), '#d7dcd2', 6, .50)         # 舷边一道白漆
        pen.fill(box(at(.74, .82), 0, W, H), lin((at(.74, .82), 0), (W + 60, 0), [(0, '#081016', 0), (1, '#081016', .72)]))      # 离灯远的那头暗下去
    for i, x in enumerate(np.arange(bow + 210, end, 122)):                     # 一排舷窗，有的亮着
        y, on = deck(x) + 94, i % 5 not in (1, 4)
        pen.fill(oval(x, y, 16, 16), '#77868a', .8)
        pen.fill(oval(x, y, 11.5, 11.5), rad((x - 2, y - 2), 13, [(0, '#ffefc4'), (1, '#e79f4c')]) if on else '#0b1217')
        if on:
            glow(pen, x, y, 58, WARM, .34)
    x, y = bow + 168, deck(bow + 168) + 104                                    # 锚
    pen.fill(oval(x, y, 21, 25), '#05090c')
    pen.fill(poly([(x - 5, y), (x + 5, y), (x + 5, y + 66), (x + 34, y + 46), (x + 24, y + 80), (x, y + 92), (x - 24, y + 80), (x - 34, y + 46), (x - 5, y + 66)]), lin((x - 30, 0), (x + 30, 0), [(0, '#5d6664'), (1, '#1d2528')]))
    pen.rim(hull, '#ffd9a0', 2, 2.4, 2, .55)


def smoke(pen, t):
    """烟囱在画面外头，烟从驾驶台后面往左飘。"""
    for i in range(9):
        u = (t * .10 + i / 9) % 1
        pen.fill(oval(at(.90, .93) - 520 * u, SKY - 420 - 70 * u + 26 * noise(i + u * 3, i), 60 + 150 * u, 34 + 70 * u), '#8c9a9e', .20 * math.sin(math.pi * u), blur=30)


# ---------- 三、码头的地：湿的。湿地好看在它照得见灯 ----------

def quay(pen):
    rs = np.random.RandomState(6)
    pen.fill(box(-200, EDGE, W + 400, H), lin((0, EDGE), (0, H + 60), [(0, '#5a6468'), (.10, '#3a454a'), (.42, '#1e272c'), (1, '#0a0f12')]))
    mid = at(.47, .5)
    for i in range(-12, 13):                                                   # 石板的缝往地平线上的一个点收
        pen.line(poly([(mid + i * 96, EDGE), (mid + i * 96 * (H + 60 - SKY) / 122, H + 60)], False), '#0a1013', 2.4, .42)
    for far_ in (.80, .62, .47, .35, .26):                                     # 横的缝，越近隔得越开
        pen.fill(box(-200, SKY + 122 / far_, W + 400, 3 / far_ ** .6), '#0a1013', .42)
        pen.fill(box(-200, SKY + 122 / far_ + 3 / far_ ** .6, W + 400, 1.6), '#9fb0b2', .14)
    for y in (EDGE + 30, EDGE + 44):                                           # 吊车走的铁轨
        pen.fill(box(-200, y, W + 400, 5), '#10171a')
        pen.fill(box(-200, y - 2, W + 400, 2.4), '#e8c795', .55)
    pen.fill(box(-200, EDGE - 13, W + 400, 20), lin((0, EDGE - 13), (0, EDGE + 7), [(0, '#a3a79a'), (.3, '#6c7472'), (1, '#262f32')]))
    pen.fill(oval(LIFT - 60, EDGE + 128, 560, 88), '#e6a860', .34, blur=46)      # 灯照着的那一片地
    for x, c, a in ((LIFT - 40, '#ffc27a', .34), (LAMP_AT[0] + 40, '#ffd9a0', .30), (at(.60, .74), '#ffc985', .16), (at(.78, .92), '#ffb765', .18), (at(.90, 1.0), '#ffb765', .16)):
        pen.fill(oval(x, EDGE + 230, 36, 230), c, a * .7, blur=28)                # 每盏灯在湿地上都拖着一道，近看是一条一条横着的碎光
        y = EDGE + 26
        while y < H + 40:
            near = (y - SKY) / 122                                             # 这里比码头边上近几倍，碎光就粗几倍
            for _ in range(3):
                w, dx = rs.uniform(9, 40) * near, rs.normal(0, 15) * near
                pen.brush([(x + dx - w, y), (x + dx, y + rs.uniform(-1, 1) * near), (x + dx + w, y)], c, 1.5 * near, a * rs.uniform(.25, 1), ends=(0, 0), blur=.6 * near)
            y += rs.uniform(5, 11) * near


def moorings(pen):
    """系船的铁桩和缆绳。绳子自己有分量，中间往下坠。"""
    for x, (hx, hy) in ((at(.30, .13), (LIFT - 312, deck(LIFT - 312) + 26)), (at(.335, .20), (LIFT - 286, deck(LIFT - 286) + 28))):
        pen.brush([(x, EDGE - 20), (lerp(x, hx, .45), lerp(EDGE - 20, hy, .45) + 34), (hx, hy)], '#c9b48c', 6, .85)
        pen.fill(blob([(x - 17, EDGE + 6, 0), (x - 13, EDGE - 26), (x - 21, EDGE - 38), (x, EDGE - 46), (x + 21, EDGE - 38), (x + 13, EDGE - 26), (x + 17, EDGE + 6, 0)]),
                 lin((x - 20, 0), (x + 20, 0), [(0, '#8b8d82'), (.3, '#4a5252'), (1, '#12181b')]))


# ---------- 四、吊车：两条腿、一根臂，剩下的在画面外头 ----------

def lattice(pen, a, b, wide, thin, color, n=12):
    """一段格构：两根弦杆，中间来回的斜撑。吊臂、铁塔、桥、脚手架都是它。"""
    a, b = np.array(a, float), np.array(b, float)
    off = np.array([-(b - a)[1], (b - a)[0]]) / np.hypot(*(b - a))
    side = lambda u, s: tuple(a + (b - a) * u + off * s * lerp(wide, thin, u) / 2)
    for i in range(n):
        pen.line(poly([side(i / n, 1), side((i + .5) / n, -1), side((i + 1) / n, 1)], False), dim(color, .8), 5)
    for s, k in ((1, .7), (-1, 1.25)):                                         # 底下那根迎着灯，亮
        pen.line(poly([side(0, s), side(1, s)], False), dim(color, k), 11)
    pen.line(poly([side(0, 1), side(1, 1)], False), WARM, 2.4, .6)


def crane(pen):
    for x, w, foot in ((at(.140, .0), 54, EDGE + 40), (at(.012, -.20), 88, EDGE + 150)):                      # 远的那条腿细，近的那条粗
        pen.fill(box(x, -200, w, foot + 160), lin((x, 0), (x + w, 0), [(0, '#1b2a27'), (.55, '#3c544c'), (.9, '#6f8a78'), (1, '#c7b489')]))
        for y in np.arange(foot % 70, foot - 40, 70):                          # 铆钉
            for dx in (.16, .84):
                pen.fill(oval(x + w * dx, y, 3.2, 3.2), '#0d1614', .7)
        pen.fill(box(x - w * .5, foot - 46, w * 2, 40, 6), lin((0, foot - 46), (0, foot), [(0, '#4d6258'), (1, '#121b19')]))
        for dx in (-.1, 1.1):
            pen.fill(oval(x + w * dx, foot - 10, 19, 19), '#0f1618')
            pen.fill(oval(x + w * dx, foot - 10, 8, 8), '#6b7672')
    x0, x1 = at(.012, -.20) + 80, at(.140, .0)
    for a, b in ((SKY - 330, SKY - 120), (SKY - 120, SKY - 330)):               # 两条腿之间的斜撑
        pen.line(poly([(x0, a), (x1, b)], False), '#2c403a', 13)
        pen.line(poly([(x0, a - 5), (x1, b - 5)], False), '#8ba08c', 2, .5)
    lattice(pen, (at(-.03, -.12), TIP - 150), (LIFT, TIP), 96, 34, '#4a6156')
    pen.fill(oval(LIFT, TIP + 8, 24, 24), '#26332f')
    pen.fill(oval(LIFT, TIP + 8, 9, 9), '#b9c0ae')
    x, y = LAMP_AT                                                             # 大灯：一个壳、一圈亮边、一片白
    shell = blob([(x - 46, y - 22, .3), (x + 12, y - 48, .1), (x + 44, y - 26, .1), (x + 60, y + 34, .1), (x + 42, y + 52, .1), (x - 26, y + 26, .3)])
    pen.fill(box(at(.012, 0) + 50, y - 16, x - at(.012, 0) - 80, 15), lin((0, y - 16), (0, y - 1), [(0, '#a9b698'), (1, '#2c403a')]))        # 托着灯的那根横杆
    pen.fill(shell, lin((x - 46, y), (x + 60, y), [(0, '#2b3b36'), (.6, '#5d7568'), (1, '#c9b98e')]))
    pen.fill(oval(x + 50, y + 8, 15, 46, -14), '#ffdf9e')
    pen.fill(oval(x + 52, y + 9, 10, 37, -14), '#fffdf2')


# ---------- 五、主角：那只箱子。它在动，它最亮，别的都看着它 ----------

def crate(pen):
    c = Crate(268, 196, 210, yaw=-34, pitch=3)
    for name in c.faces:
        with c.on(pen, name) as (w, h):
            pen.fill(box(0, 0, w, h), c.shade(name, '#b98246'))
            rs = np.random.RandomState(len(name))
            for i in range(7):                                                 # 一块一块的板，深浅不一样，带木纹
                x = w * i / 7
                pen.fill(box(x, 0, w / 7, h), c.shade(name, mix('#a8733c', '#cf9a5c', rs.rand())), .75)
                pen.brush([(x + w * .05, 0), (x + w * .07 + rs.uniform(-4, 4), h * .5), (x + w * .06, h)], '#5a3818', 2, .35)
                pen.fill(box(x, 0, 2.4, h), '#2c1a0c', .75)
            for q in ((0, 0, w, 25), (0, h - 25, w, 25), (0, 0, 25, h), (w - 25, 0, 25, h)):               # 四边钉着的框
                pen.fill(box(*q), c.shade(name, '#d0a063'))
                pen.line(box(*q), '#3a2410', 1.8, .7)
            for x in (12, w - 12):
                for y in np.linspace(12, h - 12, 5):
                    pen.fill(oval(x, y, 2.6, 2.6), '#2b1b0e', .9)
            if name == 'front':                                                # 刷上去的记号：朝上，别倒
                for x in (w * .40, w * .60):
                    pen.fill(poly([(x, h * .30), (x + 22, h * .45), (x + 8, h * .45), (x + 8, h * .64), (x - 8, h * .64), (x - 8, h * .45), (x - 22, h * .45)]), '#2a1a10', .80)
                pen.fill(box(w * .27, h * .70, w * .46, 7), '#2a1a10', .80)
    c.edges(pen, '#ffe3b4')
    return c


def load(pen, t, T):
    """钢绳、吊钩、箱子。吊着的东西绕着最上头的滑轮晃，绳子越短晃得越快。"""
    up = ease(t / T * 1.05)
    foot = lerp(EDGE + 24, EDGE - 190, up)                                     # 箱子的底走到哪儿
    with pen.at(LIFT, TIP + 8, rot=1.15 * math.sin(t * 1.7) * (1 - .4 * up)):
        y = foot - TIP - 8
        for dx in (-7, 7):
            pen.line(poly([(dx, 14), (dx, y - 330)], False), '#c9c3ae', 3, .85)
        pen.fill(box(-22, y - 344, 44, 58, 9), lin((-22, 0), (22, 0), [(0, '#d8b57a'), (.4, '#8a6a3c'), (1, '#33281a')]))
        pen.line(curve([(0, y - 288), (0, y - 270), (16, y - 256), (2, y - 242), (-13, y - 252)]), '#a9aa9e', 8)
        with pen.at(0, y):
            c = keep('箱子', lambda: Crate(268, 196, 210, yaw=-34, pitch=3))
            tops = [c.p(sx * 124, -196, sz * 96) for sx in (-1, 1) for sz in (-1, 1)]
            for p in tops[:4:2]:                                               # 箱子后头的两根吊索
                pen.line(poly([(0, -250), p], False), '#7d7254', 4, .9)
            crate(pen)
            for p in tops[1:4:2]:
                pen.line(poly([(0, -250), p], False), '#e0cda0', 5)
    return up


# ---------- 六、人：三五个，远近都有，每个人都跟那只箱子有关 ----------

LIGHT = Lamp(dx=-.75, dy=-.65, z=.55, key='#ffe2b6', dark=COLD, amb=.50, rim=WARM, ra=.9, rw=3)


def caller(h, wave, shake=0.0):
    """喊“起”的人。wave 是手举到几成，h 是他在画面里多高。手放下来的时候往外划一个弧，才不会从脸前头直着掉下来。"""
    k = h / 690
    return (Person('jacket', '#6a5638', pants='#2c3138', hat='cap', hat_color='#4a3c2a', head=dict(jaw=1.2, nose=1.2)).stand(turn=62, look=(8, -12, 0))
            .pocket('left').touch('right', (80 + 150 * math.sin(math.pi * wave) + 14 * shake * wave) * k, lerp(300, 812, wave) * k, face='out'))


def roper():
    """拽着一根绳，不让箱子打转的人。"""
    return (Person('jacket', '#3b4a52', pants='#23282e', hat='cap', hat_color='#8a7a3c', head=dict(width=1.1, chin=1.1), height=1.02)
            .stand(turn=-64, lean=-7, look=(0, -14, 0)).touch('right', -46, 118, face='out').touch('left', -30, 104, face='out'))


def sailor(turn, hat):
    return Person('jacket', '#33424c', hat=hat, hat_color='#1b242b').stand(turn=turn, lean=9, look=(0, 22, 0))


def onlooker():
    return Person('coat', '#3a4048', hat='bowler', hat_color='#2a2d33', height=1.0, girth=1.12).stand(turn=158, look=(10, -10, 0)).pocket('left').pocket('right')


def hand_up(t, T):
    """喊“起”的手举到几成：先举起来，箱子上去了，再慢慢放下。"""
    return keys(t, [(0, 0), (T * .12, 1), (T * .60, 1), (T * .80, 0)])


def dockers(pen, t, T):
    foot = EDGE + 112
    i = min(int(t * 15), int(T * 12))                                          # 小人的姿势一秒算十五次就够；手放下来以后不动了，就一直用那一张
    a = keep(('喊起的', i), lambda: caller(tall(foot), hand_up(i / 15, T), math.sin(i * .4)).image(tall(foot), LIGHT))
    x = LIFT - at(.137, .20)
    pen.fill(oval(x + 26, foot, 66, 10), '#05080a', .55, blur=6)
    Person.paste(pen, a, x, foot)

    foot = EDGE + 86
    b = keep('拽绳的', lambda: roper().image(tall(foot), LIGHT))
    x = LIFT + 300
    pen.fill(oval(x - 20, foot, 58, 9), '#05080a', .55, blur=6)
    up = ease(t / T * 1.05)
    end = LIFT + 104, lerp(EDGE + 24, EDGE - 190, up) - 8
    hand = x - 40, foot - 112
    pen.brush([end, (lerp(end[0], hand[0], .5), lerp(end[1], hand[1], .5) + 26 * (1 - up) + 6), hand, (hand[0] + 34, foot - 30), (hand[0] + 70, foot - 4)], '#d8c194', 3.4, .9)
    Person.paste(pen, b, x, foot)


def sailors(pen, t):
    """船上趴着栏杆往下看的两个人，只露半身，暗。"""
    dark = silhouette(dx=-.6, dy=.4, top='#2f3f4a', bottom='#17222a', keep=.35, rim=WARM, ra=.8, rw=3)
    for x, turn, hat in ((LIFT + 96, -20, 'none'), (LIFT + 236, -34, 'cap')):
        m = keep(('水手', hat), lambda: sailor(turn, hat).image(132, dark, face=False))
        Person.paste(pen, m, x, deck(x) + 44)


NEAR = SKY + (640 if W > H else 800)                                           # 看的人脚踩在哪：画面底下还要往下，所以他比谁都大


def watcher(pen):
    """站在我们前头看的那个人。最近，最大，最暗，只有迎着灯的那一边亮。"""
    x = at(.222, .20)
    dark = silhouette(dx=.72, dy=-.62, top='#18222b', bottom='#070b0f', keep=.16, rim='#ffcf90', ra=1.0, rw=6)
    m = keep('看的人', lambda: onlooker().image(tall(NEAR), dark, face=False))
    pen.fill(oval(x + 60, NEAR, 190, 24), '#05080a', .6, blur=14)
    Person.paste(pen, m, x, NEAR)


def pile(pen):
    """右边近处还没装的几只箱子。只是一块暗，给画面压个角，别让它抢眼。"""
    for x, y, s, yaw in ((at(.955, 1.05), H * .955, 1.36, -20), (at(.975, 1.09), H * .955 - 256, 1.08, -36)):
        c = Crate(230, 190, 200, yaw=yaw, pitch=9)
        with pen.at(x, y, sx=s):
            for name in c.faces:
                with c.on(pen, name) as (w, h):
                    pen.fill(box(0, 0, w, h), c.shade(name, '#4a3a28', .52))
                    for i in range(1, 6):
                        pen.fill(box(w * i / 6, 0, 3, h), '#07090a', .8)
                    pen.line(box(8, 8, w - 16, h - 16), '#0a0c0d', 14, .7)
            c.edges(pen, '#c79a60')


# ---------- 七、拼起来：从远到近，灯，雨，最后四周压暗 ----------

def shot_dock(t, T):
    """要看见的：一只木箱正离开地面。灯：吊车腿上一盏大灯，暖的，斜着打过来，别处是雨夜的青灰。
    会动的：钩子往上走，箱子晃，影子跟着变淡，喊“起”的人把手放下来；雨、烟一直在。镜头：跟着箱子慢慢抬头，推近一点。"""
    u = ease(t / T)
    st = Stage((0, lerp(16, -26, u), 1 + .05 * t / T), look=NIGHT.but(bloom=.30))
    st.still('远处', far, depth=.30, blur=2.2)
    st.live(lambda pen: smoke(pen, t), depth=.5)
    st.live(lambda pen: sailors(pen, t), depth=.80)
    st.still('船', ship, depth=.80)
    st.still('地', quay, depth=1.0)
    st.still('缆绳', moorings, depth=.92)
    st.still('吊车', crane, depth=1.0)

    x, y = LAMP_AT
    cone = [(x + 50, y - 34), (LIFT + 300, SKY - 290), (LIFT + 300, EDGE + 170), (x + 60, y + 52)]

    def middle(pen):
        up = ease(t / T * 1.05)
        pen.fill(oval(LIFT + 60 + 90 * up, EDGE + 84, 170 + 60 * up, 20 + 8 * up), '#05080a', .62 - .40 * up, blur=10 + 16 * up)      # 箱子的影子：越高越淡，越散
        beam(pen, cone, (x + 50, y + 8), (LIFT + 280, SKY), WARM, .50, 22)
        glow(pen, x + 52, y + 8, 360, '#ffdca0', .80)
        load(pen, t, T)
        dockers(pen, t, T)
        with pen.clip(poly(cone)):                                             # 光里的雨才看得清
            rain(pen, t * 1.05, 260, .30)

    st.live(middle, depth=1.0)
    st.over(lambda pen: ripples(pen, t))
    st.still('箱子堆', pile, depth=1.25, blur=5)
    st.still('看的人', watcher, depth=1.30)
    st.over(lambda pen: rain(pen, t, 140, .12))
    st.over(lambda pen: shade(pen, LIFT - 40, SKY + 60, W * (.70 if W > H else 1.0), H * .80, '#141d26', .30))
    return st


if __name__ == '__main__':
    name = pathlib.Path(__file__).with_suffix('.jpg')
    ims = [cv2.resize(render.picture(shot_dock, s, 4.4, 'dock'), (W // 2, H // 2), interpolation=cv2.INTER_AREA) for s in (.2, 1.6, 2.8, 4.2)]
    render.save(name, np.vstack([np.hstack(ims[:2]), np.hstack(ims[2:])]) if W > H else np.hstack(ims), 92)
