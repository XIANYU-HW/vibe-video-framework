"""一个人。从骨架开始：先定身高、站法、手要够到哪，再选从哪边看，最后才是衣服和脸。

    p = Person('coat', '#3a3f4c', hat='bowler', head=dict(width=.96, jaw=.9))
    p.stand(turn=35).reach('right', (-20, 10, 70), grip(Plate()), 'front')     # 把手里的东西举到胸前
    p.draw(pen, x=960, y=760, height=520, lamp=灯)                             # (x, y) 是脚底

单位：站直了约 690，头高 92，就是七个半头；肩宽将近两个头，手有大半个头长。这几样定死在这里，别为了看清脸把头放大。turn 是身子转向：0 面朝我们，90 朝画面右边，180 背对我们，-90 朝左。
让手到某个地方，有两种说法：
  reach  从他胸口量 (x, y, z)：x 正数往他的左手边，y 往上，z 往他面前。摆姿势用。
  touch  从画面上量：指尖（或手里的东西）正好落在离脚底右几、上几像素。按键、搭桌沿、扶栏杆用，手和东西之间不会有缝。
人朝画面右边的时候，离我们近的那条是他的右胳膊。
"""
import math

import numpy as np

from .draw import blob, dim, mix, oval, poly, to_image
from .hand import FLAT, HANG, REST, SKIN, add_hand, paint_nails, two_bones
from .light import Lamp
from .solid import Solid, turn_x, turn_y, turn_z, unit
from .stage import notice

HIP, KNEE, ANKLE = 345.0, 176.0, 14.0
UPPER, FORE, THIGH, SHIN = 122.0, 106.0, 167.0, 161.0
HAND = 72.0 / 190.0
HEAD = .92                                                    # 头照原来捏的缩到几成。头一大，人就像娃娃


# 衣服上的褶：在身子的哪一面（度）、从多高到多高、多宽、多深。大而软，顺着往下垂
CREASES = [(-62, 505, 430, 9, .30), (58, 498, 420, 9, .28), (-40, 400, 330, 10, .26), (38, 396, 318, 10, .24),
           (-125, 500, 420, 9, .28), (128, 505, 425, 9, .28), (-30, 300, 206, 13, .34), (34, 296, 206, 13, .32),
           (74, 300, 206, 12, .30), (-76, 302, 206, 12, .30), (150, 330, 206, 13, .30), (-150, 330, 206, 13, .30)]


def walked(u, height, stride=74.0):
    """走了 u 圈，人往前挪了多少像素。镜头跟着人走的时候，就让身后的布景往后挪这么多。"""
    return u * 2 * stride / .6 * height / 690
SIDE = dict(right='右手 right ', left='左手 left ')


