"""字幕、片名、右上角的小牌、金句。一套字体，一个强调色，全片一条横线。"""
from .draw import H, W, box, clamp, lin, out, oval, rad, rgb, smooth, text_path, text_width
from . import skin
from .tools import Mistake

WHITE, GOLD = skin.Skin.ink, skin.Skin.hot      # 我们自己的两个颜色。片子换了样子，下面都照 skin.NOW 来
WIDE = W > H
BASE = H - 190 if WIDE else H - 520             # 全片的字都落在这条线上。竖屏抬高，让开底下的标题和按钮
SIZES = (116, 104) if WIDE else (88, 78, 68)    # 正文字号，一行放不下就降一档
LINE = 1390 if WIDE else 860                    # 一行最宽多少。右边让开短视频平台的头像和按钮
HALF = .25                                      # 字比画面晚多少秒出来


def _fit(s):
    for size in SIZES:
        if text_width(s, size) <= LINE:
            return size
    return 0


def split(s):
    """放得下是一段；放不下，在最靠中间的逗号处分两段先后出，不缩字、不折行。"""
    s = s.rstrip('。')
    if _fit(s):
        return [(s, _fit(s), 0.0)]
    best = None
    for i, ch in enumerate(s):
        if ch in '，：；':
            a, b = s[:i + 1].rstrip('，；'), s[i + 1:]
            if _fit(a) and _fit(b):
                wa, wb = text_width(a, 100), text_width(b, 100)
                if best is None or abs(wa - wb) < best[0]:
                    best = (abs(wa - wb), a, b, wa / (wa + wb))
    if best is None:
        raise Mistake(f'这句字幕放不下：{s}。一行大约 {int(LINE / SIZES[-1])} 个字；长的在逗号、冒号那里分两段先后出，每一段也不能超')
    _, a, b, k = best
    return [(a, _fit(a), 0.0), (b, _fit(b), k)]


def fits(s):
    """这句字幕一行，或者分两段，放不放得下。"""
    try:
        split(s)
    except Mistake:
        return False
    return True


def _ink(ours):
    """平常每一处的白都调过一点；片子自己定了字的颜色，就全用那一个。"""
    return ours if skin.NOW.ink == WHITE else skin.NOW.ink


def _under(ours):
    """大字底下那团软的暗，也一样。"""
    return ours if skin.NOW.under == skin.Skin.under else skin.NOW.under


def _floor(pen, a):
    """字底下一道渐变的暗。别用描边、别用色块。"""
    y, c = BASE - 280, skin.NOW.under
    if c:
        pen.fill(box(0, y, W, H - y), lin((0, H), (0, y), [(0, c, .46), (.5, c, .40), (1, c, 0)]), a)


def _shadowed(pen, path, color, a):
    if skin.NOW.shadow:
        with pen.at(0, 4):
            pen.fill(path, '#000000' if max(rgb(skin.NOW.ink)) > .5 else '#ffffff', skin.NOW.shadow * a, blur=7)
    pen.fill(path, color, a)


def subtitle(pen, s, t, T, hot=''):
    """t 是这一句走了几秒，T 是一共几秒，hot 是要变成暖金色的那几个字。"""
    parts = split(s)
    starts = [HALF]
    if len(parts) == 2:
        starts.append(min(max(T * parts[1][2], HALF + 1.1), T - 1.1))
    _floor(pen, clamp((t - HALF) / .2))
    for i, (txt, size, _) in enumerate(parts):
        end = starts[i + 1] if i + 1 < len(parts) else 1e9
        if not starts[i] <= t < end:
            continue
        p = clamp((t - starts[i]) / .14)
        y = BASE + (1 - out(p)) * 10
        x = W / 2 - text_width(txt, size, spacing=2) / 2
        a, b, c = txt.partition(hot) if hot and hot in txt else (txt, '', '')
        for piece, color in ((a, skin.NOW.ink), (b, skin.NOW.hot), (c, skin.NOW.ink)):
            if piece:
                _shadowed(pen, text_path(piece, x, y, size, anchor='start', spacing=2), color, p)
                x += text_width(piece, size, spacing=2) + 2


