"""手。先摆姿势，再说从哪边看；手背手心、哪根手指在东西前面，都是算出来的。

用一只手之前先答四句话，答不上来就别画手：
  1. 谁的手？他站在画面的哪一边？            → shoulder（肩膀在哪，必填，胳膊从那里连过来）
  2. 他面朝哪？左手还是右手？                → side
  3. 我们看见的是手背、手心，还是拇指那一侧？  → look=(翻, 仰, 转)
  4. 他在拿什么，指头从哪边绕过去？           → holding（杆、板、球），手指自己弯下去碰到为止

    h = Hand(grip(Rod(14)), look=(20, -10, 60), at=(980, 520), shoulder=(620, 420, 160), size=230)
    h.back(pen); 画杆子(pen); h.front(pen)     # 先画手的后半，再画东西，再盖上压在前面的手指

look：翻 0 是手背、90 是拇指那一侧、180 是手心；仰 正数指尖朝我们翘；转 顺时针几度，0 指尖朝上。
从人背后看他往前伸手，看见的是手背；看他背在身后的手，看见的是手心。
"""
import math

import numpy as np

from .draw import H, W, dim, mix, rgb, to_image
from .light import Lamp
from .solid import Solid, turn_x, turn_y, turn_z, unit
from .stage import notice

# ---------- 骨头：右手，腕在原点，指尖朝上，手背朝我们，拇指在左。从腕到中指尖 190 ----------
FINGERS = ('index', 'middle', 'ring', 'little')
ROOT = {'index': (-27, 88, 0), 'middle': (-6, 92, 1.5), 'ring': (15, 87, 0), 'little': (33, 77, -3)}
BONE = {'index': (43, 26, 20), 'middle': (48, 30, 21), 'ring': (44, 28, 21), 'little': (34, 20, 18)}
THICK = {'index': (10.4, 9.2, 8.2, 7.2), 'middle': (10.8, 9.5, 8.4, 7.3),
         'ring': (10.2, 9.0, 7.9, 6.9), 'little': (9.0, 7.9, 6.9, 6.1)}
SPLAY = {'index': -7, 'middle': -1, 'ring': 5, 'little': 12}
THUMB_ROOT, THUMB_BONE, THUMB_THICK = (-17, 17, -7), (43, 33, 26), (14.5, 12.6, 10.8, 9.2)
SKIN = {'light': '#eecbb4', 'warm': '#dfb497', 'tan': '#c39272', 'deep': '#835a42'}


def pose(index=(12, 16, 10), middle=(14, 20, 12), ring=(17, 23, 13), little=(20, 24, 14), thumb=(38, 22, 12, 14, 30), splay=1.0):
    """每根手指三个弯（掌指、近节、远节，度）；拇指是（往外张, 往掌心转, 掌指弯, 指间弯, 扭）。"""
    return dict(index=tuple(index), middle=tuple(middle), ring=tuple(ring), little=tuple(little), thumb=tuple(thumb), splay=splay)


REST = pose()
# 垂在身边，放松
HANG = pose((20, 26, 16), (26, 30, 18), (30, 32, 20), (34, 32, 20), (16, 34, 18, 16, 50), .3)
OPEN = pose((4, 6, 4), (3, 5, 3), (5, 6, 4), (7, 8, 5), (52, 12, 4, 6, 25), 1.7)
FLAT = pose((6, 8, 5), (5, 8, 5), (7, 9, 5), (9, 10, 6), (24, 14, 6, 8, 30), .6)
POINT = pose((4, 5, 3), (80, 100, 62), (84, 102, 64), (86, 98, 62), (6, 54, 14, 48, -55), .4)
FIST = pose((84, 104, 66), (86, 106, 66), (87, 106, 66), (88, 102, 64), (9, 54, 13, 47, -73), .3)        # 拇指压在食指和中指外面
PRESS = pose((34, 30, 14), (38, 34, 16), (48, 48, 26), (52, 50, 28), (24, 20, 16, 20, 40), .7)      # 按电键、按钮


def blend(p, q, u):
    """两个姿势之间走到几成：张开的手慢慢攥上，就在中间取五六格。"""
    mixed = {k: tuple(a + (b - a) * u for a, b in zip(p[k], q[k])) for k in p if k != 'splay'}
    return dict(mixed, splay=p['splay'] + (q['splay'] - p['splay']) * u)


