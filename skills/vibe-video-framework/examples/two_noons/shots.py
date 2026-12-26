"""每个镜头一个函数：t 是这一镜走了几秒，T 是一共几秒，返回一个 Stage。"""
from kit import *
from props import *

# ---------- 一、慢了两分钟（1853） ----------

DAWN = Lamp(dx=-.75, dy=-.62, z=.42, key='#ffe9c6', hi=1.06, dark='#57627e', amb=.34, lo=.16, rim='#ffe2ad', ra=.92, rw=4.0)


def dawn_mist(pen):
    pen.fill(box(-200, -200, 2320, 1480), lin((0, -100), (0, 1000),
                                              [(0, '#3d4a5c'), (.38, '#8a7f70'), (.62, '#d9ab6c'), (.80, '#8c6d4c'), (1, '#2a2724')]))
    glow(pen, 520, 520, 900, '#ffd489', .85, 620)
    glow(pen, 520, 540, 330, '#fff0c8', .9)
    for x, h, w in ((180, 520, 11), (1370, 470, 10), (1720, 610, 14)):                    # 远处的电线杆，虚的
        pen.fill(box(x, 760 - h, w, h + 60), '#4b4137', .75)
        for k in (0, 44):
            pen.fill(box(x - 70, 800 - h + k, 140 + w, 8), '#4b4137', .7)
    pen.fill(blob([(-200, 800), (400, 740), (900, 770), (1500, 730), (2120, 790), (2120, 1300, 0), (-200, 1300, 0)]), '#3b332b', .9)


def watch_shot_hand():
    return Hand(grip(Plate(at=(-8, 118), thick=16)), look=(172, 6, -42), at=(1108, 602), shoulder=(1900, 1500, 300), size=1120,
                side='right', elbow=(.3, 1, 0), skin='light', sleeve='#25304a', cuff='#e6dcc8', trim='#c39a4e', lamp=DAWN)


def shot_watch(t, T):
    st = Stage(push(t, T, .05, y=-6), look=DAY.but(bloom=.30, contrast=1.09))
    st.still('雾', dawn_mist, depth=.35, blur=10)
    h = keep('手', watch_shot_hand)
    ghost = 2.0 * ease((t - .75) / 1.1)

    def draw(pen):
        with pen.at(960, 480, -7 + .6 * noise(t * .9, 3), 1):
            pen.fill(oval(24, 34, 262), '#1c130a', .42, blur=34)
        h.back(pen)
        with pen.at(960, 480, -7 + .6 * noise(t * .9, 3)):
            watch(pen, 212, 7 * 60 + 58, 20 + int(t * 5) / 5, ghost)
        h.front(pen)

    st.live(draw)
    st.over(lambda pen: dust(pen, t, (200, 120, 1500, 640), 46, '#ffe7b8', .55, 5))
    st.over(lambda pen: shade(pen, 900, 480, 1500, 1000, '#141a28', .30))
    return st


# ---------- 二、同一段铁轨 ----------

SUNRISE = silhouette(dx=.75, dy=-.62, top='#3a322e', bottom='#141216', keep=.46, rim='#ffdf9c', ra=.95, rw=3.0)


def rails_sky(pen):
    pen.fill(box(-200, -200, 2320, 1480), lin((0, -60), (0, 860),
                                              [(0, '#4b5a68'), (.34, '#a08d74'), (.66, '#eab669'), (.88, '#f3c983'), (1, '#8d6b46')]))
    glow(pen, 960, 610, 980, '#ffdc94', .9, 640)
    glow(pen, 960, 620, 360, '#fff2cd', .95)
    pen.fill(oval(960, 622, 92), '#fff8e2', .95, blur=5)


def rails_far(pen):
    for y, c, a, seed in ((652, '#b98e5e', .75, 1), (692, '#8b6a4a', .85, 2)):                       # 两层雾里的树林
        rs = np.random.RandomState(seed)
        pts = [(-200, 900, 0), (-200, y, 0)]
        for i in range(48):
            pts.append((-180 + i * 48, y - rs.rand() * 46 - 20 * math.sin(i * .5 + seed)))
        pen.fill(blob(pts + [(2120, y, 0), (2120, 900, 0)]), c, a)
    pen.fill(box(-200, 610, 2320, 190), lin((0, 610), (0, 800), [(0, '#ffdba0', 0), (.6, '#ffdba0', .55), (1, '#ffdba0', .2)]))


def rails_bank(pen):
    pen.fill(box(-200, 757, 2320, 560), lin((0, 757), (0, 1040), [(0, '#4a3828'), (.14, '#30271f'), (.5, '#211d1c'), (1, '#1b1a1c')]))
    rs = np.random.RandomState(3)
    for i in range(420):                                                                             # 路基上的碎石，顶上一点亮
        x, y = -180 + rs.rand() * 2280, 772 + rs.rand() ** 2 * 120
        r = 2 + rs.rand() * 5
        pen.fill(oval(x, y, r * 1.4, r), '#1f1a18')
        pen.fill(oval(x - r * .2, y - r * .5, r, r * .4), '#e0ac66', .5 * max(0, 1 - abs(x - 960) / 1100))
    for i in range(60):
        pen.fill(box(-190 + i * 39, 757, 24, 11, 2), '#7a5a3c', .55)
    pen.fill(box(-200, 748, 2320, 10), '#1f1b1a')
    pen.fill(box(-200, 747, 2320, 3.4), lin((0, 0), (1920, 0), [(0, '#5e4a34'), (.5, '#ffe9b8'), (1, '#5e4a34')]))


def rails_grass(pen):
    rs = np.random.RandomState(8)
    for i in range(260):
        x = -160 + rs.rand() * 2240
        h = 60 + rs.rand() * 130 * (.45 + .9 * abs(x - 960) / 1100)
        lean = (rs.rand() - .4) * 46
        pen.brush([(x, 1130), (x + lean * .4, 1130 - h * .8), (x + lean, 1130 - h * 1.5)], '#121113', 7, 1, (1, 0))


def shot_rails(t, T):
    st = Stage(push(t, T, .05), look=DAY.but(bloom=.46, contrast=1.10, vignette=.62))
    st.still('天', rails_sky, depth=.15)
    st.still('树', rails_far, depth=.35, blur=5)
    k, v = 1.12, 92.0
    left, right = lambda s: 640 + v * s, lambda s: 1280 - v * s

    def draw(pen):
        smoke(pen, t, lambda s: left(s) - 134 * k, 748 - 338 * k, k, wind=-70, seed=2)
        smoke(pen, t, lambda s: right(s) + 134 * k, 748 - 338 * k, k, wind=70, seed=5)
        train(pen, left(t), 748, k, v * t / k + 40, 1, False, '左', SUNRISE)
        train(pen, right(t), 748, k, v * t / k + 95, 1, True, '右', SUNRISE)
        for x, s in ((left(t) - 58 * k, 1), (right(t) + 58 * k, -1)):                                # 两盏头灯
            glow(pen, x, 748 - 229 * k, 150, '#fff0c4', .75 + .06 * noise(t * 5, s))
            beam(pen, [(x, 748 - 240 * k), (x + s * 330, 748 - 300 * k), (x + s * 330, 748 - 120 * k), (x, 748 - 218 * k)], (x, 520),
                 (x + s * 330, 540), '#fff0c8', .34, 9)
        for x, s in ((left(t), -1), (right(t), 1)):                                                   # 车轮边漏的汽
            for i in range(5):
                u = (t * 1.3 + i / 5) % 1
                pen.fill(oval(x + s * (70 + 190 * u) * k, 744 - 24 * u, 26 + 60 * u, 14 + 26 * u), '#ffe9c6', .28 * (1 - u) * min(1, u * 6),
                         blur=10)

    st.live(draw)
    st.still('路基', rails_bank, depth=1.0)
    st.still('草', rails_grass, depth=1.7, blur=6)
    st.over(lambda pen: shade(pen, 960, 560, 1420, 900, '#1c2330', .30))
    return st


# ---------- 三、没能回家 ----------


def stone(pen, x, y, r, seed, warm, cool):
    """一块碎石：先一整块暗的，再切几个面，朝光的面亮。"""
    rs = np.random.RandomState(seed)
    n = rs.randint(6, 9)
    ang = np.sort((np.arange(n) + rs.rand(n) * .62) / n * 6.283)
    rad_ = r * (.78 + .34 * rs.rand(n))
    p = [(x + math.cos(a) * q * 1.12, y + math.sin(a) * q * .84) for a, q in zip(ang, rad_)]
    soft = [(px, py, .34) for px, py in p]
    pen.fill(blob([(px + r * .12, py + r * .20, .5) for px, py in p]), '#07080b', .62, blur=r * .10)
    pen.fill(blob(soft), cool)
    c = (x + (rs.rand() - .62) * r * .42, y - r * (.16 + rs.rand() * .22))
    with pen.clip(blob(soft)):
        for i in range(n):
            a, b = p[i], p[(i + 1) % n]
            nx, ny = (a[0] + b[0]) / 2 - x, (a[1] + b[1]) / 2 - y
            m = math.hypot(nx, ny)
            lit = max(0, (-nx * .72 - ny * .62) / m)
            pen.fill(poly([c, a, b]), mix(cool, warm, .10 + .86 * lit ** 1.2))
        for _ in range(int(r * .5)):
            sx, sy = x + (rs.rand() - .5) * 2.1 * r, y + (rs.rand() - .5) * 1.7 * r
            pen.fill(oval(sx, sy, .8 + rs.rand() * 2.0), '#0b0c10' if rs.rand() < .6 else warm, .30)
        pen.line(blob(soft), '#0a0b0f', r * .05, .5, blur=r * .03)
    pen.rim(blob(soft), warm, -r * .030, -r * .028, 1.6, .85)


