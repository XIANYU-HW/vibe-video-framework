"""每个镜头一个函数 shot_名字(t, T)：t 是这个镜头走了几秒，T 是一共几秒。返回画好的 Stage。

下面四镜是能直接跑的骨架，拿一只杯子占着位置。先把 thing 换成这个故事里的那样东西，再照 film.py 里的 plan 一镜一镜写自己的，这四镜用不上就删。
要画什么像什么，先去翻 guide/examples/keyboard/README.md，照着最像的那个函数改。颜色、明暗，照 style.md 那张画风卡。
"""
from kit import *


def thing(pen, lit=1.0):
    """占位的杯子。换成这个故事里的那样东西：底座中心在 (0, 0)，高宽 200 上下，往上画。哪一镜都从这里拿，用 pen.at 挪位置、变大小。"""
    c = lambda a: mix('#1a1614', a, lit)
    pen.line(curve([(66, -112), (122, -104), (114, -52), (58, -36)]), c('#c9b48f'), 15)
    pen.fill(blob([(-88, -132, .1), (-78, -50), (-48, -4), (48, -4), (78, -50), (88, -132, .1)]),
             lin((-88, 0), (88, 0), [(0, c('#8d7553')), (.38, c('#fff1d2')), (.68, c('#cdb48a')), (1, c('#5d4a33'))]))
    pen.fill(oval(0, -132, 88, 15), c('#f6e6c4'))
    pen.fill(oval(0, -130, 76, 11), c('#6a3a1a'))


# 一个有纵深的地方：街、车间、仓库、走廊都是它，换墙上的东西就行
def shot_street(t, T):
    st = Stage(sway(t, .004), look=NIGHT.but(bloom=.3))
    r = Room(wide=9, high=6, deep=42, go=1.5 * t, eye=1.6)

    def shop(pen, i, w, h):
        with pen.at(0, h * .30):
            shopfront(pen, w, h * .70, i)
        with pen.at(w * .5, h * .27, 3 * math.sin(t * 1.6 + i), .62):             # 招牌：就是那样东西，挂着晃
            glow(pen, 0, -70, 190, '#ffcf80', .5)
            thing(pen)

    st.live(lambda pen: r.shell(pen, floor='#3c3a3a', wall='#333c46', time='夜', t=t, glow_end='#ffcf94'))
    st.live(lambda pen: (r.each(pen, 'left', 3.4, shop), r.each(pen, 'right', 3.4, lambda pen, i, w, h: shop(pen, i + 20, w, h))))
    st.live(lambda pen: r.haze(pen, '#ffd7a0', .26))
    st.live(lambda pen: crowd(pen, t, [r.stand(x, z + v * t) for x, z, v in ((-1.3, 7, 1.0), (1.5, 9, 1.2), (.2, 13, .9), (-2, 17, 1.1), (1.2, 22, 1.0), (-.6, 28, 1.0))], walk=.9))
    st.over(lambda pen: flying(pen, t, 'snow'))
    return st


# 一群人围着它：抢、看、怕、拜，改的是他们的动作和朝向
def shot_square(t, T):
    st = Stage(push(t, T, .08, y=-20), look=LAMP.but(bloom=.3))
    line = H * .44

    def place(pen):
        pen.fill(box(-200, -200, W + 400, H + 400), rad((W / 2, H * .34), W * .66, [(0, '#8a6a42'), (.45, '#3e3226'), (1, '#14110f')]))
        city(pen, t, '夜', line=line, tall=.5, lit=.3)
        pen.fill(box(-200, line, W + 400, H), lin((0, line), (0, H), [(0, '#5b4630'), (1, '#1a130e')]))
        beam(pen, [(W / 2 - 50, -60), (W / 2 + 50, -60), (W / 2 + 330, H * .58), (W / 2 - 330, H * .58)], (0, 0), (0, H * .62), '#ffe3a6', .6, 26)
        pool(pen, W / 2, H * .57, 430, 62, '#ffe0a0', .8)

    st.live(place)

    def it(pen):
        with pen.at(W / 2, H * .565, 1.5 * math.sin(t * 2), 1.9 + .12 * ease(t / T)):
            glow(pen, 0, -80, 190, '#ffd48a', .5)
            thing(pen)

    st.live(it)
    spots = [s for s in scatter(70, near=1.35, far=.60, line=line, seed=3) if abs(s[0] - W / 2) > 340 or s[1] > H * .86]
    st.live(lambda pen: crowd(pen, t, spots, pose=('up', 'both', 'stand', 'up'), turn=lambda x: 180 + clamp((x - W / 2) / W * 120, -60, 60), tone='#33271c'))
    st.over(lambda pen: flying(pen, t, 'paper', 26, wind=1.6))
    return st


