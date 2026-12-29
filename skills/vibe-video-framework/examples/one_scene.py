"""同一个场面，五种画风。出了什么事、谁是主角、谁站在哪、怎么动，一样没变；变的只有怎么画。

    python3 examples/one_scene.py            画出 one_scene.jpg。头一格是三块灰的大样，后面是五种画风

先读 what()：走到第 t 秒，每样东西在哪。里头一个颜色都没有，它就是这一镜的底子。后面几个函数全照着它画。
你的画风不在这里头也不要紧：what() 照样这么写，画法从最像的那个函数抄起。每种画风的卡怎么填，见“换成你的画风”那一页。
"""
import contextlib
import pathlib
import sys
from types import SimpleNamespace

sys.path[:0] = map(str, pathlib.Path(__file__).resolve().parents[:3])          # 旁边的 night_dock；工具箱 kit/ 在上一层，拷进片子的 guide/ 以后，在上两层

import cv2
import skia

from kit import *
from kit import post, render, stage, text
from kit.skin import wear
import night_dock as D
from night_dock import EDGE, LIFT, NEAR, SKY, TIP, at, deck, tall


# ---------- 底子：出了什么事。换画风，这一段一个字都不用动 ----------

def what(t, T):
    """最后一只箱子正离开地面：钩子往上走，箱子晃，绳子绷直，喊“起”的手放下来，所有人都看着它。"""
    up = ease(t / T * 1.05)
    foot = lerp(EDGE + 24, EDGE - 190, up)                                     # 主角：箱子的底走到哪儿
    a = math.radians(1.15 * math.sin(t * 1.7) * (1 - .4 * up))                 # 绕着滑轮晃多少
    swing = lambda x, y: (LIFT + x * math.cos(a) - y * math.sin(a), TIP + 8 + x * math.sin(a) + y * math.cos(a))
    c, drop = D.Crate(268, 196, 210, yaw=-34, pitch=3), foot - TIP - 8
    rs = np.random.RandomState(4)
    sheds, x = [], -120
    while x < W + 60:                                                          # 对岸一排仓库
        w, h = rs.uniform(90, 210), rs.uniform(26, 62)
        sheds.append([(x, SKY + 4), (x, SKY - h), (x + w * .5, SKY - h - rs.uniform(8, 24)), (x + w, SKY - h), (x + w, SKY + 4)])
        x += w + rs.uniform(8, 60)
    bow, end = LIFT - 370, W + 60
    ports = [(x, deck(x) + 94, i % 5 not in (1, 4)) for i, x in enumerate(np.arange(bow + 210, end, 122))]
    house = [(at(.83, .80), 330, 210), (at(.86, .86), 280, 330)]               # 驾驶台：左边在哪、多宽、比船舷高多少
    lamp = D.LAMP_AT[0] + 52, D.LAMP_AT[1] + 8
    wave = round(D.hand_up(t, T), 2)                                           # 喊“起”的手举到几成
    rx = LIFT + 300 - 40, EDGE + 86 - 112                                      # 拽绳的那只手
    tie = swing(104, drop - 8)
    return SimpleNamespace(
        up=up, foot=foot, sheds=sheds, bow=bow, ports=ports, lamp=lamp,
        hull=[(bow - 16, deck(bow) - 40), (bow + 326, deck(bow + 326) - 34), (bow + 330, deck(bow + 330)), (LIFT + 280, deck(LIFT + 280)), (end, deck(end)), (end, EDGE + 6), (bow + 150, EDGE + 6)],
        house=[(x, deck(x) - h, w, h + 10) for x, w, h in house],
        windows=[(x + 22 + i * 50, deck(x) - h + 26 + r * 74, (i * 7 + r * 3) % 10 < 7) for x, w, h in house for r in range(int(h // 78)) for i in range(int(w // 52))],
        legs=[(at(.140, .0), 54, EDGE + 40), (at(.012, -.20), 88, EDGE + 150)],          # 吊车的两条腿：左边在哪、多粗、脚踩在哪
        boom=((at(-.03, -.12), TIP - 150), (LIFT, TIP)),
        beam=[tuple(map(float, p)) for p in cv2.convexHull(np.float32([(lamp[0], lamp[1] - 44), (lamp[0] + 4, lamp[1] + 46)]
              + [(LIFT + 30 + 330 * math.cos(q), SKY - 40 + 250 * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 60)]))[:, 0]],          # 光：从灯口散开，落成一个圆
        box=[(f, [swing(x, drop + y) for x, y in c.quad(f)]) for f in c.faces],
        on=lambda face, u, v: next(((q[0][0] + (q[1][0] - q[0][0]) * u + (q[3][0] - q[0][0]) * v, q[0][1] + (q[1][1] - q[0][1]) * u + (q[3][1] - q[0][1]) * v)
                                    for q in [[swing(x, drop + y) for x, y in c.quad(face)]])),          # 箱子某一面上的一点落在画面哪儿
        cable=(swing(0, 0), swing(0, drop - 330)), hook=swing(0, drop - 250),
        slings=[swing(*(np.array(c.p(sx * 124, -196, sz * 96)) + (0, drop))) for sx in (-1, 1) for sz in (-1, 1)],
        rope=[tie, (lerp(tie[0], rx[0], .5), lerp(tie[1], rx[1], .5) + 26 * (1 - up) + 6), rx, (rx[0] + 34, EDGE + 56), (rx[0] + 70, EDGE + 82)],
        folks=[('喊起的', wave, lambda h: D.caller(h, wave), LIFT - at(.137, .20), EDGE + 112), ('拽绳的', 0, lambda h: D.roper(), LIFT + 300, EDGE + 86)],      # 谁、什么姿势、站在哪
        sailors=[(lambda: D.sailor(-20, 'none'), LIFT + 96), (lambda: D.sailor(-34, 'cap'), LIFT + 236)],
        rain=[(x, (y + 1750 * k * t) % (H + 160) - 80, 60 * k) for x, y, k in zip(rs.uniform(0, W + 200, 90), rs.uniform(0, H + 160, 90), rs.uniform(.6, 1.3, 90))])


def people(pen, w, skin, s=1.0, cloth={}):
    """人先照底子摆好姿势，再按这种画风上色。skin(什么人) 给一盏灯：平涂、描线都写在灯里。胳膊、手、谁挡谁，都不用重画。"""
    for who, x in w.sailors:
        with pen.clip(box(0, 0, W, deck(x) - 2)), pen.at(x, deck(x) + 44, sx=1 / s):
            Person.paste(pen, keep(('船上', x), lambda: who().image(132 * s, skin('船上'), face=False)), 0, 0)

    def one(name, who, foot):
        m = who(tall(foot) * s)
        m.o.update(cloth.get(name, {}))                                        # 衣服换成这种画风里的颜色
        return m.image(tall(foot) * s, skin(name))

    for name, pose, who, x, foot in w.folks:
        with pen.at(x, foot, sx=1 / s):
            Person.paste(pen, keep((name, pose), lambda: one(name, who, foot)), 0, 0)          # 同一个姿势只画一次


# ---------- 〇、大样：三块灰。先定谁最亮，再谈别的 ----------

def blocks(t, T):
    w, st = what(t, T), Stage(bg='#6b6b6b', look=PLAIN)
    pen = st.pen
    pen.fill(box(0, EDGE, W, H), '#4a4a4a')
    pen.fill(poly(w.hull), '#2b2b2b')
    for x, y, a, b in w.house:
        pen.fill(box(x, y, a, b), '#3a3a3a')
    for x, a, foot in w.legs:
        pen.fill(box(x, 0, a, foot), '#3a3a3a')
    pen.line(poly(list(w.boom), False), '#3a3a3a', 40)
    pen.fill(poly(w.beam), '#ffffff', .16)
    for x, foot in [(x, f) for *_, x, f in w.folks] + [(at(.222, .20), NEAR)]:         # 人先画成一根柱子加一个头：头顶都在地平线上
        h = tall(foot)
        pen.fill(box(x - h * .11, foot - h * .84, h * .22, h * .84, h * .08), '#1c1c1c')
        pen.fill(oval(x, foot - h * .92, h * .075, h * .085), '#1c1c1c')
    for _, q in w.box:
        pen.fill(poly(q), '#ffffff')
    pen.line(poly([w.cable[0], w.cable[1], w.hook], False), '#ffffff', 5)
    pen.line(poly([(0, SKY), (W, SKY)], False), '#ffd23f', 4)
    x, y = LIFT + 200, w.foot - 110
    pen.line(poly([(LIFT - 190, y + 90), (LIFT - 190, y - 90)], False), '#ffd23f', 12)
    pen.fill(poly([(LIFT - 222, y - 78), (LIFT - 158, y - 78), (LIFT - 190, y - 130)]), '#ffd23f')
    for s, tx, ty in (('主角：最亮，正在动', LIFT, w.foot - 246 + 330), ('人眼的高度', W * (.87 if W > H else .16), SKY - 26), ('灯', w.lamp[0] - 60, w.lamp[1] + 14), ('字幕', W / 2, text.BASE - 20)):
        pen.text(s, tx, ty, 46, '#ffd23f', 'sans', 800)
    return st


# ---------- 一块一块平的颜色，从远到近叠上去。剪纸、扁平、像素都走这里，差在颜色，和每一块怎么放上去 ----------
# 分成三段：后头的和最近的一动不动，用 st.still 画一次就存着；中间在动的才每格重画。你自己的画风也这么分，一格能快十倍。

def quiet(y):
    """底下是字幕的地方：碎的、亮的东西到了那儿就淡下去，字才好读。"""
    return lerp(1, .22, clamp((y - H * .64) / (H * .10)))


def stack(w, C, skin, card=lambda pen, up: contextlib.nullcontext(), cut=poly, s=1.0):
    """C 是每样东西什么颜色；skin 是照在人身上的灯；card(pen, 抬多高) 是放一层上去的办法；cut 是边怎么剪；s 是人先画多大再贴。返回三段画法。"""
    slab = lambda x, y, a, b: cut([(x, y), (x + a, y), (x + a, y + b), (x, y + b)])

    def back(pen):
        with card(pen, 1):                                                     # 一、远处：对岸、水
            pen.fill(slab(-60, SKY, W + 120, 300), C['水'])
            for q in w.sheds:
                pen.fill(cut(q), C['对岸'])
        with card(pen, 2):                                                     # 二、船：全场最大的一块暗
            for (x, y, a, b), c in zip(w.house, C['楼']):
                pen.fill(slab(x, y, a, b), c)
        for x, y, on in w.windows:
            pen.fill(box(x, y, 30, 24), C['楼窗'] if on else C['暗窗'])
        with card(pen, 2):
            people(pen, SimpleNamespace(sailors=w.sailors, folks=[]), skin, s)
        with card(pen, 4):
            hull = cut(w.hull)
            pen.fill(hull, C['船'])
            with pen.clip(hull):
                line = [(x, deck(x)) for x in np.linspace(w.bow - 30, W + 60, 9)]
                pen.line(curve([(x, y + 16) for x, y in line]), C['船边'], 9)
                pen.fill(slab(w.bow, EDGE - 46, W, 80), C['船底'])
        for x, y, on in w.ports:
            pen.fill(oval(x, y, 17, 17), C['船边'])
            pen.fill(oval(x, y, 11, 11), C['窗'] if on else C['暗窗'])
        for x in np.arange(w.bow + 330, W + 40, 62):
            pen.fill(box(x, deck(x) - 42, 5, 44), C['船边'], .8)
        pen.line(curve([(x, deck(x) - 42) for x in np.linspace(w.bow + 330, W + 60, 7)]), C['船边'], 5, .8)
        with card(pen, 5):                                                     # 三、地，和灯在湿地上拖的那一道
            pen.fill(slab(-60, EDGE, W + 120, H), C['地'][0])
        for i, y in enumerate((EDGE + 96, EDGE + 236)):
            with card(pen, 2):
                pen.fill(slab(-60, y, W + 120, H), C['地'][i + 1])
        rs = np.random.RandomState(2)
        for x, c in ((LIFT - 30, C['倒影'][0]), (w.lamp[0], C['倒影'][0]), (at(.80, .90), C['倒影'][1])):
            y = EDGE + 30
            while y < H:
                near = (y - SKY) / 122
                a, d = rs.uniform(9, 44) * near, rs.normal(0, 12) * near
                pen.fill(cut([(x + d - a, y), (x + d - a * .3, y - 3 * near), (x + d + a * .4, y - 2.4 * near), (x + d + a, y), (x + d + a * .2, y + 3 * near), (x + d - a * .5, y + 2.2 * near)]), c, C['倒影'][2] * quiet(y))
                y += rs.uniform(9, 20) * near
        with card(pen, 5):                                                     # 四、吊车
            D.lattice(pen, *w.boom, 96, 36, C['吊车'][1], n=9)
            pen.line(poly([w.boom[0], w.boom[1]], False), C['吊车'][0], 11)
            for x, a, foot in w.legs:
                pen.fill(slab(x, -60, a, foot + 60), C['吊车'][0])
                pen.fill(slab(x, -60, a * .42, foot + 60), C['吊车'][1])
                pen.fill(slab(x - a * .5, foot - 44, a * 2, 40), C['吊车'][1])
            pen.fill(oval(LIFT, TIP + 8, 24, 24), C['吊车'][1])
            x, y = w.lamp
            pen.fill(cut([(x - 96, y - 28), (x - 6, y - 58), (x + 12, y + 50), (x - 82, y + 24)]), C['吊车'][1])
        pen.fill(poly(w.beam), C['光'][0], C['光'][1])
        pen.fill(oval(w.lamp[0] + 2, w.lamp[1] - 2, 17, 52, -12), C['灯'])

    def alive(pen):
        pen.fill(oval(LIFT + 40 + 90 * w.up, EDGE + 86, 170 + 40 * w.up, 17), C['影'], .75 - .45 * w.up)
        with card(pen, 9):                                                     # 五、主角：抬得最高，颜色只有它有
            pen.line(poly([w.cable[0], w.cable[1]], False), C['绳'], 7)
            pen.line(poly([w.cable[1], w.hook], False), C['吊车'][1], 30)
            for q in w.slings:
                pen.line(poly([w.hook, q], False), C['绳'], 6)
            for (face, q), c, d in zip(w.box, C['箱'], C['板']):
                pen.fill(cut(q), c)
                for i in range(1, 5) if face != 'top' else ():
                    pen.line(poly([w.on(face, i / 5, .13), w.on(face, i / 5, .87)], False), d, 5)
                for u in ((0, 0, 1, .13), (0, .87, 1, 1), (0, 0, .1, 1), (.9, 0, 1, 1)) if face != 'top' else ():
                    pen.fill(poly([w.on(face, u[0], u[1]), w.on(face, u[2], u[1]), w.on(face, u[2], u[3]), w.on(face, u[0], u[3])]), C['框'][face == 'front'])
            for u in (.38, .62):
                arrow = ((0, .26), (.10, .44), (.035, .44), (.035, .68), (-.035, .68), (-.035, .44), (-.10, .44))
                pen.fill(poly([w.on('front', u + a, v) for a, v in arrow]), C['箭头'])
        for *_, x, foot in w.folks:                                          # 六、人，都看着它
            pen.fill(oval(x + 14, foot, 62, 9), C['影'], .6)
        pen.line(curve(w.rope), C['绳'], 5)
        with card(pen, 4):
            people(pen, SimpleNamespace(sailors=[], folks=w.folks), skin, s, C['衣'])
        for x, y, n in w.rain:
            pen.line(poly([(x, y), (x - n * .13, y + n)], False), C['雨'], 3, C['雨浓'])

    def front(pen):
        with card(pen, 12):                                                    # 七、最近的：看的人，和压角的箱子
            for x, y, a, b in ((at(.895, .93), H - 330, 260, 190), (at(.86, .88), H - 150, 330, 220)):
                pen.fill(slab(x, y, a, b), C['近'])
                pen.line(slab(x + 20, y + 20, a - 40, b - 40), C['近亮'], 7)
            with pen.at(at(.222, .20), NEAR, sx=1 / s):
                Person.paste(pen, keep('看的人', lambda: D.onlooker().image(tall(NEAR) * s, skin('看的人'), face=False)), 0, 0)

    return back, alive, front


# ---------- 一、剪纸：靠一层压一层的影子分远近。主角抬得最高，影子最大 ----------

def snip(points):
    """剪刀剪出来的边：直的也有一点点不直。"""
    rs, out = np.random.RandomState(int(abs(points[0][0]) * 7 + len(points))), []
    for (x0, y0), (x1, y1) in zip(points, points[1:] + points[:1]):
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / 70))
        out += [(lerp(x0, x1, i / n) + rs.uniform(-1.8, 1.8), lerp(y0, y1, i / n) + rs.uniform(-1.8, 1.8)) for i in range(n)]
    return poly(out)


@contextlib.contextmanager
def lifted(pen, up):
    """这一层纸抬起来 up 那么高：影子朝右下，越高越远越虚；迎光的边上露出一线纸的厚度。"""
    p = skia.Paint(ImageFilter=skia.ImageFilters.DropShadow(1.5 + up * 1.5, 2 + up * 2.0, 1.5 + up * .9, 1.5 + up * .9, skia.Color(4, 14, 22, 150)))
    pen.c.saveLayer(None, p)
    try:
        yield
    finally:
        pen.c.restore()


def fiber():
    """纸的纹：短短的纤维，横的竖的都有。整张乘上去。"""
    rs = np.random.RandomState(3)
    g = sum(cv2.GaussianBlur(rs.randn(H, W).astype(np.float32), (0, 0), sigmaX=a, sigmaY=b) * k for a, b, k in ((5, .7, 1.6), (.7, 5, 1.6), (.8, .8, .9)))
    v = (246 + g / g.std() * 7).clip(0, 255).astype(np.uint8)
    return to_image(np.dstack([v, v, v, np.full_like(v, 255)]))


def paper(t, T):
    C = dict(水='#2c5966', 对岸='#234a57', 楼=('#1d3f4c', '#183643'), 窗='#f2cd80', 楼窗='#a9b88f', 暗窗='#12303c', 衣={'喊起的': dict(cloth='#e3b04b', scarf='#b04e28', hat_color='#8a5a2c'), '拽绳的': dict(cloth='#6fb3a2', hat_color='#e8dabb')}, 船='#13303d', 船边='#e8dabb', 船底='#a8432f', 地=('#30434e', '#263843', '#1b2b35'),
             倒影=('#e2ab58', '#c98a4a', .9), 吊车=('#4c8a74', '#2f6455'), 光=('#f8e4b0', .30), 灯='#fff3cf', 影='#0b1a22', 绳='#e8dabb', 箱=('#f7a45c', '#b04e28', '#e5743a'),
             板=('', '#8c3b1d', '#b9552a'), 框=('#c65f33', '#f39a58'), 箭头='#5a2413', 雨='#dfe9e4', 雨浓=.42, 近='#0f2029', 近亮='#1c343f')
    coat = {'喊起的': dict(key='#fff4e0', amb=.72), '拽绳的': dict(key='#fff4e0', amb=.72), '船上': dict(flat=('#0f2833', '#0f2833', 0)), '看的人': dict(flat=('#0c1c25', '#0c1c25', 0))}
    st = Stage(bg='#41798a', look=PLAIN)
    back, alive, front = stack(what(t, T), C, lambda who: Lamp(cel=True, dx=-.8, dy=-.5, z=.5, dark='#8a8f9a', **coat[who]), lifted, snip)
    st.still('后头', back).live(alive).still('最近', front)
    st.over(lambda pen: pen.image(keep('纸纹', fiber), mode='Multiply'))
    return st


# ---------- 二、扁平：靠颜色。只有主角是橙的，别的都在一家子蓝紫里 ----------

def flat(t, T):
    C = dict(水='#34388a', 对岸='#2b2f78', 楼=('#4a4fa8', '#3d4296'), 窗='#c9cdfd', 楼窗='#7d83dd', 暗窗='#2b2f78', 衣={'喊起的': dict(cloth='#ff7d9a', scarf='#ffffff', hat_color='#c24a78', pants='#1b1e57'), '拽绳的': dict(cloth='#35c9b9', hat_color='#eef0ff', pants='#1b1e57')}, 船='#1b1e57', 船边='#eef0ff', 船底='#6d5be0', 地=('#2a2d74', '#232663', '#1c1f53'),
             倒影=('#ffb347', '#ff7e8a', .55), 吊车=('#35c9b9', '#1f9c94'), 光=('#ffe9a8', .20), 灯='#fffbe6', 影='#12143f', 绳='#eef0ff', 箱=('#ffc56b', '#e0720f', '#ff9a1f'),
             板=('', '#c4600a', '#f08508'), 框=('#f08a1c', '#ffb54d'), 箭头='#6b2f00', 雨='#cfd4ff', 雨浓=.38, 近='#14163f', 近亮='#23265f')
    coat = {'喊起的': dict(key='#ffffff', amb=.70), '拽绳的': dict(key='#ffffff', amb=.70), '船上': dict(flat=('#15184a', '#15184a', 0)), '看的人': dict(flat=('#101236', '#101236', 0))}
    st = Stage(bg='#4146a0', look=PLAIN)
    back, alive, front = stack(what(t, T), C, lambda who: Lamp(cel=True, dx=-.8, dy=-.5, z=.5, dark='#7d80b8', **coat[who]))
    st.still('后头', back).live(alive).still('最近', front)
    return st


# ---------- 三、线稿：靠留白。没画线的地方就是亮的，只有主角上了色 ----------

INK, SHEET = '#24211d', '#f8f4ea'


def line(t, T):
    w, beat = what(t, T), int(t * 5) % 4                                       # 线一秒换五张，才像手画的；四张轮着用，不动的那些画四遍就够了
    lit = poly(w.beam)

    def hand(points, close=True):
        out = []
        for i, (a, b) in enumerate(zip(points, points[1:] + points[:1] if close else points[1:])):
            n = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) / 46))
            out += [(lerp(a[0], b[0], j / n) + 1.6 * noise(j * .9 + i * 5 + beat * 7.3, 1), lerp(a[1], b[1], j / n) + 1.6 * noise(j * .9 + i * 5 + beat * 7.3, 2)) for j in range(n)]
        return poly(out + ([] if close else [points[-1]]), close)

    def draw(pen, points, width, color=INK, fill=SHEET):                       # 先拿纸的颜色盖住后头的，再描边
        q = hand(points)
        pen.fill(q, fill)
        pen.line(q, color, width)
        return q

    def hatch(pen, inside, gap, lean, width, color, a=1.0):                    # 暗的地方排线，越暗排得越密；灯照着的那一块空着
        with pen.clip(inside), pen.clip(lit, outside=True):
            for x in np.arange(-H, W + H, gap):
                pen.line(poly([(x, 0), (x + H * lean, H)], False), color, width, a)

    slab = lambda x, y, a, b: [(x, y), (x + a, y), (x + a, y + b), (x, y + b)]
    skin = lambda who: Lamp(flat=(INK, INK, 0), ra=0) if who == '看的人' else Lamp(cel=True, flat=(SHEET, SHEET, 0), ink=INK, inkw=3.0 if who != '船上' else 2.4)

    def back(pen):
        hatch(pen, box(0, 0, W, SKY), 30, -.7, 2, '#cdc5b4')
        for q in w.sheds:                                                      # 远的：线细、淡
            draw(pen, q, 2.4, '#a39b8b')
        for y in (SKY + 22, SKY + 58, SKY + 96):
            pen.line(hand([(0, y), (w.bow + 150, y)], False), '#b9b09f', 2)
        for (x, y, a, b), gap in zip(w.house, (17, 22)):
            hatch(pen, draw(pen, slab(x, y, a, b), 3, '#6d665a'), gap, -.9, 1.8, '#8d8575')
        for x, y, on in w.windows:
            pen.fill(box(x, y, 30, 24), SHEET if on else '#8d8575')
            pen.line(box(x, y, 30, 24), '#6d665a', 2)
        people(pen, SimpleNamespace(sailors=w.sailors, folks=[]), skin)
        hull = draw(pen, w.hull, 6)
        hatch(pen, hull, 13, -.55, 3, INK, .8)
        with pen.clip(hull):
            pen.line(curve([(x, deck(x) + 18) for x in np.linspace(w.bow - 30, W + 60, 9)]), SHEET, 9)
            pen.line(curve([(x, deck(x) + 26) for x in np.linspace(w.bow - 30, W + 60, 9)]), INK, 3)
        for x, y, on in w.ports:
            pen.fill(oval(x, y, 17, 17), SHEET if on else INK)
            pen.line(oval(x, y, 17, 17), INK, 4)
        for x in np.arange(w.bow + 330, W + 40, 62):
            pen.line(poly([(x, deck(x) - 42), (x, deck(x))], False), INK, 3)
        pen.line(curve([(x, deck(x) - 42) for x in np.linspace(w.bow + 330, W + 60, 7)]), INK, 4)

        pen.fill(box(-60, EDGE, W + 120, H), SHEET)
        pen.line(hand([(-20, EDGE), (W + 20, EDGE)], False), INK, 6)
        pen.line(hand([(-20, EDGE + 16), (W + 20, EDGE + 16)], False), INK, 3)
        rs = np.random.RandomState(2)
        for x, c, k in ((LIFT - 30, '#ee6a2c', 1.0), (w.lamp[0], INK, .7), (at(.80, .90), INK, .6)):      # 倒影：主角的那一道才有颜色
            y = EDGE + 34
            while y < H:
                near = (y - SKY) / 122
                a, d = rs.uniform(9, 42) * near * k, rs.normal(0, 12) * near
                pen.line(hand([(x + d - a, y), (x + d + a, y)], False), c, 2.6 * near ** .6, .9 * quiet(y))
                y += rs.uniform(11, 22) * near
        D.lattice(pen, *w.boom, 96, 36, '#4d4740', n=9)
        for x, a, foot in w.legs:
            q = draw(pen, slab(x, -60, a, foot + 60), 6)
            hatch(pen, poly(slab(x, -60, a * .45, foot + 60)), 14, -.5, 2.6, INK, .8)
            draw(pen, slab(x - a * .5, foot - 44, a * 2, 40), 5)
        x, y = w.lamp
        draw(pen, [(x - 96, y - 28), (x - 6, y - 58), (x + 12, y + 50), (x - 82, y + 24)], 5)
        pen.line(oval(x + 2, y - 2, 17, 52, -12), INK, 5)
        for a, b in ((w.lamp, (LIFT - 60, SKY - 280)), ((x + 6, y + 46), (LIFT - 190, EDGE + 40))):       # 光的边，断断续续点几下
            for u in np.arange(.06, .8, .1):
                pen.line(poly([(lerp(a[0], b[0], u), lerp(a[1], b[1], u)), (lerp(a[0], b[0], u + .04), lerp(a[1], b[1], u + .04))], False), INK, 3, .6)

    def alive(pen):
        hatch(pen, oval(LIFT + 40 + 90 * w.up, EDGE + 90, 180, 16), 11, -.4, 3, INK)
        pen.line(hand(list(w.cable), False), INK, 5)
        draw(pen, [(w.cable[1][0] - 17, w.cable[1][1] - 6), (w.cable[1][0] + 17, w.cable[1][1] - 6), (w.hook[0] + 15, w.hook[1] - 26), (w.hook[0] - 15, w.hook[1] - 26)], 5)
        for q in w.slings:
            pen.line(hand([w.hook, q], False), INK, 4)
        for (face, q), c in zip(w.box, ('#ffb27a', '#c94a14', '#ee6a2c')):
            draw(pen, q, 7, INK, c)
            for i in range(1, 5) if face != 'top' else ():
                pen.line(hand([w.on(face, i / 5, .04), w.on(face, i / 5, .96)], False), INK, 3, .75)
        for u in (.38, .62):
            pen.line(hand([w.on('front', u, .70), w.on('front', u, .30)], False), INK, 9)
            pen.line(hand([w.on('front', u - .09, .46), w.on('front', u, .28), w.on('front', u + .09, .46)], False), INK, 9)
        pen.line(curve(w.rope), INK, 4)
        people(pen, SimpleNamespace(sailors=[], folks=w.folks), skin)
        for x, y, n in w.rain[::2]:
            pen.line(poly([(x, y), (x - n * .13, y + n)], False), '#8d8575', 2, .7)

    def front(pen):
        for x, y, a, b in ((at(.895, .93), H - 330, 260, 190), (at(.86, .88), H - 150, 330, 220)):        # 最近的：整块墨，把画面压住
            pen.fill(hand(slab(x, y, a, b)), INK)
            pen.line(hand(slab(x + 20, y + 20, a - 40, b - 40)), SHEET, 4, .8)
        with pen.at(at(.222, .20), NEAR):
            Person.paste(pen, keep('看的人', lambda: D.onlooker().image(tall(NEAR), skin('看的人'), face=False)), 0, 0)

    st = Stage(bg=SHEET, look=PLAIN)
    st.still(('后头', beat), back).live(alive).still(('最近', beat), front)
    return st


