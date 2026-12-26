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

    def but(self, **k):
        return replace(self, **k)


LAMP = Look()                                          # 夜里、屋里，一盏灯
NIGHT = Look(gain=1.05, bloom=.42, contrast=1.09, deblue=.38)     # 夜里的街，灯多
DAY = Look(gain=1.02, bloom=.30, vignette=.50, deblue=.12)        # 白天
PAPER = Look(gain=1.02, bloom=.12, vignette=.46, contrast=1.10, lift=.002)    # 白纸、账本占大半个画面

_rs = np.random.RandomState(11)


def _grain():
    g = cv2.GaussianBlur(_rs.randn(H, W).astype(np.float32), (0, 0), .7)
    return g / g.std()


_GRAINS = [_grain() for _ in range(6)]
_y, _x = np.mgrid[0:H, 0:W].astype(np.float32)
_r2 = ((_x - W / 2) / (W / 2)) ** 2 + ((_y - H / 2) / (H / 2)) ** 2
_VIG = (1 - .20 * _r2 - .09 * _r2 * _r2)[..., None]


def _zoom(ch, k):
    m = np.float32([[k, 0, (1 - k) * W / 2], [0, k, (1 - k) * H / 2]])
    return cv2.warpAffine(ch, m, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def finish(img, look=LAMP, n=0, clean=None):
    """img 是带字的一格（RGB, uint8），clean 是同一格不带字的，n 是第几格。"""
    f = img.astype(np.float32) / 255
    light = f * f
    src = light if clean is None else (clean.astype(np.float32) / 255) ** 2
    # 泛光：只有真正亮的地方才漫，近的一圈、中的一圈、远的一大片加起来
    s = cv2.resize(src, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    lum = s.max(2) * .45 + (s @ np.array([.21, .72, .07], np.float32)) * .55
    k = np.clip((lum - .44) / .45, 0, 1)
    s = s * (k * k * (3 - 2 * k))[..., None]
    far = cv2.GaussianBlur(cv2.resize(s, (W // 16, H // 16), interpolation=cv2.INTER_AREA), (0, 0), 9)
    light += look.bloom * (cv2.resize(cv2.GaussianBlur(s, (0, 0), 3), (W, H)) * .30
                           + cv2.resize(cv2.GaussianBlur(s, (0, 0), 11), (W, H)) * .42
                           + cv2.resize(far, (W, H), interpolation=cv2.INTER_CUBIC) * .55)
    light[..., 0] = _zoom(light[..., 0], 1.0011)
    light[..., 2] = _zoom(light[..., 2], .9989)
    light *= 1 - (1 - _VIG) * look.vignette
    light = light * (1 + light * .08) / (1 + light * .42) * 1.30
    o = np.sqrt(np.clip(light, 0, None))
    o = np.clip(.5 + (o - .5) * look.contrast, 0, None)
    o = o * (1 - look.lift) + look.lift
    mean = o.mean(2, keepdims=True)
    o = mean + (o - mean) * look.sat
    if look.deblue:
        extra = np.clip(o[..., 2] - np.maximum(o[..., 0], o[..., 1]), 0, None) * look.deblue
        o[..., 2] -= extra
        o += extra[..., None] * .24
    hi = np.array([look.warm, 0, -look.warm], np.float32)
    lo = np.array([0, look.cool * .6, look.cool], np.float32)
    o = (o * (1 + hi * mean) + lo * (1 - mean)) * look.gain
    # 高光收肩：按颜色不变往下压，白纸和窗不糊成一片白
    top = o.max(2, keepdims=True)
    o *= np.where(top > .78, (.78 + .22 * (1 - np.exp(-np.clip(top - .78, 0, None) / .22))) / np.maximum(top, 1e-6), 1)
    g = _GRAINS[n % 6]
    g = g[::-1] if (n // 6) % 2 else g
    g = (g[:, ::-1] if (n // 12) % 2 else g)[..., None] * look.grain
    o += g * (.35 + .65 * (1 - np.abs(2 * mean - 1)))
    if clean is not None:
        ink = ((img.astype(np.int16) - clean.astype(np.int16)).max(2) > 14).astype(np.float32)
        ink = cv2.GaussianBlur(ink, (0, 0), 1.2)[..., None]
        o = o * (1 - ink) + (f + g * .5) * ink
    return np.clip(o * 255 + .5, 0, 255).astype(np.uint8)
