"""一部片子的样子：字是什么颜色、字底下垫不垫、过不过后期、一秒换几张画。

我们的画风，就是下面写着的这些数。用户有自己的画风，在 film.py 里给一套，每一镜都跟着变：

    from kit.film import PLAIN, Film, Row, Skin
    FILM = Film('片名', bpm=120, skin=Skin(ink='#26221d', hot='#d8402c', under='', shadow=0, look=PLAIN, pure=True), rows=[…])

画面怎么画，由你在 shots.py 里写；这里只管全片都一样的那几件。
"""
from dataclasses import dataclass

from . import draw
from .post import LAMP, PLAIN, Look


@dataclass(frozen=True)
class Skin:
    """全片的样子，写在 Film(…, skin=Skin(…)) 里。

    ink, hot  字的颜色；要紧的那几个字的颜色，跟主角身上那个颜色用同一个最好
    under     字底下垫一道渐变，垫什么颜色。不垫写 ''
    shadow    字的影子多重，0 是没有。深色的字，影子是一圈白边
    look      镜头没写 look= 的，用哪一套后期。PLAIN 是什么都不加，画成什么样就是什么样
    hold      一张画停几格，一秒三十格。连着动写 1；剪纸、定格写 2；像素写 3
    pure      颜色照你写的色号，一点不改。不写，发紫的暗部会往石板蓝和棕里挪
    """
    ink: str = '#f6f2ea'
    hot: str = '#ffbd5c'
    under: str = '#060a12'
    shadow: float = .85
    look: Look = LAMP
    hold: int = 1
    pure: bool = False


NOW = Skin()                   # 正在做的这部片子用的那一套


def wear(skin):
    """换上这一套。Film(…, skin=…) 会自己叫。"""
    global NOW
    NOW = skin or Skin()
    draw.keep_colors(NOW.pure)
    return NOW
