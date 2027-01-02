"""《没人选过的键盘》的镜头。大场面都是用 kit/scene.py 的搭景件拼的，再画上这个故事才有的那一样。每一镜先写一行：这句话的画面凭什么是它。"""
from kit import *
from props import *

QWERTY, ABC = ''.join(ROWS), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
MAN = dict(outfit='coat', cloth='#3b3a36', hat='top', hat_color='#1b1a19', head=dict(beard='full', hair='short', width=.96))
BACKLIT = silhouette(dx=.2, dy=-.9, top='#2b2620', bottom='#0e0d0c', keep=.30, rim='#ffdca0', ra=.95, rw=4)


# 像钢琴：干脆让琴键当地面，人走在上头
def shot_piano(t, T):
    st = Stage(sway(t, .006), look=LAMP)
    r = Room(wide=8, high=6.4, deep=27, eye=3.3, go=1.2 * t, lens=.56, mid=H * .30)

    def keys_(pen):
        r.shell(pen, floor='#2a2018', wall='#4a3a2a', roof='#1a1613', end='#f0c27c', glow_end='#ffc978')
        with r.on(pen, 'floor') as (w, h):
            for i in range(26):
                y = h - (i + 1) * 104
                down = smooth(math.sin(t * 5.5 - i * .62), .55, 1)                      # 一个接一个自己按下去，像有人在弹
                pen.fill(box(30, y + 4, w - 60, 97, 10), lin((0, y), (0, y + 97), [(0, mix('#e9dcc0', '#ffb95c', down)), (.86, mix('#cfbf9e', '#ff9d3c', down)), (1, '#6a5a42')]))
                pen.fill(box(30, y + 4, w - 60, 97, 10), '#000000', .02 + .010 * i - .02 * down)
                pen.text(ABC[i], w / 2 + (i % 2 - .5) * 300, y + 90, 104, '#2a1d12', 'serif', 900)
                if i % 7 not in (2, 6):                                                  # 黑键，只有左右两头
                    for x in (30, w - 190):
                        pen.fill(box(x, y - 22, 160, 50, 6), lin((0, y - 22), (0, y + 28), [(0, '#4a4642'), (.3, '#141211'), (1, '#050505')]))

    st.live(keys_)
    st.live(lambda pen: r.haze(pen, '#ffd59a', .30))
    x, y, tall = r.stand(.1 + .2 * math.sin(t * .9), 7.6 + .8 * t)
    st.live(lambda pen: crowd(pen, t, [(x, y, tall * 1.1)], walk=.9, tone='#352a20', seed=3))
    st.over(lambda pen: dust(pen, t, (W * .25, H * .1, W * .5, H * .6), 50))
    return st


# 规规矩矩：字母是站着接受检阅的兵
def shot_parade(t, T):
    st = Stage(sway(t, .006), look=NIGHT.but(bloom=.3))
    at = lerp(3.4, 21.6, ease((t + .25) / (T + .1)))                                  # 镜头从 A 一路摇到 Z
    r = Room(wide=60, high=20, deep=40, eye=1.9, x=at * 1.5, lens=.60, mid=H * .37)
    st.live(lambda pen: (sky(pen, t, '黄昏', line=r.mid + 4), pen.c.translate(-at * 9, 0), city(pen, t, '黄昏', line=r.mid + 6, tall=.42, lit=.3), pen.c.translate(at * 9, 0)))

    def ground(pen):
        pen.fill(box(-200, r.mid + 4, W + 400, H), lin((0, r.mid), (0, H), [(0, '#7a5a50'), (.3, '#43353a'), (1, '#171519')]))
        for i in range(26):
            x, y, k = r.p(i * 1.5, 0, 6.4)
            on = smooth(at + 2.2 - i, 0, 1.6)
            pen.fill(poly([(x - .5 * k, y), (x + .5 * k, y), (x + 1.1 * k, y + .62 * k), (x + .1 * k, y + .62 * k)]), '#000000', .38, blur=7)
            pen.fill(box(x - .09 * k, y - .7 * k, .18 * k, .7 * k), lin((x - .09 * k, 0), (x + .09 * k, 0), METAL))
            pen.fill(oval(x, y, .34 * k, .08 * k), '#20262a')
            cap(pen, ABC[i], x, y - 1.15 * k, .62 * k, lerp(.35, 1, on), on * (1 - .6 * smooth(at + 2.2 - i, 1.5, 5)))

    st.live(ground)
    man = keep('检阅', lambda: Person(**MAN).stand(turn=150, look=(-12, 0, 0)).reach('right', (16, -120, -52), FIST, 'out').image(640, BACKLIT, 2, face=False))
    st.live(lambda pen: Person.paste(pen, man, W * .17, H * 1.02), depth=1.35)
    return st


# 片名：键从两边滚进来
def shot_title(t, T):
    st = Stage(push(t, T, .06), look=LAMP)
    st.live(lambda pen: pen.fill(box(-200, -200, W + 400, H + 400), rad((W / 2, H * .5), W * .62, [(0, '#2c4a4e'), (.6, '#14262b'), (1, '#080e11')])))

    def ring(pen):
        for i in range(26):
            a = i / 26 * 2 * math.pi + t * .35
            far = lerp(900, 1, out(t / .5))
            x, y = W / 2 + math.cos(a) * (760 + far), H * .50 + math.sin(a) * (395 + far * .6)
            cap(pen, ABC[i], x, y, 62 + 10 * math.sin(a), .9, .35 + .35 * math.sin(t * 3 + i))

    st.live(ring)
    st.over(lambda pen: flying(pen, t, 'ember', 40))
    return st


