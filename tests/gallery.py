"""重画 references/images/ 里的两张对照图：手的各个角度，人的各种站法；再用字写一遍，存成 gallery.txt。
改了 kit 里的手和人以后跑一次，用眼睛看。

    python3 tests/gallery.py [输出目录]
"""
import pathlib
import sys

for out in (sys.stdout, sys.stderr):                                         # Windows 的窗口默认不是 UTF-8，中文会打不出来
    if hasattr(out, 'reconfigure'):
        out.reconfigure(encoding='utf-8', errors='replace')
HOME = pathlib.Path(__file__).resolve().parents[1] / 'skills' / 'vibe-video-framework'
sys.path[:0] = [str(HOME)]

import cv2

from kit import *
from kit.look import arm_from, facing, hand_seen

INK, SMALL = '#f2ede2', '#cfc6b4'
SOFT = Lamp(dx=-.7, dy=-.7, z=.75, amb=.40, rim='#ffe6bd', ra=.5, rw=2.2)
BRASS = [(0, '#5e3b16'), (.25, '#f2d08c'), (.5, '#c08a3c'), (1, '#5e3b16')]


def wall(cells, across, w, h, path):
    """一格一张小画，拼成一大张。cells 是 [(名字, 代码, 画的函数(pen))]，画的函数返回一句画出来是什么样。这几句也返回。"""
    rows, said = [], []
    for i, (name, code, draw) in enumerate(cells):
        sf, pen = sheet(w, h, bg='#33322f')
        pen.fill(box(0, 0, w, h), rad((w * .4, h * .36), h * .8, [(0, '#6d665b'), (1, '#33322f')]))
        said.append(f'{code}\n    {name}。{draw(pen)}')
        pen.fill(box(0, h - 92, w, 92), '#1c1b1a', .82)
        pen.text(name, w / 2, h - 54, 28, INK, weight=700)
        pen.text(code, w / 2, h - 21, 17, SMALL, 'mono', 500)
        cell = to_array(sf)[..., 2::-1].copy()
        cell[:, -4:] = cell[-4:] = 24
        if i % across == 0:
            rows.append([])
        rows[-1].append(cell)
    cv2.imwrite(str(path), cv2.vconcat([cv2.hconcat(r) for r in rows]), [cv2.IMWRITE_JPEG_QUALITY, 86])
    print(path)
    return said


# ---------- 手 ----------


def rod(pen, h, x, y):
    """顺着手里那根杆子的方向画一根。"""
    v, r = h.view @ h.thing.a, h.thing.r * h.k
    with pen.at(x, y, math.degrees(math.atan2(-v[1], v[0]))):
        pen.fill(box(-190, -r, 380, 2 * r, r * .4), lin((0, -r), (0, r), BRASS))


def watch(pen, h, x, y):
    pen.fill(oval(x - 40, y - 62, 104), lin((x - 140, y - 160), (x + 60, y + 40), BRASS))
    pen.fill(oval(x - 40, y - 62, 90), rad((x - 70, y - 90), 160, [(0, '#fbf4e4'), (1, '#cdbd98')]))
    pen.brush([(x - 40, y - 62), (x - 40, y - 128)], '#2b2119', 6)
    pen.brush([(x - 40, y - 62), (x - 2, y - 40)], '#2b2119', 7)


def letter(pen, h, x, y):
    with pen.at(x - 78, y - 40, -10):
        pen.fill(box(-112, -80, 224, 160, 3), lin((0, -80), (0, 80), [(0, '#fbf5e6'), (1, '#dccfb0')]))
        for i in range(5):
            pen.fill(box(-90, -52 + i * 24, 180 if i < 4 else 96, 3), '#6b6254', .6)


def ball(pen, h, x, y):
    r = h.thing.r * h.k
    pen.fill(oval(x, y, r), rad((x - r * .4, y - r * .4), r * 1.7, [(0, '#f6d9a0'), (.6, '#b98438'), (1, '#5e3b16')]))


