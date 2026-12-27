"""把一张图贴到画布上：挪一点、放大一点、转一点，再叠上去。

skia 自己也会贴，可是慢，它的 Windows 包贴一整张要半秒多。所以这里用 OpenCV 把要贴的那一块算好，直接写进画布：
三个系统都快，和 skia 贴的一样细；镜头慢慢推的时候，细线也不会一阵清楚一阵糊。画布正在单独叠一层、裁成了不规则的形状、
或者叠法少见的时候，算好的那一块交给 skia 去盖。
"""
import math

import cv2
import numpy as np
import skia

SOFT = skia.SamplingOptions(skia.CubicResampler.Mitchell())
PLAIN = skia.SamplingOptions(skia.FilterMode.kLinear)
EVEN = np.array([1, 16, 1], np.float32) / 18                                  # 贴出来带一点点柔，斜线的边才不毛
_boxes = {}


def paste(c, img, x=0.0, y=0.0, w=None, h=None, a=1.0, mode=None):
    """把 skia 图 img 贴到画布 c 上，左上角在 (x, y)，占 w×h 那么大（不写就是原大）。a 是多浓，mode 是叠法。"""
    p = skia.Paint(AntiAlias=True)
    p.setAlphaf(min(max(a, 0.0), 1.0))
    if mode:
        p.setBlendMode(getattr(skia.BlendMode, 'k' + mode))
    w, h = w or img.width(), h or img.height()
    m = c.getTotalMatrix()
    got = None if m.hasPerspective() else _pixels(img)
    if got is None:
        c.drawImageRect(img, skia.Rect.MakeXYWH(x, y, w, h), SOFT, p)
        return
    pix, box, solid = got
    if box is None:
        return
    # to 把图上的一点换算到画布上
    to = np.array([[m.getScaleX(), m.getSkewX(), m.getTranslateX()], [m.getSkewY(), m.getScaleY(), m.getTranslateY()]], float)
    to = to @ np.array([[w / img.width(), 0, x], [0, h / img.height(), y], [0, 0, 1]])
    if np.hypot(to[0, :2], to[1, :2]).min() < 1 / 1.3:
        pix, box, to = _shrink(pix, box, to)
    ends = to[:, :2] @ np.array([[box[0], box[2], box[2], box[0]], [box[1], box[1], box[3], box[3]]], float) + to[:, 2:]
    see, (lo_x, lo_y), (hi_x, hi_y) = c.getDeviceClipBounds(), ends.min(1), ends.max(1)
    l, t = max(see.left(), math.floor(lo_x + 1e-4)), max(see.top(), math.floor(lo_y + 1e-4))
    r, b = min(see.right(), math.ceil(hi_x - 1e-4)), min(see.bottom(), math.ceil(hi_y - 1e-4))
    if r <= l or b <= t:
        return
    straight = abs(to[0, 1]) + abs(to[1, 0]) < 1e-7 and to[0, 0] > 0 and to[1, 1] > 0
    to[:, 2] -= l, t
    g = (_straight if straight else _turned)(pix, box, to, r - l, b - t)
    full = solid and straight and lo_x <= l and lo_y <= t and hi_x >= r and hi_y >= b        # 整块都盖得严严实实
    page = _top(c) if mode in (None, 'Screen', 'Plus') and c.isClipRect() else None
    if page is None:
        c.save()
        c.resetMatrix()
        c.drawImage(skia.Image.fromarray(np.ascontiguousarray(g), skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType), l, t, PLAIN, p)
        c.restore()
        return
    if a < 1:
        g = cv2.convertScaleAbs(g, alpha=max(a, 0.0))
    _lay(page[t:b, l:r], g, mode, full and a >= 1)


def _lay(on, g, mode, full):
    """叠到画布那一块上。颜色都是乘过透明度的。"""
    if mode == 'Plus':
        cv2.add(on, g, dst=on)
        return
    if full and not mode:
        on[:] = g
        return
    if mode == 'Screen':
        rest = cv2.bitwise_not(g)
    else:
        rest = cv2.merge([cv2.extractChannel(g, 3)] * 4)
        g = cv2.min(g, rest)
        rest = cv2.bitwise_not(rest)
    cv2.multiply(on, rest, dst=on, scale=1 / 255)
    cv2.add(on, g, dst=on)


def _pixels(img):
    """图的像素、有东西的那一块 (左, 上, 右, 下)、整张是不是一点不透。"""
    pm = skia.Pixmap()
    if not img.peekPixels(pm) or pm.colorType() != skia.kRGBA_8888_ColorType:
        return None
    a, key = np.array(pm, copy=False), img.uniqueID()
    if key not in _boxes:
        if len(_boxes) > 4000:
            _boxes.clear()
        alpha = cv2.extractChannel(a, 3)
        x, y, w, h = cv2.boundingRect(alpha)
        # 四周多留三个点，边上才接得平
        _boxes[key] = (max(0, x - 3), max(0, y - 3), min(a.shape[1], x + w + 3), min(a.shape[0], y + h + 3)) if w else None, cv2.minMaxLoc(alpha)[0] == 255
    return a, *_boxes[key]