def bones(p):
    """姿势 → 每根指头的四个关节点、每一节的方向、指背朝哪。"""
    j, d, o = {}, {}, {}
    for f in FINGERS:
        a = math.radians(SPLAY[f] * p['splay'] * (1 - .75 * min(1, max(0, p[f][0]) / 95)))
        ahead, t = np.array([math.sin(a), math.cos(a), 0]), 0.0
        j[f], d[f], o[f] = [np.array(ROOT[f], float)], [], []
        for length, bend in zip(BONE[f], p[f]):
            t += math.radians(bend)
            d[f].append(math.cos(t) * ahead + np.array([0, 0, -math.sin(t)]))
            o[f].append(math.sin(t) * ahead + np.array([0, 0, math.cos(t)]))
            j[f].append(j[f][-1] + d[f][-1] * length)
    out, over, b1, b2, twist = p['thumb']
    a, b, w = math.radians(out), math.radians(over), math.radians(twist)
    m = math.cos(b) * np.array([-math.sin(a), math.cos(a), 0]) + np.array([0, 0, -math.sin(b)])
    back = np.array([-math.cos(w), 0, math.sin(w)])
    back = unit(back - m * (back @ m))
    axis = np.cross(m, -back)
    j['thumb'], d['thumb'], o['thumb'], t = [np.array(THUMB_ROOT, float)], [], [], 0.0
    for length, bend in zip(THUMB_BONE, (0, b1, b2)):
        t += math.radians(bend)
        rot = lambda v: v * math.cos(t) + np.cross(axis, v) * math.sin(t) + axis * (axis @ v) * (1 - math.cos(t))
        d['thumb'].append(rot(m))
        o['thumb'].append(rot(back))
        j['thumb'].append(j['thumb'][-1] + d['thumb'][-1] * length)
    return j, d, o


# ---------- 手里的东西（手自己的坐标） ----------


class Rod:
    """杆子、把手、杯子。r 是半径，axis 是杆子的方向，默认横在掌心。"""

    def __init__(self, r=14.0, center=None, axis=(1, -.2, 0)):
        self.r, self.a = r, unit(axis)
        self.c = np.array(center if center is not None else (0, 70, -13 - r), float)
        self.thumb = self.c + np.array([-r - 20, -26, -r * .5])                  # 粗的（杯子）：拇指在食指对面

    def gap(self, p):
        q = p - self.c
        return np.linalg.norm(q - (q @ self.a)[..., None] * self.a, axis=-1) - self.r

    def nearest(self, p):
        q = p - self.c
        n = unit(q - (q @ self.a) * self.a)
        return self.c + (q @ self.a) * self.a + n * self.r, n

    def middle(self, view, x, y):
        """画面上 (x, y) 那里，东西的中线有多深。手比它近，就在前面。"""
        c, a = view @ self.c, view @ self.a
        k = a[0] ** 2 + a[1] ** 2
        t = ((x - c[0]) * a[0] + (y - c[1]) * a[1]) / k if k > .02 else 0
        return c[2] + t * a[2]


class Plate:
    """薄的：纸、表、手机、票、盘子边。四根手指平着托在背面，拇指压在前面。at 是手捏在掌心上面多高的地方，thick 是厚。"""

    def __init__(self, at=(-4, 116), thick=6.0):
        self.n, self.h = np.array([0.0, 0, 1]), thick / 2
        self.c = np.array([at[0], at[1], -14.5 - self.h], float)
        side = self.n if self.n[2] < 0 else -self.n      # 拇指压在手心那一面，四根手指在背面托着
        self.thumb = self.c + side * 20 + np.array([-8, -14, 0])

    def gap(self, p):
        return np.abs((p - self.c) @ self.n) - self.h

    def nearest(self, p):
        s = 1.0 if (p - self.c) @ self.n > 0 else -1.0
        return p - self.n * ((p - self.c) @ self.n) + self.n * s * self.h, self.n * s

    def middle(self, view, x, y):
        c, n = view @ self.c, view @ self.n
        return c[2] - ((x - c[0]) * n[0] + (y - c[1]) * n[1]) / (n[2] if abs(n[2]) > .05 else math.copysign(.05, n[2]))


class Ball:
    def __init__(self, r=30.0, center=None):
        self.r = r
        self.c = np.array(center if center is not None else (-2, 82, -14 - r), float)
        self.thumb = self.c + np.array([-r * .7, -r * .5, -r * .7])

    def gap(self, p):
        return np.linalg.norm(p - self.c, axis=-1) - self.r

    def nearest(self, p):
        n = unit(p - self.c)
        return self.c + n * self.r, n

    def middle(self, view, x, y):
        return (view @ self.c)[2]