# ---------- 四、像素：先画小，再放大。一共十六个颜色，最亮的三个只给主角和灯 ----------

INKS = np.array([rgb(c) for c in ('#0b0e1f', '#151b35', '#1f2a4b', '#2d3d63', '#445a80', '#6a83a4', '#a5b9c8', '#efe6cf', '#ffd98a', '#f2a33c', '#c9652b', '#7e3b22', '#40283a', '#2b5550', '#4f8f78', '#c8403c')], np.float32) * 255
DOT = 6                                                                        # 一个像素点是几个像素


def pixel(t, T):
    C = dict(水='#1f2a4b', 对岸='#151b35', 楼=('#2d3d63', '#1f2a4b'), 窗='#a5b9c8', 楼窗='#6a83a4', 暗窗='#0b0e1f', 衣={'喊起的': dict(cloth='#c8403c', scarf='#efe6cf', hat_color='#7e3b22', pants='#445a80'), '拽绳的': dict(cloth='#4f8f78', hat_color='#efe6cf', pants='#445a80')}, 船='#151b35', 船边='#6a83a4', 船底='#7e3b22', 地=('#1f2a4b', '#151b35', '#0b0e1f'),
             倒影=('#f2a33c', '#c9652b', .8), 吊车=('#4f8f78', '#2b5550'), 光=('#ffd98a', .20), 灯='#efe6cf', 影='#0b0e1f', 绳='#a5b9c8', 箱=('#ffd98a', '#c9652b', '#f2a33c'),
             板=('', '#7e3b22', '#c9652b'), 框=('#c9652b', '#ffd98a'), 箭头='#40283a', 雨='#a5b9c8', 雨浓=.55, 近='#0b0e1f', 近亮='#1f2a4b')
    coat = {'喊起的': dict(key='#fff0d8', amb=.6), '拽绳的': dict(key='#fff0d8', amb=.6), '船上': dict(flat=('#0b0e1f', '#0b0e1f', 0)), '看的人': dict(flat=('#0b0e1f', '#0b0e1f', 0))}
    sf, pen = sheet(W // DOT, H // DOT, 1.0)
    pen.c.scale(1 / DOT, 1 / DOT)
    pen.fill(box(0, 0, W, H), lin((0, 0), (0, SKY), [(0, '#0f1530'), (.55, '#2d3d63'), (1, '#5a7194')]))
    for part in stack(what(t, T), C, lambda who: Lamp(cel=True, dx=-.8, dy=-.5, z=.5, dark='#5a6a90', **coat[who])):      # 这张小，三段都直接画
        part(pen)
    a = to_array(sf)[..., :3].astype(np.float32)
    b = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float32) / 16 - .47
    near = lambda q: ((q[:, :, None] - INKS) ** 2).sum(-1)
    between = np.clip(np.sqrt(near(a).min(-1)) / 9 - .6, 0, 1)                 # 正好是这十六个颜色的不动，夹在两个颜色中间的，隔一个点放一个
    a += (np.tile(b, (a.shape[0] // 4 + 1, a.shape[1] // 4 + 1))[:a.shape[0], :a.shape[1]] * between * 34)[..., None]
    a = INKS[near(a).argmin(-1)].astype(np.uint8)
    a = a.repeat(DOT, 0).repeat(DOT, 1)
    st = Stage(look=PLAIN)
    st.over(lambda pen: pen.image(to_image(np.dstack([a, np.full(a.shape[:2], 255, np.uint8)]))))
    return st


# ---------- 每种画风的字和后期。做一部片子，这一行写在 film.py 的 Film(…, skin=…) 里 ----------

SKINS = {
    '大样': (blocks, Skin(look=PLAIN, under='', shadow=0, ink='#ffd23f', hot='#ffd23f')),
    '电影光': (D.shot_dock, Skin()),
    '剪纸': (paper, Skin(ink='#f6ead0', hot='#f7a45c', under='', shadow=.5, look=PLAIN, hold=2, pure=True)),
    '扁平': (flat, Skin(ink='#ffffff', hot='#ffb347', under='', shadow=0, look=PLAIN, pure=True)),
    '线稿': (line, Skin(ink='#24211d', hot='#d9500f', under='', shadow=1, look=PLAIN, pure=True)),
    '像素': (pixel, Skin(ink='#efe6cf', hot='#f2a33c', under='', shadow=.6, look=PLAIN, hold=3, pure=True)),
}


def cell(name, t=1.9, T=4.4, words=True):
    """一格：换上这种画风的字和后期，画，写字幕。"""
    fn, skin = SKINS[name]
    wear(skin)
    stage.new_shot(name)
    st = fn(t, T)
    if words and name != '大样':
        text.subtitle(st.pen, '最后一只箱子，吊上了船', 2.0, T, '最后一只')
    return post.finish(st.frame(), st.look)


if __name__ == '__main__':
    w, h = (800, 450) if W > H else (450, 800)
    ims = [cv2.resize(cell(n), (w, h), interpolation=cv2.INTER_AREA) for n in SKINS]
    grid = np.vstack([np.hstack(ims[:3]), np.hstack(ims[3:])])
    sf, pen = sheet(grid.shape[1], grid.shape[0])
    pen.image(to_image(np.dstack([grid, np.full(grid.shape[:2], 255, np.uint8)])))
    for i, n in enumerate(SKINS):                                              # 左上角写上名字
        x, y = i % 3 * w + 18, i // 3 * h + 16
        pen.fill(box(x, y, 34 * len(n) + 26, 50, 8), '#101318', .82)
        pen.text(n, x + 13, y + 38, 34, '#ffffff', 'sans', 800, 'start')
    render.save(pathlib.Path(__file__).with_suffix('.jpg'), to_array(sf)[..., :3], 92)