def tag(pen, s, t):
    """右上角的小牌：在哪、哪一年。"""
    p = out(clamp((t - .05) / .3))
    if not s or p <= 0:
        return
    size, w = 27, text_width(s, 27, 'mono', 500, 2)
    x1, y = W - 220 + (1 - p) * 24, 74 if WIDE else 210
    pen.fill(box(x1 - w - 62, y - 32, w + 80, 46, 3), skin.NOW.under and '#0b0c10' or skin.NOW.ink, .50 * p if skin.NOW.under else .08 * p)
    pen.fill(box(x1 - w - 40, y - 14, 9, 9, 5), skin.NOW.hot, .95 * p)
    pen.text(s, x1, y, size, _ink('#e8dfcd'), 'mono', 500, 'end', 2, a=p)


def title(pen, s, sub, t, y=H * .52, size=168):
    """片名：宋体，一个字接一个字落定。底下要有这一期自己的主画面，不能只有一行字。"""
    n = len(s)
    step = min(size + 8, W * .78 / n)
    size = min(size, step - 6)
    if under := _under('#000000'):
        soft = rad((W / 2, y - size * .35), W * .51, [(0, under, .46), (.6, under, .20), (1, under, 0)], .42)
        pen.fill(box(0, 0, W, H), soft, clamp(t * 3))
    for i, ch in enumerate(s):
        p = clamp((t - .05 - i * .06) / .34)
        if p <= 0:
            continue
        cx = W / 2 + (i - (n - 1) / 2) * step
        with pen.at(cx, y - size * .35, sx=1.2 - .2 * out(p)):
            _shadowed(pen, text_path(ch, 0, size * .35, size, 'serif', 900), skin.NOW.ink, clamp(p * 1.4))
    p = out((t - .10 - n * .06) / .6)
    if p > 0:
        long = text_width(sub, 40, 'mono', 700) + 12 * len(sub)
        if under := _under('#0d0a08'):
            pen.fill(oval(W / 2, y + 92, long * .72, 62), under, .50 * p, blur=34)                # 小字底下垫一层软的暗，什么底色上都读得出来
        pen.fill(box(W / 2 - 300 * p, y + 46, 600 * p, 3), skin.NOW.ink, .9)
        _shadowed(pen, text_path(sub, W / 2, y + 108, 40, 'mono', 700, spacing=18 - 8 * p), skin.NOW.ink, clamp(p))


def headline(pen, lines, x, y, size=200, hot='', anchor='start', gap=1.14):
    """封面上的大字：一两行，最粗的黑体，一处暖金。(x, y) 是第一行的左下角，anchor='middle' 就是居中。写在 st.words 里。"""
    for i, s in enumerate(lines):
        base, w = y + i * size * gap, text_width(s, size, spacing=4)
        left = x - (w / 2 if anchor == 'middle' else 0)
        if under := _under('#000000'):
            pen.fill(oval(left + w / 2, base - size * .34, w * .62, size * .95), under, .42, blur=size * .30)
        a, b, c = s.partition(hot) if hot and hot in s else (s, '', '')
        for piece, color in ((a, skin.NOW.ink), (b, skin.NOW.hot), (c, skin.NOW.ink)):
            if piece:
                _shadowed(pen, text_path(piece, left, base, size, anchor='start', spacing=4), color, 1)
                left += text_width(piece, size, spacing=4) + 4


def quote(pen, s, who, t):
    """金句：宋体，底下一行出处。只放有出处的原话。"""
    p = out(clamp((t - .1) / .34))
    size = next((q for q in (108, 92, 76, 62) if text_width(s, q, 'serif', 900, 3) < W * .81), 54)
    _floor(pen, p)
    y = BASE - 36 + (1 - p) * 14
    x = W / 2 - text_width(s, size, 'serif', 900, 3) / 2
    _shadowed(pen, text_path('“', x - 14, y + 18, size * 1.6, 'serif', 900, 'end'), skin.NOW.hot, p)
    _shadowed(pen, text_path(s, W / 2, y, size, 'serif', 900, spacing=3), _ink('#fbf3e4'), p)
    q = smooth(t, .5, .95)
    pen.fill(box(W / 2 - 60 * q, BASE + 4, 120 * q, 3), skin.NOW.hot, .9)
    pen.text(who, W / 2, BASE + 58, 30, _ink('#ece4d4'), 'mono', 600, spacing=3, a=q)
