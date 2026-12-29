"""光。一幅画一盏灯：先想清楚灯在哪，照不到的地方就让它黑下去。

画在画布上的：glow 光晕、pool 地上的光摊、beam 斜光、shade 四周压暗、dust 浮尘。
算在图上的：Lamp 和 relight，给画好的人和东西按同一盏灯分明暗、勾亮边。
"""
import math
from dataclasses import dataclass

import cv2
import numpy as np

from .draw import H, W, box, lin, mix, oval, poly, rad, rgb, smooth

_FALL = (0, .08, .18, .30, .45, .62, .80, 1.0)


def glow(pen, x, y, r, color='#ffcf8a', a=.5, ry=None):
    """灯周围的光晕。滤色叠上去，不会发灰。r 大一点、a 小一点，比小而亮的好看。"""
    ry = ry or r
    stops = [(u, color, a * (1 - u) ** 2.2) for u in _FALL]
    pen.fill(oval(x, y, r, ry), rad((x, y), r, stops, ry / r), mode='Screen')


def pool(pen, x, y, rx, ry, color='#ffcf8a', a=.5):
    """落在地上、桌上的一摊光。"""
    glow(pen, x, y, rx, color, a, ry)


def beam(pen, quad, a_from, a_to, color='#ffe6b8', a=.45, blur=10):
    """一道斜光。quad 四个角；从 a_from 亮到 a_to 淡没。窗、门缝、车灯都用它。"""
    fade = lin(a_from, a_to, [(0, color, a), (.5, color, a * .40), (1, color, 0)])
    pen.fill(poly(quad), fade, blur=blur, mode='Screen')


def shade(pen, x, y, rx, ry, dark='#0b0e16', inner=.22, a=1.0):
    """四周暗下去，只留 (x, y) 附近被灯照着的一块。dark 是最外头乘成的颜色，带一点蓝或褐，别用纯黑。"""
    stops = [(0, '#ffffff')]
    for j in range(9):
        u = j / 8
        stops.append((inner + (1 - inner) * u, mix('#ffffff', dark, smooth(u))))
    pen.fill(box(-600, -600, W + 1200, H + 1200), rad((x, y), rx, stops, ry / rx), a, mode='Multiply')


def dust(pen, t, area, n=40, color='#ffe9c4', a=.5, seed=1, size=(1.0, 2.6), drift=(6, -9)):
    """灯光里飘的浮尘。每一粒自己慢慢走，走出去从另一边回来，不会闪。"""
    x0, y0, w, h = area
    rs = np.random.RandomState(seed)
    px, py, pz, ph = rs.rand(n), rs.rand(n), rs.rand(n), rs.rand(n)
    for i in range(n):
        k = .4 + pz[i]
        x = x0 + (px[i] * w + drift[0] * t * k + 14 * math.sin(t * .5 + ph[i] * 6.3)) % w
        y = y0 + (py[i] * h + drift[1] * t * k) % h
        edge = min(x - x0, x0 + w - x, y - y0, y0 + h - y)
        twinkle = .55 + .45 * math.sin(t * (.6 + pz[i]) + ph[i] * 6.3)
        r = size[0] + (size[1] - size[0]) * pz[i]
        pen.fill(oval(x, y, r), color, a * twinkle * smooth(edge, 0, 60), blur=.6 + r * .4, mode='Screen')


# ---------- 给画好的东西打光 ----------


@dataclass(frozen=True)
class Lamp:
    """一盏灯。

    dx, dy    灯在哪边（右为正，下为正）；z 往我们这边多少，大是平光，小是侧光
    key, hi   亮面的颜色和亮度；dark, amb 暗面的颜色和亮度
    lo, sw    明暗分界在哪（大就是暗的多）、分界有多窄；soft 分界以外留多少渐变
    rim, ra, rw   迎光那道亮边的颜色、亮度、宽度；rfade 亮边往下淡掉多少
    back, ba  背后另一边的冷边，不写就没有
    flat      (上面的暗色, 脚下的暗色, 留多少原色)：写了就只剩剪影和亮边，给路人、配角用
    cel       明暗只有两块，硬边，没有亮边和渐变：扁平、剪纸、动画片那种
    ink, inkw 描一圈线的颜色、多粗：线稿、漫画那种。谁挡住谁是照立体算的，线不会画穿
    """
    dx: float = 1.0
    dy: float = -.6
    z: float = .55
    key: str = '#fff1da'
    hi: float = 1.05
    dark: str = '#6a6f86'
    amb: float = .42
    lo: float = .10
    sw: float = .32
    soft: float = .28
    rim: str = '#ffe6bd'
    ra: float = .8
    rw: float = 6.0
    rfade: float = .0
    back: str = ''
    ba: float = .45
    flat: tuple = ()
    cel: bool = False
    ink: str = ''
    inkw: float = 3.0