def ballast(pen):
    pen.fill(box(-200, -200, 2320, 1480), '#0c0e13')
    rs = np.random.RandomState(12)
    spots = [(gx * 176 - 150 + (gy % 2) * 88 + (rs.rand() - .5) * 74,
              gy * 128 - 120 + (rs.rand() - .5) * 60) for gy in range(12) for gx in range(14)]
    for i, (x, y) in enumerate(sorted(spots, key=lambda q: q[1])):
        near = max(0, 1 - math.hypot((x - 860) / 1150, (y - 430) / 640))
        w = mix('#5b5148', '#e2b57c', near ** 1.1)
        stone(pen, x, y, 78 + rs.rand() * 46, 100 + i, w, mix('#23272f', '#3a3b40', near))


def ballast_near(pen):
    """表旁边的一圈是清楚的，远了就虚掉：满地都是石头，眼睛还是先落在表上。"""
    with pen.group():
        ballast(pen)
        pen.fill(box(-300, -300, 2600, 1700), rad((930, 500), 720, [(0, '#ffffff', 1), (.46, '#ffffff', 1), (1, '#ffffff', 0)], .74),
                 mode='DstIn')


def one_rail(pen):
    """画面上头横着的一根钢轨：交代这是在铁路上。"""
    with pen.at(960, 40, -4.5):
        pen.fill(box(-1300, 96, 2600, 60), '#050608', .75, blur=16)
        pen.fill(box(-1300, -96, 2600, 190), lin((0, -96), (0, 94),
                                                 [(0, '#40454e'), (.10, '#cdb189'), (.17, '#fff0cf'), (.30, '#a98f6d'), (.36, '#3c3a3c'),
                                                  (.60, '#24262c'), (.84, '#5c4a3a'), (1, '#1a1a1d')]))


def shot_stopped(t, T):
    st = Stage(push(t, T, .045), look=DAY.but(bloom=.22, sat=.94, vignette=.80, contrast=1.10))
    st.still('碎石虚', ballast, blur=11)
    st.still('碎石', ballast_near)
    st.still('钢轨', one_rail, depth=1.05, blur=7)

    def draw(pen):
        with pen.at(950, 505, 0):
            pen.fill(oval(46, 62, 232, 214), '#040507', .80, blur=26)
            chain(pen, [(-100, -272), (-230, -300), (-350, -214), (-500, -250), (-640, -170), (-830, -196)], 21, 44)
            with pen.at(rot=-21):
                watch(pen, 188, 7 * 60 + 58, 31, cracked=True)
        pen.fill(box(-200, -200, 2320, 1480), rad((900, 480), 1150,
                                                  [(0, '#ffcf8c', .20), (.40, '#ffcf8c', .04), (.7, '#0a1222', .34), (1, '#0a1222', .60)]))
        for i in range(7):                                                                           # 贴着地面飘过去的汽
            u = (t * .085 + i / 7) % 1
            pen.fill(oval(-300 + 2500 * u, 210 + 110 * (i % 4) + 20 * math.sin(i * 2 + t), 420, 90), '#d8dde6', .10 * math.sin(math.pi * u),
                     blur=46)

    st.live(draw)
    return st


# ---------- 四、片名 ----------


def title_sky(pen):
    pen.fill(box(-200, -200, 2320, 1480), lin((0, -80), (0, 900),
                                              [(0, '#223a47'), (.36, '#5d7069'), (.66, '#c8975c'), (.90, '#e2a75e'), (1, '#7b573a')]))
    glow(pen, 960, 430, 1000, '#ffcf80', .62, 760)


def title_town(pen):
    pen.fill(box(-200, 815, 2320, 60), lin((0, 815), (0, 875), [(0, '#ffcf8c', 0), (1, '#ffcf8c', .5)]))
    town(pen, -160, 560, 868, 4, '#3a332f', '#292423', '#ffc873', 1.0, .30)
    town(pen, 1330, 2090, 868, 9, '#3a332f', '#292423', '#ffc873', 1.05, .30)
    steeple(pen, 420, 872, 330, '#3f3833', '#2a2524', '#ffd48a')
    steeple(pen, 1560, 872, 292, '#3f3833', '#2a2524', '#ffd48a')
    pen.fill(blob([(-200, 868, 0), (960, 852), (2120, 868, 0), (2120, 1300, 0), (-200, 1300, 0)]),
             lin((0, 852), (0, 1060), [(0, '#4b3b2c'), (.2, '#2b2624'), (1, '#1d1c1f')]))
    pen.fill(box(-200, 923, 2320, 4), lin((0, 0), (1920, 0), [(0, '#5e4a34'), (.5, '#ffdf9f'), (1, '#5e4a34')]))
    hooks = [pole(pen, x, 926, 250, '#231f1e') for x in (-60, 330, 720, 1110, 1500, 1890)]
    for a, b in zip(hooks, hooks[1:]):
        for p, q in zip(a, b):
            pen.line(wire(p, q, 26), '#231f1e', 1.8, .8)


def shot_title(t, T):
    """太阳就是钟面。针走到十二点，亮一下；退回去四分钟，再走到十二点，又亮一下。"""
    st = Stage(push(t, T, .045), look=DAY.but(bloom=.36, vignette=.58))
    st.still('天', title_sky, depth=.12)
    minute = keys(t, [(0, 717.2), (.5, 720), (1.75, 720), (2.5, 716), (3.5, 720)])                      # 两次正午都落在拍子上
    noon = max(1 - abs(t - .55) / .6, 1 - abs(t - 3.55) / .45, 0)

    def sun(pen):
        with pen.at(960, 420):
            glow(pen, 0, 0, 640, '#ffe0a0', .55 + .35 * noon)
            pen.fill(oval(0, 0, 336), '#a8672a', .75)
            dial(pen, 326, minute, None, ('#ffdf9d', '#e39a42'), '#8d5118', '#5c3010')

    st.live(sun, depth=.2)
    st.live(lambda pen: [pen.line(curve([(x - 13, y - 5 - 4 * math.sin(t * 7 + x)), (x, y), (x + 13, y - 5 - 4 * math.sin(t * 7 + x))]),
                                  '#3a2d25', 3.2)
                         for x, y in ((520 + t * 26, 300), (566 + t * 25, 276), (604 + t * 27, 316), (1380 + t * 20, 236))], depth=.4)
    st.still('镇', title_town)

    def cars(pen):
        x = -240 + 330 * t
        smoke(pen, t, lambda s: -240 + 330 * s - 134 * .5, 925 - 338 * .5, .5, n=18, wind=-40, a=.62, dark='#8a6a4c')
        train(pen, x, 925, .5, x / .5, 3, False, '小',
              silhouette(dx=.4, dy=-.8, top='#2c2522', bottom='#141216', keep=.42, rim='#ffd38a', rw=2.0))

    st.live(cars)
    st.over(lambda pen: shade(pen, 960, 500, 1420, 930, '#16202b', .34))
    return st


# ---------- 五、自己的中午 ----------

EARTH = (960, 2560, 1850)                                                                  # 弯弯的大地：圆心和半径
CITIES = ((1440, 0, 720), (960, 1, 700), (480, 2, 671))                                    # 从东到西；钟面上各是各的时间


def ground_at(x):
    cx, cy, r = EARTH
    return cy - math.sqrt(r * r - (x - cx) ** 2), math.degrees(math.asin((x - cx) / r))


def beam_night(pen):
    pen.fill(box(-200, -200, 2320, 1480), lin((0, -100), (0, 800), [(0, '#0f1c26'), (.6, '#1f3640'), (1, '#3c5355')]))
    rs = np.random.RandomState(5)
    for _ in range(130):
        pen.fill(oval(rs.rand() * 2200 - 140, rs.rand() ** 1.5 * 560, .7 + rs.rand() * 1.3), '#dfe8e4', .15 + .45 * rs.rand())


def beam_land(pen):
    cx, cy, r = EARTH
    pen.fill(oval(cx, cy, r), lin((0, 700), (0, 1060), [(0, '#3b5654'), (.10, '#253c40'), (.5, '#172730'), (1, '#131d26')]))
    pen.line(oval(cx, cy, r - 1), '#87a39a', 2.5, .6)
    for k in range(-15, 16):                                                               # 横贯大地的铁路
        a = k * 2.05 + 1
        with pen.at(cx, cy, a):
            pen.fill(box(-24, -r + 34, 48, 5), '#0f1a21', .8)
    for q in (31, 40):
        pen.line(oval(cx, cy, r - q), '#8a7a58', 2.4, .75)


