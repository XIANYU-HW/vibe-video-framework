"""每个镜头一个函数 shot_名字(t, T)：t 是这个镜头走了几秒，T 是一共几秒。返回画好的 Stage。

下面两个是能直接跑的骨架，换成你自己的。要画什么像什么，先去翻样片的 README；最要紧的那两三镜画复杂一点，先看 guide/examples/night_dock.py。
颜色、明暗、描不描边，照 style.md 那张画风卡。
"""
from kit import *

TABLE = H * (.70 if W > H else .58)                                             # 桌面多高。竖屏字幕抬得高，东西也往上放

# ---------- 一、灯下的一杯茶：没有人，一盏灯，一样东西 ----------


def wall(pen):
    pen.fill(box(-200, -200, W + 400, H + 400), rad((W * .5, H * .42), W * .62, [(0, '#75573a'), (.45, '#3d2e22'), (1, '#17120f')]))


def table(pen):
    pen.fill(box(-200, TABLE, W + 400, H), lin((0, TABLE), (0, H), [(0, '#9a6a3c'), (.06, '#6b4629'), (1, '#1d130d')]))
    pool(pen, W / 2, TABLE + 26, W * .30, 40, '#ffe0a0', .7)                      # 灯照在桌面上的一片


def cup(pen, x, y):
    pen.fill(oval(x + 26, y + 6, 150, 18), '#0a0604', .6, blur=12)
    pen.line(curve([(x + 78, y - 112), (x + 134, y - 104), (x + 126, y - 52), (x + 70, y - 36)]), '#c9b48f', 15)
    pen.fill(blob([(x - 88, y - 132, .1), (x - 78, y - 50), (x - 48, y - 4), (x + 48, y - 4), (x + 78, y - 50), (x + 88, y - 132, .1)]),
             lin((x - 88, 0), (x + 88, 0), [(0, '#8d7553'), (.38, '#fff1d2'), (.68, '#cdb48a'), (1, '#5d4a33')]))
    pen.fill(oval(x, y - 132, 88, 15), '#f6e6c4')
    pen.fill(oval(x, y - 130, 76, 11), '#6a3a1a')


def shot_lamp(t, T):
    st = Stage(push(t, T, .04), look=LAMP)
    st.still('墙', wall, depth=.5, blur=5)                                      # 远的：虚一点，走得慢
    st.still('桌', table)

    def steam(pen):                                                             # 茶的热气，慢慢往上飘
        for i in range(5):
            u = (t * .22 + i / 5) % 1
            x = W / 2 + 26 * math.sin(i * 2 + t * 1.3 + u * 5) * u
            pen.fill(oval(x, TABLE - 100 - 210 * u, 22 + 46 * u, 34 + 60 * u), '#ffeccb', .20 * math.sin(math.pi * u), blur=16)

    st.live(lambda pen: cup(pen, W / 2, TABLE + 20))
    st.live(steam)

    def lamp(pen):                                                              # 吊灯，轻轻地晃
        with pen.at(W / 2, -60, 1.6 * math.sin(t * 1.2)):
            y = H * .24
            pen.fill(box(-3, 0, 6, y), '#120d09')
            beam(pen, [(-110, y + 50), (110, y + 50), (W * .30, TABLE + 150), (-W * .30, TABLE + 150)], (0, y), (0, TABLE + 150), '#ffdf9f', .30, 26)
            pen.fill(blob([(-150, y + 54, 0), (-96, y - 8), (-30, y - 44), (30, y - 44), (96, y - 8), (150, y + 54, 0)]),
                     lin((-150, 0), (150, 0), [(0, '#142a22'), (.4, '#4f8a6e'), (1, '#0f1f19')]))
            pen.fill(oval(0, y + 54, 150, 13), '#fff3cf')
            glow(pen, 0, y + 70, 260, '#ffe3a0', .8, 120)

    st.live(lamp)
    st.over(lambda pen: dust(pen, t, (W * .3, H * .25, W * .4, H * .45), 30))    # 光里的灰
    return st


# ---------- 二、门口的人：人先捏成立体的，再照着灯画 ----------

DOOR = silhouette(dx=.55, dy=-.7, top='#17161b', bottom='#0d0d11', keep=.06, rim='#ffc878', ra=.85, rw=3)


def night(pen):
    pen.fill(box(-200, -200, W + 400, H + 400), lin((0, 0), (0, H), [(0, '#1a222c'), (1, '#20262c')]))
    x, y, w, h = W / 2 - 190, H * .16, 380, H * .66
    glow(pen, W / 2, y + h * .5, 620, '#ffca7c', .5)
    pen.fill(box(x - 26, y - 26, w + 52, h + 26), '#33261b')                     # 门框
    pen.fill(box(x, y, w, h), lin((0, y), (0, y + h), [(0, '#e0a457'), (.6, '#f6cd88'), (1, '#c98d48')]))


def ground(pen):
    y = H * .82
    pen.fill(box(-200, y, W + 400, H), lin((0, y), (0, H), [(0, '#262a2e'), (1, '#15181c')]))
    pen.fill(poly([(W / 2 - 190, y), (W / 2 + 190, y), (W / 2 + 470, H + 60), (W / 2 - 470, H + 60)]),
             lin((0, y), (0, H + 40), [(0, '#ffd693', .75), (1, '#ffd693', .05)]), blur=8)


def shot_door(t, T):
    st = Stage(push(t, T, .05), look=NIGHT.but(bloom=.14))
    st.still('夜', night, depth=.8)
    st.still('地', ground)
    tall = H * .52
    man = keep('人', lambda: Person('coat', '#2a2e38', hat='bowler', girth=1.1).stand(turn=196, look=(-10, -12, 0)).image(tall, DOOR, face=False))

    def person(pen):
        pen.fill(poly([(W / 2 - 60, H * .86), (W / 2 + 60, H * .86), (W / 2 + 210, H + 60), (W / 2 - 210, H + 60)]), '#0c0e12', .55,
                 blur=14)                                                       # 影子朝我们这边倒
        Person.paste(pen, man, W / 2, H * .865)

    st.live(person)
    return st


# ---------- 封面：python3 make.py cover ----------


def shot_cover(t, T):
    st = shot_door(0, 1)
    st.words(lambda pen: headline(pen, ['封面', '大字'], W * .06, H * .40, 190, '大字'))
    return st
