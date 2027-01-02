"""画布：平滑的形状、有笔锋的线、渐变、字。

坐标一律按 1920x1080 写。做竖屏就把下面一行改成 W, H = 1080, 1920，字幕、后期、检查都会跟着变。
"""
import colorsys
import contextlib
import math
from functools import lru_cache

import cv2
import numpy as np
import skia

from .blit import paste

W, H = 1920, 1080

# ---------- 数 ----------


def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def lerp(a, b, t):
    return a + (b - a) * t


def smooth(x, a=0.0, b=1.0):
    """x 从 a 走到 b 的时候，0 缓缓变成 1。"""
    x = clamp((x - a) / (b - a))
    return x * x * (3 - 2 * x)


def ease(t):
    """两头都停得住的一条运动曲线。推拉、开门、走位都用它。"""
    t = clamp(t)
    return t * t * t * (t * (6 * t - 15) + 10)


def out(t):
    """一下子出去，慢慢停。"""
    t = clamp(t)
    return 1 - (1 - t) ** 3


def keys(t, points):
    """points=[(秒, 值), …]，中间缓着走。值可以是一个数，也可以是一组数。"""
    if t <= points[0][0]:
        return points[0][1]
    for (a, x), (b, y) in zip(points, points[1:]):
        if t <= b:
            u = ease((t - a) / (b - a))
            if isinstance(x, (tuple, list)):
                return tuple(lerp(p, q, u) for p, q in zip(x, y))
            return lerp(x, y, u)
    return points[-1][1]


def noise(x, seed=0):
    """一条连着走的随机曲线，-1 到 1。灯火晃、手抖、风，都别每格随机一次，那样会闪。"""
    i = math.floor(x)
    f = x - i
    f = f * f * (3 - 2 * f)
    h = lambda n: math.sin(n * 127.1 + seed * 311.7) * 43758.5453 % 1.0
    return 2 * lerp(h(i), h(i + 1), f) - 1


# ---------- 颜色 ----------


def _no_purple(c):
    """暗部不染紫：蓝紫挪到石板蓝，紫红挪到棕。画面发紫是最容易露的 AI 味。"""
    h, l, s = colorsys.rgb_to_hls(*c)
    deg = h * 360
    if 232 < deg <= 300:
        h, s = 207 / 360, s * 0.52
    elif 300 < deg < 346:
        h, s = 19 / 360, s * 0.60
    elif deg >= 346 and l < 0.42 and s < 0.66:
        h, s = 13 / 360, s * 0.84
    else:
        return c
    return colorsys.hls_to_rgb(h, l, s)


PURE = False                    # 片子自己定了画风，写了 Skin(pure=True)，颜色就一点不改


def keep_colors(yes):
    global PURE
    if PURE != yes:
        PURE = yes
        _hex.cache_clear()


@lru_cache(maxsize=4096)
def _hex(c):
    h = c.lstrip('#')
    v = tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return v if PURE else _no_purple(v)


def rgb(c):
    """'#rrggbb' 或 0–1 的三个数，变成三个数。'#rrggbbaa' 后两位是透明度，画笔和渐变都认。"""
    return _hex(c) if isinstance(c, str) else tuple(float(v) for v in c[:3])


def _clear(c):
    """颜色里自带的透明度：'#rrggbbaa' 的后两位；别的都是 1。"""
    return int(c.lstrip('#')[6:8], 16) / 255 if isinstance(c, str) and len(c.lstrip('#')) == 8 else 1.0


def mix(a, b, t):
    a, b = rgb(a), rgb(b)
    t = clamp(t)
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def dim(c, k):
    return tuple(clamp(v * k) for v in rgb(c))


def lin(p0, p1, stops):
    """直的渐变。stops=[(0–1 的位置, 颜色[, 不透明度]), …]"""
    cols = [skia.Color4f(*rgb(s[1]), (s[2] if len(s) > 2 else 1.0) * _clear(s[1])) for s in stops]
    return skia.GradientShader.MakeLinear(
        [skia.Point(*p0), skia.Point(*p1)], [c.toColor() for c in cols], [float(s[0]) for s in stops])


def rad(c, r, stops, squash=1.0):
    """圆的渐变。squash 小于 1 就是压扁的椭圆。"""
    cols = [skia.Color4f(*rgb(s[1]), (s[2] if len(s) > 2 else 1.0) * _clear(s[1])) for s in stops]
    m = skia.Matrix()
    m.setScale(1, squash, c[0], c[1])
    return skia.GradientShader.MakeRadial(
        skia.Point(*c), float(r), [q.toColor() for q in cols], [float(s[0]) for s in stops],
        skia.TileMode.kClamp, 0, m)