def shot_beam(t, T):
    st = Stage(push(t, T, .035), look=NIGHT.but(bloom=.40, deblue=.30))
    st.still('夜', beam_night, depth=.15)
    sun = 1760 - 640 * min(t, 2) - (640 * (t - 2) - 320 * (t - 2) ** 2 if t > 2 else 0)      # 第 .5、1.25、2 秒正好在三座城头顶

    def light(pen):
        y = 170 + ((sun - 960) / 1000) ** 2 * 120
        g, _ = ground_at(clamp(sun, 60, 1860))
        glow(pen, sun, y, 330, '#ffdf9c', .75)
        pen.fill(oval(sun, y, 30), '#fff6da')
        for w, a in ((300, .20), (170, .26), (74, .34)):                                   # 正午：太阳正在头顶，光直直地下来
            pen.fill(poly([(sun - 16, y), (sun + 16, y), (sun + w / 2, g + 60), (sun - w / 2, g + 60)]),
                     lin((0, y), (0, g + 60), [(0, '#ffe9b4', a), (1, '#ffd489', a * .62)]), blur=w * .07, mode='Screen')

    st.live(light, depth=.5)
    for x, kind, minute in CITIES:
        y, rot = ground_at(x)
        on = smooth(x - sun, -40, 50)
        hit = clamp((x - sun) / 420) if sun < x else 0

        def one(pen, on=on, x=x, y=y, rot=rot, kind=kind, minute=minute, hit=hit):
            with pen.at(x, y + 6, rot):
                for name, c, a in (('暗', CITY_DIM, 1), ('亮', CITY_LIT, on)):
                    lit = name == '亮'
                    draw = lambda p: city(p, kind, 720 if lit else minute, c, lit)
                    if a > 0:
                        pen.image(*keep(('城', kind, name), lambda: sprite(draw, (-260, -500, 520, 580))), a=a)
                if hit:
                    top = {0: -260, 1: -214, 2: -181}[kind]
                    glow(pen, 0, top, 150, '#ffdf9c', .62 * (1 - hit * .55))
                    pen.line(oval(0, top, 40 + 190 * out(hit)), '#ffe2a6', 5 * (1 - hit), .9 * (1 - hit))

        st.live(one)
    st.still('地', beam_land)
    st.live(lambda pen: glow(pen, sun, ground_at(clamp(sun, 60, 1860))[0] + 14, 260, '#ffd68c', .55, 46))
    st.over(lambda pen: shade(pen, 960, 560, 1400, 860, '#0c1620', .40))
    return st


# ---------- 六、差十二分 ----------


def wood(pen, area, tone='#5a3a24', step=170, seed=1):
    """一面木板墙：竖着的板，每块深浅差一点，有木纹，缝里是暗的。"""
    x0, y0, w, h = area
    rs = np.random.RandomState(seed)
    pen.fill(box(x0, y0, w, h), tone)
    x = x0
    while x < x0 + w:
        k = .86 + rs.rand() * .26
        pen.fill(box(x, y0, step, h), lin((x, 0), (x + step, 0), [(0, dim(tone, k * 1.18)), (.5, dim(tone, k)), (1, dim(tone, k * .78))]))
        for _ in range(16):
            gx, a = x + rs.rand() * step, (rs.rand() - .5) * 16
            pen.line(curve([(gx, y0), (gx + a, y0 + h * .3), (gx - a, y0 + h * .7), (gx, y0 + h)]), dim(tone, .55), .8 + rs.rand() * 1.4,
                     .22)
        pen.fill(box(x - 2, y0, 4, h), '#0e0805', .8)
        pen.fill(box(x + 2, y0, 1.6, h), mix(tone, '#ffd9a0', .4), .35)
        x += step


def clocks_wall(pen):
    wood(pen, (-200, -200, 2320, 1480), '#4a3020', 193, 3)
    pen.fill(box(-200, 742, 2320, 26), lin((0, 742), (0, 768), [(0, '#a5764a'), (.2, '#6e4a2d'), (1, '#24150c')]))
    pen.fill(box(-200, 768, 2320, 40), '#070403', .55, blur=12)


def wall_clock(pen, x, y, r, minutes, seconds, city, slice_=None, slice_a=0.0):
    pen.fill(oval(x + 14, y + 40, r * 1.40), '#050302', .62, blur=30)
    with pen.at(x, y):
        pen.fill(oval(0, 0, r * 1.36), lin((-r, -r), (r, r), [(0, '#a26d3e'), (.42, '#6a4224'), (1, '#2b190d')]))
        pen.line(oval(0, 0, r * 1.33), '#d9a468', 2.4, .5)
        pen.line(oval(0, 0, r * 1.24), '#1f1108', 5, .8)
        ring_metal(pen, r, r * 1.13)
        dial(pen, r, minutes, None)
        if slice_a:
            a0, a1 = slice_
            end = a0 + (a1 - a0) * slice_a
            pen.fill(slice_of(r * .12, r * .87, a0, end), '#ffab2e', .42)
            pen.fill(slice_of(r * .87, r * .965, a0, end), '#ef8f12', .95)
        needle(pen, hand_at(seconds), r * .86, r * .016, '#8e2f22', .24, 'plain')
        pen.fill(oval(0, 0, r * .036), '#6b4a24')
        pen.fill(oval(0, 0, r * .98), rad((-r * .3, -r * .5), r * 1.9, [(0, '#ffffff', .10), (.5, '#ffffff', 0), (1, '#1a0d04', .34)]))
    y1 = y + r * 1.36 + 30
    pen.fill(box(x - 170, y1 + 4, 340, 62, 5), '#050302', .6, blur=9)
    pen.fill(box(x - 170, y1, 340, 58, 5), lin((x - 170, y1), (x + 170, y1 + 58),
                                               [(0, '#e9c37c'), (.35, '#b98842'), (.6, '#d9ab60'), (1, '#7c5524')]))
    pen.line(box(x - 163, y1 + 6, 326, 46, 3), '#5a3b16', 2, .8)
    pen.text(city, x, y1 + 41, 33, '#3a240c', 'roman', 700, spacing=4)


def hanging_lamp(pen, x, y, r=120, shade_color='#2f5a48'):
    pen.fill(box(x - 3, -200, 6, y + 200 - r * .5), '#1a120b')
    pen.fill(blob([(x - r, y, 0), (x - r * .66, y - r * .34), (x - r * .20, y - r * .62), (x + r * .20, y - r * .62),
                   (x + r * .66, y - r * .34), (x + r, y, 0)]),
             lin((x - r, 0), (x + r, 0), [(0, dim(shade_color, .55)), (.35, mix(shade_color, '#bfe5cf', .25)), (.6, shade_color),
                                          (1, dim(shade_color, .45))]))
    pen.fill(oval(x, y, r, r * .10), '#fff3cf')
    glow(pen, x, y + 8, r * 1.7, '#ffe3a0', .8, r * .7)


def shot_two_clocks(t, T):
    st = Stage(push(t, T, .045), look=LAMP.but(bloom=.24, vignette=.66))
    st.still('墙', clocks_wall)
    sec = int(t * 2) * 1.0 + ease((t * 2 % 1) / .3) - 1                                     # 一秒两格，每一格都有个停顿

    def draw(pen):
        wall_clock(pen, 600, 372, 196, 11 * 60 + 48, 24 + sec, 'WASHINGTON', (288, 360), ease((t - 1.15) / .9))
        wall_clock(pen, 1320, 372, 196, 12 * 60, 24 + sec, 'NEW YORK')

    st.live(draw)
    st.over(lambda pen: shade(pen, 960, 420, 1240, 960, '#33241d', .20))
    st.live(lambda pen: hanging_lamp(pen, 960, 118, 128))
    st.live(lambda pen: beam(pen, [(850, 122), (1070, 122), (1760, 900), (160, 900)], (960, 100), (960, 860), '#ffdf9f', .20, 24))
    st.over(lambda pen: dust(pen, t, (420, 160, 1080, 560), 34, '#ffe7b8', .45, 8))
    return st


# ---------- 七、六种时间 ----------

HALL = Lamp(dx=-.80, dy=-.55, z=.36, key='#ffe7bd', hi=.92, dark='#4c5566', amb=.30, lo=.24, rim='#ffe0a6', ra=.95, rw=3.4)


def hall_wall(pen):
    pen.fill(box(-200, -200, 2320, 1130), lin((0, 0), (0, 900), [(0, '#5b4a38'), (.5, '#7a6247'), (1, '#4c3b2c')]))
    for x in (-60, 1700):                                                                  # 两边的拱窗
        shape = blob([(x, 640, 0), (x, 210, .1), (x + 30, 90), (x + 130, 30), (x + 230, 90), (x + 260, 210, .1), (x + 260, 640, 0)])
        sky = ('#fff2cf', '#e8bd7c') if x < 0 else ('#8d8468', '#665741')                  # 左边那扇朝着太阳
        pen.fill(shape, lin((0, 30), (0, 640), [(0, sky[0]), (1, sky[1])]))
        with pen.clip(shape):
            for k in range(1, 4):
                pen.fill(box(x + k * 65 - 4, 0, 8, 700), '#3a2b1e')
            for k in range(6):
                pen.fill(box(x, 60 + k * 104, 270, 7), '#3a2b1e')
        pen.line(shape, '#3a2b1e', 16)
        pen.line(shape, '#a98755', 3, .7)
    pen.fill(box(-200, 640, 2320, 14), lin((0, 640), (0, 654), [(0, '#c69c66'), (1, '#4b3522')]))
    wood(pen, (-200, 654, 2320, 270), '#4e3524', 145, 7)
    pen.fill(box(-200, 905, 2320, 24), lin((0, 905), (0, 929), [(0, '#8a6440'), (1, '#24170e')]))
    pen.fill(box(-200, 926, 2320, 360), lin((0, 926), (0, 1100), [(0, '#5c4836'), (1, '#2c231d')]))
    for k in range(-14, 15):                                                               # 地砖往远处收
        pen.line(poly([(960 + k * 92, 928), (960 + k * 250, 1290)], False), '#1d1611', 2, .5)
    pen.fill(box(290, 118, 1340, 306, 6), '#0b0705', .6, blur=22)                           # 挂钟的木板
    pen.fill(box(290, 108, 1340, 300, 6), lin((290, 108), (1630, 408), [(0, '#70492c'), (.5, '#523420'), (1, '#331f12')]))
    pen.line(box(302, 120, 1316, 276, 4), '#c08f55', 2.4, .6)
    pen.text('DEPARTURES', 960, 164, 33, '#f0cf95', 'roman', 700, spacing=16)


