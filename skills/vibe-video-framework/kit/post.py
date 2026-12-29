"""逐帧后期：每一格都过一遍。画面的电影感一大半在这里。

顺序：灯和窗的泛光、极轻的色散、暗角、影调、对比、饱和、亮部偏暖暗部偏冷、高光收住、胶片颗粒。
字不过泛光也不调色：render.py 会把不带字的那一张一起交进来。
"""
from dataclasses import dataclass, replace

import cv2
import numpy as np

from .draw import H, W


@dataclass(frozen=True)
class Look:
    """一段戏的影调。每一镜可以换一套，差别要小：靠灯和布景分场，不靠滤镜分场。"""
    gain: float = 1.03       # 整体亮度
    bloom: float = .34       # 灯、窗、太阳往外漫多少。有白纸白墙的镜头压到 .1–.25，不然字会糊
    vignette: float = .55    # 四角压暗多少
    contrast: float = 1.07
    lift: float = .005       # 暗部抬起来一点，底边看得见，不死黑
    sat: float = 1.02
    warm: float = .013       # 亮的地方往暖里走
    cool: float = .003       # 暗的地方往冷里走
    grain: float = .008
    deblue: float = .20      # 大片的蓝往回收，夜景才不会一片宝蓝
    done: bool = False       # 不过后期，画成什么样就是什么样

    def but(self, **k):
        return replace(self, **k)


LAMP = Look()                                          # 夜里、屋里，一盏灯
NIGHT = Look(gain=1.05, bloom=.42, contrast=1.09, deblue=.38)     # 夜里的街，灯多
DAY = Look(gain=1.02, bloom=.30, vignette=.50, deblue=.12)        # 白天
PAPER = Look(gain=1.02, bloom=.12, vignette=.46, contrast=1.10, lift=.002)    # 白纸、账本占大半个画面
PLAIN = Look(done=True)                                # 什么都不加：平涂、线稿、剪纸、像素，画成什么样就是什么样

_rs = np.random.RandomState(11)


def _grain():
    g = cv2.GaussianBlur(_rs.randn(H, W).astype(np.float32), (0, 0), .7)
    return g / g.std()


_GRAINS = [_grain() for _ in range(6)]
_y, _x = np.mgrid[0:H, 0:W].astype(np.float32)
_r2 = ((_x - W / 2) / (W / 2)) ** 2 + ((_y - H / 2) / (H / 2)) ** 2
_VIG = (1 - .20 * _r2 - .09 * _r2 * _r2)[..., None]


_SQUARE = (np.arange(256, dtype=np.float32) / 255) ** 2                                  # 0–255 换成线性的光
_BAND = 24                                                                          # 一次算多少行：一条一条算，数都在缓存里，比整张算快一倍


def _shift(light, c, k):
    """红和蓝各放大缩小一点点，边上就有极轻的色散。"""
    m = np.float32([[k, 0, (1 - k) * W / 2], [0, k, (1 - k) * H / 2]])
    ch = cv2.warpAffine(cv2.extractChannel(light, c), m, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    cv2.insertChannel(ch, light, c)


def finish(img, look=LAMP, n=0, clean=None):
    """img 是带字的一格（RGB, uint8），clean 是同一格不带字的，n 是镜头里第几格，颗粒照它换。"""
    if look.done:
        return img
    light = cv2.LUT(img, _SQUARE)
    # 泛光：只有真正亮的地方才漫，近的一圈、中的一圈、远的一大片加起来
    s = cv2.resize(light if clean is None else cv2.LUT(clean, _SQUARE), (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    lum = s.max(2) * .45 + (s @ np.array([.21, .72, .07], np.float32)) * .55
    k = np.clip((lum - .44) / .45, 0, 1)
    s *= (k * k * (3 - 2 * k))[..., None]
    far = cv2.GaussianBlur(cv2.resize(s, (W // 16, H // 16), interpolation=cv2.INTER_AREA), (0, 0), 9)
    s = cv2.GaussianBlur(s, (0, 0), 3) * .30 + cv2.GaussianBlur(s, (0, 0), 11) * .42 + cv2.resize(far, (W // 4, H // 4), interpolation=cv2.INTER_CUBIC) * .55
    cv2.scaleAdd(cv2.resize(s, (W, H)), look.bloom, light, light)
    _shift(light, 0, 1.0011)
    _shift(light, 2, .9989)
    ink = None
    if clean is not None and not np.array_equal(img, clean):
        ink = np.where(cv2.subtract(img, clean).max(2) > 14, np.float32(1), np.float32(0))
        ink = cv2.GaussianBlur(ink, (0, 0), 1.2)
    g = _GRAINS[n % 6]
    g = g[::-1] if (n // 6) % 2 else g
    g = g[:, ::-1] if (n // 12) % 2 else g
    out = np.empty((H, W, 3), np.uint8)
    for y in range(0, H, _BAND):
        r = slice(y, y + _BAND)
        out[r] = _tone(light[r], look, _VIG[r], g[r, :, None] * look.grain, None if ink is None else ink[r, :, None], img[r])
    return out


def _tone(light, look, vig, grain, ink, img):
    """一条横的，从光变成最后的颜色。"""
    light *= 1 - (1 - vig) * look.vignette
    light *= (1 + light * .08) / (1 + light * .42) * 1.30
    o = np.sqrt(np.maximum(light, 0, out=light), out=light)
    o -= .5
    o *= look.contrast
    o += .5
    np.maximum(o, 0, out=o)
    o *= 1 - look.lift
    o += look.lift
    red, green, blue = o[..., 0], o[..., 1], o[..., 2]
    mean = ((red + green + blue) / 3)[..., None]
    o -= mean
    o *= look.sat
    o += mean
    if look.deblue:
        extra = np.maximum(blue - np.maximum(red, green), 0) * look.deblue
        blue -= extra
        o += (extra * .24)[..., None]
    dark = 1 - mean[..., 0]
    red *= 1 + look.warm * mean[..., 0]
    green += look.cool * .6 * dark
    blue *= 1 - look.warm * mean[..., 0]
    blue += look.cool * dark
    o *= look.gain
    # 高光收肩：按颜色不变往下压，白纸和窗不糊成一片白
    top = np.maximum(np.maximum(red, green), blue)
    if top.max() > .78:
        o *= np.where(top > .78, (.78 + .22 * (1 - np.exp(-np.maximum(top - .78, 0) / .22))) / np.maximum(top, 1e-6), 1)[..., None]
    o += grain * (.35 + .65 * (1 - np.abs(2 * mean - 1)))
    if ink is not None:                                                             # 字照原样，不调色
        o *= 1 - ink
        o += (img.astype(np.float32) / 255 + grain * .5) * ink
    o *= 255
    o += .5
    return np.clip(o, 0, 255, out=o).astype(np.uint8)