def _shrink(pix, box, to):
    """要缩到七成多以下的，先按面积平均缩一遍再贴。直接隔着取点，细线和小字会起锯齿，动起来还会闪。"""
    l, t, r, b = box
    less = np.hypot(to[0, :2], to[1, :2])                                   # 横的、竖的各缩到几成
    keep = np.minimum(1, less * np.clip(1 / (np.maximum(less, 1e-6) * 1.1), 1.3, 1.5))
    w, h = max(1, round((r - l) * keep[0])), max(1, round((b - t) * keep[1]))
    small = cv2.resize(pix[t:b, l:r], (w, h), interpolation=cv2.INTER_AREA)
    return small, (0, 0, w, h), to @ np.array([[(r - l) / w, 0, l], [0, (b - t) / h, t], [0, 0, 1]])


def _top(c):
    """画布自己的像素，可以直接写。正在单独叠一层的时候拿不到，交回 None。"""
    c.drawImage(_DOT, 0, 0)                     # 先叫 skia 知道画布要变了：它可能刚拍过一张快照，和画布共用着像素
    pm, top = skia.Pixmap(), c.accessTopLayerPixels()
    if top is None or not c.peekPixels(pm):
        return None
    a = np.array(pm, copy=False)
    return a if np.asarray(top).ctypes.data == a.ctypes.data else None


_DOT = skia.Image.fromarray(np.zeros((1, 1, 4), np.uint8), skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType)


def _taps(d):
    """往后挪 d 个像素（0 到 1），前后八个像素各占多少。挪半个点也和不挪一样清楚，镜头走得很慢的时候，细节才稳得住。"""
    x = np.arange(-2, 4) - d
    w = np.sinc(x) * np.sinc(x / 3)
    return np.convolve(w / w.sum(), EVEN).astype(np.float32)


def _straight(pix, box, to, w, h):
    """没有转的：先在原图上挪零点几个像素，再放大缩小。"""
    (kx, _, tx), (_, ky, ty) = to
    kx, ky = (1.0 if abs(k - 1) < 5e-6 else k for k in (kx, ky))
    (x, dx, nx), (y, dy, ny) = (_reach(k, t, n) for k, t, n in ((kx, tx, w), (ky, ty, h)))
    g = cv2.sepFilter2D(_cut(pix, x - 3, y - 3, x + nx + 4, y + ny + 4), -1, _taps(dx), _taps(dy), anchor=(3, 3))[3:3 + ny, 3:3 + nx]
    if kx != 1 or ky != 1:
        g = cv2.resize(g, None, fx=kx, fy=ky, interpolation=cv2.INTER_CUBIC)[:h, :w]
    # 图的边要是落在画布里头，边上那一排点盖住多少算多少
    for row, out in ((np.s_[:, 0], tx + box[0] * kx), (np.s_[:, -1], w - tx - box[2] * kx), (np.s_[0], ty + box[1] * ky), (np.s_[-1], h - ty - box[3] * ky)):
        if .001 < out < 1:
            g[row] = (g[row] * (1 - out) + .5).astype(np.uint8)
    return g


def _reach(k, t, n):
    """画布上要 n 个点，图放大 k 倍、挪了 t：从图上第几个点取起、再挪零点几个、取多少个。"""
    s = -t / k
    i = math.floor(s + 1e-5)
    return i, max(0.0, s - i), n if k == 1 else math.ceil((n + 1) / k) + 1


def _cut(a, x0, y0, x1, y1):
    """切一块下来。伸到图外面的地方，照边上那一个点补。"""
    h, w = a.shape[:2]
    pad = max(0, -y0), max(0, y1 - h), max(0, -x0), max(0, x1 - w)
    a = a[min(max(0, y0), h - 1):max(1, min(h, y1)), min(max(0, x0), w - 1):max(1, min(w, x1))]
    return cv2.copyMakeBorder(a, *pad, cv2.BORDER_REPLICATE) if any(pad) else a


def _turned(pix, box, to, w, h):
    """转了、斜了、翻过来的。"""
    back = np.linalg.inv(to[:, :2])
    at = back @ (np.array([[0, w, w, 0], [0, 0, h, h]], float) - to[:, 2:])                 # 画布上这一块，对着图上哪一块
    (x0, y0), (x1, y1) = np.floor(at.min(1)).astype(int) - 3, np.ceil(at.max(1)).astype(int) + 3
    x0, y0, x1, y1 = max(box[0], x0), max(box[1], y0), min(box[2], x1), min(box[3], y1)
    g = cv2.sepFilter2D(pix[y0:y1, x0:x1], -1, EVEN, EVEN)
    # 先放大一倍再直直地取，和一步取四个点一样细，快三倍
    g = cv2.resize(g, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
    k = np.column_stack([to[:, :2] / 2, to[:, :2] @ (x0 + .25, y0 + .25) + to[:, 2] - .5])
    return cv2.warpAffine(g, k, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