# 很多很多：一排排亮到天边，镜头往上升
def shot_many(t, T):
    st = Stage(sway(t, .004), look=LAMP.but(bloom=.34))
    u = ease(t / T)
    r = Room(wide=60, high=20, deep=40, eye=lerp(1.9, 4.4, u), go=lerp(2.4, .2, u), mid=H * lerp(.32, .17, u))
    st.live(lambda pen: pen.fill(box(-200, -200, W + 400, H + 400), lin((0, 0), (0, H), [(0, '#101a20'), (r.mid / H, '#40392c'), (1, '#1a1510')])))

    def one(pen, i, j, a, hot):
        pool(pen, 0, 0, 105, 26, '#ffcf80', .7 * a)
        with pen.at(0, 0, 3 * math.sin(t * 3 + i + j), .50):
            thing(pen, lerp(.12, 1, a))
        glow(pen, 0, -50, 110, '#ffd890', .45 * a)

    st.live(lambda pen: field(pen, t, one, cols=19, rows=16, room=r, every=1.7, wave=lambda i, j: smooth(t * 15 - i * 1.2 - abs(j - 9) * .8, 0, 1.4)))
    return st


# 一个人和它：人在做事，影子比人大
def shot_wall(t, T):
    st = Stage(push(t, T, .06), look=LAMP)
    floor = H * .74
    st.still('屋', lambda pen: (pen.fill(box(-200, -200, W + 400, H + 400), rad((W * .46, H * .40), W * .60, [(0, '#c08a4e'), (.5, '#5b3f29'), (1, '#1a120d')])),
                               pen.fill(box(-200, floor, W + 400, H), lin((0, floor), (0, H), [(0, '#6a4629'), (1, '#1a110b')]))))

    def shadow(pen):
        with pen.at(W * .40, floor, 1.2 * math.sin(t * 7)):                                       # 灯火在跳，影子跟着跳
            cast(pen, thing, 0, 0, big=3.2 + .12 * math.sin(t * 5), color='#120b08', a=.66)

    st.live(shadow)
    st.live(lambda pen: (pen.fill(box(W * .60, floor - 40, 380, 26, 6), lin((0, floor - 40), (0, floor - 14), [(0, '#d09a5c'), (1, '#4a2e1a')])),
                         [pen.fill(box(W * .60 + x, floor - 14, 20, 170), '#2b1a10') for x in (24, 336)], glow(pen, W * .60 + 190, floor - 120, 330, '#ffd084', .55)))

    def it(pen):
        with pen.at(W * .60 + 190, floor - 40, 0, .9):
            thing(pen)

    st.live(it)
    back = math.sin(t * 1.5 + .4)                                                                  # 来回踱步
    st.live(lambda pen: crowd(pen, t, [(W * (.36 + .13 * back), H * .92, H * .56)], walk=.9, turn=90 if math.cos(t * 1.5 + .4) > 0 else -90, tone='#3a281a', seed=3))
    st.over(lambda pen: dust(pen, t, (W * .3, H * .15, W * .5, H * .5), 40))
    return st


# ---------- 封面：python3 make.py cover ----------

def shot_cover(t, T):
    st = shot_square(1, 3)
    st.words(lambda pen: headline(pen, ['封面', '大字'], W * .06, H * .40, 190, '大字'))
    return st
