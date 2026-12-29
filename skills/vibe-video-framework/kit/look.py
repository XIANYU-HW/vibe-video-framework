"""不看图，也知道画成了什么样：把一格画面量成字和数。

    python3 make.py look watch 1.2     这一格细细地说：哪里亮，每一层占了哪、被挡掉多少，什么在动，手和人在哪
    python3 make.py look               每一镜说一两行

给看不了图的模型用；看得了图的，拿它核对位置。只说量得出来的，好不好看它不知道，还是要请用户看一眼。
"""
import contextlib
import inspect
import re
import sys

import cv2
import numpy as np

from . import render, skin, text
from .draw import H, W, box, rgb, sheet, text_width, to_array
from .figure import Person
from .hand import Hand
from .stage import Stage, new_shot

S, CELL = .25, 60                                             # 每一层单独画在四分之一大的透明纸上；亮暗图一格 60 个像素
ROUND = ('右', '右上', '上', '左上', '左', '左下', '下', '右下')


# ---------- 画的时候在旁边记 ----------


def _sheer(st, draw, img):
    """乘上去、滤上去的一层（纸纹、压暗、光）：垫白的、垫黑的各画一遍，两遍不一样的地方，底下的还看得见，不算挡住。"""
    two = []
    for c in ('#ffffff', '#000000'):
        st.sf, st.pen = sheet(scale=S)
        st.pen.fill(box(-1, -1, W + 2, H + 2), c)
        draw()
        two.append(to_array(st.sf)[..., :3])
    img, clear = img.copy(), cv2.absdiff(*two).max(2) > 6
    img[clear, 3] = np.minimum(img[clear, 3], 140)
    return img


@contextlib.contextmanager
def _noting(layers, figures, cams, again=False):
    """每画一层，就在透明的小纸上单独再画一遍；手和人，记下它们落在画面的哪里。画出来的那张图一点不变。

    again 是拿来比动没动的那一格：只画小纸，镜头照 cams 里记着的摆，前后两格一比，剩下的就是真的在动的。
    """
    real = [(c, n, inspect.getattr_static(c, n)) for c, n in ((Stage, '__init__'), (Stage, 'still'), (Stage, 'live'), (Stage, 'over'),
                                                              (Hand, '__init__'), (Hand, 'back'), (Person, 'paste'))]
    was = {(c, n): getattr(c, n) for c, n, _ in real}
    small, left = [False], iter(list(cams))                   # small：正在往小纸上画，手和人就不用再记了

    def begin(self, *a, **k):
        was[Stage, '__init__'](self, *a, **k)
        if again:
            self.cam = next(left, self.cam)
        else:
            cams.append(self.cam)

    def layer(kind):
        def f(self, *a, **k):
            if small[0] or not again:
                was[Stage, kind](self, *a, **k)
            if small[0]:
                return self
            page, small[0] = (self.sf, self.pen), True
            self.sf, self.pen = sheet(scale=S)
            try:
                was[Stage, kind](self, *a, **k)
                img = to_array(self.sf)
                if (k.get('mode') or kind == 'over') and (img[..., 3] > 150).mean() > .02:
                    img = _sheer(self, lambda: was[Stage, kind](self, *a, **k), img)
            finally:
                (self.sf, self.pen), small[0] = page, False
            layers.append((kind, str(k.get('key', a[0] if a else '')) if kind == 'still' else _name(k.get('draw') or a[0]), img))
            return self
        return f

    def new_hand(self, *a, **k):
        was[Hand, '__init__'](self, *a, **k)
        self.told = inspect.signature(was[Hand, '__init__']).bind(self, *a, **k).arguments

    def back(self, pen, dx=0.0, dy=0.0):
        was[Hand, 'back'](self, pen, dx, dy)
        if not small[0] and not again:
            figures.append(_hand(self, _spot(pen, dx, dy)))

    def person(pen, m, x, y, holding=None):
        was[Person, 'paste'](pen, m, x, y, holding)
        if not small[0] and not again:
            figures.append(_person(m, _spot(pen, x, y)))

    Stage.__init__, Hand.__init__, Hand.back, Person.paste = begin, new_hand, back, staticmethod(person)
    for kind in ('still', 'live', 'over'):
        setattr(Stage, kind, layer(kind))
    try:
        yield
    finally:
        for c, n, f in real:
            setattr(c, n, f)