def suitcase(pen, k):
    """提在手里的箱子，提手在原点。"""
    w, h = 150 * k, 104 * k
    pen.line(curve([(-26 * k, 14 * k), (-22 * k, -2 * k), (22 * k, -2 * k), (26 * k, 14 * k)]), '#2a1a10', 7 * k)
    pen.fill(box(-w / 2, 12 * k, w, h, 9 * k), lin((-w / 2, 0), (w / 2, 0), [(0, '#a8703d'), (.3, '#7c4e2a'), (1, '#3b2414')]))
    for x in (-.30, .30):
        pen.fill(box(x * w - 7 * k, 12 * k, 14 * k, h), '#4a2e18')
        pen.fill(box(x * w - 6 * k, 34 * k, 12 * k, 12 * k, 2 * k), '#e0b060')
    pen.line(box(-w / 2 + 4 * k, 16 * k, w - 8 * k, h - 8 * k, 7 * k), '#d59a5c', 1.6 * k, .45)


def shot_six(t, T):
    st = Stage(push(t, T, .05, y=-4), look=LAMP.but(bloom=.28, vignette=.60))
    st.still('墙', hall_wall)
    off = (0, -7, 12, -19, 4, 21)

    def clocks(pen):
        for i, m in enumerate(off):
            x, y = 430 + i * 212, 286
            pen.fill(oval(x + 5, y + 12, 92), '#070403', .6, blur=11)
            pen.fill(oval(x, y, 90), lin((x - 90, y - 90), (x + 90, y + 90), [(0, '#eec680'), (.4, '#a8763a'), (1, '#4c3115')]))
            with pen.at(x, y):
                dial(pen, 78, 600 + m + t * .02, (i * 17 + t * (1.0 + .13 * i) * 2) % 60)
    st.live(clocks)
    st.live(lambda pen: beam(pen, [(40, 90), (200, 90), (1280, 1000), (620, 1000)], (120, 60), (930, 980), '#ffe3ab', .34, 22))

    def someone():
        return (Person('coat', '#39424f', hat='bowler', hat_color='#23262c', hair='#2b211b', girth=1.14)
                .stand(turn=186, look=(-6, -17, 0))
                .reach('right', (-66, -178, 6), grip(Rod(5))).image(740, HALL))
    man = keep('人', someone)

    def traveller(pen):
        pen.fill(oval(1010, 1072, 210, 26), '#0c0806', .62, blur=16)
        x, y = man['at']['right']
        Person.paste(pen, man, 960, 1072)
        with pen.at(960 + x, 1072 + y + 4):
            suitcase(pen, 1.2)
        Person.paste_hand(pen, man, 'right', 960, 1072)
    st.live(traveller)

    def crowd(pen):                                                                        # 近处走过的人，虚的，只留影子
        for x, h, c in ((150 + 26 * t, 1180, '#1a1512'), (1800 - 18 * t, 1120, '#17130f')):
            pen.fill(blob([(x - 190, 1300, 0), (x - 176, 1080 - (h - 1000)), (x - 90, 900 - (h - 1000)), (x + 90, 900 - (h - 1000)),
                           (x + 176, 1080 - (h - 1000)), (x + 190, 1300, 0)]), c)
            pen.fill(oval(x, 800 - (h - 1000), 74, 92), c)
            pen.fill(box(x - 104, 742 - (h - 1000), 208, 14, 7), c)
            pen.fill(blob([(x - 70, 746 - (h - 1000), .2), (x - 62, 680 - (h - 1000)), (x, 654 - (h - 1000)), (x + 62, 680 - (h - 1000)),
                           (x + 70, 746 - (h - 1000), .2)]), c)
    st.live(crowd, depth=1.5, blur=13)
    st.over(lambda pen: shade(pen, 930, 480, 1400, 980, '#2a2320', .30))
    st.over(lambda pen: dust(pen, t, (260, 160, 1100, 720), 44, '#ffe7b8', .5, 11))
    return st


# ---------- 八、一起对表 ----------

OFFICE = Lamp(dx=.86, dy=-.10, z=.40, key='#ffe2a8', hi=1.04, dark='#46586b', amb=.30, lo=.20, rim='#ffe2a6', ra=.85, rw=3.4,
              back='#8fb0c4', ba=.42)


def office_wall(pen):
    pen.fill(box(-200, -200, 2320, 1000), lin((0, 0), (0, 780), [(0, '#2c3433'), (.6, '#3d4440'), (1, '#2b2d2a')]))
    pen.fill(box(70, 66, 384, 520), '#1c1712')                                             # 左边的窗：外头是大白天，冷一点
    pen.fill(box(90, 86, 344, 480), lin((0, 86), (0, 566), [(0, '#c4d6d6'), (.6, '#dcdcc4'), (1, '#a6a78e')]))
    with pen.clip(box(90, 86, 344, 480)):
        pen.fill(blob([(90, 470, 0), (170, 440), (260, 462), (340, 432), (434, 456, 0), (434, 566, 0), (90, 566, 0)]), '#7f8a7a')
        for x, foot, high, c in ((210, 520, 330, '#4b4a40'), (372, 512, 250, '#5c5b50')):
            for q in pole(pen, x, foot, high, c, '#e9dcae'):
                pen.line(wire(q, (q[0] + 260, q[1] - 10), 16), c, 1.6, .7)
    for x in (90, 258, 424):
        pen.fill(box(x - 6, 80, 14, 490), '#1c1712')
    pen.fill(box(84, 316, 356, 12), '#1c1712')
    pen.fill(box(52, 566, 420, 22), lin((0, 566), (0, 588), [(0, '#6e5a3e'), (1, '#2b2117')]))
    # 墙上一张铁路图
    pen.fill(box(958, 78, 330, 226), '#0c0b09', .5, blur=12)
    pen.fill(box(950, 70, 330, 226), '#b9a679')
    pen.line(box(950, 70, 330, 226), '#4a3420', 9)
    with pen.clip(box(955, 75, 320, 216)):
        pen.fill(blob([(1210, 60), (1226, 120), (1196, 170), (1232, 214), (1210, 310), (1300, 310, 0), (1300, 60, 0)]), '#93a08a', .8)
        for river in ([(960, 120), (1040, 150), (1090, 210), (1120, 300)], [(1040, 150), (1110, 118), (1180, 134), (1206, 150)]):
            pen.line(curve(river), '#7f9089', 3, .8)
    rs = np.random.RandomState(6)
    knots = [(976 + rs.rand() * 226, 98 + rs.rand() * 168) for _ in range(12)]
    for i, p in enumerate(knots):
        for q in sorted(knots, key=lambda q: math.hypot(q[0] - p[0], q[1] - p[1]))[1:4]:
            pen.line(poly([p, q], False), '#5b3a22', 2.4, .75)
        pen.fill(oval(*p, 4.4), '#7a2d1c')


def desk(pen):
    pen.fill(box(-200, 736, 2320, 30), lin((0, 736), (0, 766), [(0, '#b88350'), (.3, '#7b5230'), (1, '#3d2616')]))
    pen.fill(box(-200, 766, 2320, 520), lin((0, 766), (0, 1080), [(0, '#4f321e'), (.3, '#382417'), (1, '#251812')]))
    for x in (260, 1290):
        pen.line(box(x, 800, 430, 230, 4), '#1a0f08', 5, .7)
        pen.line(box(x + 4, 804, 422, 222, 4), '#a87646', 2, .35)
        pen.fill(oval(x + 215, 866, 24, 8), '#c79a55')
    pen.fill(box(-200, 766, 2320, 40), lin((0, 766), (0, 806), [(0, '#0a0503', .55), (1, '#0a0503', 0)]))


def green_lamp(pen, x, y):
    """桌上的绿灯罩油灯，底座踩在 y。"""
    pen.fill(blob([(x - 58, y, 0), (x - 46, y - 18), (x - 14, y - 34), (x + 14, y - 34), (x + 46, y - 18), (x + 58, y, 0)]),
             lin((x - 58, 0), (x + 58, 0), [(0, '#8a6227'), (.35, '#f0cd86'), (.6, '#a9793a'), (1, '#4d3213')]))
    pen.fill(box(x - 8, y - 190, 16, 160), lin((x - 8, 0), (x + 8, 0), [(0, '#8a6227'), (.4, '#f0cd86'), (1, '#4d3213')]))
    pen.fill(blob([(x - 34, y - 150), (x, y - 186), (x + 34, y - 150), (x + 20, y - 116), (x - 20, y - 116)]),
             lin((x - 34, 0), (x + 34, 0), [(0, '#8a6227'), (.35, '#f6d793'), (.6, '#a9793a'), (1, '#4d3213')]))
    pen.fill(box(x - 15, y - 330, 30, 146, 10), lin((0, y - 330), (0, y - 184), [(0, '#ffe9b8', .35), (1, '#fff3cf', .9)]))
    pen.fill(blob([(x - 148, y - 236, .1), (x - 118, y - 292), (x - 44, y - 336), (x + 44, y - 336), (x + 118, y - 292),
                   (x + 148, y - 236, .1)]),
             lin((x - 148, 0), (x + 148, 0), [(0, '#1c4a38'), (.26, '#5fae8c'), (.5, '#3b8468'), (1, '#123427')]))
    pen.fill(blob([(x - 148, y - 236, .1), (x - 118, y - 292), (x - 44, y - 336), (x + 44, y - 336), (x + 118, y - 292),
                   (x + 148, y - 236, .1)]),
             lin((0, y - 336), (0, y - 236), [(0, '#e8ffd9', 0), (1, '#e8ffd9', .55)]))
    pen.fill(oval(x, y - 236, 148, 12), '#fff6d6')


def small_key(pen, x, y, down=0.0):
    """桌上的电键，远看的。"""
    pen.fill(box(x - 66, y - 12, 190, 12, 3), '#241710')
    pen.fill(box(x - 60, y - 17, 178, 6, 2), '#c99a4c')
    pen.line(poly([(x - 34, y - 34 + down), (x + 96, y - 30)], False), '#e6bd70', 6)
    pen.fill(box(x + 44, y - 42, 12, 28, 2), '#a9793a')
    pen.fill(box(x - 52, y - 44 + down, 40, 9, 4), '#15110f')


