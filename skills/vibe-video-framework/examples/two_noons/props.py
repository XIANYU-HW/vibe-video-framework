"""这部片子自己的道具：表、钟、火车头、电线杆、钟楼。都画在原点附近，用 pen.at 挪过去。"""
from kit import *

ROMAN = ('XII', 'I', 'II', 'III', 'IIII', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI')
BRASS = ('#f7dc9c', '#c08a3c', '#5e3b16')           # 亮、中、暗
GOLDEN = '#ffb648'


def hand_at(minutes, of=60):
    """表针转到几度，0 是十二点。"""
    return minutes / of * 360


def needle(pen, angle, length, w, color, tail=.18, kind='spade', a=1.0, blur=0.0, mode=None):
    """一根表针，绕原点转。spade 是老怀表那种带桃形的针。"""
    with pen.at(rot=angle):
        if kind == 'spade':
            y = -length * .66
            pen.fill(poly([(-w * .5, length * tail), (w * .5, length * tail), (w * .34, y), (-w * .34, y)]), color, a, blur, mode)
            pen.fill(blob([(0, y - length * .20, 0), (w * 1.35, y - length * .05), (0, y + length * .04, .4),
                           (-w * 1.35, y - length * .05)]), color, a, blur, mode)
            pen.fill(poly([(-w * .30, y - length * .1), (w * .30, y - length * .1), (0, -length)]), color, a, blur, mode)
        else:
            pen.fill(poly([(-w * .5, length * tail), (w * .5, length * tail), (w * .22, -length), (-w * .22, -length)]), color, a, blur,
                     mode)


def dial(pen, r, minutes, seconds=None, face=('#fbf4e4', '#d9c9a6'), ink='#211d1b', steel='#121a2e', sub=False, numerals=True,
         light=(-.4, -.5)):
    """钟面。minutes 从零点数的分钟；seconds 给了就画秒针，sub 是六点那里的小秒盘。"""
    lx, ly = light
    pen.fill(oval(0, 0, r), rad((lx * r * .7, ly * r * .7), r * 1.9, [(0, face[0]), (.55, mix(face[0], face[1], .45)), (1, face[1])]))
    for i in range(60):
        with pen.at(rot=i * 6):
            big = i % 5 == 0
            pen.fill(box(-r * (.011 if big else .004), -r * .955, r * (.022 if big else .008), r * (.075 if big else .05)), ink,
                     .95 if big else .75)
    pen.line(oval(0, 0, r * .955), ink, r * .006, .7)
    pen.line(oval(0, 0, r * .875), ink, r * .004, .45)
    if numerals:
        for i, s in enumerate(ROMAN):
            if sub and i == 6:
                continue
            with pen.at(rot=i * 30), pen.at(0, -r * .665, sx=.74, sy=1):
                pen.text(s, 0, 0, r * .20, ink, 'roman', 600)
    if sub:
        with pen.at(0, r * .52):
            q = r * .245
            pen.fill(oval(0, 0, q), rad((-q * .3, -q * .4), q * 1.8, [(0, mix(face[0], face[1], .30)), (1, mix(face[1], '#8d7a58', .25))]))
            pen.line(oval(0, 0, q), ink, r * .006, .6)
            for i in range(12):
                with pen.at(rot=i * 30):
                    pen.fill(box(-r * .003, -q * .96, r * .006, q * .18), ink, .8)
            if seconds is not None:
                needle(pen, hand_at(seconds), q * .84, r * .014, steel, .3, 'plain')
    # 针落在钟面上的影子，先画，往背光那边错开一点
    h, m = hand_at(minutes / 12), hand_at(minutes % 60)
    for angle, length, w in ((h, r * .56, r * .05), (m, r * .86, r * .038)):
        with pen.at(-lx * r * .035, -ly * r * .05 + r * .012):
            needle(pen, angle, length, w, '#3a2a18', a=.34, blur=r * .014)
        needle(pen, angle, length, w, steel)
        with pen.at(rot=angle):
            pen.fill(box(-w * .10, -length * .62, w * .16, length * .6), '#8fa6cf', .55)
    if seconds is not None and not sub:
        needle(pen, hand_at(seconds), r * .88, r * .014, '#8e2f22', .24, 'plain')
    pen.fill(oval(0, 0, r * .034), rad((-r * .01, -r * .012), r * .05, [(0, BRASS[0]), (1, BRASS[2])]))


def slice_of(r0, r1, a0, a1):
    """一圈里的一截：从 a0 度到 a1 度，0 是十二点。"""
    n = max(2, int(abs(a1 - a0) / 3) + 2)
    arc = [math.radians(a0 + (a1 - a0) * i / (n - 1)) for i in range(n)]
    return poly([(math.sin(a) * r1, -math.cos(a) * r1) for a in arc] + [(math.sin(a) * r0, -math.cos(a) * r0) for a in arc[::-1]])


def ring_metal(pen, r0, r1, tones=BRASS, light=-52):
    """一圈车出来的金属：亮、暗、亮，跟着灯的方向转。"""
    hi, mid, low = tones
    with pen.at(rot=light):
        pen.fill(oval(0, 0, r1), lin((-r1, 0), (r1, 0),
                                     [(0, mix(mid, low, .3)), (.10, hi), (.20, mid), (.5, low), (.78, mid), (.88, hi), (.94, mid),
                                      (1, low)]))
        m = (r0 + r1) / 2
        pen.fill(oval(0, 0, m), lin((-m, 0), (m, 0), [(0, low), (.14, mid), (.32, hi), (.45, mid), (.72, low), (.9, mid), (1, hi)]))
    pen.line(oval(0, 0, r1 - 1), low, 2, .8)
    pen.line(oval(0, 0, r0 + 1), '#1d1208', 4, .75)


def watch(pen, r, minutes, seconds=0.0, ghost=0.0, cracked=False):
    """怀表。ghost 是那根走在前面的金针走了几分钟。"""
    R = r * 1.17
    for s in (-1, 1):                                                                       # 提环
        pen.line(curve([(0, -R - r * .37), (s * r * .17, -R - r * .33), (s * r * .20, -R - r * .16), (s * r * .10, -R - r * .05)]),
                 BRASS[2], r * .075)
        pen.line(curve([(0, -R - r * .375), (s * r * .165, -R - r * .335), (s * r * .195, -R - r * .17), (s * r * .10, -R - r * .06)]),
                 BRASS[1], r * .045)
    pen.line(curve([(-r * .19, -R - r * .19), (-r * .155, -R - r * .32), (0, -R - r * .375)]), BRASS[0], r * .016, .9)
    pen.fill(box(-r * .085, -R - r * .20, r * .17, r * .22, r * .03),
             lin((-r * .09, 0), (r * .09, 0), [(0, BRASS[2]), (.28, BRASS[0]), (.55, BRASS[1]), (1, BRASS[2])]))
    for i in range(7):
        x = r * (-.07 + i * .0235)
        pen.fill(box(x, -R - r * .19, r * .007, r * .12), BRASS[2], .7)
    ring_metal(pen, r, R)
    with pen.at(rot=-52):                                                                   # 外圈一道细细的滚花
        for i in range(120):
            with pen.at(rot=i * 3):
                pen.fill(box(-R, -r * .006, r * .035, r * .012), BRASS[2], .35)
    dial(pen, r * .985, minutes, seconds, sub=True)
    if ghost:
        a0, a1 = hand_at(minutes % 60), hand_at(minutes % 60 + ghost)
        pen.fill(slice_of(r * .30, r * .87, a0, a1), GOLDEN, .30)
        pen.fill(slice_of(r * .87, r * .965, a0, a1), '#f0941c', .95)
        needle(pen, a1, r * .88, r * .052, GOLDEN, a=.55, blur=r * .03, mode='Screen')
        needle(pen, a1, r * .86, r * .040, '#e08a16')
    # 玻璃：一圈内影，左上一道弯弯的反光
    pen.fill(oval(0, 0, r * .985), rad((0, 0), r * .985, [(0, '#000000', 0), (.86, '#000000', 0), (1, '#1a1006', .42)]))
    with pen.clip(oval(0, 0, r * .96)):
        shine = blob([(-r * .90, -r * .10), (-r * .62, -r * .66), (-r * .02, -r * .93), (-r * .34, -r * .70), (-r * .70, -r * .26)])
        pen.fill(shine, lin((-r * .9, -r * .3), (r * .1, -r * .9), [(0, '#ffffff', .05), (.5, '#ffffff', .34), (1, '#ffffff', .04)]),
                 blur=r * .012)
        if cracked:
            _cracks(pen, r)


def _cracks(pen, r):
    """裂纹从磕着的一点散开，线是折的，越远越细，旁边跟一道亮。"""
    rs = np.random.RandomState(4)
    x0, y0 = r * .36, -r * .30
    for i in range(11):
        a = i * 2 * math.pi / 11 + rs.rand() * .35
        far = r * (.55 + rs.rand() * 1.1)
        pts, d = [(x0, y0)], 0.0
        while d < far:
            d += r * (.12 + rs.rand() * .16)
            b = a + (rs.rand() - .5) * .5
            pts.append((x0 + math.cos(b) * d, y0 + math.sin(b) * d))
        for (p, q), k in zip(zip(pts, pts[1:]), range(9)):
            w = r * .017 * (1 - k * .10)
            pen.line(poly([p, q], False), '#22282e', w, .62)
            pen.line(poly([(p[0] - r * .006, p[1] - r * .006), (q[0] - r * .006, q[1] - r * .006)], False), '#ffffff', w * .7, .75)
    for k in (.10, .19):
        pts = [(x0 + math.cos(j * .7) * r * k * (1 + rs.rand() * .3),
                y0 + math.sin(j * .7) * r * k * (1 + rs.rand() * .3)) for j in range(9)]
        pen.line(poly(pts), '#ffffff', r * .006, .5)
    pen.fill(poly([(x0 - r * .02, y0), (x0 + r * .10, y0 - r * .05), (x0 + r * .06, y0 + r * .08)]), '#15181c', .55)


def chain(pen, points, size=15.0, n=None, a=1.0):
    """表链：一节平一节侧。"""
    xy = along(points, n or 40)
    for i, (p, q) in enumerate(zip(xy, xy[1:])):
        ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
        with pen.at((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, ang):
            flat = i % 2 == 0
            h = size * (.46 if flat else .16)
            pen.line(oval(0, 0, size * .72, h), BRASS[2], size * .30, a)
            pen.line(oval(-.5, -size * .05, size * .72, h), BRASS[1], size * .17, a)
            pen.line(curve([(-size * .6, -h * .7), (0, -h - size * .05), (size * .5, -h * .7)]), BRASS[0], size * .08, a)


# ---------- 火车 ----------


def spokes(pen, x, y, r, turn, color, light, n=12):
    pen.line(oval(x, y, r * .90), color, r * .17)
    pen.line(oval(x, y, r * .80), light, r * .025, .5)
    with pen.at(x, y, turn):
        for i in range(n):
            with pen.at(rot=i * 360 / n):
                pen.fill(box(-r * .035, 0, r * .07, r * .85), color)
        pen.fill(blob([(-r * .30, r * .66), (0, r * .80), (r * .30, r * .66), (0, r * .52)]), color)                 # 配重
    pen.fill(oval(x, y, r * .17), color)
    pen.line(oval(x, y, r * .11), light, r * .03, .6)


def engine_body(pen, warm='#ffcf86'):
    """一台 4-4-0 蒸汽机车的侧面，车头朝右，铁轨在 y=0，往上是负的。轮子另画，要转。"""
    ink, edge = '#1b1d22', '#3a3a3c'
    pen.fill(box(-236, -84, 440, 15), ink)                                                                           # 车架
    pen.fill(poly([(182, -86), (214, -78), (272, -8), (276, 0), (196, 0), (182, -40)]), ink)                         # 排障器
    for i in range(6):
        pen.line(poly([(204 + i * 4, -72), (206 + i * 12, -3)], False), edge, 3, .9)
    pen.fill(box(120, -78, 58, 44, 8), ink)                                                                          # 汽缸
    pen.fill(box(-146, -194, 292, 84, 10), lin((0, -196), (0, -108), [(0, '#4a463f'), (.18, '#33323a'), (.5, '#1d1e24'), (1, '#0f1014')]))
    for x in (-96, -40, 16, 72):
        pen.fill(box(x, -196, 7, 88), lin((0, -196), (0, -108), [(0, '#e8bd72'), (.35, '#8a6a38'), (1, '#33261a')]))
    pen.fill(box(112, -200, 60, 96, 8), lin((0, -200), (0, -104), [(0, '#3d3a37'), (.3, '#222328'), (1, '#0d0e12')]))
    pen.fill(box(-150, -112, 330, 7), edge)
    pen.fill(poly([(131, -198), (157, -198), (155, -262), (133, -262)]), ink)                                        # 烟囱：细脖子，上头一个大漏斗
    pen.fill(blob([(131, -258, .2), (112, -298), (106, -326, .2), (182, -326, .2), (176, -298), (157, -258, .2)]),
             lin((106, 0), (182, 0), [(0, '#101116'), (.62, '#33312f'), (1, '#4c4538')]))
    pen.fill(box(102, -336, 84, 13, 5), ink)
    pen.fill(poly([(150, -196), (214, -206), (214, -198), (172, -182)]), ink)                                        # 头灯和托它的架子
    pen.fill(box(176, -252, 40, 48, 4), ink)
    pen.fill(poly([(172, -252), (220, -252), (210, -264), (182, -264)]), ink)
    pen.fill(box(213, -246, 7, 34, 3), warm)
    pen.fill(blob([(20, -192, .1), (24, -226), (42, -240), (60, -226), (64, -192, .1)]),
             lin((20, 0), (64, 0), [(0, '#141519'), (.7, '#3b3833'), (1, '#5a4f3d')]))
    pen.fill(blob([(-88, -192, .1), (-86, -232), (-62, -252), (-38, -232), (-36, -192, .1)]),
             lin((-88, 0), (-36, 0), [(0, '#141519'), (.7, '#3b3833'), (1, '#5a4f3d')]))
    pen.line(curve([(76, -194), (78, -222), (92, -230), (106, -222), (108, -194)]), ink, 5)                          # 铃铛
    pen.fill(blob([(84, -204, .3), (87, -220), (92, -224), (97, -220), (100, -204, .3)]), '#8a6a38')
    pen.fill(poly([(-236, -84), (-236, -250), (-142, -250), (-142, -84)]), ink)                                      # 司机室
    pen.fill(blob([(-252, -248, .1), (-190, -268), (-128, -250, .1), (-128, -240, .1), (-252, -238, .1)]), ink)
    for x in (-226, -184):
        pen.fill(box(x, -228, 34, 52, 3), lin((0, -228), (0, -176), [(0, warm), (1, '#c4853c')]), .92)
        pen.line(poly([(x + 17, -228), (x + 17, -176)], False), ink, 3)


def tender(pen):
    ink = '#1b1d22'
    pen.fill(poly([(-446, -84), (-446, -176), (-268, -176), (-262, -84)]),
             lin((0, -176), (0, -84), [(0, '#37353a'), (.3, '#212228'), (1, '#111216')]))
    pen.fill(box(-452, -184, 190, 9, 3), ink)
    pen.fill(blob([(-440, -182, .1), (-410, -204), (-372, -196), (-330, -210), (-290, -194), (-268, -182, .1)]), '#121317')
    pen.fill(box(-456, -88, 226, 12), ink)
    pen.line(box(-434, -164, 152, 66, 4), '#8a6a38', 2, .6)


def coach(pen, x, warm='#ffcf86', n=9):
    """客车厢，右头在 x。"""
    ink, w = '#1c1d22', 470
    pen.fill(box(x - w, -226, w - 14, 142, 5), lin((0, -226), (0, -84), [(0, '#3b3330'), (.4, '#2a2425'), (1, '#141316')]))
    pen.fill(blob([(x - w - 10, -224, .1), (x - w + 8, -244), (x - 24, -244), (x - 4, -224, .1)]), ink)
    pen.fill(box(x - w + 40, -262, w - 96, 22, 6), ink)
    for i in range(n):
        q = x - w + 34 + i * (w - 80) / n
        pen.fill(box(q, -206, 30, 50, 5), lin((0, -206), (0, -156), [(0, warm), (1, '#b87a3a')]), .92)
        pen.line(poly([(q, -181), (q + 30, -181)], False), ink, 2.5)
    pen.fill(box(x - w + 6, -140, w - 26, 3), '#8a6a38', .7)
    pen.fill(box(x - w - 4, -88, w, 10), ink)


def running_gear(pen, dist, cars=0):
    """轮子和连杆。dist 是车走了多远，轮子照它转，不打滑。"""
    ink, light = '#17181d', '#7d6a4c'
    for i in range(cars):
        for q in (60, 118, 372, 430):
            spokes(pen, -468 - i * 474 - q, -24, 24, dist / 24 * 57.3, ink, light, 8)
    for x in (-424, -372, -330, -286):
        spokes(pen, x, -24, 24, dist / 24 * 57.3, ink, light, 8)
    for x in (112, 176):
        spokes(pen, x, -24, 24, dist / 24 * 57.3, ink, light, 8)
    a = dist / 54
    for x in (-150, -34):
        spokes(pen, x, -54, 54, math.degrees(a), ink, light, 14)
    cx, cy = math.cos(a + 1.57) * 24, math.sin(a + 1.57) * 24
    for w, c in ((11, ink), (4, '#a08a62')):
        pen.line(poly([(-150 + cx, -54 + cy), (-34 + cx, -54 + cy)], False), c, w)
        pen.line(poly([(-34 + cx, -54 + cy), (126 + cx * .9, -56)], False), c, w * .9)


def train(pen, x, y, k, dist, cars=1, flip=False, key='车', lamp=None):
    """整列车：车头最前面在 x，铁轨在 y，k 是大小。"""
    def body(p):
        engine_body(p)
        tender(p)
        for i in range(cars):
            coach(p, -468 - i * 474)
    img = keep(('train', key, cars), lambda: sprite(body, (-490 - cars * 480, -380, 800 + cars * 480, 400), lamp, k))
    with pen.at(x, y, 0, -k if flip else k, k):
        with pen.at(-276, 0):
            running_gear(pen, dist, cars)
            pen.image(*img)


def smoke(pen, t, x_at, y, k=1.0, n=22, life=2.6, wind=-60, rise=46, lit='#ffe3b0', dark='#6f6257', a=.5, seed=2):
    """烟。x_at(秒) 告诉它那一刻烟囱在哪：烟留在原地往后飘，车往前走。"""
    rs = np.random.RandomState(seed)
    r1, r2, r3 = rs.rand(n), rs.rand(n), rs.rand(n)
    for i in range(n):
        age = (t + life * i / n) % life
        u = age / life
        x = x_at(t - age) + wind * age * k + (r1[i] - .5) * 60 * u * k
        yy = y - (rise * age + 30 * math.sqrt(u)) * k - r2[i] * 30 * u * k
        r = (20 + 92 * u ** .8 * (.7 + .6 * r3[i])) * k
        long = max(1, abs(x_at(t - age) - x_at(t - age - life / n)) * 1.6 / r)      # 车快的时候前后两团离得远，拉长了接上，不然是一颗颗圆点
        al = a * min(1, u * 9 * long) * (1 - u) ** 1.3
        with pen.at(x, yy, 0, long, 1):
            pen.fill(oval(0, 0, r), rad((0, 0), r, [(0, dark, al), (.55, dark, al * .6), (1, dark, 0)]))
            pen.fill(oval(-r * .16, -r * .22, r * .8),
                     rad((-r * .16, -r * .22), r * .8, [(0, lit, al * .75), (.5, lit, al * .35), (1, lit, 0)]))


def pole(pen, x, y, h, color='#1d1b1a', lit='#e0b06a', arms=2):
    """电线杆，返回每根横担两头挂线的地方。"""
    w = max(2.0, h * .022)
    pen.fill(poly([(x - w * .5, y), (x - w * .32, y - h), (x + w * .32, y - h), (x + w * .5, y)]), color)
    pen.fill(poly([(x - w * .5, y), (x - w * .32, y - h), (x - w * .12, y - h), (x - w * .22, y)]), lit, .5)
    hooks = []
    for i in range(arms):
        yy = y - h * (.95 - i * .10)
        half = h * (.15 - i * .012)
        pen.fill(box(x - half, yy, half * 2, w * .62), color)
        pen.fill(box(x - half, yy, half * 2, w * .18), lit, .55)
        for s in (-1, -.5, .5, 1):
            pen.fill(box(x + s * half * .94 - w * .2, yy - w * .85, w * .4, w * .9, w * .15), mix(color, '#8fb8b0', .35))
            hooks.append((x + s * half * .94, yy - w * .8))
    return hooks


def wire(p, q, sag):
    """两根杆子之间垂下来的一段线。"""
    return curve([p, ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2 + sag), q])


# ---------- 房子 ----------


def panes(pen, x, y, w, h, cols, rows, lit, dark, seed=0, share=.4, arch=False):
    """一面墙上的窗。有的亮有的不亮，别排得一模一样。"""
    rs = np.random.RandomState(seed)
    cw, ch = w / cols, h / rows
    for j in range(rows):
        for i in range(cols):
            q = box(x + (i + .24) * cw, y + (j + .20) * ch, cw * .52, ch * .58, cw * .24 if arch else 0)
            on = rs.rand() < share
            pen.fill(q, lit if on else dark, .95 if on else .8)
            pen.fill(box(x + (i + .16) * cw, y + (j + .80) * ch, cw * .68, ch * .07), lit, .16)


def clock_face(pen, x, y, r, minutes, glow_a=0.0, face=('#fff3d2', '#e9c987'), ink='#2a1f17', ring='#6b4a24', numerals=False):
    """远处的钟：只要圈、刻度、两根针。"""
    if glow_a:
        glow(pen, x, y, r * 4.2, '#ffd38a', glow_a)
    pen.fill(oval(x, y, r * 1.14), ring)
    with pen.at(x, y):
        dial(pen, r, minutes, None, face, ink, ink, numerals=numerals)


def town(pen, x0, x1, y, seed, wall, roof, lit, high=1.0, share=.3):
    """一排小镇的房子：尖顶、平顶、烟囱，高低错开。"""
    rs = np.random.RandomState(seed)
    x = x0
    while x < x1:
        w, h = (62 + rs.rand() * 74) * high, (54 + rs.rand() * 86) * high
        pen.fill(box(x, y - h, w, h + 40), lin((x, 0), (x + w, 0), [(0, mix(wall, '#ffd9a0', .16)), (.3, wall), (1, dim(wall, .72))]))
        if rs.rand() < .62:
            top = (22 + rs.rand() * 34) * high
            pen.fill(poly([(x - 5, y - h + 1), (x + w * (.3 + rs.rand() * .4), y - h - top), (x + w + 5, y - h + 1)]), roof)
        else:
            pen.fill(box(x - 4, y - h - 8 * high, w + 8, 10 * high), roof)
        if rs.rand() < .7:
            cx = x + w * (.2 + rs.rand() * .6)
            pen.fill(box(cx, y - h - 42 * high, 9 * high, 40 * high), roof)
        panes(pen, x + 6, y - h + 10, w - 12, h - 14, max(2, int(w / (30 * high))), max(1, int(h / (38 * high))), lit, dim(wall, .5),
              seed + int(x) % 97, share)
        x += w + rs.rand() * 10


def steeple(pen, x, y, h, wall, roof, lit):
    """教堂的尖塔。"""
    w = h * .17
    pen.fill(box(x - w / 2, y - h * .62, w, h * .64),
             lin((x - w / 2, 0), (x + w / 2, 0), [(0, mix(wall, '#ffd9a0', .22)), (.4, wall), (1, dim(wall, .7))]))
    pen.fill(poly([(x - w * .62, y - h * .61), (x, y - h), (x + w * .62, y - h * .61)]),
             lin((x - w / 2, 0), (x + w / 2, 0), [(0, mix(roof, '#ffd9a0', .20)), (.5, roof)]))
    pen.line(poly([(x, y - h * 1.0), (x, y - h * 1.09)], False), roof, h * .012)
    pen.line(poly([(x - h * .022, y - h * 1.06), (x + h * .022, y - h * 1.06)], False), roof, h * .010)
    pen.fill(box(x - w * .20, y - h * .56, w * .40, h * .13, w * .2), lit, .85)


CITY_LIT = dict(wall='#a97c4e', trim='#f0cf95', roof='#6a4a34', win='#ffe3a6', dark='#5d4230')
CITY_DIM = dict(wall='#2b3b46', trim='#40535e', roof='#1c2932', win='#54666c', dark='#18242c')


def city(pen, kind, minutes, c, on):
    """一座城：正中一座钟楼，两边几栋房子，地面在 y=0。kind 0 高楼，1 工厂，2 小城。"""
    side = lambda x, w: lin((x, 0), (x + w, 0), [(0, mix(c['wall'], c['trim'], .42)), (.38, c['wall']), (1, dim(c['wall'], .66))])
    for x, w, h, s in {0: ((-190, 92, 138, 1), (-104, 70, 196, 2), (54, 84, 172, 3), (132, 74, 116, 4)),
                       1: ((-200, 120, 98, 5), (60, 150, 112, 6)),
                       2: ((-176, 88, 84, 7), (-96, 56, 108, 8), (46, 66, 96, 9), (108, 84, 70, 10))}[kind]:
        pen.fill(box(x, -h, w, h + 60), side(x, w))
        pen.fill(box(x - 4, -h - 8, w + 8, 10), c['roof'])
        panes(pen, x + 6, -h + 10, w - 12, h - 16, max(2, w // 24), max(2, h // 34), c['win'], c['dark'], s, .66 if on else .16)
    if kind == 1:                                                                          # 烟囱
        for x, h in ((-176, 236), (-138, 214), (150, 250), (188, 222)):
            pen.fill(poly([(x - 9, 0), (x - 6, -h), (x + 6, -h), (x + 9, 0)]), side(x - 9, 18))
            pen.fill(box(x - 9, -h - 4, 18, 8), c['roof'])
    w, h = (78, 300) if kind == 0 else (74, 252) if kind == 1 else (64, 214)
    pen.fill(box(-w / 2, -h, w, h + 60), side(-w / 2, w))
    pen.fill(box(-w / 2 - 6, -h * .66, w + 12, 7), c['trim'], .8)
    panes(pen, -w / 2 + 8, -h * .64, w - 16, h * .58, 2, 4, c['win'], c['dark'], 21 + kind, .6 if on else .1, True)
    if kind == 0:
        pen.fill(poly([(-w / 2 - 8, -h), (-w / 2 + 8, -h - 62), (w / 2 - 8, -h - 62), (w / 2 + 8, -h)]), side(-w / 2, w))
        pen.fill(poly([(-10, -h - 60), (0, -h - 132), (10, -h - 60)]), c['roof'])
        pen.line(poly([(0, -h - 130), (0, -h - 176)], False), c['roof'], 3)
        pen.fill(oval(0, -h - 158, 8), c['trim'])                                          # 旗杆上的报时球
    elif kind == 1:
        pen.fill(poly([(-w / 2 - 8, -h), (0, -h - 78), (w / 2 + 8, -h)]), side(-w / 2 - 8, w + 16))
    else:
        pen.fill(box(-w / 2 + 8, -h - 36, w - 16, 40), side(-w / 2 + 8, w - 16))
        pen.fill(blob([(-w / 2 + 4, -h - 34, .1), (-w * .30, -h - 66), (0, -h - 82), (w * .30, -h - 66), (w / 2 - 4, -h - 34, .1)]),
                 side(-w / 2 + 4, w - 8))
        pen.line(poly([(0, -h - 80), (0, -h - 112)], False), c['roof'], 3)
    pen.fill(box(-w / 2 - 8, -h - 5, w + 16, 9), c['trim'], .9)
    face = ('#fff3d2', '#edcb88') if on else ('#75868a', '#51636a')
    clock_face(pen, 0, -h + w * .52, w * .37, minutes, 0, face, '#2a1f17' if on else '#1a262e', c['roof'])