def _name(draw):
    """这一层叫什么：画它的函数，和它在第几行，照着就能找到。"""
    code = getattr(getattr(draw, 'func', draw), '__code__', None)
    if not code:
        return getattr(draw, '__name__', '?')
    name = code.co_name if code.co_name != '<lambda>' else next(iter(code.co_names + code.co_freevars), '')
    return f'{name}（第 {code.co_firstlineno} 行）' if name else f'第 {code.co_firstlineno} 行'


def _spot(pen, dx, dy):
    """画的地方换算成整张画面上的位置。"""
    m = pen.c.getTotalMatrix()

    def at(p):
        x = round(m.getScaleX() * (p[0] + dx) + m.getSkewX() * (p[1] + dy) + m.getTranslateX())
        y = round(m.getSkewY() * (p[0] + dx) + m.getScaleY() * (p[1] + dy) + m.getTranslateY())
        return f'({x}, {y})' + ('' if 0 <= x < W and 0 <= y < H else '在画面外')
    return at


def _way(x, y):
    """(右几, 上几) 是朝哪个方向。"""
    return ROUND[round(np.degrees(np.arctan2(y, x)) / 45) % 8]


def hand_seen(h, side='right'):
    """看见的是哪只手、哪一面，指尖朝哪。"""
    face, thumb, tip = (h.view @ np.array(v, float) for v in ((0, 0, 1), (-1, 0, 0), (0, 1, 0)))
    seen = '手背' if face[2] > .55 else '手心' if face[2] < -.55 else '拇指那一侧' if thumb[2] > 0 else '小指那一侧'
    return f'{"左" if side == "left" else "右"}手，看见{seen}，' + (f'指尖朝{_way(*tip[:2])}' if abs(tip[2]) < .8 else '指尖正对着镜头')


def arm_from(shoulder):
    return f'胳膊从{_way(shoulder[0], -shoulder[1])}边过来'


def _hand(h, at):
    told = getattr(h, 'told', {})
    s = f'手：{hand_seen(h, told.get("side"))}。手腕 {at(h.wrist)}，食指尖 {at(h.tips["index"])}，拇指尖 {at(h.tips["thumb"])}'
    if h.thing is not None:
        s += f'，拿的{dict(Rod="杆子", Plate="薄片", Ball="球").get(type(h.thing).__name__, "东西")}中心在 {at(h.at)}'
    return s + ('。' + arm_from(told['shoulder']) if 'shoulder' in told else '')


def facing(view):
    """人朝哪边。"""
    x, _, z = view @ np.array([0, 0, 1.0])
    side = '右' if x > 0 else '左'
    if abs(x) < .3:
        return '正对我们' if z > 0 else '背对我们'
    if abs(z) > .75:
        return f'{"面朝" if z > 0 else "背对"}我们，偏{side}'
    return f'朝{side}' + ('，侧着背' if z < -.25 else '')


def _person(m, at):
    hands = '，'.join(f'{dict(right="右", left="左")[k]}手 {at(m["at"][k])}' for k in ('right', 'left') if k in m['at'])
    return f'人：{facing(m["view"])}，从头到脚 {690 * m["scale"]:.0f} 像素。脚底 {at((0, 0))}，头 {at(m["at"]["head"])}，{hands}'


# ---------- 量 ----------


def _own():
    """这部片子用的是自己的画风：不过我们那一套后期的，就是。"""
    return skin.NOW.look.done


def _first(s):
    """每个点有多显眼。我们的画风是暗底子，亮的显眼；自己的画风，离画面上最多的那个颜色越远越显眼，颜色不一样比深浅不一样更显眼。s 是 0 到 1 的 RGB。"""
    if not _own():
        return s.max(2) ** 2
    lab = cv2.cvtColor(s, cv2.COLOR_RGB2LAB)
    return ((lab - np.median(lab.reshape(-1, 3), 0)) ** 2 @ np.float32([1, 2.5, 2.5])) + 1e-6