def hands(path):
    size = 300
    kinds = [
        ('垂着：手背', 'Hand(HANG, look=(12, 0, 172))', HANG, (12, 0, 172), 'right', None, None),
        ('放松：手背', 'Hand(REST, look=(12, 0, 8))', REST, (12, 0, 8), 'right', None, None),
        ('张开：手心', 'Hand(OPEN, look=(180, 0, 6))', OPEN, (180, 0, 6), 'right', None, None),
        ('握拳', 'Hand(FIST, look=(48, -8, 12))', FIST, (48, -8, 12), 'right', None, None),
        ('指', 'Hand(POINT, look=(30, 0, 62))', POINT, (30, 0, 62), 'right', None, None),
        ('按下去', 'Hand(PRESS, look=(60, -24, -68))', PRESS, (60, -24, -68), 'right', None, None),
        ('握杆子：手背', 'grip(Rod(15)), look=(10, -14, -28)', grip(Rod(15)), (10, -14, -28), 'right', rod, None),
        ('握杆子：手心', 'grip(Rod(15)), look=(200, 0, -18)', grip(Rod(15)), (200, 0, -18), 'left', rod, None),
        ('拿着表：拇指在前', 'grip(Plate()), look=(180, 6, -36)', grip(Plate()), (180, 6, -36), 'right', watch, None),
        ('捏着纸', 'grip(Plate(thick=2)), look=(168, 0, -58)', grip(Plate(thick=2)), (168, 0, -58), 'right', letter, None),
        ('托着小东西', 'grip(Ball(36)), look=(110, 0, -30)', grip(Ball(36)), (110, 0, -30), 'right', ball, None),
        ('平放在桌上', 'Hand(FLAT, look=(56, 0, -86))', FLAT, (56, 0, -86), 'right', None, None),
    ]

    def one(pose_, look, side, thing, anchor):
        def draw(pen):
            m = -1 if side == 'left' else 1
            view = turn_z(look[2]) @ turn_x(look[1]) @ turn_y(look[0] * m)
            far = view @ np.array([30.0 * m, -560, 40]) * size / 190                     # 肩膀放在顺着手的那头，手腕就不拧
            a = math.radians(look[2])
            x, y = 240 - 20 * math.sin(a), 212 + (46 if pose_ in (OPEN, REST) else 0) * math.cos(a)
            h = Hand(pose_, look, (x, y), (far[0], -far[1], far[2]), size=size, side=side, anchor=anchor, lamp=SOFT)
            h.back(pen)
            if thing:
                thing(pen, h, x, y)
            h.front(pen)
            return f'{hand_seen(h, side)}，{arm_from((far[0], -far[1]))}'
        return draw

    return wall([(name, code, one(*rest)) for name, code, *rest in kinds], 4, 480, 520, path)


# ---------- 人 ----------