def silhouette(dx=1.0, dy=-.6, top='#161d2c', bottom='#07090f', keep=.10, rim='#ffd79a', ra=.95, rw=7.0, **more):
    """只剩剪影加一道亮边的灯。"""
    return Lamp(dx=dx, dy=dy, z=.3, rim=rim, ra=ra, rw=rw, flat=(top, bottom, keep), **more)


def _edge(alpha, dx, dy, width):
    h, w = alpha.shape
    move = lambda q: cv2.warpAffine(alpha, np.float32([[1, 0, -dx * q], [0, 1, -dy * q]]), (w, h),
                                    flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    r = np.clip(alpha - move(width), 0, 1)
    # 朝着光再走几步又碰上自己（脖子和领子之间那种窄缝）：光照不进去，不亮边
    gap = np.maximum(np.maximum(move(width * 2.2), move(width * 3.4)), move(width * 5.0))
    return cv2.GaussianBlur(r * (1 - gap), (0, 0), max(.45, width * .22)) * alpha


def relight(rgba, lamp, scale=1.0, form=None):
    """给一张透明底的图打光。一个人只有一大块亮、一大块暗，按这一点在身子的哪一边算，胳膊和身子共用一道分界。

    form 是 0–1 的明暗图（立体的人和手自己算好了交进来），不写就按外形估。
    """
    alpha = rgba[..., 3].astype(np.float32) / 255.0
    m = alpha > .5
    if not m.any():
        return rgba
    color = rgba[..., :3].astype(np.float32)
    h, w = alpha.shape
    n = math.sqrt(lamp.dx ** 2 + lamp.dy ** 2 + lamp.z ** 2)
    lx, ly, lz = lamp.dx / n, lamp.dy / n, lamp.z / n
    ys, xs = np.where(m.any(1))[0], np.where(m.any(0))[0]
    y0, y1, x0, x1 = ys[0], ys[-1], xs[0], xs[-1]
    down = np.clip((np.arange(h, dtype=np.float32)[:, None] - y0) / max(1, y1 - y0), 0, 1)
    if form is None:
        across = np.clip((np.arange(w, dtype=np.float32)[None] - (x0 + x1) / 2) / max(4, (x1 - x0) / 2), -1.2, 1.2)
        q = across * lx + (down * 2 - 1) * ly * .8 + lz
        k = np.clip((q - lamp.lo + lamp.sw) / (2 * lamp.sw), 0, 1)
        k = k * k * (3 - 2 * k)
        k = np.broadcast_to(k * (1 - lamp.soft) + lamp.soft * np.clip(q * .5 + .35, 0, 1), alpha.shape)
    else:
        k = form
    if lamp.cel:
        k = np.clip((k - .5) * 12 + .5, 0, 1)
    unit = lambda c: np.array(rgb(c), np.float32) / max(rgb(c))
    k = k[..., None]
    g = color * (unit(lamp.dark) * lamp.amb * (1 - k) + unit(lamp.key) * lamp.hi * k)
    if lamp.flat:
        top, bottom, keep = lamp.flat
        v = down[..., None]
        plain = np.array(rgb(top), np.float32) * (1 - v) + np.array(rgb(bottom), np.float32) * v
        g = plain * 255 * (1 + .35 * k) * alpha[..., None] + g * keep
    fade = 1 - lamp.rfade * np.clip(down * 1.5, 0, 1)
    width = max(.9, lamp.rw * scale)
    m2 = math.hypot(lamp.dx, lamp.dy) or 1.0
    if lamp.back:
        r = (_edge(alpha, -lamp.dx / m2, lamp.dy / m2, width * .8) * lamp.ba * fade)[..., None]
        g = g * (1 - r) + np.array(rgb(lamp.back), np.float32) * 255 * r
    if lamp.ra and not lamp.cel:
        r = (_edge(alpha, lamp.dx / m2, lamp.dy / m2, width) * lamp.ra * fade)[..., None]
        g = g * (1 - r) + np.array(rgb(lamp.rim), np.float32) * 255 * r
    g = np.minimum(np.clip(g, 0, 255), alpha[..., None] * 255)
    return np.dstack([g.astype(np.uint8), rgba[..., 3]])