def judge(img):
    """一格画面（RGB）哪里不对劲：亮的东西离字幕远不远、底下是不是死黑、整张够不够亮、有没有一大片蓝、紫、平色。"""
    w, h = W // 10, H // 10
    s = cv2.resize(img, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    g, n = s.max(2), int(h * .70)                             # n 往上是字幕以上的部分
    top, what = _first(s)[:n], '显眼的' if _own() else '亮的'
    cx, cy = (top.sum(0) @ np.arange(w)) / top.sum() / w, (top.sum(1) @ np.arange(n)) / top.sum() / h
    notes = []
    if not .27 < cx < .73:
        notes.append(f'{what}东西偏在{"左" if cx < .5 else "右"}边，离字幕远')
    if cy < .23:
        notes.append(what + '东西太靠上，看完画面再看字要来回跑')
    if g[int(h * .89):].mean() < .022 and not _own():         # 这一条、大片的蓝，还有下面的平色，说的是我们的画风
        notes.append('底下死黑，抬一点')
    if g.mean() < .07:
        notes.append('整张太暗，手机上看不清')
    blue = ((s[..., 2] > s[..., 0] * 1.7) & (s[..., 2] > .30)).mean()
    if blue > .25 and not _own():
        notes.append(f'大片的蓝占了 {blue:.0%}，收一收')
    return notes, (cx, cy)


def flat(img):
    """画面里有多少是一整块平色、一点渐变都没有。img 是还没加颗粒的。"""
    g = cv2.cvtColor(cv2.resize(img, (W // 4, H // 4), interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2GRAY)
    lit = cv2.blur(g, (9, 9)) > 40                            # 暗处平一点看不出来，不算
    same = cv2.dilate(g, np.ones((9, 9), np.uint8)) == cv2.erode(g, np.ones((9, 9), np.uint8))
    return (same & lit).mean()


def called(c):
    """一个颜色平常叫什么。"""
    r, g, b = (float(v) / 255 for v in c)
    v, low = max(r, g, b), min(r, g, b)
    s = (v - low) / max(v, 1e-6)
    if v < .07:
        return '黑'
    if s < .12:
        return '深灰' if v < .3 else '灰' if v < .62 else '浅灰' if v < .88 else '白'
    d = v - low
    hue = (60 * ((g - b) / d % 6) if v == r else 60 * ((b - r) / d + 2) if v == g else 60 * ((r - g) / d + 4)) % 360
    if hue < 14 or hue >= 345:
        return '红褐' if v < .45 else '红' if s > .45 else '粉'
    if hue < 66:
        return '深棕' if v < .30 else '棕' if v < .58 else '米色' if s < .34 else '橙' if hue < 27 else '暖黄'
    if hue < 165:
        return '墨绿' if v < .35 else '灰绿' if s < .3 else '绿'
    if hue < 255:
        return '青灰' if s < .42 or v < .2 else '青' if hue < 197 else '蓝'
    return '紫'


def _hex(c):
    return '#%02x%02x%02x' % tuple(int(round(float(v))) for v in c)


def colors(img, n=5):
    """主要的几种颜色：[(占多少, 颜色)]，多的在前。"""
    p = cv2.resize(img, (96, 54) if W > H else (54, 96), interpolation=cv2.INTER_AREA).reshape(-1, 3).astype(np.float32)
    cv2.setRNGSeed(1)
    _, which, mid = cv2.kmeans(p, n, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, .5), 2, cv2.KMEANS_PP_CENTERS)
    return sorted(((float((which == i).mean()), c) for i, c in enumerate(mid)), key=lambda x: -x[0])


def _area(mask):
    """一块东西从哪到哪，换回正式尺寸。零星几个点不算。"""
    y, x = np.nonzero(mask)
    (l, r), (t, b) = (np.percentile(v, (.2, 99.8)) / S for v in (x, y))
    return f'横 {l:.0f}–{r + 1 / S:.0f} 竖 {t:.0f}–{b + 1 / S:.0f}'


class Seen:
    """一格画面，量过的。"""

    def __init__(self, stand, later, row=None):
        """stand() 摆好这一格的布景，返回 (Stage, 镜头里的第几格)；later() 摆的是拿来比动没动的另一格；row 是这时候的字幕。
        封面这样本来就不动的，later 不写。"""
        cams, self.layers, self.figures, after = [], [], [], []
        with _noting(self.layers, self.figures, cams):
            st, i = stand()
        self.img, self.raw = render.develop(st, i)
        if later:
            with _noting(after, [], cams, True):
                later()
        solid = [(img[..., 3] > 150) for _, _, img in self.layers]
        self.top = np.full(solid[0].shape, -1) if solid else np.full((round(H * S), round(W * S)), -1)
        for i, m in enumerate(solid):                         # 每个地方，最上面那样实的东西是哪一层
            if self.layers[i][0] != 'over':
                self.top[m] = i
        small = cv2.resize(self.img, self.top.shape[::-1], interpolation=cv2.INTER_AREA)
        self.rows, self.over, self.moving, self.lost = [], [], [], []
        for i, ((kind, name, img), m) in enumerate(zip(self.layers, solid)):
            if kind == 'over':
                self.over.append(name)
                continue
            moved = None
            if len(after) == len(self.layers) and after[i][:2] == (kind, name):
                moved = cv2.absdiff(img, after[i][2]).max(2) > 14
                moved = moved if moved.mean() > .0002 else None
            if moved is not None:
                self.moving.append(name)
            if img[..., 3].max() < 6:
                self.lost.append(f'{name} 这一刻没画出东西：在画面外面、是透明的，或者还没轮到它')
                self.rows.append(f'  {name}：空的')
                continue
            if m.mean() < .0002:
                self.rows.append(f'  {name}：一层光或者雾，{_area(img[..., 3] > 5)}' + ('，在动' if moved is not None else ''))
                continue
            here = m & (self.top == i)
            shown = here.sum() / m.sum()
            tone = small[here].mean(0) if here.any() else None
            if shown < .03:
                self.lost.append(f'{name} 画了，可是让后面画的盖住了')
            self.rows.append(f'  {name}：{_area(m)}，露出来 {shown:.0%}' + (f'，{called(tone)} {_hex(tone)}' if tone is not None else '')
                             + (f'，在动（{_area(moved)}）' if moved is not None else ''))
        self.notes, self.mid = judge(self.img)
        self.under = self._under(row)
        if self.under and not self.under[1]:
            self.notes.append('字幕底下的颜色和字太近，或者太碎，字会看不清：淡下去，把东西挪开，或者在 Skin 里给字垫一层（under=）' if _own() else
                              '字幕底下太亮或者太碎，字会看不清：压暗一点，或者把东西挪开')
        self.flat = flat(self.raw)
        if self.flat > .12 and not _own():
            self.notes.append(f'有 {self.flat:.0%} 是一整块平色，没有渐变，看着会糙、像卡通。每个面给一头亮一头暗')
        if later and self.layers and not self.moving:
            self.notes.append('除了镜头，没有东西在动。有意让它静着就不用管，不然让一样东西动起来，或者加一点灰尘、烟')
        self.notes += [say for what, say in (('头', '有人的头在画面外面'), ('食指尖', '有一只手的手指在画面外面'))
                       if any(re.search(what + r' \([^)]*\)在画面外', s) for s in self.figures)] + self.lost

    def spots(self, n=3):
        """最亮的几处，和那里画的是哪一层。自己的画风，说最显眼的几处。"""
        g = cv2.resize(cv2.cvtColor(self.img, cv2.COLOR_RGB2GRAY), (W // CELL, H // CELL), interpolation=cv2.INTER_AREA).astype(np.float32)
        if _own():
            g = np.sqrt(_first(cv2.resize(self.img, (W // CELL, H // CELL), interpolation=cv2.INTER_AREA).astype(np.float32) / 255)) * 1.5
        out = []
        for _ in range(n):
            y, x = np.unravel_index(int(g.argmax()), g.shape)
            i = self.top[min(int((y + .5) * CELL * S), self.top.shape[0] - 1), min(int((x + .5) * CELL * S), self.top.shape[1] - 1)]
            out.append((int((x + .5) * CELL), int((y + .5) * CELL), g[y, x] / 255, self.layers[i][1] if i >= 0 else '底色'))
            g[max(0, y - 3):y + 4, max(0, x - 3):x + 4] = -1
        return out

    def _under(self, row):
        """字幕压着的那一块：亮不亮，碎不碎。返回 (说法, 好不好读)。界线是拿样片量的：每一句都看得清，最亮的 .46，最碎的 .037。"""
        if row is None or row.kind != 'line' or not row.text:
            return None
        s, size, _ = max(text.split(row.text), key=lambda p: text_width(p[0], p[1]))
        half = text_width(s, size) / 2
        g = cv2.cvtColor(self.img, cv2.COLOR_RGB2GRAY)[int(text.BASE - size * .9):int(text.BASE + size * .2), int(W / 2 - half):int(W / 2 + half)]
        g = cv2.resize(g, None, fx=S, fy=S, interpolation=cv2.INTER_AREA).astype(np.float32) / 255
        if _own():
            ink, under = (float(np.dot(rgb(c), (.299, .587, .114))) if c else None for c in (skin.NOW.ink, skin.NOW.under))
            g = g if under is None else g * .6 + under * .4
            gap, busy = float(np.percentile(np.abs(g - ink), 20)), float(np.abs(cv2.Laplacian(g, cv2.CV_32F)).mean())
            return f'字幕压着的地方：平均亮度 {g.mean():.2f}，字的亮度 {ink:.2f}，差 {gap:.2f}', gap > .35 and busy < .06
        g *= .6                                               # 字底下自带一层暗
        bright, busy = float(np.percentile(g, 95)), float(np.abs(cv2.Laplacian(g, cv2.CV_32F)).mean())
        return f'字幕压着的地方：平均亮度 {g.mean():.2f}，最亮 {bright:.2f}', bright < .52 and busy < .055


def grid(img):
    """亮暗摆成一张数字图：0 最暗，9 最亮。"""
    g = cv2.resize(cv2.cvtColor(img, cv2.COLOR_RGB2GRAY), (W // CELL, H // CELL), interpolation=cv2.INTER_AREA)
    head = '     ' + ''.join(f'{x * CELL:<5d}' for x in range(0, W // CELL, 5))
    return '\n'.join([head] + [f'{y * CELL:4d} ' + ''.join(str(min(9, int(v) * 10 // 255)) for v in row) for y, row in enumerate(g)])


# ---------- 说 ----------


def _seen(film, shots, name, sec=None):
    f = render.when(film, name, sec)
    if f is None:                                             # 小节表里没有的，比如封面
        t, draw = float(sec or 0), render.shot_of(shots, name)
        new_shot(name)
        return Seen(lambda: (draw(t, max(t, 1.0)), 0), None), t
    a, b = next((a, b) for n, a, b, _ in film.shots if n == name)
    later = f + 15 if f + 15 < b else max(a, f - 15)
    return Seen(lambda: render.stand(film, shots, f), lambda: render.stand(film, shots, later), film.row_at(f)[0]), (f - a) / film.fps


def one(film, shots, name, sec=None):
    seen, t = _seen(film, shots, name, sec)
    print(f'{name} 第 {t:.1f} 秒。画面 {W}×{H}，(横, 竖) 从左上角量起')
    print('\n亮暗，一格 60 像素，0 最暗 9 最亮：')
    print(grid(seen.img))
    most, how = ('显眼', '显眼') if _own() else ('亮', '亮度')
    print(f'\n最{most}的几处：' + '；'.join(f'({x}, {y}) {how} {v:.2f}，是“{who}”' for x, y, v, who in seen.spots()))
    print(f'{most}的重心：({seen.mid[0] * W:.0f}, {seen.mid[1] * H:.0f})。横向 620–1300、竖向 400–740 里最好' if W > H else
          f'{most}的重心：({seen.mid[0] * W:.0f}, {seen.mid[1] * H:.0f})')
    print('主要的颜色：' + '，'.join(f'{called(c)} {_hex(c)} {k:.0%}' for k, c in colors(seen.img)))
    if seen.under:
        print(seen.under[0] + ('，好读' if seen.under[1] else ''))
    print('\n一层一层，先画的在前面，后画的盖在上面：')
    print('\n'.join(seen.rows + ([f'  整张罩着的光、暗、灰尘：{"、".join(seen.over)}'] if seen.over else [])))
    if seen.figures:
        print('\n' + '\n'.join(dict.fromkeys(seen.figures)))
    print('\n' + ('\n'.join('看  ' + n for n in seen.notes) if seen.notes else '没有量出毛病。'))


def _line(name):
    """一镜说一两行。"""
    cv2.setNumThreads(1)
    sys.path[:0] = [str(render.HERE)]
    film, shots = render.load()
    seen, t = _seen(film, shots, name)
    x, y, v, who = seen.spots(1)[0]
    s = (f'{name} 第 {t:.1f} 秒：{"最显眼的" if _own() else "最亮"}在 ({x}, {y})，是“{who}”；重心 ({seen.mid[0] * W:.0f}, {seen.mid[1] * H:.0f})；'
         + '、'.join(f'{called(c)} {k:.0%}' for k, c in colors(seen.img, 4)) + f'；在动的：{"、".join(seen.moving) or "没有"}')
    return name, '\n'.join([s] + ['    看  ' + n for n in seen.notes])


def every(film, names=()):
    """每一镜挑一格（三分之二的地方），说一两行。"""
    names = [n for n in dict.fromkeys(s[0] for s in film.shots) if not names or n in names]
    if not names:
        raise render.Mistake('小节表里没有这几个镜头')
    done, at = {}, 0
    with render.Crew(render.workers(6)) as pool:
        for name, said in pool.imap_unordered(_line, names):
            done[name] = said
            while at < len(names) and names[at] in done:          # 照片子的先后说，画好一个说一个
                print(done[names[at]], flush=True)
                at += 1