def shot_operator(t, T):
    st = Stage(push(t, T, .045, x=6), look=LAMP.but(bloom=.34, vignette=.60))
    st.still('墙', office_wall, depth=.8, blur=1.2)
    late = 30 + t * 7.5

    def clock(pen):
        pen.fill(oval(1569, 246, 128), '#070605', .6, blur=14)
        pen.fill(oval(1560, 232, 124), lin((1440, 110), (1680, 350), [(0, '#8a5a34'), (.5, '#553420'), (1, '#24140b')]))
        with pen.at(1560, 232):
            ring_metal(pen, 96, 106)
            dial(pen, 96, 719 + late / 60, late % 60)
    st.live(clock, depth=.8)
    st.live(lambda pen: glow(pen, 1330, 512, 760, '#ffd993', .50 + .02 * noise(t * 3, 4)), depth=.9)

    def operator():
        return (Person('vest', '#4b3a2e', '#2a2622', '#ddd5c4', '#5e2a22', skin='light', hair='#3a2a1e', hat='visor', hat_color='#2c5a45',
                       head=dict(width=.95, jaw=.96, nose=1.15, beard='mustache'))
                .sit(turn=64, lean=9, look=(0, -13, 0))
                .touch('right', 1022 - 640, 1330 - 698, PRESS)                             # 指尖正好落在电键上
                .touch('left', 900 - 640, 1330 - 726, HANG).image(1420, OFFICE))
    man = keep('人', operator)

    def seated(pen):
        small_key(pen, 1052, 742)
        Person.paste(pen, man, 640, 1330)
    st.live(seated)
    st.still('桌', desk)

    def things(pen):
        green_lamp(pen, 1330, 742)
        pen.fill(poly([(1450, 744), (1700, 744), (1742, 758), (1470, 758)]), '#efe3c6')     # 电报纸
        pen.fill(poly([(1462, 740), (1690, 742), (1722, 752), (1480, 752)]), '#fbf2db')
        pen.fill(box(1600, 690, 46, 52, 8), lin((1600, 0), (1646, 0), [(0, '#2d4a57'), (.4, '#7fa3ae'), (1, '#15262e')]))
        pen.fill(box(1612, 676, 22, 18, 3), '#1a1410')
        pool(pen, 1330, 748, 460, 22, '#ffe2a0', .75)
    st.live(things)
    st.live(lambda pen: glow(pen, 1330, 530, 330, '#ffe7ae', .62))
    st.over(lambda pen: shade(pen, 1040, 480, 1380, 980, '#1c2224', .28))
    st.over(lambda pen: dust(pen, t, (860, 200, 820, 520), 26, '#ffe7b8', .5, 13))
    return st


# ---------- 九、按下去 ----------

NEAR_LAMP = Lamp(dx=.70, dy=-.62, z=.40, key='#ffe4b0', hi=1.05, dark='#4a5666', amb=.30, lo=.16, rim='#ffe6b4', ra=.8, rw=3.0)


def bench(pen):
    pen.fill(box(-200, -200, 2320, 960), lin((0, 0), (0, 760), [(0, '#171a1a'), (.7, '#2c2a24'), (1, '#4a3a26')]))
    for x, y, r, a in ((1500, 220, 210, .60), (380, 190, 130, .22), (1130, 130, 90, .18)):  # 虚掉的灯
        pen.fill(oval(x, y, r), '#ffcf86', a * .5, blur=26)
        glow(pen, x, y, r * 2.2, '#ffcf86', a)
    pen.fill(box(-200, 690, 2320, 600), lin((0, 690), (0, 1080), [(0, '#a9723f'), (.12, '#7a4e2c'), (.5, '#4a2e1b'), (1, '#2c1c13')]))
    rs = np.random.RandomState(2)
    for _ in range(90):
        y = 696 + rs.rand() ** 1.4 * 380
        x = rs.rand() * 2200 - 200
        pen.line(curve([(x, y), (x + 200, y + 3), (x + 460, y - 2)]), '#2a180d' if rs.rand() < .7 else '#d9a468', 1 + rs.rand() * 2, .28)


def brass_bar(pen, path, y0, y1):
    pen.fill(path, lin((0, y0), (0, y1), [(0, '#fff0c4'), (.16, '#e8bd70'), (.5, '#a87636'), (.85, '#5f3e18'), (1, '#c08a44')]))


def big_key(pen, down):
    """电键的特写。down 是按下去多少，0 到 1。"""
    pen.fill(box(560, 706, 960, 60, 10), '#080402', .7, blur=20)
    pen.fill(box(560, 660, 940, 62, 8), lin((0, 660), (0, 722), [(0, '#6d4526'), (.15, '#4a2d18'), (1, '#1e120a')]))
    brass_bar(pen, box(600, 640, 860, 24, 4), 640, 664)
    for x in (640, 1420):
        pen.fill(oval(x, 642, 20, 7), '#f3d494')
        pen.fill(box(x - 13, 640, 26, 3), '#5f3e18')
    brass_bar(pen, box(1110, 520, 26, 124, 3), 520, 644)                                   # 支架和转轴
    brass_bar(pen, box(1174, 520, 26, 124, 3), 520, 644)
    brass_bar(pen, box(822, 604, 34, 40, 4), 604, 644)                                     # 下触点
    pen.fill(box(830, 594, 18, 12, 2), '#dfe6ea')
    with pen.at(1155, 560, -down * 1.9 + 1.0):
        brass_bar(pen,
                  blob([(-520, -8, .1), (-300, -22), (-40, -26), (240, -16), (292, -6, .1), (292, 12, .1), (240, 14), (-40, 14), (-300, 12),
                        (-520, 14, .1)]), -26, 16)
        pen.fill(box(-325, 10, 18, 20, 2), '#dfe6ea')                                      # 上触点
        brass_bar(pen, box(196, -52, 22, 92, 4), -52, 40)
        pen.fill(oval(207, -54, 26, 9), '#f3d494')
        pen.fill(box(-486, -44, 26, 40), '#a87636')
        pen.fill(blob([(-590, -62, .2), (-588, -40), (-540, -30), (-406, -30), (-358, -40), (-356, -62, .2)]),
                 lin((-590, 0), (-356, 0), [(0, '#0b0a0c'), (.4, '#3a3a40'), (.7, '#17171a'), (1, '#0a0a0b')]))
        pen.fill(oval(-473, -62, 117, 17), lin((-590, 0), (-356, 0), [(0, '#1d1d21'), (.55, '#5c5c64'), (1, '#1a1a1d')]))
        pen.fill(oval(0, 0, 16), '#5f3e18')
        pen.fill(oval(-2, -2, 11), '#f3d494')


def shot_key(t, T):
    st = Stage(push(t, T, .035), look=LAMP.but(bloom=.50, vignette=.62))
    st.still('桌', bench, blur=7)
    down = ease((t - .38) / .12)                                                            # 第 .5 秒按到底，正好一拍
    flash = max(0, 1 - (t - .5) / .32) if t >= .5 else 0

    def finger():
        tip = bones(PRESS)[0]['middle'][3]
        return Hand(PRESS, look=(-46, 30, 104), at=(705, 487), shoulder=(-2200, -640, -120), size=760, side='right', anchor=tip,
                    elbow=(0, 1, .2), skin='light', sleeve='#d9d1c0', cuff='#efe8da', lamp=NEAR_LAMP)
    h = keep('手', finger)
    dy = -8 + 17 * down

    def draw(pen):
        big_key(pen, down)
        if flash:
            glow(pen, 839, 598, 420, '#bfe6ff', .85 * flash)
            glow(pen, 839, 598, 90, '#ffffff', flash)
        h.draw(pen, 0, dy)
        for i in range(2):                                                                 # 消息从触点散出去
            u = (t - .5 - i * .16) / .9
            if 0 < u < 1:
                pen.line(oval(839, 598, 60 + 900 * out(u), (60 + 900 * out(u)) * .62), '#d3edff', 5 * (1 - u), .55 * (1 - u) ** 1.4,
                         blur=1.5)
    st.live(draw)
    st.over(lambda pen: shade(pen, 880, 540, 1240, 860, '#1d1a1a', .28))
    return st


# ---------- 十、传遍全国 ----------

FAR = (1240, 548)                                                                          # 电线杆往那一点收


def plain_sky(pen):
    pen.fill(box(-200, -200, 2320, 1480), lin((0, -80), (0, 600), [(0, '#4d7480'), (.5, '#a3ad97'), (.85, '#ecc98a'), (1, '#f5d79b')]))
    glow(pen, *FAR, 900, '#ffe6b0', .75, 420)
    rs = np.random.RandomState(15)
    for cx, cy, k in ((420, 250, 1.3), (900, 160, .9), (1580, 290, 1.1), (1880, 170, 1.0), (60, 390, .8), (1180, 400, .6)):     # 平底的积云
        for i in range(12):
            u = (i + rs.rand()) / 12
            r = (34 + 64 * math.sin(math.pi * u)) * k
            x, y = cx + (u - .5) * 430 * k, cy - r * .5
            pen.fill(oval(x, y, r, r * .74), rad((x - r * .3, y - r * .5), r * 1.5,
                                                 [(0, '#fff6de', .85), (.6, '#e9d3ad', .7), (1, '#a9a593', .55)]), blur=7)