# 乱了套：真的让风把它们卷走
def shot_storm(t, T):
    st = Stage(shake(sway(t, .012, much=9), t, T * .62, 16), look=LAMP)
    st.live(lambda pen: pen.fill(box(-200, -200, W + 400, H + 400), rad((W / 2, H * .44), W * .60, [(0, '#a87c47'), (.45, '#4c3926'), (1, '#16110d')])))
    st.over(lambda pen: flying(pen, t * 1.6, 'paper', 26, wind=3.5))
    home = three_rows(74, 2.25)

    def letters(pen):
        some = []
        for i, ch in enumerate(ABC):
            x0, y0 = W / 2 + (i % 13 - 6) * 142, H * .30 + (i // 13) * 170
            x1, y1 = W / 2 + home[ch][0], H * .415 + home[ch][1]
            go, land = smooth(t, .10 + i * .012, .7 + i * .012), smooth(t, T * .46 + i * .018, T * .62 + i * .018)
            a, far = i * 2.4 + t * 5.2, 330 + 250 * noise(i * 3.1, 4)
            x2, y2, z = W / 2 + math.cos(a) * far * 1.75, H * .42 + math.sin(a) * far * .62, 1 + .75 * math.sin(a + .8)
            x, y = lerp(lerp(x0, x2, go), x1, land), lerp(lerp(y0, y2, go), y1, land)
            some.append((z if land < .5 else 1, ch, x, y, lerp(lerp(58, 58 * z, go), 74, land), lerp(40 * math.sin(t * 7 + i), 0, land) * go, land))
        for z, ch, x, y, r, spin, land in sorted(some):
            with pen.at(x, y, spin):
                cap(pen, ch, 0, 0, r, clamp(.45 + .5 * z), .9 * smooth(land, .8, 1) * (1 - smooth(t, T * .8, T * 1.05) * .6))

    st.live(letters)
    return st


# 枪厂：同一间厂房，左边是枪，右边是打字机
def shot_guns(t, T):
    st = Stage(sway(t, .004), look=LAMP.but(bloom=.3))
    r = Room(wide=9, high=4.8, deep=36, go=1.5 * t, eye=1.55)

    def rack(pen, i, w, h):
        pen.fill(box(0, h * .18, w, h * .82), '#1d1510', .75)
        pen.fill(box(0, h * .40, w, 12), '#7a5330')
        pen.fill(box(0, h * .94, w, 26), '#5f3f24')
        for q in range(6):
            rifle(pen, w * (q + .5) / 6, h * .95, h * .70)

    def shelf_(pen, i, w, h):
        pen.fill(box(0, h * .10, w, h * .9), '#10161a', .8)
        for q in range(3):
            y = h * (.40 + .285 * q)
            typewriter(pen, w * .5, y, .30, t + i)
            pen.fill(box(0, y, w, 12), lin((0, y), (0, y + 12), [(0, '#a8763f'), (1, '#3c2714')]))
        pen.fill(box(0, h * .1, 9, h * .9), '#6b4828')

    st.live(lambda pen: r.shell(pen, floor='#5b4330', wall='#4a3b2e', roof='#17130f', glow_end='#ffdca0'))
    st.live(lambda pen: (r.each(pen, 'left', 1.9, rack), r.each(pen, 'right', 2.0, shelf_)))
    st.live(lambda pen: (r.haze(pen, '#ffdfae', .30), r.lamps(pen, every=5, color='#ffe2a8')))
    st.live(lambda pen: crowd(pen, t, [r.stand(-1.1, 7.4 + 1.05 * t), r.stand(1.3, 10 + 1.2 * t), r.stand(-.2, 15 + .9 * t), r.stand(1.0, 20 + t)], walk=.9, tone='#3a2c20', seed=1))
    st.over(lambda pen: flying(pen, t, 'dust'))
    return st


# 橱窗：贵，所以全街的人都在外头看
def shot_window(t, T):
    st = Stage(push(t, T, .07, y=10), look=NIGHT.but(bloom=.34))
    x, y, w, h = W * .24, H * .10, W * .52, H * .56

    def street(pen):
        pen.fill(box(-200, -200, W + 400, H + 400), lin((0, 0), (0, H), [(0, '#151d27'), (1, '#2a3038')]))
        for j in range(12):
            for i in range(20):
                pen.fill(box(-60 + i * 110 + (j % 2) * 55, -20 + j * 74, 104, 68, 4), mix('#2d3138', '#3c3a3c', noise(i * 3 + j * 7, 2) * .5 + .5), .7)
        pen.fill(box(x - 46, y - 96, w + 92, h + 130, 6), lin((0, y - 96), (0, y + h), [(0, '#31514f'), (1, '#172b2c')]))
        pen.text('打 字 机', W / 2, y - 22, 62, '#ffdf9c', 'serif', 900)

    def inside(pen):
        glow(pen, W / 2, y + h * .5, 900, '#ffc878', .6)
        with pen.clip(box(x, y, w, h)):
            pen.fill(box(x, y, w, h), lin((0, y), (0, y + h), [(0, '#7d3f2e'), (.7, '#c9854a'), (1, '#e7b26b')]))
            for i in range(15):                                                         # 后面垂着的绒布
                pen.fill(box(x + i * w / 15, y, w / 30, h * .8), '#4a1f18', .35, blur=12)
            beam(pen, [(W / 2 - 90, y - 20), (W / 2 + 90, y - 20), (W / 2 + 360, y + h), (W / 2 - 360, y + h)], (0, y), (0, y + h), '#fff0c8', .5, 20)
            pen.fill(oval(W / 2, y + h * .90, 360, 46), lin((0, y + h * .84), (0, y + h), [(0, '#8d2f2a'), (1, '#3d1210')]))
            turn = math.cos(t * .9 - .5)
            with pen.at(W / 2, y + h * .90, sx=max(.62, abs(turn)), sy=1):
                typewriter(pen, 0, 0, .92, t)
            with pen.at(W / 2 + 258, y + h * .30, 6 * math.sin(t * 2.1)):
                pen.fill(poly([(-96, 8), (-70, -44), (100, -44), (100, 60), (-70, 60)]), '#fdf3dc')
                pen.text('$125', 20, 36, 74, '#a8322a', 'serif', 900)
            pen.fill(poly([(x + w * .1, y), (x + w * .25, y), (x + w * .02, y + h), (x - w * .13, y + h)]), '#ffffff', .10)
        for i in range(1, 3):
            pen.fill(box(x + w * i / 3 - 4, y, 8, h), '#1c3434')

    st.still('街', street)
    st.live(inside)
    st.live(lambda pen: crowd(pen, t, [(W * u, H * 1.13 + 26 * (i % 2), 480 + 40 * (i % 3)) for i, u in enumerate((.10, .215, .33, .445, .60, .71, .82, .93))],
                              pose=('stand', 'stand', 'point'), tone='#2b2f38', seed=2))
    st.over(lambda pen: flying(pen, t, 'snow'))
    return st


# 相撞：人钻不进去的地方，镜头钻进去
def shot_clash(t, T):
    hit = T * .42
    st = Stage(shake(sway(t, .014), t, hit, 34, .6), look=LAMP.but(bloom=.36))
    st.live(lambda pen: pen.fill(box(-200, -200, W + 400, H + 400), rad((W / 2, H * .36), W * .60, [(0, '#5d7274'), (.4, '#26383c'), (1, '#090f12')])))
    cx, cy = W / 2, H * .30

    def arms(pen):
        beam(pen, [(cx - 120, -40), (cx + 120, -40), (cx + 620, H), (cx - 620, H)], (0, 0), (0, H), '#ffe6b0', .34, 40)
        for i in range(17):                                                             # 一圈杆子躺着，像剧场的座位
            if i in (5, 11):
                continue
            a = math.pi * (.04 + .92 * i / 16)
            x0, y0 = cx - math.cos(a) * 1010, H * .80 + math.sin(a) * 330
            shiver = 5 * math.sin(t * 50 + i) * max(0, 1 - abs(t - hit - .12) * 4)
            slug(pen, x0, y0, cx - math.cos(a) * 560 + shiver, H * .60 + math.sin(a) * 210, QWERTY[i], 30, .55 + .25 * math.sin(a))
        for ch, side, late in (('T', -1, 0), ('H', 1, .07)):
            u = smooth(t, .12 + late, hit)
            u = u * u if u < 1 else 1
            back = .06 * math.sin((t - hit) * 30) * math.exp(-(t - hit) * 7) if t > hit else 0
            a = (lerp(1.25, -.33, u) + back) * side
            x0, y0 = cx + side * 290, H * 1.02
            slug(pen, x0, y0, x0 + math.sin(a) * 760, y0 - math.cos(a) * 760, ch, 50, 1.1)

    st.live(arms)
    st.live(lambda pen: burst(pen, t, hit, cx, H * .34, 60, far=560, last=1.2, smoke='#9aa4a2'))
    st.over(lambda pen: flying(pen, t - hit, 'ember', 46) if t > hit else None)
    return st


# 报务员：点和划顺着线跑过整片原野，跑到他手底下
def shot_wires(t, T):
    st = Stage(sway(t, .008, x=-14), look=NIGHT.but(bloom=.34))
    r = Room(wide=30, high=12, deep=90, eye=1.7, lens=.60, mid=H * .50)
    st.live(lambda pen: sky(pen, t, '夜', line=r.mid + 20, stars=160))

    def land(pen):
        pen.fill(blob([(-200, r.mid + 16), (W * .2, r.mid - 36), (W * .5, r.mid + 8), (W * .8, r.mid - 52), (W + 200, r.mid + 10), (W + 200, H + 200, 0), (-200, H + 200, 0)]), lin((0, r.mid), (0, H), [(0, '#31434c'), (.2, '#22313a'), (1, '#0a1014')]))
        poles = [r.p(-6.2 + .045 * z, 0, z) for z in np.linspace(62, 3.6, 13)]
        top = lambda q, k: (q[0] + k * q[2], q[1] - 6.2 * q[2])
        for (ax, ay, ak), (bx, by, bk) in zip(poles, poles[1:]):
            for s in (-.8, 0, .8):
                (x0, y0), (x1, y1) = top((ax, ay, ak), s), top((bx, by, bk), s)
                wire = [(lerp(x0, x1, u), lerp(y0, y1, u) + .7 * lerp(ak, bk, u) * 4 * u * (1 - u)) for u in np.linspace(0, 1, 9)]
                pen.line(poly(wire, False), '#93a7ad', max(1.1, .022 * bk), .75)
        whole = []
        for (ax, ay, ak), (bx, by, bk) in zip(poles, poles[1:]):
            (x0, y0), (x1, y1) = top((ax, ay, ak), 0), top((bx, by, bk), 0)
            whole += [(lerp(x0, x1, u), lerp(y0, y1, u) + .7 * lerp(ak, bk, u) * 4 * u * (1 - u), lerp(ak, bk, u)) for u in np.linspace(0, 1, 12, False)]
        for i, kind in enumerate('..-..-.-..-.'):                                       # 一点一划，越近跑得越快
            u = (t * .55 + i * .083) % 1
            x, y, k = whole[int(u ** 1.25 * (len(whole) - 1))]
            x2, y2, _ = whole[min(len(whole) - 1, int(u ** 1.25 * (len(whole) - 1)) + (2 if kind == '-' else 0))]
            pen.brush([(x, y), (x2 + .1, y2)], '#fff2c8', max(5, .13 * k), 1, (1, 1))
            glow(pen, x2, y2, max(44, 1.2 * k), '#ffcf70', .9)
        for x, y, k in poles:
            pen.fill(poly([(x - .10 * k, y), (x - .07 * k, y - 6.6 * k), (x + .07 * k, y - 6.6 * k), (x + .10 * k, y)]), lin((x - .1 * k, 0), (x + .1 * k, 0), [(0, '#8b6a4a'), (1, '#1c1512')]))
            pen.fill(box(x - 1.0 * k, y - 6.25 * k, 2.0 * k, .13 * k), '#5a4532')

    st.live(land)
    hut = (W * .60, H * .30, W * .34, H * .44)

    def cabin(pen):
        x, y, w, h = hut
        glow(pen, x + w / 2, y + h / 2, 760, '#ffb95c', .55)
        pen.fill(poly([(x - 70, y + 20), (x + w / 2, y - 120), (x + w + 70, y + 20)]), '#1a1512')
        pen.fill(box(x - 30, y, w + 60, h + 260), lin((0, y), (0, y + h + 200), [(0, '#3a2a1e'), (1, '#120d0a')]))
        pen.fill(box(x, y + 24, w, h - 24), rad((x + w * .62, y + h * .36), w * .8, [(0, '#ffdf9e'), (.5, '#d48f45'), (1, '#6b3f1e')]))

    man = keep('报务员', lambda: Person('vest', '#3a4a4c', hat='visor', hat_color='#1f5a48', hair='#2a1c12', head=dict(beard='mustache')).sit(turn=-74, seat=230, lean=9).touch('right', -168, 196, FLAT)
               .reach('left', (20, 40, 66), REST, 'front').image(520, Lamp(dx=-.5, dy=-.8, rim='#ffe2ae'), 2))

    def work(pen):
        x, y, w, h = hut
        with pen.clip(box(x, y + 24, w, h - 24)):
            Person.paste(pen, man, x + w * .60, y + h + 128)
            pen.fill(box(x, y + h - 74, w * .52, 90), lin((0, y + h - 74), (0, y + h), [(0, '#a8703a'), (1, '#4a2c16')]))
            tap = 7 * (math.sin(t * 21) > .2)
            pen.fill(box(x + w * .20, y + h - 94, 96, 20, 4), '#3a2a1a')
            pen.brush([(x + w * .20 + 6, y + h - 104), (x + w * .20 + 92, y + h - 112 + tap)], '#e7b964', 9, 1, (1, 1))
            pen.fill(oval(x + w * .62, y + 60, 70, 20), '#2b6a54')
            glow(pen, x + w * .62, y + 90, 300, '#fff0c0', .8)
        for q in (1 / 3, 2 / 3):
            pen.fill(box(x + w * q - 5, y + 24, 10, h - 24), '#2a1d14')
        pen.fill(box(x, y + h * .40, w, 9), '#2a1d14')

    st.live(cabin)
    st.live(work)
    return st


# 谁也没说服谁：两边都举着牌子，一百多年了
def shot_quarrel(t, T):
    st = Stage(push(t, T, .07), look=LAMP)
    st.live(lambda pen: (pen.fill(box(-200, -200, W + 400, H + 400), lin((0, 0), (0, H), [(0, '#31484c'), (.62, '#8a7a5c'), (1, '#2a2119')])),
                         beam(pen, [(W / 2 - 60, -40), (W / 2 + 60, -40), (W / 2 + 420, H * .74), (W / 2 - 420, H * .74)], (0, 0), (0, H * .8), '#fff0c6', .55, 30)))
    st.live(lambda pen: (pen.fill(box(-200, H * .70, W + 400, H), lin((0, H * .70), (0, H), [(0, '#6a5336'), (1, '#1a130d')])), pool(pen, W / 2, H * .74, 560, 90, '#ffe2a2', .6)))
    st.live(lambda pen: (pen.fill(box(W / 2 - 190, H * .64, 380, 130, 6), lin((W / 2 - 190, 0), (W / 2 + 190, 0), [(0, '#4a3422'), (.4, '#b07c48'), (1, '#2b1c11')])), typewriter(pen, W / 2, H * .645, .86, t, .9)))

    def side(pen, s, said):
        for i in range(9):
            j, far = divmod(i, 3)
            x, foot, tall = W / 2 + s * (390 + far * 205 + 52 * (j % 2)), H * (.80 + .13 * j), 400 + 88 * j
            bob = 34 * math.sin(t * (6 + j * .7) + i * 1.7 + s)
            if (i + (s > 0)) % 2 == 0:                                                  # 隔一个举一块牌子
                with pen.at(x + s * 34, foot - tall * 1.02 + bob * .5, 7 * math.sin(t * 4 + i)):
                    pen.fill(box(-5, -30, 10, 210), '#a77a48')
                    pen.fill(box(-116, -128, 232, 116, 5), lin((0, -128), (0, -12), [(0, '#f8eed7'), (1, '#cbb88f')]))
                    pen.text(said, 0, -50, 58, '#a8322a' if s < 0 else '#1f5a5a', 'sans', 900)
            crowd(pen, t, [(x, foot, tall)], pose=('up', 'both', 'up'), turn=-s * 65, tone='#4a3a2c' if s < 0 else '#2e4246', seed=i + 20 * (s > 0))

    st.live(lambda pen: (side(pen, -1, '怕撞杆'), side(pen, 1, '报务员')))
    st.over(lambda pen: shade(pen, W / 2, H * .5, 1350, 900, '#120e0a', .22))
    return st


# 十万台：从一台亮到天边
def shot_hundred(t, T):
    st = Stage(sway(t, .004), look=LAMP.but(bloom=.34))
    u = ease(t / T)
    r = Room(wide=60, high=20, deep=44, eye=lerp(1.9, 4.6, u), go=lerp(2.6, .2, u), mid=H * lerp(.30, .16, u), lens=.62)
    st.live(lambda pen: pen.fill(box(-200, -200, W + 400, H + 400), lin((0, 0), (0, H), [(0, '#0c1519'), (r.mid / H, '#3e3a2c'), (1, '#1a1510')])))

    def one(pen, i, j, a, hot):
        pool(pen, 0, 0, 105, 26, '#ffcf80', .7 * a)
        pen.fill(box(-62, -4, 124, 12), mix('#15110d', '#7d5630', a))
        with pen.at(0, -4, sx=.20):
            if i < 7:
                typewriter(pen, 0, 0, 1, t + i * .37 + j * .61, a)
            else:                                                                       # 远的只剩一个样子
                pen.fill(box(-226, -262, 452, 46, 22), '#4a5458')
                pen.fill(box(-120, -430, 240, 190), '#f0e6cc')
                pen.fill(blob([(-205, -214, 0), (205, -214, 0), (262, -14), (-262, -14)]), '#1d262a')
        if a < 1:
            pen.fill(box(-66, -96, 132, 108), '#0b0e0f', .86 * (1 - a), blur=4)
        glow(pen, 0, -84, 120, '#ffd890', .42 * a)

    st.live(lambda pen: field(pen, t, one, cols=21, rows=20, room=r, every=1.75, wave=lambda i, j: smooth(t * 15 - i * 1.15 - abs(j - 10) * .8, 0, 1.4)))
    return st


# 并成一家：真的把五座厂房挤成一座
def shot_merge(t, T):
    st = Stage(shake(sway(t, .006), t, T * .55, 18), look=LAMP.but(bloom=.3))
    line, u = H * .66, smooth(t, T * .08, T * .55)
    st.live(lambda pen: sky(pen, t, '黄昏', line=line), depth=.4)
    st.live(lambda pen: city(pen, t, '黄昏', line=line, tall=.5, lit=.2, seed=4), depth=.5)

    def five(pen):
        for i in (0, 4, 1, 3, 2):
            works(pen, W / 2 + (i - 2) * lerp(450, 205, u), line + 6, lerp(330, 300, u) + 60 * (i == 2), lerp(150, 205, u) + 50 * (i == 2), i, t)
        k = smooth(t, T * .56, T * .66)
        if k > 0:
            sign(pen, '联 合 打 字 机 公 司', W / 2, line - 385, 78, '#ffb04a', t, k, 'bulbs', '#1b1411')

    st.live(five)
    st.live(lambda pen: pen.fill(box(-200, line, W + 400, H), lin((0, line), (0, H), [(0, '#6d4a3c'), (1, '#1a1210')])))
    for s in (1, -1):                                                                   # 一拨往右走，一拨往左走
        spots = [((i * 205 + t * 110 * s) % (W + 300) - 150, line + 66 + 52 * (i % 3), 175 + 40 * (i % 3)) for i in range(11)]
        st.live(lambda pen, s=s, spots=spots: crowd(pen, t, spots, walk=.95, turn=90 * s, tone='#33241f', seed=6 + s))
    return st


# 照这一排造：冲床砸一下，出一排
def shot_press(t, T):
    beat = T / 3
    n, u = int(t / beat), (t / beat) % 1
    st = Stage(shake(sway(t, .006), t, (n + .30) * beat, 26, .3), look=LAMP.but(bloom=.34))

    def back(pen):
        pen.fill(box(-200, -200, W + 400, H + 400), rad((W / 2, H * .42), W * .62, [(0, '#4d6568'), (.5, '#22343a'), (1, '#0a1114')]))
        for i in range(4):                                                              # 后面还有一排机器
            x = W * (.06 + .29 * i)
            pen.fill(box(x, H * .06, 210, H * .52), '#1b2a2f')
            pen.fill(oval(x + 105, H * .18, 78), '#31474c')
            for q in range(6):
                a = q / 6 * 2 * math.pi + t * (2 if i % 2 else -2)
                pen.line(poly([(x + 105, H * .18), (x + 105 + math.cos(a) * 74, H * .18 + math.sin(a) * 74)], False), '#1b2a2f', 13)

    def belt(pen):
        y = H * .60
        go = smooth(u, .55, .98)
        pen.fill(box(-200, y + 60, W + 400, 74), lin((0, y + 60), (0, y + 134), [(0, '#3a4144'), (1, '#0d1113')]))
        for i in range(-2, 30):
            pen.fill(oval(i * 90 - 90 * go, y + 134, 30), lin((0, y + 104), (0, y + 164), METAL))
        for i in range(-2, 3):
            x = W / 2 + (i - go) * 900 + 0
            done = i < 0 or i == 0 and u > .30
            hot = clamp(1 - (u - .30) * 1.3) if i == 0 and u > .3 else .25 * (i == -1) * (1 - u)
            pen.fill(box(x - 400, y - 46, 800, 108, 14), lin((0, y - 46), (0, y + 62), [(0, mix('#a9b6b8', '#ffd27a', hot)), (.4, mix('#5b686c', '#ff8a3a', hot)), (1, '#22292c')]))
            if done:
                for q, ch in enumerate('QWERTY'):
                    cap(pen, ch, x + (q - 2.5) * 128, y + 6, 48, 1, hot)

    def ram(pen):
        d = keys(u, [(0, 0), (.22, .06), (.30, 1), (.40, 1), (.62, 0), (1, 0)])
        y = lerp(H * .18, H * .60 - 62, d)
        for s in (-1, 1):
            pen.fill(box(W / 2 + s * 330 - 26, -60, 52, y + 60), lin((W / 2 + s * 330 - 26, 0), (W / 2 + s * 330 + 26, 0), METAL))
        pen.fill(box(W / 2 - 440, y - 150, 880, 166, 12), lin((0, y - 150), (0, y + 16), [(0, '#5e7479'), (.25, '#33474c'), (1, '#0e1619')]))
        pen.text('QWERTY', W / 2, y - 40, 92, '#8fa6aa', 'mono', 900, spacing=34, a=.8)
        for q in range(7):
            pen.fill(oval(W / 2 - 400 + q * 133, y - 128, 9), '#8a9a9d')

    st.live(back)
    st.live(belt)
    st.live(lambda pen: burst(pen, t, (n + .30) * beat, W / 2, H * .60, 40, far=620, last=.5, smoke=''))
    st.live(ram)
    return st


# 没人换：同一间讲堂，坐满，再走空
def shot_lecture(t, T):
    turn = T * .6
    gone = smooth(t, turn - .1, turn + .9)
    st = Stage(move(t, turn - .2, 1.4, (0, 0, 1.10), (0, 24, 1.0)), look=LAMP.but(bloom=.3))

    def hall(pen):
        pen.fill(box(-200, -200, W + 400, H + 400), lin((0, 0), (0, H), [(0, '#2d2620'), (1, '#16110e')]))
        for i in range(9):
            pen.fill(box(-60 + i * 240, -40, 200, H * .8), lin((-60 + i * 240, 0), (140 + i * 240, 0), [(0, '#5b4230'), (.5, '#3c2b20'), (1, '#2a1e16')]), .8)
        glow(pen, W * .54, H * .30, 1000, '#ffdca0', lerp(.55, .34, gone))
        pen.fill(box(W * .27, H * .09, W * .54, H * .40, 6), '#8a6038')
        pen.fill(box(W * .28, H * .105, W * .52, H * .37), lin((0, H * .1), (0, H * .48), [(0, '#31574c'), (1, '#1c362f')]))

    st.live(hall)

    def board(pen):
        for i, row in enumerate(("PYFGCRL", "AOEUIDHTNS", "QJKXBMWVZ")):
            writing(pen, ' '.join(row), W * .415, H * (.205 + .105 * i), 64, clamp((t + .5) / 2.1 * 3 - i), '#f4f0e0')

    st.live(board)
    man = lambda up: Person('jacket', '#6a5238', pants='#2b2724', hair='#4a3a2a', head=dict(width=.95, chin=1.05), hat='none').stand(turn=150 if not up else 24, look=(0, 0, 0) if not up else (-8, 6, 0))
    writes = keep('写', lambda: man(0).reach('right', (-96, 96, 76), REST).image(430, Lamp(dx=.4, dy=-.8), 2))
    looks = keep('回头', lambda: man(1).reach('right', (-58, -96, 60), OPEN, 'down').image(430, Lamp(dx=.4, dy=-.8), 2))
    st.live(lambda pen: Person.paste(pen, looks if t > turn - .05 else writes, W * .335, H * .70))

    def seats(pen):
        for r in range(4):                                                              # 椅背，人走了才看得清
            u = (r + 1) / 4
            y, w = lerp(H * .70, H * .99, u ** 1.2), lerp(70, 150, u)
            for i in range(int(W / w) + 2):
                pen.fill(box(i * w - w * .5 + (r % 2) * w * .5, y, w * .86, H * .3, w * .16), lin((0, y), (0, y + 120), [(0, mix('#7a3a2c', '#1a0f0c', .25 + .2 * u)), (1, '#160c0a')]))

    st.live(seats)
    if gone < 1:
        st.live(lambda pen: audience(pen, t, top=H * .62, rows=4, color='#2a211b', rim='#ffdca0'), a=1 - gone)
    st.over(lambda pen: shade(pen, W * .5, H * .36, 1500, 1000, '#141110', lerp(.20, .10, gone)))
    return st


# 手记住了：光从指尖流回手腕
def shot_hand(t, T):
    st = Stage(push(t, T, .07), look=LAMP.but(bloom=.42))
    st.live(lambda pen: pen.fill(box(-200, -200, W + 400, H + 400), rad((W / 2, H * .44), W * .6, [(0, '#2e4b50'), (.5, '#152a30'), (1, '#070d10')])))
    st.live(lambda pen: [cap(pen, ch, W / 2 + x * 2.6, H * .42 + y * 2.3, 86, .30 + .22 * math.sin(t * 3 + i), .0) for i, (ch, (x, y)) in enumerate(three_rows(50).items())], blur=7, a=.55)
    h = keep('手', lambda: Hand(OPEN, (180, 4, 0), (W / 2 - 20, H * .53), (40, 900, 40), 470, sleeve='#3a2c22', lamp=Lamp(dx=-.5, dy=-.6, key='#ffe9c6', amb=.30, rim='#ffd694', ra=.9, rw=6)))

    def nerves(pen):
        h.draw(pen)
        for i, (f, ch) in enumerate(zip(('thumb', 'index', 'middle', 'ring', 'little'), ' FDSA')):
            x, y = h.tips[f]
            wx, wy = h.wrist
            on = smooth(t, .15 + i * .16, .5 + i * .16)
            mid = (lerp(x, wx, .55) + (x - wx) * .14, lerp(y, wy, .5))
            for q in range(7):                                                          # 一粒粒光往回流
                u = (t * .8 + q / 7 + i * .13) % 1
                px = (1 - u) ** 2 * x + 2 * u * (1 - u) * mid[0] + u * u * wx
                py = (1 - u) ** 2 * y + 2 * u * (1 - u) * mid[1] + u * u * wy
                glow(pen, px, py, 46, '#ffb648', 1.0 * on * math.sin(math.pi * u))
                pen.fill(oval(px, py, 6), '#fff2cc', on * math.sin(math.pi * u))
            if ch != ' ':
                cap(pen, ch, x + (x - W / 2) * .22, y - 34, 50 * out(on) + .1, 1, on)

    st.live(nerves)
    st.over(lambda pen: flying(pen, t, 'ember', 30))
    return st


# 换了一代又一代：键盘钉死不动，只换上头的机器
def shot_eras(t, T):
    beat = T / 4
    n, u = min(3, int(t / beat)), t - min(3, int(t / beat)) * beat
    st = Stage(shake(sway(t, .004), t, n * beat, 14, .3), look=LAMP.but(bloom=.32))
    tint = ('#7c6038', '#3f6a70', '#3a5a86', '#4a4470')[n]
    st.live(lambda pen: pen.fill(box(-200, -200, W + 400, H + 400), rad((W / 2, H * .34), W * .62, [(0, tint), (.5, dim(tint, .42)), (1, '#090c0f')])))

    def machine(pen):
        drop = (1 - out(u / .22)) * -H * .5
        with pen.at(0, drop):
            said = 'QWERTY'[:1 + int(u * 7)]
            if n == 0:
                pen.fill(box(W / 2 - 190, H * .02, 380, H * .26, 4), lin((0, 0), (0, H * .28), [(0, '#fbf3df'), (1, '#c4b590')]))
                pen.text(said, W / 2, H * .17, 84, '#2a2420', 'mono', 800)
                pen.fill(box(W / 2 - 560, H * .25, 1120, 104, 50), lin((0, H * .25), (0, H * .25 + 104), [(0, '#5d6a6f'), (.3, '#1b2226'), (1, '#07090b')]))
                pen.fill(poly([(W / 2 - 500, H * .33), (W / 2 + 500, H * .33), (W / 2 + 620, H * .47), (W / 2 - 620, H * .47)]), lin((0, H * .33), (0, H * .47), [(0, '#2a353a'), (1, '#0f1518')]))
            elif n == 1:
                screen(pen, W / 2, H * .22, 620, 380, lambda p, w, h: (p.text('> ' + said, 50, 130, 92, '#8dffb0', 'mono', 800, 'start'), p.fill(box(60, 170, 40, 60), '#8dffb0', float(math.sin(t * 14) > 0))), 'crt', '#7dffb0', 1, t)
            elif n == 2:
                screen(pen, W / 2, H * .21, 940, 440, lambda p, w, h: (p.fill(box(0, 0, w, h), lin((0, 0), (w, h), [(0, '#2e6fb0'), (1, '#8ac4e0')])), p.fill(box(140, 70, w - 280, h - 120, 12), '#f7f8f8'), p.text(said, w / 2, h * .58, 100, '#1d2b38', 'sans', 800)), 'flat', '#9fd0ff')
            else:
                screen(pen, W / 2, H * .17, 760, 520, lambda p, w, h: (p.fill(box(0, 0, w, h), '#10151d'), p.fill(box(w * .34, h * .42, w * .60, 130, 50), '#3a8cff'), p.text(said, w * .64, h * .42 + 92, 78, '#ffffff', 'sans', 800)), 'phone', '#7fb4ff')

    def board(pen):
        y = H * .555
        pen.fill(box(W / 2 - 850, y - 166, 1700, 330, 30), lin((0, y - 176), (0, y + 196), [(0, ('#2a353a', '#d2c5a5', '#c3c9ce', '#10141a')[n]), (1, ('#0c1114', '#8d8166', '#7d858b', '#05070a')[n])]))
        for i, (ch, (x, dy)) in enumerate(three_rows(48, 2.16).items()):
            press = ch == 'QWERTY'[min(5, int(u * 7))] and (u * 7) % 1 < .7
            if n == 0:
                cap(pen, ch, W / 2 + x * 1.46, y + dy + 6 * press, 54, 1, .9 * press)
            else:
                k = ('', '#efe6cd', '#22272c', '#2b323d')[n]
                pen.fill(box(W / 2 + x * 1.46 - 66, y + dy - 46 + 6 * press, 132, 94, (0, 10, 14, 18)[n]), mix(k, '#ffb64a', .9 * press))
                pen.text(ch, W / 2 + x * 1.46, y + dy + 20 + 6 * press, 58, '#2c2a26' if n == 1 or press else '#f0f2f4', 'sans', 800)

    st.live(machine)
    st.live(board)
    if u < .12 and n:
        st.over(lambda pen: pen.fill(box(-200, -200, W + 400, H + 400), '#fff4dc', .55 * (1 - u / .12)))
    return st


# 它还在：玻璃里映着早就没了的铁杆
def shot_glass(t, T):
    st = Stage(move(t, 0, T * 1.1, (0, 0, 1.0), (0, -18, 1.10)), look=NIGHT.but(bloom=.4))

    def room_(pen):
        pen.fill(box(-200, -200, W + 400, H + 400), lin((0, 0), (0, H), [(0, '#10181f'), (1, '#1a2128')]))
        rs = np.random.RandomState(5)
        for i in range(26):
            pen.fill(oval(rs.uniform(0, W), rs.uniform(0, H * .7), rs.uniform(18, 52)), ('#ffb866', '#6fb0c8', '#ff8a5c')[i % 3], .10 + .07 * math.sin(t * 2 + i), blur=7)

    def inside(pen, w, h):
        pen.fill(box(0, 0, w, h), lin((0, 0), (0, h), [(0, '#1b2a3a'), (1, '#0c141d')]))
        for i in range(19):                                                             # 倒影：一圈铅字杆，一下一下地扬
            a = math.pi * (.06 + .88 * i / 18)
            up = max(0, math.sin(t * 7 + i * 2.1)) ** 8
            pen.brush([(w / 2 - math.cos(a) * w * .47, h * .62), (w / 2 - math.cos(a) * w * lerp(.27, .03, up), h * lerp(.40, .16, up) - math.sin(a) * 40)], '#a9c2cc', 11, .30 + .3 * up, (1, .6))
        said = '它还在这儿'
        n = int(clamp(t / 1.6) * 5.2)
        pen.fill(box(w * .30, h * .12, w * .64, 128, 44), '#2f7df0', .95)
        pen.text(said[:n], w * .62, h * .12 + 88, 70, '#ffffff', 'sans', 800)
        pen.fill(box(0, h * .50, w, h * .5), '#1c232c', .94)
        for i, (ch, (x, dy)) in enumerate(three_rows(40, 2.16).items()):
            press = abs((t * 5.5 + i * 3.7) % 13) < .8
            px, py = w / 2 + x * (w / 940), h * .735 + dy * 1.28
            pen.fill(box(px - w * .043, py - 47, w * .086, 94, 13), '#5b6674' if not press else '#ffb64a')
            pen.text(ch, px, py + 18, 50, '#ffffff', 'sans', 700)
            if press:
                glow(pen, px, py, 130, '#ffc060', .7)

    st.live(room_)

    def phone(pen):
        with pen.at(W / 2, H * .365, -3 + 1.4 * math.sin(t * .8)):
            screen(pen, 0, 0, 1080, 690, inside, 'phone', '#7fb4ff', 1, t)

    st.live(phone)
    return st


# 都是它：满城的窗，就是满城的键
def shot_night(t, T):
    st = Stage(move(t, .5, T - .9, (0, -40, 1.5), (0, 0, 1.0)), look=NIGHT.but(bloom=.42))
    line = H * .80
    st.live(lambda pen: sky(pen, t, '夜', line=line, stars=150), depth=.35)
    st.live(lambda pen: city(pen, t, '夜', line=line, tall=1.25, lit=.5, seed=9, night_on=.15 + .85 * ease(t / (T * .7))), depth=.6)
    x, y, w = W / 2, H * .44, 1040

    def tower(pen):
        pen.fill(box(x - w / 2, y - 250, w, H), lin((x - w / 2, 0), (x + w / 2, 0), [(0, '#2c3a42'), (.5, '#1d282f'), (1, '#121a1f')]))
        pen.fill(box(x - w / 2 - 20, y - 272, w + 40, 30), '#3a4a52')
        for i, (ch, (dx, dy)) in enumerate(three_rows(44, 2.2).items()):
            on = smooth(t, .05 + .045 * i, .18 + .045 * i)
            px, py = x + dx * .98, y + dy * 1.5
            pen.fill(box(px - 40, py - 58, 80, 112, 4), '#0b1014')
            pen.fill(box(px - 34, py - 52, 68, 100), lin((0, py - 52), (0, py + 48), [(0, mix('#141c22', '#ffe9b4', on)), (1, mix('#141c22', '#e99a45', on))]))
            pen.text(ch, px, py + 22, 66, mix('#1f2a31', '#4a2a10', on), 'serif', 900)
            glow(pen, px, py, 120, '#ffbf66', .5 * on)
        for j in range(3):
            for i in range(12):
                pen.fill(box(x - w / 2 + 34 + i * 83, y + 236 + j * 96, 46, 62), '#ffcf86' if noise(i * 3.1 + j * 5.7, 3) > .05 else '#10171c', .55)

    st.live(tower)
    st.live(lambda pen: audience(pen, t, top=H * .90, rows=2, color='#090d11', phones=.35))
    st.over(lambda pen: flying(pen, t, 'snow', 70))
    return st


def shot_cover(t, T):                                                            # 全片认得出的那一样东西，放大；只有最上头那六个亮着
    st = Stage(look=LAMP.but(bloom=.3))
    home = three_rows(82, 2.2)

    def keys(pen):
        pen.fill(box(0, 0, W, H), rad((W * .36, H * .22), W * .75, [(0, '#8a5f31'), (.4, '#3a2a1d'), (1, '#0f0b09')]))
        flying(pen, 3.1, 'paper', 16, wind=3.5)
        for ch, (x, y) in home.items():
            on = ch in 'QWERTY'
            cap(pen, ch, W / 2 + x, H * .36 + y, 82, 1.0 if on else .30, 1.0 if on else 0, on)

    st.live(keys)
    st.words(lambda pen: headline(pen, ['谁选的键盘？'], W / 2, H * .89, 205, '谁选的', 'middle'))
    return st