def grip(thing, fingers=FINGERS, start=REST, thumb_at=None, soft=1.0):
    """自己握上去：手指一节一节往下弯，碰到东西就停；拇指去找对面。返回 (姿势, 东西)。"""
    p = dict(start)
    if isinstance(thing, Plate):
        p.update(index=(2, 3, 2), middle=(3, 3, 2), ring=(3, 3, 2), little=(3, 3, 2), splay=1.1)
        fingers = ()
    u = np.linspace(0, 1, 9)[:, None]
    for f in fingers:
        q = [min(p[f][0], 6.0), 2.0, 1.0]
        for i, most in enumerate((92, 108, 74)):
            while q[i] < most:
                q[i] += 3.0
                p[f] = tuple(q)
                j = bones(p)[0][f]
                r = THICK[f][i] + (THICK[f][i + 1] - THICK[f][i]) * u[:, 0]
                if (thing.gap(j[i] * (1 - u) + j[i + 1] * u) - r).min() < -soft:
                    break
    if thumb_at is not False:
        p['thumb'] = _thumb_to(p, thing, thumb_at)
    return p, thing


def _thumb_to(p, thing, target):
    """拇指肚贴到东西的另一面。五个关节一点一点试，哪样最近用哪样。"""
    c, n = thing.nearest(np.array(thing.thumb if target is None else target, float))
    if target is None and isinstance(thing, Rod) and thing.r < 24:         # 攥细杆子：拇指压在食指和中指外面，不塞进指缝
        j = bones(p)[0]
        m = j['index'][2] * .42 + j['index'][3] * .18 + j['middle'][2] * .40
        n = thing.nearest(m)[1]
        c = m + n * 9
    lo, hi = np.array([-10, -10, -20, -20, -95.]), np.array([72, 86, 62, 80, 95.])
    x, step = np.array(p['thumb'], float), 16.0

    def miss(v):
        j, _, o = bones({**p, 'thumb': tuple(v)})
        tip = j['thumb'][2] * .4 + j['thumb'][3] * .6 - o['thumb'][2] * THUMB_THICK[3]
        return np.linalg.norm(tip - c) + 14 * (1 - o['thumb'][2] @ n) + .05 * np.abs(v - np.array(REST['thumb'])).sum()

    best = miss(x)
    while step > .8:
        moved = False
        for i in range(5):
            for s in (step, -step):
                y = x.copy()
                y[i] = np.clip(y[i] + s, lo[i], hi[i])
                m = miss(y)
                if m < best - 1e-3:
                    x, best, moved = y, m, True
        if not moved:
            step *= .5
    return tuple(x)


# ---------- 画 ----------


def two_bones(a, b, l1, l2, pole):
    """两节胳膊（腿）：肩在 a、腕在 b，肘往 pole 那边拐。够不着就伸直。"""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = np.linalg.norm(b - a)
    if d >= (l1 + l2) * .999:
        return a + (b - a) * l1 / (l1 + l2)
    k = np.clip((l1 * l1 + d * d - l2 * l2) / (2 * max(d, 1e-6) * l1), -1, 1)
    e = unit(b - a)
    side = np.asarray(pole, float) - e * (np.asarray(pole, float) @ e)
    return a + e * l1 * k + unit(side) * l1 * math.sqrt(1 - k * k)


def add_hand(solid, p, basis=np.eye(3), origin=(0, 0, 0), k=1.0, group='skin', empty=True):
    """把一只手接进一副身子里（figure.py 也用它）。basis 是手的朝向，k 是大小，empty 是手里没拿东西。返回指甲、关节的位置。"""
    j, d, o = bones(p)
    put = lambda v: np.asarray(origin, float) + basis @ np.asarray(v, float) * k
    q = lambda v, r: (*put(v), r * k)
    # 手掌：四根掌骨、掌心的肉、拇指根和小指根两块、手腕，融成一片；关节再各鼓一点
    palm = [((-9, 4, -2), ROOT['index'], 14, 11), ((-3, 3, -1), ROOT['middle'], 14, 11.4),
            ((4, 3, -2), ROOT['ring'], 14, 10.8), ((9, 4, -3), ROOT['little'], 13, 9.4),
            ((-12, 10, -8), j['thumb'][1], 14, 12.6), ((14, 16, -9), (29, 58, -9), 12, 9.5),
            ((-6, -12, -2), (-9, 14, -5), 13, 13), ((7, -12, -2), (10, 16, -6), 13, 12),
            (j['thumb'][0] * .35 + j['thumb'][1] * .65, (-20, 62, -3), 9, 8)]                  # 虎口
    for a, b, ra, rb in palm:
        solid.tube(group, [q(a, ra), q(b, rb)], 9 * k)
    solid.ball(group, put((2, 52, -6)), (31 * k, 38 * k, 10 * k), 12 * k, basis)
    for f in FINGERS:
        high = 2.2 + 2.2 * min(1, max(0, p[f][0]) / 80)
        solid.ball(group, put(np.array(ROOT[f]) + [0, 1, high]), THICK[f][0] * .92 * k, 5 * k)
        if empty and sum(p[f]) > 215:                                                          # 攥紧了，指头中间的肉挤满，不留洞
            solid.ball(group, put(sum(j[f]) / 4), THICK[f][0] * .96 * k, 4 * k)
    tips = {}
    for f in FINGERS:
        for i in range(3):
            solid.tube(group, [q(j[f][i], THICK[f][i]), q(j[f][i + 1], THICK[f][i + 1])], (6, 2.5, 2.5)[i] * k)
        tips[f] = (len(solid.parts) - 1, put(j[f][2]), basis @ d[f][2], basis @ o[f][2], BONE[f][2] * k, THICK[f][3] * k)
    for i in (1, 2):
        solid.tube(group, [q(j['thumb'][i], THUMB_THICK[i]), q(j['thumb'][i + 1], THUMB_THICK[i + 1])], 3 * k)
    tips['thumb'] = (len(solid.parts) - 1, put(j['thumb'][2]), basis @ d['thumb'][2], basis @ o['thumb'][2], THUMB_BONE[2] * k,
                     THUMB_THICK[3] * k)
    return dict(tips=tips, joints={f: [put(v) for v in j[f]] for f in j})