class Person:
    """衣服：coat 大衣（到膝盖）、jacket 短外套、vest 马甲、dress 长裙。hat：bowler、fedora、wide（宽檐，草帽也用它）、cone（斗笠）、cap、top、visor、none。ruff 是翻在外头的大白领子（十七世纪的欧洲人），写颜色。

    head 是这个人自己的骨头：width 脸宽、jaw 下巴方不方、chin 下巴长、nose 鼻子、brow 眉骨和眉毛粗细、eyes 眼睛大小、
    lips 嘴唇的颜色（不给就不画口红）、hair 发型（short、bald、bun、bob、long）、beard 胡子（mustache、full）。
    一人一副，别两个人用同一套数；这是“脸都一个样”最常见的来由。
    """

    def __init__(self, outfit='coat', cloth='#39404f', pants='#23262e', shirt='#e9e2d4', tie='#7a2f28', shoes='#17130f',
                 skin='warm', hair='#2a211b', hat='none', hat_color='#23262e', head=None, girth=1.08, height=1.0, ruff=None):
        self.o = dict(outfit=outfit, cloth=cloth, pants=pants, shirt=shirt, tie=tie, shoes=shoes, hair=hair, hat=hat, hat_color=hat_color, ruff=ruff)
        self.skin = SKIN.get(skin, skin)
        self.head = dict(width=1.0, jaw=1.0, chin=1.0, nose=1.0, brow=1.0, eyes=1.0, lips=None, hair='short', beard='none')
        self.head.update(head or {})
        self.girth, self.tall = girth, height
        self.stand()

    # ---------- 姿势 ----------

    def stand(self, turn=30, lean=0.0, look=(0, 0, 0)):
        """turn 身子朝哪；lean 往前倾几度；look 头比身子多转、低头、歪头几度。"""
        self.turn, self.lean, self.look, self.drop = turn, lean, look, 0.0
        self.feet = {'right': (-18, 0, 5, 12), 'left': (17, 0, -5, -10)}        # x, 离地, z, 脚尖往外
        self.pitch = {'right': 0.0, 'left': 0.0}
        self.aside = max(1, self.girth / 1.08)                # 胖的人手垂得离身子远一点，不然陷进衣服里
        self.arms = {side: ((sgn * 72 * self.aside, -176, 20), HANG, None) for side, sgn in (('right', -1), ('left', 1))}
        self.wish = {}
        self.knee_out = 0.0
        return self

    def walk(self, u, stride=74.0):
        """走路，u 是走了几圈，一圈两步。人往前挪多少用 walked(u, 身高) 算，脚踩在地上才不打滑。"""
        for side, v in (('right', u % 1), ('left', (u + .5) % 1)):
            x = -11 if side == 'right' else 11
            if v < .6:                                       # 踩在地上，匀速往后
                s = v / .6
                z, up = stride * (1 - 2 * s), 0.0
                p = -16 * max(0, 1 - s * 7) + 30 * max(0, (s - .72) / .28) ** 1.4      # 先脚跟着地，最后脚尖蹬
                up = 9 * max(0, (s - .72) / .28)
            else:                                            # 抬起来往前迈
                s = (v - .6) / .4
                e = s * s * (3 - 2 * s)
                z, up = stride * (2 * e - 1), 19 * math.sin(math.pi * s) * (1 - .35 * s) + 9 * (1 - s)
                p = 34 * (1 - s) ** 1.2 - 16 * s
            self.feet[side], self.pitch[side] = (x, up, z, 4 if side == 'right' else -4), p
        self.drop = 2 + 9 * math.cos(2 * math.pi * u) ** 2                     # 两脚都着地时最低，单脚撑着时最高
        self.lean = max(self.lean, 3)
        for side, sgn in (('right', -1), ('left', 1)):
            swing = -math.cos(2 * math.pi * (u + (0 if side == 'right' else .5)))        # 胳膊和同一边的腿反着摆
            if self.arms[side][2] is None:
                self.arms[side] = ((sgn * 68 * self.aside, -180 + 26 * max(0, swing), 10 + 56 * swing), HANG, None)
        return self

    def sit(self, turn=60, seat=205.0, lean=2.0, look=(0, 0, 0)):
        """坐着：seat 是椅面离地多高。"""
        self.stand(turn, lean, look)
        self.drop = HIP - seat - 26
        self.feet = {'right': (-20, 0, 168, 6), 'left': (20, 0, 160, -6)}
        self.arms = {side: ((sgn * 30, -103, 98), FLAT, 'up') for side, sgn in (('right', -1), ('left', 1))}      # 手搁在大腿上
        return self

    def reach(self, side, target, hand=REST, face=None):
        """这只手伸到哪、摆什么样（姿势，或 grip(…) 的结果）。手指总是顺着小臂。

        face 是手背朝哪：'out' 手心朝身子（垂着、握东西），'up' 手心朝下（按、放在桌上），'down' 手心朝上（托着），
        'front' 手心朝自己（看手里的表、信），或者直接给一个方向 (x, y, z)。
        """
        self.arms[side] = (target, hand, face)
        self.wish.pop(side, None)
        return self

    def pocket(self, side):
        """这只手插在兜里。没有东西要拿、又不想让手抢眼的时候，这样最稳。"""
        sgn = -1 if side == 'right' else 1
        return self.reach(side, (sgn * 38, -144, 10), None, 'pocket')

    def touch(self, side, right, above, hand=REST, face='up', near=None):
        """让中指尖（手里有东西就是那样东西）落在画面上：离脚底往右 right、往上 above 像素。near 是比胸口离我们近多少。"""
        sgn = -1 if side == 'right' else 1
        self.arms[side] = ((sgn * 40, -60, 110), hand, face)
        self.wish[side] = (right, above, near)
        return self

    def _settle(self, k):
        """搭身子。touch 过的手，一点点挪到说好的那一点上。"""
        view, spine = turn_y(self.turn), turn_x(self.lean)
        for _ in range(8 if self.wish else 0):
            self.build()
            for side, (right, above, near) in self.wish.items():
                h = self.hands[side]
                now = view @ (h['grip'] if h['thing'] else h['info']['joints']['middle'][3])
                depth = (view @ self.chest)[2] + near if near is not None else .7 * (view @ h['shoulder'])[2]
                miss = np.array([right / k, above / k, depth]) - now
                target, hand, face = self.arms[side]
                self.arms[side] = (tuple(np.array(target) + spine.T @ view.T @ miss * .6), hand, face)       # 一次只补六成，不来回晃
        self.build()
        for side, (right, above, _) in self.wish.items():
            h = self.hands[side]
            now = view @ (h['grip'] if h['thing'] else h['info']['joints']['middle'][3])
            off = math.hypot(right - now[0] * k, above - now[1] * k)
            if off > 9:
                notice(f'{SIDE[side]}够不着，还差 {off:.0f} 像素：把人挪近，或者身子往前倾一点。')
        for side, h in self.hands.items():
            if (spine.T @ (h['elbow'] - self.chest))[2] < -92:
                notice(f'{SIDE[side]}的胳膊肘拐到背后去了：手离身子太近，往前放一点。')
            sgn = -1 if side == 'right' else 1
            if h['info'] and sgn * (spine.T @ (h['wrist'] - self.chest))[0] < -64:
                notice(f'{SIDE[side]}伸到身子另一边去了，胳膊要从胸口穿过去：换另一只手，或者让人转过去一点。')

    # ---------- 搭起来 ----------

    def build(self):
        s, g, o = Solid(), self.girth, self.o
        self.points = {}
        hip = np.array([0, HIP - self.drop, 0])
        spine = turn_x(self.lean)                                               # 上身绕着胯往前倾
        up = lambda x, y, z: hip + spine @ np.array([x, y - HIP, z], float)     # 上身的一点
        body = spine
        long = o['outfit'] in ('coat', 'dress')
        legs = []
        # 腿和鞋
        for side, sgn in (('right', -1), ('left', 1)):
            fx, fy, fz, toe = self.feet[side]
            basis = turn_y(toe) @ turn_x(self.pitch[side])
            heel = np.array([fx, fy + ANKLE, fz], float)
            root = hip + np.array([sgn * 14 * g, -4, 0])
            knee = two_bones(root, heel, THIGH, SHIN, (sgn * (.06 + self.knee_out), .12, 1))
            legs.append((root, knee, heel))
            s.tube('pants', [(*root, 24 * g), (*(root * .5 + knee * .5), 20.5 * g), (*knee, 16.5 * g), (*(knee * .45 + heel * .55), 15 * g),
                             (*(heel + [0, 4, 0]), 13.5)], 8)
            put = lambda x, y, z: heel + basis @ np.array([x, y - ANKLE, z], float)
            s.tube('shoes', [(*put(0, 9, -8), 8.5, 9, 8.5), (*put(0, 8, 6), 9, 8, 9), (*put(0, 5.5, 24), 9.5, 5.5, 9),
                             (*put(0, 4.5, 34), 7, 4, 6)], 3, True, basis)
            s.tube('shoes', [(*put(0, 2.2, -9), 8.5, 2.2, 7), (*put(0, 2.2, 32), 9.2, 2.0, 8)], 0, False, basis)
        # 身子：肩、胸、腰、胯
        torso = [(550, 21, 15, -4), (541, 42, 20, -4), (525, 58, 27, -2), (490, 58, 31.5, 0), (450, 51, 29, 0), (412, 44, 26, 1),
                 (375, 46, 27.5, 0), (345, 49, 29, 0)]
        seated = self.drop > 60
        if long and seated or o['outfit'] == 'jacket':
            torso += [(312, 51, 31.5, 0), (290, 52, 32, 0)]
        if o['outfit'] == 'dress':
            torso = [(548, 17, 13, -4), (539, 35, 18, -4), (522, 47, 25, -2), (488, 46, 30, 1), (450, 39, 25, 0), (416, 33, 22, 1),
                     (392, 38, 26, 0), (362, 47, 32, -1), (345, 52, 35, -1)]
        wide = 44 if o['outfit'] == 'dress' else 56
        if long and seated:                                                      # 坐着：衣摆搭在大腿上，裙子再从膝盖垂下去
            skirt = o['outfit'] == 'dress'
            torso = torso[:-1] + [(306, 51, 33, 1)]
            for root, knee, heel in legs:
                on = lambda u: root + (knee - root) * u
                s.tube('cloth', [(*(on(0) + [0, 2, 0]), 27 * g), (*(on(.5) + [0, 2, 0]), 25.5 * g),
                                 (*(on(1.04 if skirt else .84) + [0, 1, 0]), (24 if skirt else 23) * g)], 12, True)
            if skirt:
                kx, ky, kz = (legs[0][1] + legs[1][1]) / 2
                s.tube('cloth', [(kx, ky + 3, kz - 2, 40 * g, 9, 24 * g), (kx, ky * .55, kz - 1, 47 * g, 9, 27 * g),
                                 (kx, 26, kz, 54 * g, 7, 30 * g)], 14, True)
        elif long:
            low = 24 if o['outfit'] == 'dress' else 196
            flare = .42 if o['outfit'] == 'dress' else .20
            back = math.radians(self.lean)                                       # 身子往前倾，下摆还是直着垂，不跟着往后翘
            for y in np.linspace(312, low, 9):                                   # 衣摆跟着腿走：腿迈到哪，下摆就撑到哪
                at, down = [], y - self.drop
                for root, knee, heel in legs:
                    a, b = (root, knee) if down > knee[1] else (knee, heel)
                    q = a + (b - a) * np.clip((a[1] - down) / max(a[1] - b[1], 1), 0, 1)
                    leg = np.interp(down, (KNEE, HIP), (24, 28))                 # 腿有多粗；迈开以后是斜的，平着切一刀更长
                    at.append((q[0] / g, q[2], leg, leg * np.linalg.norm(b - a) / max(a[1] - b[1], 1)))
                z = sum(q[1] for q in at) / 2
                spread = 1 + flare * (312 - y) / 116
                rx = max(50 * spread, abs(at[0][0]) + 27)
                # 下摆是个椭圆，两条腿整个都要在里头：沿着腿的外边一圈，一个一个算要撑多大
                around = [(x + wx * math.cos(v), (c - z) / g + wz * math.sin(v)) for x, c, wx, wz in at for v in np.arange(0, 6.2, .5)]
                rz = max(31 * spread, *(abs(b) / math.sqrt(1 - min(.9, (a / rx) ** 2)) for a, b in around))
                torso.append((y, rx, rz, (z - (y - HIP) * math.sin(back)) / math.cos(back)))
        self.torso = torso
        s.tube('cloth', [(*up(0, y, z), rx * g, 9, rz * g) for y, rx, rz, z in torso], 6, True, body)
        # 胳膊和手
        self.hands = {}
        slump = 23 * max(0, g - 1.15)                                            # 胖的人胳膊粗，肩头往下落一点，不然比脖子根还高
        for side, sgn in (('right', -1), ('left', 1)):
            target, hand, face = self.arms[side]
            sh = up(sgn * wide * g, 512 - slump, -3)                                # 肩关节在肩线底下一个袖子半径，肩头才是圆着下来，不是一块垫肩
            vest = o['outfit'] == 'vest'
            # 肩膀是斜的：从脖子根缓缓下来。马甲只盖到肩头，袖子从底下接出来
            s.tube('cloth', [(*up(sgn * 15, 540, -5), 12), (*up(sgn * (wide - (17 if vest else 4)) * g, (527 if vest else 519) - slump, -3),
                                                            (13 if vest else 17) * g)], 12)
            self.chest = up(0, 480, 0)
            wrist = self.chest + spine @ np.array(target, float)
            reach = np.linalg.norm(wrist - sh)
            if reach > UPPER + FORE + 6:
                wrist = sh + (wrist - sh) * (UPPER + FORE) / reach
            el = two_bones(sh, wrist, UPPER, FORE, spine @ np.array([sgn * .35, -.55, -.75]))
            arm = unit(wrist - el)
            sleeve = 'shirt' if vest else 'cloth'
            k = 1.0 if o['outfit'] != 'coat' else 1.08
            top = sh - spine @ np.array([sgn * 3.0, 6.0, 0]) if vest else sh
            s.tube(sleeve, [(*top, (17.5 if vest else 21) * g * k), (*(sh * .5 + el * .5), 18.5 * g * k), (*el, 16.5 * k), (*(el * .4 + wrist * .6), 14.6 * k),
                            (*(wrist - arm * 9), 12.8 * k)], 12, True)
            if hand is None:                                                          # 插在兜里：袖口没进衣服里，手不用画
                self.hands[side] = dict(wrist=wrist, elbow=el, shoulder=sh, basis=np.eye(3), grip=wrist, info=None, thing=None)
                continue
            s.tube('shirt', [(*(wrist - arm * 12), 11.2), (*(wrist - arm * 3), 11.0)])
            pose_, thing = hand if isinstance(hand, tuple) else (hand, None)
            basis = self._hand_basis(side, arm, face, spine)
            put = wrist + arm * 2
            info = add_hand(s, pose_, basis, put, HAND, empty=thing is None)
            grip_at = put + basis @ (thing.c if thing else np.array([0, 70, -14])) * HAND
            self.hands[side] = dict(wrist=wrist, elbow=el, shoulder=sh, basis=basis, grip=grip_at, info=info, thing=thing)
        # 脖子和头：头骨、脸、颧骨、下颌、鼻子一块块融起来，原点在两眼中间往里一点
        hd, (yaw, nod, tilt) = self.head, self.look
        neck = up(0, 548, -4)
        turn = spine @ turn_y(yaw) @ turn_x(nod) @ turn_z(tilt)
        c = up(0, 548, -4) + spine @ np.array([0, 57, 8.0])
        began = len(s.parts)
        self.skull, self.face = c, turn
        at = lambda x, y, z: c + turn @ np.array([x, y, z], float)
        w, j, ch, n = hd['width'], hd['jaw'], hd['chin'], hd['nose']
        # 头颅
        s.ball('skin', at(0, 13, -8), (34 * w, 35, 42), 0, turn)
        # 脸
        s.ball('skin', at(0, -6, 6), (30 * w, 36, 29), 12, turn)
        s.tube('skin', [(*at(-23 * w * j, -20, -4), 9), (*at(-15 * w * j, -37 * ch, 18), 8), (*at(0, -42 * ch, 25), 9),
                        # 下颌
                        (*at(15 * w * j, -37 * ch, 18), 8), (*at(23 * w * j, -20, -4), 9)], 13, True)
        for sgn in (-1, 1):
            # 颧骨
            s.ball('skin', at(sgn * 18 * w, -8, 20), (11, 8, 9), 15, turn)
        # 眉骨
        s.tube('skin', [(*at(-17 * w, 10, 27), 5.5), (*at(0, 9, 31.5), 5.5), (*at(17 * w, 10, 27), 5.5)], 9 * hd['brow'], True)
        # 鼻梁到鼻尖
        s.tube('skin', [(*at(0, 7, 33), 3.6), (*at(0, -4, 36 + 2.0 * n), 3.9), (*at(0, -11.5, 38.2 + 3.0 * n), 4.6)], 6)
        for sgn in (-1, 1):
            # 鼻翼
            s.ball('skin', at(sgn * 4.9, -13.2, 35 + 1.4 * n), (3.8, 3.3, 4.6), 5, turn)
        # 上唇
        s.tube('skin', [(*at(-8, -26, 30), 2.6), (*at(0, -25.4, 33.2), 3.0), (*at(8, -26, 30), 2.6)], 6, True)
        # 下唇
        s.tube('skin', [(*at(-6.5, -30.6, 30), 2.6), (*at(0, -31, 32.4), 3.4), (*at(6.5, -30.6, 30), 2.6)], 6, True)
        for sgn in (-1, 1):
            # 耳朵
            s.ball('skin', at(sgn * 32.4 * w, -3, -8), (3.6, 9.2, 5.8), 4, turn @ turn_y(sgn * 20))
        self._hair(s, at, turn, w)
        self._hat(s, at, turn, w)
        for i in range(began, len(s.parts)):                                     # 整个头往里缩一圈，下巴还在原来的地方
            group, q, *more = s.parts[i]
            s.parts[i] = (group, np.hstack([c + (q[:, :3] - c) * HEAD, q[:, 3:] * HEAD]), more[0] * HEAD, *more[1:])
        thick = 17.0 if o['outfit'] == 'dress' else 20.5
        s.tube('skin', [(*neck, thick), (*(neck + spine @ np.array([0, 22, 0])), thick), (*(c + turn @ np.array([0, -13, -10.0])), thick + 1.5)], 12)
        self._collar(s, up, spine)
        self.solid = s
        return self

    def _hand_basis(self, side, arm, face, spine):
        """手指顺着小臂，手背朝 face 说的那边。"""
        sgn = -1 if side == 'right' else 1
        to = {None: (sgn, .15, .25), 'out': (sgn, .15, .25), 'up': (sgn * .25, 1, .1), 'down': (sgn * .3, -1, .1),
              'front': (sgn * .25, .1, 1)}
        v = spine @ np.array(to[face] if face is None or isinstance(face, str) else face, float)
        z = unit(v - arm * (v @ arm))
        m = np.stack([np.cross(arm, z), arm, z], 1)
        return m if side == 'right' else m @ np.diag([-1.0, 1, 1])

    def _hair(self, s, at, turn, w):
        style = self.head['hair']
        if style == 'bald':
            return
        s.ball('hair', at(0, 17, -11), (36.6 * w, 35.5, 42), 6, turn)
        for sgn in (-1, 1):
            # 鬓角
            s.tube('hair', [(*at(sgn * 32.5 * w, 14, 5), 4.6), (*at(sgn * 33 * w, -4, 3), 3)], 5)
        # 后颈往下越收越短，不一刀切断
        s.tube('hair', [(*at(0, 4, -31), 19), (*at(0, -8, -31), 13), (*at(0, -16, -29), 7)], 9)
        for sgn in (-1, 1):
            s.tube('hair', [(*at(sgn * 27 * w, 5, -22), 9), (*at(sgn * 20 * w, -8, -25), 8.5), (*at(sgn * 9 * w, -14, -28), 7)], 9)
        if style == 'short' and self.o['hat'] == 'none':
            # 分缝在他的右边，两边往两头梳
            s.tube('hair', [(*at(-25 * w, 31, 14), 7), (*at(-13 * w, 40, 17), 7.5)], 7)
            s.tube('hair', [(*at(-8 * w, 41, 17), 7.5), (*at(10 * w, 42, 17), 8.5), (*at(26 * w, 32, 12), 7.5)], 8, True)
        if style == 'bun':
            # 中间分开，两边鼓一下、盖住耳朵上半截，再往后挽成髻
            for sgn in (-1, 1):
                s.tube('hair', [(*at(sgn * 3 * w, 44, 14), 8), (*at(sgn * 20 * w, 37, 17), 9.5), (*at(sgn * 32 * w, 20, 9), 9),
                                (*at(sgn * 35 * w, 2, -7), 8.5), (*at(sgn * 26 * w, -3, -28), 9)], 9, True)
            s.ball('hair', at(0, 22, -57), (18, 17, 15), 5, turn)
        if style in ('bob', 'long'):
            low = -34 if style == 'bob' else -74
            for sgn in (-1, 1):
                s.tube('hair', [(*at(sgn * 30 * w, 24, -4), 12), (*at(sgn * 36 * w, -8, -8), 11), (*at(sgn * 32 * w, low, -8), 8)], 10,
                       True)
            s.tube('hair', [(*at(0, 10, -40), 26), (*at(0, low * .7, -34), 20)], 14)

    def _hat(self, s, at, turn, w):
        hat = self.o['hat']
        if hat == 'none':
            return
        disk = lambda y, r, h, z=0, d=1.12: (*at(0, y, -6 + z), r * w, h, r * d)
        if hat in ('bowler', 'top'):
            # 帽檐
            s.tube('hat', [disk(33, 57, 2.2), disk(35.5, 58, 2.4)], 0, False, turn)
            s.tube('band', [disk(35, 42.6, 3), disk(44, 42.4, 3)], 0, False, turn)
            if hat == 'bowler':
                s.tube('hat', [disk(43, 41.6, 4), disk(56, 40.5, 6), disk(70, 32, 9), disk(74, 20, 6)], 3, True, turn)
            else:
                s.tube('hat', [disk(43, 41, 4), disk(70, 39.5, 4), disk(104, 41.5, 4)], 3, True, turn)
        # 宽檐帽：十七世纪的商人、牛仔、草帽，换个颜色就是
        if hat == 'wide':
            s.tube('hat', [disk(31, 74, 2.2), disk(34, 75, 2.2)], 0, False, turn)
            s.tube('band', [disk(35, 42.6, 3.4), disk(45, 42, 3.4)], 0, False, turn)
            s.tube('hat', [disk(44, 41.6, 4), disk(66, 37, 6), disk(84, 32, 6)], 3, True, turn)
        if hat == 'cone':
            s.tube('hat', [disk(20, 92, 2.0), disk(24, 88, 3), disk(44, 50, 5), disk(62, 14, 5), disk(67, 4, 3)], 2, False, turn)
        # 软呢帽：上世纪上半叶的城里人
        if hat == 'fedora':
            s.tube('hat', [disk(32, 58, 2.2), disk(35, 59, 2.2)], 0, False, turn)
            s.tube('band', [disk(35, 42.2, 3.6), disk(46, 41.2, 3.6)], 0, False, turn)
            s.tube('hat', [disk(45, 41, 4), disk(60, 37, 6), disk(70, 27, 6, 3, 1.35)], 3, True, turn)
        # 列车员、水手那种硬顶帽
        if hat == 'cap':
            s.tube('band', [disk(28, 41.5, 4), disk(43, 42.5, 4)], 0, False, turn)
            s.tube('hat', [disk(44, 43, 4), disk(56, 50, 5, 1), disk(62, 47, 5, 2)], 3, True, turn)
        if hat in ('cap', 'visor'):
            y = 27 if hat == 'cap' else 18
            s.tube('brim', [(*at(0, y, 24), 35 * w, 1.6, 16), (*at(0, y - 6, 42), 29 * w, 1.6, 14)], 0, False, turn @ turn_x(18))
        if hat == 'visor':
            s.tube('band', [disk(19.5, 40.4, 2.4, -2, 1.14), disk(23, 40.6, 2.4, -2, 1.14)], 0, False, turn)

    def _collar(self, s, up, spine):
        o = self.o['outfit']
        if self.o['ruff']:                                   # 翻在外头的大白领子，搭到肩上
            s.tube('ruff', [(*up(0, 556, -4), 20, 4, 18), (*up(0, 546, -3), 30, 4, 26), (*up(0, 532, 0), 52, 4, 36), (*up(0, 516, 1), 66, 4, 43), (*up(0, 500, 2), 69, 3, 45)], 4, True, spine)
        if o == 'dress':                                    # 贴着脖子的矮立领，上沿露一线白边
            s.tube('collar', [(*up(0, 545, -3), 21.5, 4, 19), (*up(0, 556, -4), 19.4, 3.4, 17.6)], 0, False, spine)
            s.tube('shirt', [(*up(0, 560, -4), 19.6, 1.8, 17.8), (*up(0, 561.5, -4), 19.6, 1.6, 17.8)], 0, False, spine)
            return
        # 衬衫领：后高前低
        tilt = spine @ turn_x(9)
        s.tube('shirt', [(*up(0, 542, -3), 23.5, 4, 21), (*up(0, 554, -4), 21.6, 3.5, 19.6)], 0, False, tilt)
        # 外套领子：绕过后颈，到锁骨就贴下去，前面是翻领
        if o in ('coat', 'jacket'):
            s.tube('collar', [(*up(-29, 541, 6), 4), (*up(-25, 551, -10), 6), (*up(0, 556, -23), 6.5), (*up(25, 551, -10), 6),
                              (*up(29, 541, 6), 4)], 5, True)
            s.tube('collar', [(*up(-27, 539, 2), 4), (*up(-23, 543, -13), 5.5), (*up(0, 545, -23), 6), (*up(23, 543, -13), 5.5),
                              (*up(27, 539, 2), 4)], 5, True)

    # ---------- 上色、画细节 ----------

    def _on_torso(self, a, y):
        """身子表面上的一点：a 是绕着身子的角度，0 在正前方。"""
        t = self.torso
        ys = [q[0] for q in t][::-1]
        f = lambda i: float(np.interp(y, ys, [q[i] for q in t][::-1]))
        hip = np.array([0, HIP - self.drop, 0])
        x = math.sin(math.radians(a)) * f(1) * self.girth
        z = math.cos(math.radians(a)) * f(2) * self.girth + f(3)
        return hip + turn_x(self.lean) @ np.array([x, y - HIP, z])

    def _dress(self, r):
        o, xy = self.o, r.xy
        k = r.scale
        P = lambda a, y: xy(self._on_torso(a, y))
        c = o['cloth']
        dark, lit = dim(c, .50), mix(c, '#ffffff', .16)
        front = r.facing(turn_x(self.lean) @ np.array([0, 0, 1.0]))

        def cloth(pen):
            if front > -.1:
                open_ = {'coat': 470, 'jacket': 440, 'vest': 488}.get(o['outfit'])
                if open_:
                    # 领口露出的衬衫
                    v = [P(-24, 548), P(-15, 520), P(2, open_), P(17, 520), P(24, 548)]
                    pen.fill(poly(v), o['shirt'])
                    if o['tie']:
                        pen.fill(poly([P(-5, 543), P(5, 543), P(6, 512), P(1, open_ + 2), P(-5, 512)]), o['tie'])
                        pen.fill(poly([P(-6, 545), P(6, 545), P(4, 535), P(-4, 535)]), dim(o['tie'], .8))
                    # 翻领
                    for s_ in (-1, 1):
                        lapel = [P(s_ * 25, 549), P(s_ * 40, 528), P(s_ * 47, 508), P(s_ * 34, 503), P(s_ * 2, open_), P(s_ * 15, 520)]
                        pen.fill(poly(lapel), mix(c, '#ffffff', .05))
                        pen.line(poly(lapel), dark, 1.5 * k, .8, blur=.4 * k)
                low = self.torso[-1][0]
                pen.brush([P(4, open_ or 520), P(5, 420), P(5, 340), P(6, low + 4)], dark, 2.4 * k, .85, (.8, .8))
                pen.brush([P(6.5, open_ or 520), P(7.5, 420), P(7.5, 340), P(8.5, low + 4)], lit, 1.4 * k, .5, (.8, .8))
                step = 44 if o['outfit'] == 'coat' else 32
                y = (open_ or 520) - 16
                while y > max(300, low + 20):
                    x, y2 = P(-2, y)
                    pen.fill(oval(x, y2, 2.7 * k), dark)
                    pen.fill(oval(x - .6 * k, y2 - .7 * k, 1.5 * k), lit, .7)
                    y -= step
                if o['outfit'] != 'dress':
                    for s_ in (-1, 1):
                        y = 352 if o['outfit'] != 'vest' else 392
                        pen.fill(poly([P(s_ * 26, y), P(s_ * 58, y + 4), P(s_ * 58, y - 6), P(s_ * 26, y - 10)]), mix(c, '#000000', .16))
                        pen.brush([P(s_ * 26, y - 9), P(s_ * 58, y - 5)], dark, 1.6 * k, .8, (.7, .7))
            # 背后一道中缝，腰上收一下
            else:
                low = self.torso[-1][0]
                pen.brush([P(180, 540), P(180, 440), P(180, low + 4)], dark, 1.8 * k, .7, (.6, .8))
                pen.brush([P(150, 405), P(180, 401), P(210, 405)], dark, 2.2 * k, .55, (.4, .4))
            for a, y0, y1, wd, al in CREASES:
                n = np.array([math.sin(math.radians(a)), 0, math.cos(math.radians(a))])
                # 褶：大、软，顺着衣服垂
                if y1 >= self.torso[-1][0] and r.facing(n) > .12:
                    pen.brush([P(a, y0), P(a + 5, (y0 + y1) / 2), P(a + 3, y1)], dark, wd * k, al, (.1, .7), blur=wd * .32 * k)

        r.decal(cloth, 'cloth')
        self._sleeves(r, dark, lit, k)

    def _sleeves(self, r, dark, lit, k):
        for side in ('right', 'left'):
            h = self.hands[side]
            e, w, s_ = (np.array(r.xy(h[q])) for q in ('elbow', 'wrist', 'shoulder'))

            def folds(pen):
                for a, b, i in ((e, w, 1), (e, s_, -1)):
                    d = b - a
                    m = np.hypot(*d)
                    if m < 26 * k:
                        continue
                    d /= m
                    n = np.array([-d[1], d[0]]) * i
                    for u, wd, al in ((6, 8, .34), (22, 7, .26), (42, 6, .16)):
                        pts = [a + d * u * k * .6 + n * 15 * k, a + d * (u + 5) * k, a + d * (u + 14) * k - n * 12 * k]
                        pen.brush([tuple(q) for q in pts], dark, wd * k, al, blur=wd * .42 * k)

            r.decal(folds, 'cloth' if self.o['outfit'] != 'vest' else 'shirt')

    def _face(self, r):
        """五官：先是眼窝的影子，再是眼睛、眉毛、嘴。离远了只剩眉眼那一道暗，就是“不画五官”的路人。"""
        if r.facing(self.face @ np.array([0, 0, 1.0])) < -.05:
            return
        k, hd, w = r.scale * HEAD, self.head, self.head['width']
        at = lambda x, y, z: r.xy(self.skull + self.face @ np.array([x, y, z], float) * HEAD)
        see = lambda x, z: r.facing(self.face @ np.array([x, 0, z], float))
        skin, hair = self.skin, self.o['hair']
        deep = mix(dim(skin, .42), '#3a1c12', .35)

        def draw(pen):
            for s_ in (-1, 1):
                if see(s_ * .55, .85) < .10:
                    continue
                b = hd['brow']
                f = lambda x, y, z: at(s_ * (15.4 * w + x), y, z - abs(x) * .22 - (x > 0) * x * .3)
                e = lambda x, y: f(x * hd['eyes'] * 1.1, y * hd['eyes'] * 1.14, 28.5)
                # 眼窝
                pen.brush([e(-9, 4.5), e(0, 6.5), e(9.5, 3)], deep, 9 * k, .34, (.3, .3), blur=2.6 * k)
                pen.fill(blob([e(-6.6, -.8), e(-1, 2.5), e(4, 2.0), e(7.4, -.4), e(2, -2.9), e(-3, -2.8)]), mix('#d9cdbd', skin, .25),
                         .95)
                g = hd.get('gaze', 0) * s_
                pen.fill(oval(*e(g * 2.2, -.1), 3.2 * k * hd['eyes']), '#33211a')
                pen.fill(oval(*e(g * 2.2, -1.5), 1.9 * k * hd['eyes'], 1.0 * k * hd['eyes']), '#8a5c3c', .75, blur=.4 * k)     # 眼珠下半边透一点亮，才有神
                pen.fill(oval(*e(g * 2.2, 0), 1.5 * k * hd['eyes']), '#140c09')
                pen.fill(oval(*e(g * 2.2 + .9 * s_, 1.1), .85 * k), '#ffffff', .9)
                # 上眼皮
                pen.brush([e(-7.4, -.6), e(-1, 3.1), e(4, 2.7), e(8.6, -.2)], '#24150f', 2.1 * k, .95, (.4, .3))
                pen.brush([e(-4.6, -3.0), e(2, -3.4), e(6.6, -1.4)], deep, 1.1 * k, .45, (.2, .2))
                if hd['lips']:
                    pen.brush([e(4, 2.7), e(8.6, .2), e(11, 1.6)], '#24150f', 1.7 * k, .9, (.5, .1))
                # 双眼皮那道褶
                pen.brush([e(-6.4, 6.8), e(1, 7.8), e(8.4, 4.6)], deep, 1.2 * k, .40, (.2, .2))
                pen.brush([f(-8.6, 9.6 - hd.get('frown', 0) * 3, 33), f(-1, 12.0, 32), f(6.4, 11.6, 30), f(12, 8.2, 26)], hair, 4.0 * b * k,
                          .9, (.75, .1), blur=.35 * k)
            if hd['lips']:
                pen.brush([at(-9, -27, 31), at(-3, -25.4, 35), at(0, -26, 35.5), at(3, -25.4, 35), at(9, -27, 31)], hd['lips'], 3.0 * k, .85,
                          (.15, .15))
                pen.brush([at(-7, -29.4, 31), at(0, -31, 34.5), at(7, -29.4, 31)], hd['lips'], 4.2 * k, .8, (.2, .2))
            pen.brush([at(-10, -27.8, 31), at(-3, -28.4, 35.5), at(3, -28.2, 35.5), at(10, -27.6 + hd.get('smile', 0) * 3, 31)], '#5a2a20',
                      1.9 * k, .85, (.2, .2))
            pen.brush([at(-6, -35.0, 30), at(0, -35.8, 32), at(6, -35.0, 30)], deep, 3 * k, .30, (.2, .2), blur=1.2 * k)
            pen.brush([at(-6.2, -16.8, 37), at(-1, -17.6, 40), at(5.4, -16.8, 37)], deep, 2.4 * k, .50, (.2, .2), blur=.8 * k)
            for s_ in (-1, 1):
                # 法令纹
                pen.brush([at(s_ * 8, -15, 35), at(s_ * 13, -22, 31), at(s_ * 14, -29, 27)], deep, 1.7 * k, .06 if hd['lips'] else .15,
                          (.1, .1), blur=.7 * k)

        r.decal(draw, 'skin')
        self._beard(r, at, k, hair)

    def _beard(self, r, at, k, hair):
        kind = self.head['beard']
        if kind == 'none':
            return
        lit = mix(hair, '#ffffff', .22)

        def draw(pen):
            if kind in ('mustache', 'full'):
                for s_ in (-1, 1):
                    pen.brush([at(0, -20.2, 36.5), at(s_ * 8, -22.2, 35), at(s_ * 14, -26, 29.5), at(s_ * 18, -24.6, 26)], hair, 7.4 * k, 1,
                              (.62, .06))
                    pen.brush([at(s_ * 2, -19.2, 36.5), at(s_ * 9, -21.6, 34.6), at(s_ * 14, -25, 29.5)], lit, 1.6 * k, .5, (.1, .1))
            if kind == 'full':
                for s_ in (-1, 1):                                               # 左右各画一片，侧着看也还在
                    pts = [at(s_ * 33, 0, 6), at(s_ * 31, -24, 12), at(s_ * 20, -44, 25), at(0, -53, 32), at(s_ * -2, -34, 38),
                           at(s_ * 15, -27, 34), at(s_ * 25, -16, 22)]
                    pen.fill(blob(pts), hair, 1, blur=.6 * k)

        r.decal(draw, 'skin')

    def draw(self, pen, x, y, height=520.0, lamp=Lamp(), ss=2, holding=None, face=True):
        """(x, y) 是两脚中间踩着的地方。holding={'right': 画东西的函数}：手的后半、东西、压在前面的手指，自己按次序来。
        画东西的函数收一支笔，(0, 0) 就是手心里握着的那一点，照着它画，不用自己算手在哪。"""
        img = self.image(height, lamp, ss, face)
        self.paste(pen, img, x, y, holding)
        return img

    def image(self, height=520.0, lamp=Lamp(), ss=2, face=True):
        """画成一张图存着，之后每格只贴。同一个姿势只要画一次。"""
        k = height / 690.0 * self.tall
        self._settle(k)
        view = turn_y(self.turn)
        r = self.solid.render(view, k, ss)
        o = self.o
        hat = o['hat_color']
        legs = o['shoes'] if o['outfit'] == 'dress' else o['pants']
        r.color(dict(skin=self.skin, hair=o['hair'], pants=legs, shoes=o['shoes'], cloth=o['cloth'], shirt=o['shirt'],
                     collar=mix(o['cloth'], '#ffffff', .05), ruff=o['ruff'] or '#e9e2d4', hat=hat, band=dim(hat, .55), brim=dim(hat, .7)))
        self._dress(r)
        for h in self.hands.values():
            if h['info']:
                paint_nails(r, h['info'], self.skin, .7)
        if face:
            self._face(r)
        img, left, top = r.lit(lamp)
        marks = {s_: r.xy(h['grip']) for s_, h in self.hands.items()}
        near = {}
        for s_, h in self.hands.items():
            if h['thing'] is not None:
                near[s_] = to_image(r.lit(lamp, mask=self._ahead(r, h))[0])
        marks['head'] = r.xy(self.skull)
        return dict(img=to_image(img), left=left, top=top, near=near, at=marks, scale=k, view=view, hands=self.hands)

    def _ahead(self, r, h):
        """手里的东西前面那几根手指。"""
        thing, basis = h['thing'], h['basis']
        view = r.view @ basis
        w0 = r.xy(h['wrist'])
        s = r.scale * HAND * r.ss
        hh, ww = r.depth.shape
        x = (np.arange(ww) + .5 - r.org[0] - w0[0] * r.ss)[None] / s
        y = -(np.arange(hh) + .5 - r.org[1] - w0[1] * r.ss)[:, None] / s
        z0 = (r.view @ h['wrist'])[2] * r.scale * r.ss
        mine = (np.abs(x) < 230) & (np.abs(y) < 230) & r.where('skin')
        return (mine & ((r.depth - z0) / s > thing.middle(view, x, y))).astype(np.float32)

    @staticmethod
    def paste(pen, m, x, y, holding=None):
        pen.image(m['img'], x + m['left'], y + m['top'])
        for side, fn in (holding or {}).items():
            gx, gy = m['at'][side]
            with pen.at(x + gx, y + gy):
                fn(pen)
            Person.paste_hand(pen, m, side, x, y)

    @staticmethod
    def paste_hand(pen, m, side, x, y):
        """只贴压在东西前面的那几根手指。东西自己画的时候用：paste、画东西、paste_hand。"""
        if side in m['near']:
            pen.image(m['near'][side], x + m['left'], y + m['top'])