def plain_ground(pen):
    town(pen, 1290, 1420, 556, 31, '#8d6d45', '#6b5134', '#ffe3a0', .30, .5)
    steeple(pen, 1352, 556, 92, '#8d6d45', '#6b5134', '#ffe3a0')
    pen.fill(box(-200, 548, 2320, 760), lin((0, 548), (0, 1080), [(0, '#e2b56e'), (.10, '#b98a4a'), (.42, '#75572f'), (1, '#40301f')]))
    rs = np.random.RandomState(21)
    for _ in range(900):
        v = rs.rand() ** 2.2
        y, x = 556 + v * 560, rs.rand() * 2240 - 160
        h = 4 + v * 74
        pen.brush([(x, y), (x + h * .12, y - h * .6), (x + h * (.3 + rs.rand() * .3), y - h)], mix('#5a421f', '#e9bf74', rs.rand()),
                  1 + v * 5, .55, (1, 0))
    for s in (-1, 1):                                                                      # 往天边去的铁轨
        a, b = 700 + s * 120, 700 + s * 150
        pen.fill(poly([FAR, (b, 1300), (a, 1300)]), lin((0, 548), (0, 1080), [(0, '#ffe7b6'), (.3, '#d9b37a'), (1, '#6b5338')]))
    for i in range(46):
        d = 1.02 * 1.085 ** i
        y = FAR[1] + 640 / d
        if y > 556:
            c, w = FAR[0] + (700 - FAR[0]) / d, 190 / d
            pen.fill(box(c - w, y, w * 2, 15 / d), '#3a2a1c', .55)


def post_at(i):
    """第几根电线杆：离我们几倍远，立在哪，多高。"""
    d = .92 + i * .82
    return d, FAR[0] + (150 - FAR[0]) / d, FAR[1] + 470 / d, 880 / d


def shot_wires(t, T):
    st = Stage(push(t, T, .055, x=10), look=DAY.but(bloom=.34, vignette=.56))
    st.still('天', plain_sky, depth=.2)
    st.still('地', plain_ground)
    n = 15
    hooks = keep('线头', lambda: [None] * n)

    def poles(pen):
        for i in range(n - 1, -1, -1):
            d, x, y, h = post_at(i)
            fog = clamp((d - 1) / 9)
            hooks[i] = pole(pen, x, y, h, mix('#2a211a', '#c79a5e', fog * .8), mix('#ffdf9f', '#f3cf90', fog))
        for i in range(n - 1):
            d = post_at(i)[0]
            for a, b in zip(hooks[i], hooks[i + 1]):
                pen.line(wire(a, b, 34 / d), '#2a211a', max(.7, 3.0 / d), .85)
    st.still('杆', poles)

    def pulse(pen):
        for k, lane in enumerate((0, 3, 5)):
            s = t - k * .25
            if s <= 0:
                continue
            q = (n - 1) * (1 - (1 - clamp(s / 1.5)) ** 1.7)                                # 第 1.5、1.75、2 秒先后到
            for j in range(26):                                                            # 光点后面拖一道亮
                v = q - j * .055
                if v < 0 or v >= n - 1:
                    continue
                i, f = int(v), v % 1
                a, b = hooks[i][lane], hooks[i + 1][lane]
                d = post_at(i)[0] + .82 * f
                x = lerp(a[0], b[0], f)
                y = lerp(a[1], b[1], f) + 4 * (34 / d) * f * (1 - f) * .5
                r = (40 if j == 0 else 24 * (1 - j / 26)) / d ** .72
                glow(pen, x, y, r * 3.6, '#ffe9b0', (1 if j == 0 else .62 * (1 - j / 26)))
                if j == 0:
                    pen.fill(oval(x, y, r * .42), '#ffffff')
        there = smooth(t, 1.4, 1.6)
        if there:
            glow(pen, 1352, 520, 200, '#fff0c0', .8 * there)
    st.live(pulse)
    st.over(lambda pen: shade(pen, 1000, 560, 1500, 960, '#3a2f28', .34))
    return st


# ---------- 十一、停下来 ----------

STILL = Lamp(dx=-.66, dy=-.62, z=.42, key='#ffe9c2', hi=1.06, dark='#46546a', amb=.30, lo=.20, rim='#ffe8ba', ra=.95, rw=3.4)
PIVOT_AT = (790, 288)                                                                      # 钟摆挂在钟面后头
GRAB = 604                                                                                 # 手捏在摆杆的哪一截


def still_wall(pen):
    pen.fill(box(-200, -200, 2320, 1480), lin((0, 0), (1920, 700), [(0, '#5a5246'), (.5, '#453f39'), (1, '#262529')]))
    with pen.group(.80, 'Screen', 5):                                                      # 窗格的光斜斜落在墙上
        for i in range(3):
            for j in range(3):
                x, y = 150 + i * 330, -70 + j * 262 + i * 96
                pen.fill(poly([(x, y), (x + 296, y + 86), (x + 296, y + 314), (x, y + 228)]),
                         lin((x, y), (x + 296, y + 300), [(0, '#c08c4c'), (1, '#7d5a33')]))
    pen.fill(box(-200, 850, 2320, 20), lin((0, 850), (0, 870), [(0, '#8d6a43'), (1, '#2a1d13')]))
    wood(pen, (-200, 870, 2320, 420), '#5e442e', 210, 5)


def tall_clock(pen):
    """落地的标准钟：钟箱的门开着，里头是摆。"""
    x = PIVOT_AT[0]
    pen.fill(box(x - 170, 60, 430, 1200), '#060403', .55, blur=34)
    grain = lambda x0, x1: lin((x0, 0), (x1, 0), [(0, '#b97a46'), (.12, '#8a5530'), (.6, '#5d371f'), (1, '#2e190e')])
    pen.fill(box(x - 168, 486, 336, 800), grain(x - 168, x + 168))
    pen.fill(blob([(x - 226, 500, 0), (x - 226, 150, .1), (x - 170, 74), (x, 24), (x + 170, 74), (x + 226, 150, .1), (x + 226, 500, 0)]),
             grain(x - 226, x + 226))
    pen.line(blob([(x - 206, 486, 0), (x - 206, 158, .1), (x - 156, 92), (x, 46), (x + 156, 92), (x + 206, 158, .1), (x + 206, 486, 0)]),
             '#e2ab6c', 3, .55)
    for y, h in ((486, 20), (516, 9)):
        pen.fill(box(x - 240 + (y > 500) * 40, y, 480 - (y > 500) * 80, h, 4),
                 lin((0, y), (0, y + h), [(0, '#d79a5e'), (.4, '#8a5530'), (1, '#28150b')]))
    pen.fill(box(x - 138, 534, 276, 760), lin((0, 534), (0, 900), [(0, '#070505'), (.4, '#17110d'), (1, '#1c1510')]))   # 箱子里头
    pen.fill(poly([(x + 138, 534), (x + 96, 560), (x + 96, 1290), (x + 138, 1290)]),
             lin((x + 96, 0), (x + 138, 0), [(0, '#5e3c22'), (1, '#8a5a34')]))
    pen.fill(poly([(x - 138, 534), (x + 138, 534), (x + 96, 560), (x - 138, 560)]), '#0c0806')
    door = [(x - 146, 530), (x - 236, 512), (x - 236, 1290), (x - 146, 1290)]               # 开着的门，几乎侧对着我们
    pen.fill(poly(door), lin((x - 236, 0), (x - 146, 0), [(0, '#a96d3d'), (1, '#6a4126')]))
    pen.fill(poly([(x - 162, 556), (x - 220, 544), (x - 220, 1290), (x - 162, 1290)]),
             lin((x - 220, 0), (x - 162, 0), [(0, '#d9c79c'), (.5, '#7d7a68'), (1, '#4a4c49')]), .8)


def pendulum(pen, angle, part='all'):
    x, y = PIVOT_AT
    with pen.at(x, y, angle):
        if part == 'rod':
            pen.fill(box(-5, GRAB - y - 52, 10, 104), lin((-5, 0), (5, 0), [(0, '#ffe9b4'), (.4, '#d7a554'), (1, '#6b4719')]))
            return
        pen.fill(box(-5, 200, 10, 290), lin((-5, 0), (5, 0), [(0, '#ffe9b4'), (.4, '#d7a554'), (1, '#6b4719')]))
        pen.fill(oval(10, 470, 70), '#000000', .5, blur=14)
        pen.fill(oval(0, 462, 68), rad((-24, 436), 104, [(0, '#fff3cd'), (.28, '#eebf6c'), (.62, '#a8742f'), (1, '#4f3312')]))
        pen.line(oval(0, 462, 56), '#7d5522', 2.5, .7)
        pen.fill(blob([(-46, 446), (-20, 414), (14, 408), (-8, 428), (-30, 456)]), '#ffffff', .40, blur=5)


def shot_stop(t, T):
    st = Stage(push(t, T, .045, x=4), look=DAY.but(bloom=.30, vignette=.66))
    st.still('墙', still_wall, depth=.9, blur=1.5)
    st.still('钟', tall_clock)
    held = 1.0                                                                             # 第 16 小节：正午，捏住
    angle = 6.4 * math.sin(math.pi * (t - held)) if t < held else .5 * math.exp(-(t - held) * 9) * math.sin((t - held) * 34)
    waited = 3.97 * smooth(t, 1.6, 4.5)

    def face(pen):
        with pen.at(*PIVOT_AT):
            ring_metal(pen, 164, 182)
            dial(pen, 164, 720, 59 + math.floor(t * 2) / 2 if t < held else 60)
            if waited:                                                                     # 真正的时间还在往前走：一根金色的针
                a = hand_at(waited)
                pen.fill(slice_of(18, 143, 0, a), '#ffab2e', .40)
                pen.fill(slice_of(143, 158, 0, a), '#ef8f12', .95)
                needle(pen, a, 144, 6.4, '#e08a16')
                pen.fill(oval(0, 0, 6), '#6b4a24')
        pendulum(pen, angle)
    st.live(face)

    u = round(ease((t - .42) / .56), 3)                                                    # 手伸过去：动的时候一格一个姿势，停住就用存着的
    feet = (1236, 1622)

    def someone():
        pinch, rod = grip(Rod(6, axis=(1, .05, 0)))
        at = (lerp(1010, PIVOT_AT[0], u), lerp(700, GRAB, u))
        return (Person('jacket', '#46505c', '#2b2c31', hair='#6e655c',
                       head=dict(width=.96, jaw=1.04, nose=1.1, chin=1.04, beard='mustache'))
                .stand(turn=-72, lean=5, look=(-4, 6, 0))
                .touch('left', at[0] - feet[0], feet[1] - at[1], (blend(REST, pinch, u), rod), 'out').image(1500, STILL))
    man = keep(('人', u), someone)

    def hold(pen):
        Person.paste(pen, man, *feet)
        if u > .85:
            pendulum(pen, angle, 'rod')
            Person.paste_hand(pen, man, 'left', *feet)
    st.live(hold)
    st.over(lambda pen: shade(pen, 900, 470, 1320, 960, '#1d2028', .30))
    st.over(lambda pen: dust(pen, t * .7, (240, 120, 1100, 640), 60, '#ffe7b8', .62, 21))
    return st