# ---------- 形状 ----------


def _handles(pts, soft, closed):
    n = len(pts)
    ins, outs = [None] * n, [None] * n
    for i in range(n):
        a = pts[(i - 1) % n] if closed or i > 0 else pts[i]
        b = pts[(i + 1) % n] if closed or i < n - 1 else pts[i]
        p = pts[i]
        dx, dy = b[0] - a[0], b[1] - a[1]
        m = math.hypot(dx, dy) or 1
        dx, dy = dx / m, dy / m
        la, lb = math.hypot(p[0] - a[0], p[1] - a[1]), math.hypot(b[0] - p[0], b[1] - p[1])
        q = soft[i] * 0.36
        ins[i] = (p[0] - dx * la * q, p[1] - dy * la * q)
        outs[i] = (p[0] + dx * lb * q, p[1] + dy * lb * q)
    return ins, outs


def blob(points, closed=True):
    """过每个点的平滑形状。点写 (x, y) 是圆的，(x, y, 0) 是尖角，第三个数是圆的程度。"""
    pts = [(float(p[0]), float(p[1])) for p in points]
    soft = [1.0 if len(p) < 3 else float(p[2]) for p in points]
    ins, outs = _handles(pts, soft, closed)
    path = skia.Path()
    path.moveTo(*pts[0])
    n = len(pts)
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        path.cubicTo(*outs[i], *ins[j], *pts[j])
    if closed:
        path.close()
    return path


def curve(points):
    return blob(points, closed=False)


def poly(points, closed=True):
    path = skia.Path()
    path.addPoly([skia.Point(float(x), float(y)) for x, y in points], closed)
    return path


def oval(cx, cy, rx, ry=None, rot=0.0):
    ry = rx if ry is None else ry
    path = skia.Path()
    path.addOval(skia.Rect(cx - rx, cy - ry, cx + rx, cy + ry))
    if rot:
        m = skia.Matrix()
        m.setRotate(rot, cx, cy)
        path.transform(m)
    return path


def box(x, y, w, h, r=0.0):
    path = skia.Path()
    if r:
        path.addRoundRect(skia.Rect(x, y, x + w, y + h), r, r)
    else:
        path.addRect(skia.Rect(x, y, x + w, y + h))
    return path


def along(points, n=24, closed=False):
    """平滑曲线上等分取 n 个点。"""
    pts = [(float(p[0]), float(p[1])) for p in points]
    soft = [1.0 if len(p) < 3 else float(p[2]) for p in points]
    ins, outs = _handles(pts, soft, closed)
    seg = len(pts) if closed else len(pts) - 1
    t = np.linspace(0, seg, n, endpoint=not closed)
    i = np.minimum(t.astype(int), seg - 1)
    f = (t - i)[:, None]
    a, j = np.array(pts), (i + 1) % len(pts)
    o, q = np.array(outs)[i], np.array(ins)[j]
    return a[i] * (1 - f) ** 3 + 3 * o * (1 - f) ** 2 * f + 3 * q * (1 - f) * f * f + a[j] * f ** 3


def taper(points, width, ends=(0.0, 0.0), n=None):
    """有笔锋的线，返回形状。width 是最粗的地方，ends 是两头剩几成。"""
    xy = along(points, n or max(10, min(48, len(points) * 9)))
    d = np.gradient(xy, axis=0)
    m = np.hypot(d[:, 0], d[:, 1]) + 1e-9
    nrm = np.c_[-d[:, 1] / m, d[:, 0] / m]
    u = np.linspace(0, 1, len(xy))
    s = np.sin(u * math.pi) ** 0.8
    h = np.where(u < 0.5, ends[0] + (1 - ends[0]) * s, ends[1] + (1 - ends[1]) * s) * width / 2
    return poly(np.r_[xy + nrm * h[:, None], (xy - nrm * h[:, None])[::-1]])


# ---------- 字体 ----------

FAMILIES = {                                     # 思源那一家（Noto、Source Han）开源、能商用，装了就先用；没装再用系统自带的
    'sans': ['Noto Sans CJK SC', 'Source Han Sans SC', 'Noto Sans SC', 'PingFang SC', 'Microsoft YaHei', 'Heiti SC'],
    'serif': ['Noto Serif CJK SC', 'Source Han Serif SC', 'Noto Serif SC', 'Songti SC', 'STSong', 'SimSun'],
    'mono': ['JetBrains Mono', 'Menlo', 'Consolas', 'DejaVu Sans Mono', 'Liberation Mono'],
    'roman': ['Noto Serif', 'Times New Roman', 'Georgia', 'Liberation Serif', 'DejaVu Serif'],
}