def paint_nails(relief, info, skin, strength=1.0):
    """指甲、指尖和关节的一点红。照骨头的方向算位置，转到哪个角度都贴在指背上。"""
    p = relief.local()
    flip = np.array([1, -1, 1])
    base = np.array(rgb(skin), np.float32)
    for f, (part, root, d, o, length, r) in info['tips'].items():
        m = relief.part == part
        if not m.any():
            continue
        q = p[m] - root
        u, v = q @ d / length, q @ np.cross(d, o) / r
        up = relief.normal[m] @ ((relief.view @ o) * flip)
        edge = ((u - .72) / .40) ** 4 + (v / .80) ** 4
        nail = np.clip((1 - edge) * 5, 0, 1) * np.clip((up - .25) * 4, 0, 1) * strength
        rimmed = nail * np.clip((edge - .45) * 2.2, 0, 1)
        c = relief.albedo[m]
        c = c + (base * np.array([1.0, .72, .66]) - c) * (np.clip(u - .2, 0, 1) * .22)[:, None]
        c = c + (np.array(mix(skin, '#ffe9df', .55), np.float32) - c) * (nail * .75)[:, None]
        relief.albedo[m] = c * (1 - .30 * rimmed)[:, None]


class Hand:
    """一只连着胳膊的手。shoulder 是从 at 量到肩膀的 (右几, 下几, 朝我们几)，必填：没有肩膀的手就是凭空伸出来的。

    at 写它真在画面上的位置：画面外的那一截不算，先写 (0, 0) 再用 draw(pen, dx, dy) 大段挪过去，胳膊会缺一块。
    draw、back、front 的 dx、dy 只用来小小地动：敲一下、抖一下。
    """

    def __init__(self, pose_, look, at, shoulder, size=190.0, side='right', anchor=None, elbow=(0, 1, 0),
                 skin='warm', sleeve='#2b3a57', cuff='#e9e2d4', trim='', lamp=Lamp(), thick=1.0):
        p, self.thing = pose_ if isinstance(pose_, tuple) else (pose_, None)
        k = size / 190.0
        yaw, pitch, roll = look
        m = -1.0 if side == 'left' else 1.0
        view = turn_z(roll) @ turn_x(pitch) @ turn_y(yaw * m) @ np.diag([m, 1.0, 1.0])
        self.view, self.k, self.at = view, k, at
        s = Solid()
        info = add_hand(s, p, empty=self.thing is None)
        anchor = np.array(anchor if anchor is not None else (self.thing.c if self.thing else (0, 60, 0)), float)
        back = lambda v: view.T @ (np.asarray(v, float) * np.array([1, -1, 1]) / k)        # 画面上的一段 → 手的坐标
        sh = anchor + back(shoulder)
        wrist = np.array([0, -4, -1.5])
        el = two_bones(sh, wrist, 305, 268, view.T @ (np.asarray(elbow, float) * np.array([1, -1, 1])))
        arm = unit(el - wrist)
        bend = math.degrees(math.acos(np.clip(arm @ np.array([0, -1, 0]), -1, 1)))
        far = np.linalg.norm(sh - wrist)
        if bend > 62 or far > 640:
            easy = view @ (np.array([0, -540, 60.0]) + wrist - anchor) * k                # 胳膊顺着手伸直的时候，肩膀在哪
            why = f'手腕折了 {bend:.0f} 度，人做不到' if bend > 62 else f'肩膀太远，胳膊要伸长到 {far / 573:.1f} 倍'
            notice(f'{why}。shoulder 改到 ({easy[0]:.0f}, {-easy[1]:.0f}, {easy[2]:.0f}) 附近就顺了，或者改 look 的第三个数。')
        g = lambda v, r: (*v, r * thick)
        s.tube('skin', [g(wrist + arm * 2, 17), g(wrist + arm * 46, 19)], 10)
        s.tube('cuff', [g(wrist + arm * 24, 24.5), g(wrist + arm * 60, 26)])
        s.tube('sleeve', [g(wrist + arm * 38, 28), g(wrist + arm * 130, 33), g(el, 38), g(el + unit(sh - el) * 120, 44), g(sh, 52)], 14)
        s.tube('trim' if trim else 'sleeve', [g(wrist + arm * 38, 29.4), g(wrist + arm * 56, 30.6)])
        flat = view @ anchor * k
        x0, y0 = at[0] - flat[0], at[1] + flat[1]                                         # 腕子在画面的哪里；画面外的不算
        r = self.relief = s.render(view, k, window=(-140 - x0, -140 - y0, W + 140 - x0, H + 140 - y0))
        skin = SKIN.get(skin, skin)
        r.color(dict(skin=skin, cuff=cuff, sleeve=sleeve, trim=trim or sleeve))
        paint_nails(r, info, skin)
        r.decal(lambda pen: self._folds(pen, wrist, arm, el, sh, sleeve, thick), 'sleeve')
        ax, ay = r.xy(anchor)
        img, left, top = r.lit(lamp)
        self.x, self.y = at[0] - ax + left, at[1] - ay + top
        self.whole = to_image(img)
        self.near = None
        if self.thing is not None:
            h, w = r.depth.shape
            x = (np.arange(w) + .5 - r.org[0])[None] / (k * r.ss)
            y = -(np.arange(h) + .5 - r.org[1])[:, None] / (k * r.ss)
            ahead = (r.depth / (k * r.ss) > self.thing.middle(view, x, y)) & r.where('skin')
            self.near = to_image(r.lit(lamp, mask=ahead.astype(np.float32))[0])
        j = info['joints']
        tip = lambda f: tuple(np.array(at) + np.array(r.xy(j[f][3])) - np.array([ax, ay]))
        self.tips = {f: tip(f) for f in j}
        self.wrist = tuple(np.array(at) + np.array(r.xy(wrist)) - np.array([ax, ay]))

    def _folds(self, pen, wrist, arm, el, sh, color, thick):
        """袖子上的褶：从胳膊肘里侧散开几道，袖口上面堆两道。大而软，别画成一道道黑线。"""
        k = self.k * thick
        w, e, s = (np.array(self.relief.xy(v)) for v in (wrist, el, sh))
        dark, lit = dim(color, .42), mix(color, '#ffffff', .20)

        def fold(pts, width, a):
            pen.brush([tuple(p) for p in pts], dark, width * k, a, blur=width * .34 * k)
            pen.brush([(p[0] - 3 * k, p[1] - width * .42 * k) for p in pts], lit, width * .55 * k, a * .5, blur=width * .24 * k)

        for a, b, near in ((e, w, True), (e, s, False)):
            d = b - a
            m = np.hypot(*d)
            if m < 60 * k:
                continue
            d /= m
            n = np.array([-d[1], d[0]])
            inner = (s if near else w) - e
            n = n if n @ inner > 0 else -n           # 朝着胳膊肘里侧
            for reach, lean, width, alpha in ((44, 10, 15, .50), (78, 40, 12, .38), (112, 78, 10, .26)):
                fold([a + n * 32 * k + d * lean * .3 * k, a + n * 8 * k + d * (lean + 16) * k, a - n * 20 * k + d * reach * k], width,
                     alpha)
            if near and m > 170 * k:
                for u, width, alpha in ((66, 11, .34), (92, 9, .22)):
                    fold([b - d * u * k + n * 26 * k, b - d * (u + 9) * k, b - d * (u + 2) * k - n * 22 * k], width, alpha)

    def back(self, pen, dx=0.0, dy=0.0):
        pen.image(self.whole, self.x + dx, self.y + dy)

    def front(self, pen, dx=0.0, dy=0.0):
        if self.near is not None:
            pen.image(self.near, self.x + dx, self.y + dy)

    def draw(self, pen, dx=0.0, dy=0.0):
        self.back(pen, dx, dy)