# ---------- 十二、响了两次 ----------


def belfry(pen):
    pen.fill(box(-200, -200, 2320, 1480), lin((0, -100), (0, 1080), [(0, '#1c1a1b'), (.5, '#2d2824'), (1, '#161415')]))
    rs = np.random.RandomState(4)
    for j in range(16):                                                                    # 石头墙
        for i in range(12):
            x, y = -220 + i * 200 + (j % 2) * 100, -150 + j * 82
            pen.fill(box(x + 3, y + 3, 194, 76, 5), mix('#2a2624', '#4a4038', rs.rand()), .75)
            pen.line(poly([(x + 6, y + 4), (x + 190, y + 4)], False), '#7a6650', 1.4, .22)
    for x, w, top in ((70, 330, 120), (1520, 330, 120), (590, 740, -60)):                  # 三个拱窗，窗里是一片片百叶
        arch = blob([(x, 760, 0), (x, top + w * .52, .1), (x + w * .14, top + w * .16), (x + w / 2, top), (x + w * .86, top + w * .16),
                     (x + w, top + w * .52, .1), (x + w, 760, 0)])
        pen.line(arch, '#0b0a0a', 34, .8)
        pen.line(arch, '#7d6b55', 22)
        pen.fill(arch, lin((0, top), (0, 760), [(0, '#cfe0dc'), (.5, '#fff0c9'), (1, '#f1c27a')]))
        with pen.clip(arch):
            for k in range(20):
                y = top - 20 + k * 47
                pen.fill(poly([(x, y), (x + w, y), (x + w, y + 27), (x, y + 27)]),
                         lin((0, y), (0, y + 27), [(0, '#8a6b48'), (.25, '#4a3827'), (1, '#1d1712')]))
            pen.fill(box(x + w / 2 - 7, top, 14, 800), '#241b14')
    pen.fill(box(-200, 758, 2320, 34), lin((0, 758), (0, 792), [(0, '#c79a63'), (.3, '#6d5338'), (1, '#1c1511')]))
    pen.fill(box(-200, 792, 2320, 500), lin((0, 792), (0, 1080), [(0, '#4a3a2c'), (1, '#2b2320')]))
    for x in range(-160, 2100, 310):
        pen.fill(box(x, 792, 5, 420), '#1a1310', .7)


BRONZE = [(0, '#241a10'), (.10, '#7a5a30'), (.24, '#f0c983'), (.36, '#a97c42'), (.62, '#4f3a20'), (.86, '#2a1e12'), (.95, '#8b6a3c'),
          (1, '#3a2a18')]


def big_bell(pen, clapper):
    """大铜钟，挂在原点。clapper 是钟锤偏了多少度。"""
    half = [(64, 70), (112, 92), (136, 140), (146, 260), (158, 360), (186, 440), (236, 506), (262, 542), (258, 560)]
    pen.fill(oval(0, 556, 256, 34), '#0c0806')
    with pen.at(0, 90, clapper):
        pen.line(poly([(0, 60), (0, 470)], False), '#33271a', 16)
        pen.fill(oval(0, 496, 40, 44), rad((-12, 482), 62, [(0, '#c79c5c'), (.5, '#6a4d29'), (1, '#1f160d')]))
    body = blob([(-x, y) for x, y in half[::-1]] + half)
    front = blob([(-258, 556)] + [(-x, y) for x, y in half[::-1][1:]] + half[:-1] + [(258, 556), (150, 586), (0, 594), (-150, 586)])
    pen.fill(front, lin((-262, 0), (262, 0), BRONZE))
    with pen.clip(front):
        for y, h in ((150, 9), (166, 4), (372, 6), (386, 12), (404, 5), (512, 8), (528, 5)):     # 一圈圈凸起来的线
            sag = 8 + (y - 150) * .06
            pen.line(curve([(-280, y - sag), (0, y + sag), (280, y - sag)]), '#1d140b', h + 3, .55)
            pen.line(curve([(-280, y - sag - 3), (0, y + sag - 3), (280, y - sag - 3)]), '#ffe0a0', h * .4, .45)
        pen.fill(box(-300, 60, 600, 560), lin((0, 70), (0, 590),
                                              [(0, '#0a0705', .55), (.35, '#0a0705', 0), (.8, '#0a0705', .05), (1, '#0a0705', .5)]))
    pen.rim(body, '#ffe2a4', 3.0, 1.0, 3.0, .8)
    pen.fill(box(-70, 34, 140, 50, 10), lin((-70, 0), (70, 0), BRONZE))
    pen.fill(box(-330, -34, 660, 76, 12), lin((0, -34), (0, 42), [(0, '#a5764a'), (.25, '#6b482b'), (1, '#24160d')]))     # 横木
    for x in (-52, 0, 52):
        pen.fill(box(x - 9, -40, 18, 90, 4), '#1a1513')


def pigeon(pen, x, y, k, flap, dir_=1):
    """一只飞着的鸽子：身子、尾巴、两只翅膀。flap −1 到 1。"""
    with pen.at(x, y, -12 * dir_, k * dir_, k):
        far = [(4, -4), (-6, -40 * flap - 10), (-34, -62 * flap - 8), (-26, -20 * flap - 2), (-20, 0)]
        pen.fill(blob(far), '#8b8276')
        pen.fill(blob([(-46, 6, .2), (-22, -5), (8, -9), (24, -10), (30, -4), (20, 6), (-8, 10)]),
                 lin((0, -10), (0, 10), [(0, '#efe3cc'), (1, '#6d6660')]))
        pen.fill(poly([(29, -7), (37, -3), (29, -2)]), '#b98a4a')
        near = [(8, -3), (0, -48 * flap - 8), (-30, -78 * flap - 6), (-22, -28 * flap), (-14, 3)]
        pen.fill(blob(near), lin((0, 0), (0, -70 * flap - 8), [(0, '#d8ccb6'), (1, '#6a625a')]))


def shot_bell(t, T):
    knock = [0.0, 2.0]                                                                     # 当、当：两次正午
    hit = max([math.exp(-(t - k) * 5) for k in knock if t >= k] + [0])
    st = Stage(push(t, T, .05, y=2.5 * hit * math.sin(t * 60)), look=DAY.but(bloom=.54, vignette=.70, contrast=1.10))
    st.still('钟楼', belfry, depth=.6, blur=2.5)
    st.live(lambda pen: [beam(pen, [(x, y), (x, y + 26), (x + 420, y + 640), (x + 330, y + 560)], (x, y), (x + 380, y + 560), '#ffe9b8',
                              .16, 12)
                         for x in (620, 960, 1230) for y in (170, 311, 452)], depth=.8)
    rs = np.random.RandomState(9)
    flock = [(rs.rand(), rs.rand(), rs.rand(), rs.rand()) for _ in range(9)]

    def birds(pen, near):
        for i, (a, b, c, d) in enumerate(flock):
            if (i % 3 == 0) != near:
                continue
            s = t - .04 - .22 * a
            side = 1 if i % 2 else -1
            x = 960 + side * (330 + 330 * b) + side * (70 * s + 330 * s * s) if s > 0 else 960 + side * (330 + 330 * b)
            y = 742 - (330 + 160 * c) * max(s, 0) ** 1.15
            flap = math.sin(s * (30 + 8 * d) + i) if s > 0 else .12
            pigeon(pen, x, y, (1.5 if near else .95) + .3 * d, flap, side)
    st.live(lambda pen: birds(pen, False), depth=.8)

    def ring(pen):
        with pen.at(960, 84, 12.5 * math.cos(math.pi * t / 2)):
            big_bell(pen, -9 * math.cos(math.pi * t / 2 - .5))
        for k in knock:                                                                    # 声音一圈圈荡开
            for j in range(3):
                u = (t - k - j * .13) / 1.1
                if 0 < u < 1:
                    r = 230 + 900 * out(u)
                    pen.line(oval(960, 590, r, r * .46), '#ffe9bd', 7 * (1 - u) ** 1.2, .62 * (1 - u) ** 1.5, blur=1.2)
    st.live(ring)
    st.live(lambda pen: birds(pen, True), depth=1.25)
    st.over(lambda pen: shade(pen, 960, 470, 1240, 940, '#171a20', .34))
    st.over(lambda pen: dust(pen, t, (420, 160, 1080, 600), 60, '#ffe7b8', .55 + .3 * hit, 17))
    return st


# ---------- 十三、火车说了算 ----------

NOON = Lamp(dx=-.62, dy=-.74, z=.36, key='#ffedc9', hi=1.02, dark='#4b5b6d', amb=.32, lo=.22, rim='#ffe9bd', ra=.50, rw=2.4)
IRON = Lamp(dx=-.55, dy=-.80, z=.34, key='#ffe6bb', hi=1.10, dark='#3f4d5c', amb=.42, lo=.20, rim='#ffe4ae', ra=.80, rw=3.0)


