"""一个镜头：几层布景，中间站着人，镜头慢慢往前推。

    st = Stage(push(t, T, .04), look=DAY)
    st.still('天', 画天, depth=.3)              # 不动的只画一次，之后每一格只挪位置
    st.still('屋', 画屋, depth=1.0)
    st.live(lambda pen: 画钟摆(pen, t))          # 会动的每格画
    st.still('栏杆', 画栏杆, depth=1.6, blur=9)  # 离镜头近的虚掉
    return st

depth 是远近：1 跟着镜头走，小于 1 的远景走得慢，大于 1 的前景走得快。纵深就从这里来。
"""
import cv2

from .draw import H, W, ease, sheet, to_array, to_image
from .light import relight
from . import skin

PAD = 130
PIVOT = (W / 2, H * .44)
_cache, _shot, _told = {}, [None], set()


def push(t, T, amount=.04, x=0.0, y=0.0):
    """整个镜头匀速往前推 amount（每秒一个百分点上下，全程别过六个点）。x、y 是横移的像素。"""
    u = t / max(T, .001)
    return (x * u, y * u, 1 + amount * u)


def pull(t, T, amount=.04, x=0.0, y=0.0):
    u = t / max(T, .001)
    return (x * u, y * u, 1 + amount * (1 - u))


def move(t, start, seconds, a, b):
    """一次性的推、拉、摇，两头都停得住。a、b 都是 (x, y, 放大)。"""
    u = ease((t - start) / seconds)
    return tuple(p + (q - p) * u for p, q in zip(a, b))


def new_shot(name):
    """换镜头了：上一个镜头存着的布景扔掉，省内存。渲染的时候会自己叫。"""
    if _shot[0] != name:
        _cache.clear()
        _shot[0] = name


def notice(words):
    """画的时候发现不对，说一句，带上是哪个镜头。同一句话只说一遍。"""
    words = f'  {"镜头 " + _shot[0] + "：" if _shot[0] else ""}{words}'
    if words not in _told:
        _told.add(words)
        print(words)


def keep(key, make):
    """算一次就存着：keep('脸', lambda: …)。换镜头时清空。"""
    if key not in _cache:
        _cache[key] = make()
    return _cache[key]


def sprite(draw, area, lamp=None, scale=1.0, blur=0.0):
    """把 draw(pen) 画成一张小图，可以打光、可以虚。返回 (图, x, y, w, h)，用 pen.image(*…) 贴。"""
    x, y, w, h = area
    sf, pen = sheet(w, h, scale)
    pen.c.translate(-x, -y)
    draw(pen)
    a = to_array(sf)
    if lamp:
        a = relight(a, lamp, scale)
    if blur:
        a = cv2.GaussianBlur(a, (0, 0), blur * scale)
    return to_image(a), x, y, w, h


class Stage:
    def __init__(self, cam=(0.0, 0.0, 1.0), bg='#05070c', look=None):
        self.cam, self.look, self.late = cam, look or skin.NOW.look, None
        self.sf, self.pen = sheet(bg=bg)

    def _enter(self, depth):
        x, y, z = self.cam
        k = 1 + (z - 1) * depth
        c = self.pen.c
        c.save()
        c.translate(PIVOT[0] - x * depth, PIVOT[1] - y * depth)
        c.scale(k, k)
        c.translate(-PIVOT[0], -PIVOT[1])

    def still(self, key, draw, depth=1.0, blur=0.0, lamp=None, a=1.0, mode=None, scale=None):
        """不动的一层：draw(pen) 只跑一次。blur 大的自动用小图画，快，也看不出来。"""
        scale = scale or (.5 if blur >= 5 else 1.0)
        img = keep(('still', key), lambda: sprite(draw, (-PAD, -PAD, W + 2 * PAD, H + 2 * PAD), lamp, scale, blur))
        self._enter(depth)
        self.pen.image(*img, a=a, mode=mode)
        self.pen.c.restore()
        return self

    def live(self, draw, depth=1.0, blur=0.0, a=1.0, mode=None):
        """会动的一层：每一格都画。"""
        self._enter(depth)
        if blur or a < 1 or mode:
            with self.pen.group(a, mode, blur):
                draw(self.pen)
        else:
            draw(self.pen)
        self.pen.c.restore()
        return self

    def over(self, draw):
        """不跟镜头走的一层：整张压暗、整张的雾。"""
        draw(self.pen)
        return self

    def words(self, draw):
        """画面过完泛光以后才写上去的大字，比如封面标题：不发光，边是干净的。"""
        self.late = draw
        return self

    def frame(self):
        return cv2.cvtColor(to_array(self.sf), cv2.COLOR_RGBA2RGB)