@lru_cache(maxsize=64)
def _face(kind, weight):
    style = skia.FontStyle(weight, 5, skia.FontStyle.kUpright_Slant)
    mgr = skia.FontMgr()
    for name in FAMILIES[kind]:
        face = mgr.matchFamilyStyle(name, style)
        if face is None:
            continue
        if face.getFamilyName().lower() == name.lower() or kind in ('sans', 'serif') and face.unicharToGlyph(ord('中')):
            return face                                        # 有的系统报的是本地化的字体名，对不上名字就看它有没有汉字
    if kind not in ('sans', 'serif'):
        return _face('sans', weight)
    raise RuntimeError('没找到中文字体。装一个 Noto Sans CJK SC（思源黑体），或者把你有的字体名字加进 draw.py 的 FAMILIES。')


def font_name(kind):
    """这台电脑上，这一类字真正会用哪个字体；一个都没有就是 None。"""
    try:
        return _face(kind, 800).getFamilyName()
    except RuntimeError:
        return None


def _font(kind, size, weight):
    face = _face(kind, weight)
    f = skia.Font(face, size)
    f.setEdging(skia.Font.Edging.kAntiAlias)
    f.setSubpixel(True)
    f.setHinting(skia.FontHinting.kNone)
    f.setEmbolden(weight >= 700 and face.fontStyle().weight() < 600)      # Windows 自带的宋体只有细的一档，做片名太单薄，描粗一点
    return f


def _glyphs(s, kind, size, weight):
    """一个字一个字找字体：等宽体里没有汉字，就换黑体。"""
    main, spare = _font(kind, size, weight), None
    for ch in s:
        f, g = main, main.textToGlyphs(ch)
        if g[0] == 0:
            spare = spare or _font('serif' if kind == 'roman' else 'sans', size, weight)
            f, g = spare, spare.textToGlyphs(ch)
        yield f, g[0], f.getWidths(g)[0]


def text_width(s, size, kind='sans', weight=800, spacing=0.0):
    ws = [w for _, _, w in _glyphs(s, kind, size, weight)]
    return sum(ws) + spacing * max(0, len(ws) - 1)


def text_path(s, x, y, size, kind='sans', weight=800, anchor='middle', spacing=0.0):
    """一行字的轮廓。anchor 写 start、middle、end。"""
    gs = list(_glyphs(s, kind, size, weight))
    total = sum(g[2] for g in gs) + spacing * max(0, len(gs) - 1)
    x -= {'start': 0, 'middle': total / 2, 'end': total}[anchor]
    path = skia.Path()
    for f, g, w in gs:
        p = f.getPath(g)
        if p is not None:
            path.addPath(p, x, y)
        x += w + spacing
    return path


# ---------- 笔 ----------


def _paint(color, a, width=0.0, blur=0.0, mode=None, cap='round'):
    p = skia.Paint(AntiAlias=True)
    p.setDither(True)
    if isinstance(color, skia.Shader):
        p.setShader(color)
        p.setAlphaf(clamp(a))
    else:
        p.setColor4f(skia.Color4f(*rgb(color), clamp(a) * _clear(color)), None)
    if width:
        p.setStyle(skia.Paint.kStroke_Style)
        p.setStrokeWidth(width)
        p.setStrokeCap(skia.Paint.kRound_Cap if cap == 'round' else skia.Paint.kButt_Cap)
        p.setStrokeJoin(skia.Paint.kRound_Join)
    if blur:
        p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur, True))
    if mode:
        p.setBlendMode(getattr(skia.BlendMode, 'k' + mode))
    return p