def yard(pen):
    pen.fill(box(-200, -200, 2320, 1100), lin((0, 0), (0, 780), [(0, '#7ea1a3'), (.5, '#c3bf9e'), (1, '#f0cf96')]))
    glow(pen, 420, 380, 900, '#fff0c4', .75, 520)
    town(pen, -180, 1500, 770, 13, '#b3946c', '#8f7355', '#fff0c6', 1.1, .35)
    steeple(pen, 300, 772, 330, '#b3946c', '#8f7355', '#fff0c6')
    for x in (-280, 120, 520, 920, 1320, 1720):
        hooks = pole(pen, x, 800, 420, '#6d5a45', '#f3d9a4')
        for q in hooks:
            pen.line(wire(q, (q[0] + 400, q[1]), 20), '#6d5a45', 1.6, .7)


def platform_floor(pen):
    pen.fill(box(-200, 806, 2320, 500), lin((0, 806), (0, 1080), [(0, '#b59468'), (.10, '#8c6f4e'), (.5, '#5a4838'), (1, '#332a25')]))
    for k in range(-16, 17):
        pen.line(poly([(960 + k * 116, 812), (960 + k * 236, 1290)], False), '#33271d', 2.4, .45)
    for y in (856, 930, 1030):
        pen.line(poly([(-200, y), (2120, y)], False), '#33271d', 2.4, .40)
    pen.fill(box(-200, 800, 2320, 12), lin((0, 800), (0, 812), [(0, '#fff0cc'), (.5, '#d8b684'), (1, '#6b5239')]))


def canopy(pen):
    """站台的顶棚：木板、横梁、铁柱子，和吊着的钟。"""
    pen.fill(poly([(-200, -200), (2120, -200), (2120, 64), (-200, 64)]), lin((0, -60), (0, 64), [(0, '#1a1513'), (1, '#3a2c20')]))
    for x in range(-180, 2120, 74):
        pen.fill(box(x, -200, 6, 262), '#120e0c', .8)
    pen.fill(box(-200, 58, 2320, 26), lin((0, 58), (0, 84), [(0, '#a97d4e'), (.3, '#5f452d'), (1, '#1f1610')]))
    for i in range(62):                                                                    # 顶棚边上一排木头花边
        x = -200 + i * 38
        pen.fill(blob([(x, 82, 0), (x + 38, 82, 0), (x + 36, 98), (x + 19, 114), (x + 2, 98)]), '#2a1f17')
        pen.fill(oval(x + 19, 97, 4), '#d9b888')
    for x in (232, 1560):
        pen.fill(box(x - 13, 80, 26, 760), lin((x - 13, 0), (x + 13, 0),
                                               [(0, '#7c8a86'), (.25, '#3b4a4a'), (.7, '#1d2729'), (1, '#4b5551')]))
        pen.fill(box(x - 24, 790, 48, 26, 4), '#1d2729')
        for s in (-1, 1):
            pen.line(curve([(x + s * 10, 250), (x + s * 34, 150), (x + s * 130, 92)]), '#26302f', 12)
            pen.line(oval(x + s * 46, 122, 24), '#26302f', 7)


def station_clock(pen, x, y, r, seconds):
    pen.fill(box(x - 5, 80, 10, y - r - 70), '#1d2729')
    pen.fill(blob([(x - 46, y - r - 6), (x - 22, y - r - 30), (x, y - r - 38), (x + 22, y - r - 30), (x + 46, y - r - 6)]), '#1d2729')
    pen.fill(oval(x + 5, y + 9, r * 1.24), '#0b0a0a', .5, blur=12)
    pen.fill(oval(x, y, r * 1.22), lin((x - r, y - r), (x + r, y + r), [(0, '#6b7c78'), (.4, '#2c3939'), (1, '#121a1b')]))
    with pen.at(x, y):
        ring_metal(pen, r, r * 1.08)
        dial(pen, r, 720 + seconds / 60, seconds)


def shot_platform(t, T):
    st = Stage(move(t, 0, T, (232, -6, 1.24), (0, 0, 1.0)), look=DAY.but(bloom=.34, vignette=.58))
    st.still('远', yard, depth=.45, blur=4)
    k, stop = 1.62, 3.0                                                                    # 第 21 小节停稳
    front = lambda s: 1090 + 860 * (1 - clamp(s / stop)) ** 2

    def engine(pen):
        x = front(t)
        smoke(pen, t, lambda s: front(s) + 134 * k, 806 - 338 * k, k * .9, n=20, wind=30, rise=60, a=.62, dark='#7d7468', lit='#fff0d0')
        train(pen, x, 806, k, (1950 - x) / k, 2, True, '进站', IRON)
        glow(pen, x + 58 * k, 806 - 229 * k, 120, '#fff0c4', .55)
    st.live(engine, depth=.9)
    st.still('地', platform_floor)

    def steam(pen, near):
        for i in range(16):                                                                # 汽缸放汽，贴着站台漫开
            s = t - (1.2 + i * .19)
            if s < 0 or (i % 3 == 0) != near:
                continue
            u = s / 3.2
            if u < 1:
                x = front(t - s) + 120 - (150 + 40 * (i % 4)) * s * (1.4 - u)
                pen.fill(oval(x, 786 - 70 * u + (60 if near else 0), 60 + 210 * u, 34 + 110 * u), '#fff3dc',
                         .34 * min(1, u * 8) * (1 - u) ** 1.4, blur=22)
    st.live(lambda pen: steam(pen, False))
    st.still('顶棚', canopy)
    st.live(lambda pen: station_clock(pen, 930, 236, 80, (t * 2) // 1 / 2))

    up = round(smooth(t, 6.1, 6.9), 3)                                                     # 合上表盖，抬头
    feet = (700, 924)

    def traveller():
        cup, thing = grip(Ball(30, (-2, 92, -44)))
        shut = grip(Ball(17, (-2, 84, -32)))[0]
        return (Person('coat', '#39424f', hat='bowler', hat_color='#23262c', hair='#2b211b', girth=1.14,
                       head=dict(width=.95, jaw=.94, nose=1.05))
                .stand(turn=52, look=(-8 + 14 * up, 30 - 40 * up, 0))
                .reach('right', (-16, -22 - 14 * up, 84), (blend(cup, shut, up), thing), (-.2, -.75, .6)).image(640, NOON))
    man = keep(('人', up), traveller)
    lid = 1 - smooth(t, 5.82, 6.0)                                                          # 第 6 秒扣上，配乐收在这一拍

    def pocket_watch(pen):
        gold = lin((-15, -8), (15, 10), [(0, '#fff0c4'), (.35, '#e2b162'), (.7, '#94682c'), (1, '#4c3212')])
        with pen.at(rot=-10):
            pen.fill(oval(0, 0, 15, 8), gold)
            pen.fill(oval(0, -1.5, 12, 5.6), mix('#fdf6e4', '#c08a3c', 1 - lid))
            if lid:                                                                        # 掀开的表盖
                pen.fill(oval(-9, -3 - 13 * lid, 7 + 4 * lid, 14 * lid), gold)

    def person(pen):
        pen.fill(oval(feet[0] + 44, feet[1] + 2, 150, 15), '#17110c', .55, blur=9)
        with pen.at(feet[0] - 128, feet[1] - 104):
            suitcase(pen, .92)
        Person.paste(pen, man, *feet, holding={'right': pocket_watch})
        x, y = feet[0] + man['at']['right'][0], feet[1] + man['at']['right'][1]
        fob = curve([(x - 5, y + 11), (x - 3, y + 58), (feet[0] + 30, feet[1] - 348)])       # 表链，连到衣襟的口袋里
        pen.line(fob, '#5b3f18', 3.4)
        pen.line(fob, '#e8bd70', 1.7)
    st.live(person)
    st.live(lambda pen: steam(pen, True), depth=1.15)

    def others(pen):
        c = '#1b1a1d'
        for x, h, turn, hat in ((96, 1180, 30, 'top'), (1830, 1080, -40, 'bowler')):
            who = Person('coat', c, c, c, c, c, skin=c, hair=c, hat=hat, hat_color=c).stand(turn=turn)
            who.draw(pen, x, 1420, h, IRON, 1, face=False)
    st.still('旁人', others, depth=1.5, blur=10)
    st.over(lambda pen: shade(pen, 860, 500, 1500, 960, '#262c33', .30))
    return st


# ---------- 封面 ----------


def shot_cover(t, T):
    """不进小节表，用 make.py still cover 出图。钟面是第一眼，字是第二眼，别的都压下去。"""
    st = Stage(look=DAY.but(bloom=.34, vignette=.70))
    st.still('天', title_sky)
    st.still('镇', title_town)

    def clock(pen):
        with pen.at(1440, 452):
            glow(pen, 0, 0, 760, '#ffe0a0', .8)
            pen.fill(oval(0, 0, 392), '#8f5522', .85)
            dial(pen, 380, 720, None, ('#ffe6b0', '#eda94c'), '#7a4514', '#4a260c')
            needle(pen, hand_at(716), 380 * .80, 380 * .052, '#b8471a', a=.80)               # 差的那四分钟
        train(pen, 700, 925, .62, 300, 1, False, '封面',
              silhouette(dx=.4, dy=-.8, top='#2c2522', bottom='#141216', keep=.42, rim='#ffd38a', rw=2.0))

    st.live(clock)
    st.over(lambda pen: shade(pen, 1240, 480, 1300, 900, '#16202b', .38))
    st.words(lambda pen: headline(pen, ['有两个中午', '的一天'], 96, 440, 178, '两个中午'))
    return st