def people(path):
    w, h, foot, tall = 400, 900, 780, 660
    k = tall / 690
    him = dict(width=.95, jaw=.92)
    her = dict(width=.88, jaw=.78, chin=.92, nose=.8, brow=.55, eyes=1.18, lips='#a4504a', hair='bun')

    def one(p, lamp=SOFT, face=True, dx=0, front=None, behind=None, holding=None):
        def draw(pen):
            x = w / 2 + dx
            pen.fill(oval(x + 26, foot + 2, 120, 15), '#141312', .5, blur=8)
            if behind:
                behind(pen, x)
            seen = p.draw(pen, x, foot, tall, lamp, holding=holding, face=face)
            if front:
                front(pen, x)
            return facing(seen['view'])
        return draw

    def chair(pen, x):
        pen.fill(box(x - 66, foot - 196 * k, 100, 12, 3), '#3b2a1c')
        for lx in (-58, 20):
            pen.fill(box(x + lx, foot - 190 * k, 9, 190 * k), '#2c1f15')

    def pocket_watch(pen):
        pen.fill(oval(0, -7, 12), lin((-9, -16), (9, 4), BRASS))
        pen.fill(oval(0, -7, 9.6), '#f4ead2')
        pen.line(poly([(0, -7), (0, -13)], False), '#2b2119', 1.4)
        pen.line(poly([(0, -7), (4, -5)], False), '#2b2119', 1.4)

    def desk(pen, x):
        pen.fill(box(x + 78, foot - 300 * k, 250, 16, 2), '#5a3f28')
        pen.fill(box(x + 104, foot - 290 * k, 12, 290 * k), '#3b2a1c')

    folk = [
        ('大衣，转 35 度', "Person('coat').stand(35)",
         one(Person('coat', '#3b4454', hat='bowler', head=dict(width=.95, jaw=.9, beard='mustache')).stand(35))),
        ('短外套，朝左', "Person('jacket').stand(-40)",
         one(Person('jacket', '#5a4632', hat='cap', hat_color='#2a2f3a', head=dict(width=1.03, jaw=1.1, beard='full')).stand(-40))),
        ('马甲，侧面', "Person('vest').stand(80)",
         one(Person('vest', '#4a3a2e', shirt='#d9d2c4', hat='visor', hat_color='#2f5a44', head=dict(width=.92, nose=1.2)).stand(80))),
        ('长裙，盘发', "Person('dress', head=dict(hair='bun'))",
         one(Person('dress', '#4b5a52', head=her, hair='#3a2618', skin='light').stand(22))),
        ('背影', "Person('coat').stand(170)", one(Person('coat', '#46423c', hat='top').stand(170))),
        ('只留剪影的旁人', 'lamp=silhouette(), face=False',
         one(Person('coat', '#3b4454', hat='bowler').stand(50), silhouette(dx=-.7, dy=-.6, rw=3), False)),
        ('手插兜，最稳', ".pocket('left').pocket('right')",
         one(Person('coat', '#4b4038', hair='#8a857c', head=dict(width=.98, jaw=1.0, beard='mustache')).stand(-32).pocket('left').pocket('right'))),
        ('走路', '.stand(80).walk(0)', one(Person('coat', '#3b4454', hat='bowler', head=him).stand(80).walk(0))),
        ('走路，迈到一半', '.stand(80).walk(.3)', one(Person('coat', '#3b4454', hat='bowler', head=him).stand(80).walk(.3))),
        ('看手里的表', ".reach('right', …, grip(Ball(17)))",
         one(Person('jacket', '#4b4038', head=him).stand(48, look=(-6, 26, 0))
             .reach('right', (-16, -30, 84), grip(Ball(17, (-2, 84, -32))), (-.2, -.75, .6)), holding={'right': pocket_watch})),
        ('坐着，手落在桌上', ".sit(66).touch('right', 124, 292)",
         one(Person('vest', '#4b3a2e', '#2a2622', '#ddd5c4', head=dict(width=.97, jaw=1.02)).sit(66, lean=7, look=(0, 14, 0))
             .touch('right', 124, 292, FLAT), dx=-70, front=desk, behind=chair)),
        ('低头，转头', '.stand(-30, look=(18, 16, 0))',
         one(Person('coat', '#5a5046', head=dict(width=1.0, jaw=.96)).stand(-30, look=(18, 16, 0)))),
    ]
    return wall(folk, 6, w, h, path)


if __name__ == '__main__':
    out = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else HOME / 'references' / 'images'
    out.mkdir(parents=True, exist_ok=True)
    said = ['两张对照图，用字写一遍，给打不开图的用。挑一个最像的抄下来，再改。\n手还要写上 at（落在画面哪里）、shoulder（肩膀在哪）、size（多大）。'
            '\n\n一、手（hands.jpg）\n', *hands(out / 'hands.jpg'),
            '\n二、人（people.jpg）\n', *people(out / 'people.jpg')]
    (out / 'gallery.txt').write_text('\n'.join(said) + '\n', encoding='utf-8')