class Pen:
    """画布外面包一层。颜色的位置也可以放 lin(…)、rad(…)。

    mode 常用三种：'Screen' 加光，'Multiply' 压暗，不写就是盖上去。
    """

    def __init__(self, canvas):
        self.c = canvas

    def fill(self, path, color='#000000', a=1.0, blur=0.0, mode=None):
        self.c.drawPath(path, _paint(color, a, 0, blur, mode))
        return self

    def line(self, path, color, width, a=1.0, blur=0.0, mode=None, cap='round'):
        self.c.drawPath(path, _paint(color, a, width, blur, mode, cap))
        return self

    def brush(self, points, color, width, a=1.0, ends=(0.0, 0.0), blur=0.0, mode=None):
        """有笔锋的一笔，沿着 points 走。ends 是两头各剩几成粗：(0, 0) 两头都尖，(1, 1) 一样粗，(1, 0) 收成一个尖。"""
        self.c.drawPath(taper(points, width, ends), _paint(color, a, 0, blur, mode))
        return self

    def rim(self, path, color, dx, dy, blur=1.5, a=1.0, mode=None):
        """形状朝 (dx, dy) 那一边，边上一道光。暗的东西靠它从黑里跳出来。"""
        q = skia.Path()
        path.offset(-dx, -dy, q)
        q.toggleInverseFillType()
        with self.clip(path):
            self.c.drawPath(q, _paint(color, a, 0, blur, mode))
        return self

    def text(self, s, x, y, size, color='#f6f2ea', kind='sans', weight=800, anchor='middle', spacing=0.0,
             a=1.0, blur=0.0, mode=None):
        return self.fill(text_path(s, x, y, size, kind, weight, anchor, spacing), color, a, blur, mode)

    def image(self, img, x=0.0, y=0.0, w=None, h=None, a=1.0, mode=None):
        """img 是 skia 图或 RGBA 的 numpy（已经乘过透明度的）。"""
        paste(self.c, to_image(img) if isinstance(img, np.ndarray) else img, x, y, w, h, a, mode)
        return self

    @contextlib.contextmanager
    def at(self, x=0.0, y=0.0, rot=0.0, sx=1.0, sy=None):
        """挪过去画：with pen.at(960, 400, rot=12, sx=.8): …"""
        self.c.save()
        self.c.translate(x, y)
        if rot:
            self.c.rotate(rot)
        if sx != 1.0 or sy is not None:
            self.c.scale(sx, sx if sy is None else sy)
        try:
            yield self
        finally:
            self.c.restore()

    @contextlib.contextmanager
    def clip(self, path, outside=False):
        self.c.save()
        self.c.clipPath(path, skia.ClipOp.kDifference if outside else skia.ClipOp.kIntersect, True)
        try:
            yield self
        finally:
            self.c.restore()

    @contextlib.contextmanager
    def group(self, a=1.0, mode=None, blur=0.0):
        """里头画的先合成一张，再一起变淡、变虚、换叠法。"""
        p = skia.Paint()
        p.setAlphaf(clamp(a))
        if mode:
            p.setBlendMode(getattr(skia.BlendMode, 'k' + mode))
        if blur:
            p.setImageFilter(skia.ImageFilters.Blur(blur, blur))
        self.c.saveLayer(None, p)
        try:
            yield self
        finally:
            self.c.restore()


# ---------- 纸 ----------


def sheet(w=W, h=H, scale=1.0, bg=None):
    """一张新画布，返回 (surface, pen)。不写 bg 就是透明的。"""
    info = skia.ImageInfo.Make(int(round(w * scale)), int(round(h * scale)),
                               skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType)
    sf = skia.Surface.MakeRaster(info)
    c = sf.getCanvas()
    c.clear(0 if bg is None else skia.Color4f(*rgb(bg), 1).toColor())
    c.scale(scale, scale)
    return sf, Pen(c)


def to_array(sf):
    img = sf.makeImageSnapshot()
    a = np.empty((img.height(), img.width(), 4), np.uint8)
    img.readPixels(skia.ImageInfo.Make(img.width(), img.height(), skia.kRGBA_8888_ColorType,
                                       skia.kPremul_AlphaType), a, img.width() * 4, 0, 0)
    return a


def to_image(a):
    return skia.Image.fromarray(np.ascontiguousarray(a), skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType)


@lru_cache(8)
def picture(path):
    """读一张图来贴：pen.image(picture('船.png'), x, y, 宽, 高)。透明底的照样透明。路径从片子的文件夹算起，有中文也行。"""
    a = cv2.imdecode(np.fromfile(str(path), np.uint8), cv2.IMREAD_UNCHANGED)
    if a is None:
        raise ValueError(f'{path} 打不开。用 PNG 或者 JPG')
    a = (a // 257).astype(np.uint8) if a.dtype == np.uint16 else a
    a = cv2.cvtColor(a, cv2.COLOR_GRAY2RGBA if a.ndim == 2 else cv2.COLOR_BGR2RGBA if a.shape[2] == 3 else cv2.COLOR_BGRA2RGBA)
    a[..., :3] = a[..., :3].astype(np.uint16) * a[..., 3:] // 255
    return to_image(a)
