"""工具箱里有什么、每样怎么写。直接从代码里取，不会和代码对不上。

    python3 make.py kit              一组一行，只有名字
    python3 make.py kit Hand         一样东西怎么写、能做什么
    python3 make.py kit light 门     写组名是整组；写别的，名字和说明里带它的都列出来

不用先把几千行的工具箱读完。要细看怎么算的，再去读那一个文件。
"""
import difflib
import importlib
import inspect
import re

GROUPS = {'film': '小节表', 'scene': '搭景件：屋子和街、城、人群、满天飞的、屏幕、招牌，先用它们搭场面', 'stage': '布景、镜头怎么走', 'draw': '画笔、形状、颜色、快慢', 'light': '光', 'post': '影调', 'skin': '全片的样子：字什么颜色、过不过后期、一张画停几格', 'hand': '手', 'figure': '人',
          'text': '字', 'solid': '自己捏立体的东西', 'tune': '自己会编的曲子，score.py 里用', 'sound': '音效，自己写配乐，score.py 里用'}
MORE = {                                                      # 代码里没写说明的几样
    'Row': '一句一行：从第几小节到第几小节、哪个镜头、哪句字幕、哪几个字变色、右上角的小牌、画面里有什么',
    'Film': '整部片子：片名、一分钟几拍、上面那些行、快慢',
    'Stage': '一个镜头。先画的在后面。cam 是镜头怎么走，用 push、pull、move；look 是影调',
    'Pen': '画笔。镜头里 lambda pen: … 拿到的就是它。mode 写 Screen 是加光，Multiply 是压暗',
    'Pen.fill': '填一个形状。color 可以是颜色，也可以是 lin(…)、rad(…)', 'Pen.line': '描一条线',
    'Pen.brush': '有笔锋的一笔。points 是经过的点；ends 是两头各剩几成粗：(0, 0) 两头都尖，(1, 1) 一样粗，(1, 0) 收成一个尖', 'Pen.text': '写字', 'Pen.clip': '只在这个形状里面画：with pen.clip(形状): …',
    'Look.but': '照着它小改几样：LAMP.but(bloom=.24)', 'pull': '和 push 反过来，往后退', 'mix': '两个颜色之间', 'dim': '一个颜色压暗到几成',
    'curve': '过每个点的弯线，不闭合', 'poly': '直边的形状', 'oval': '椭圆', 'box': '方的，r 是圆角', 'text_width': '一行字多宽',
    'Stage.frame': '画好了，变成一张图。渲染的时候自己会叫', 'Person.build': '摆好姿势以后算成立体的。draw、image 自己会叫',
    'Person.paste': '把 image 存好的图贴上去，(x, y) 是脚底', 'Relief.where': '这几组占了哪些像素', 'finish': '过后期。渲染的时候自己会叫',
    'Hand.back': '先画：手在东西后面的那一半', 'Hand.front': '后画：压在东西前面的手指', 'Hand.draw': '手里没有东西的时候，一次画完',
    'Solid': '一样立体的东西：用 tube、ball 一段段接起来，render 出来', 'Solid.tube': '一根粗细会变的管子', 'Solid.ball': '一个球',
    'Ball': '圆的：球、苹果、灯泡、门把手', 'Mix': '一条声音：往里放一下一下的声音，在第几秒、多大', 'bass': '低音', 'wear': '换上一套样子。Film(…, skin=…) 会自己叫', 'noise': '噪声，风和水从它做起'}


def _kit():
    return importlib.import_module(__package__)


def _named(value):
    """默认值要是工具箱里有名字的，就写名字：hand=REST，比一长串数好认。"""
    for n, v in vars(_kit()).items():
        if n.isupper() and v is value and not isinstance(v, (int, float, str)):
            return n
    s = repr(value)
    return s if len(s) < 22 else '…'


def call(f, name=''):
    """一样东西怎么写：参数，和不写时候的值。"""
    said = []
    for p in inspect.signature(f).parameters.values():
        if p.name != 'self':
            star = {p.VAR_POSITIONAL: '*', p.VAR_KEYWORD: '**'}.get(p.kind, '')
            said.append(star + p.name + ('' if p.default is p.empty else f'={_named(p.default)}'))
    return f'{name or f.__name__}({", ".join(said)})'


def _says(o, name):
    doc = '' if o.__doc__ and o.__doc__.startswith(name + '(') else inspect.getdoc(o) or ''      # dataclass 自己配的那句不算
    return MORE.get(name) or doc


def _things(group):
    """这一组里的函数和类，照代码里的先后。"""
    m = importlib.import_module(f'{__package__}.{group}')
    own = [(n, o) for n, o in vars(m).items() if callable(o) and not n.startswith('_') and getattr(o, '__module__', '') == m.__name__]
    return sorted(own, key=lambda x: inspect.getsourcelines(x[1])[1])


def _doings(cls):
    return [(n, getattr(cls, n)) for n in vars(cls) if not n.startswith('_') and inspect.isroutine(getattr(cls, n))]


def _ready(group):
    """现成的：手势、影调。"""
    m = importlib.import_module(f'{__package__}.{group}')
    if group == 'hand':
        return [n for n, v in vars(m).items() if n.isupper() and isinstance(v, dict) and 'index' in v and 'splay' in v]
    return [n for n, v in vars(m).items() if group == 'post' and isinstance(v, m.Look)]


def _full(name, o):
    print(f'{call(o, name)}\n    ' + _says(o, name).replace('\n', '\n    '))
    for n, f in _doings(o) if inspect.isclass(o) else []:
        print(f'  .{call(f, n)}\n      {_says(f, f"{name}.{n}").splitlines()[0]}' if _says(f, f'{name}.{n}') else f'  .{call(f, n)}')


def show(words=()):
    if not words:
        for g, what in GROUPS.items():
            names = [n + (f'（{" ".join("." + d for d, _ in _doings(o))}）' if inspect.isclass(o) and _doings(o) else '') for n, o in _things(g)]
            print(f'{g}  {what}：{" ".join(names)}' + (f'。现成的：{" ".join(_ready(g))}' if _ready(g) else ''))
        print('\n后面写一个名字，看它怎么写：make.py kit Hand。写组名看整组：make.py kit light。例子都在样片的 shots.py 里')
        return
    every = [(g, n, o) for g in GROUPS for n, o in _things(g)]
    for w in words:
        hit = [(n, o) for _, n, o in every if n.lower() == w.lower()]
        ready = next((g for g in GROUPS if w.upper() in _ready(g)), '')
        if hit:
            _full(*hit[0])
        if w.upper() == 'PLAIN':
            print('PLAIN：什么后期都不加，画成什么样就是什么样。自己的画风用它：Film(…, skin=Skin(look=PLAIN, …))')
        elif ready:
            print(f'{w.upper()}：现成的一套{"手势，Hand、reach、touch 都能用" if ready == "hand" else "影调，Stage(look=…)"}。'
                  + ('要不一样的，用 pose(…) 自己写，或者 grip(…) 照东西算' if ready == 'hand' else f'要改一点：{w.upper()}.but(bloom=.24)'))
        if hit or ready:
            continue
        if w.lower() in ('scene', 'tune'):
            print(inspect.getdoc(importlib.import_module(f'{__package__}.{w.lower()}')) + '\n')
        found = [(n, o) for g, n, o in every if g == w.lower() or w.lower() in n.lower() or w in _says(o, n)]
        for n, o in found:
            print(f'{call(o, n)}\n    {_says(o, n).splitlines()[0] if _says(o, n) else ""}'.rstrip())
        if w.lower() in GROUPS and _ready(w.lower()):
            print(f'现成的：{" ".join(_ready(w.lower()))}')
        if not found:
            print(f'工具箱里没有“{w}”。' + (f'像的有：{"、".join(_like(w))}' if _like(w) else '不带词跑一次，看都有什么'))


def _like(name, inside=None):
    names = [n for g in GROUPS for n, _ in _things(g)] if inside is None else inside
    return difflib.get_close_matches(name, names, 3, .55)


def right_way(e):
    """片子的代码叫错了工具箱里的东西：对的写法是什么。看不出来就返回空的。"""
    said, every = str(e), {n: o for g in GROUPS for n, o in _things(g)}
    if isinstance(e, TypeError) and (m := re.match(r'(\w+)(?:\.(\w+))?\(\) (?:got|missing|takes)', said)):
        o, part = every.get(m[1]), m[2] if m[2] != '__init__' else None
        if o and (not part or hasattr(o, part)):
            return '对的写法：' + (call(getattr(o, part), f'{m[1]}.{part}') if part else call(o, m[1]))
    if isinstance(e, NameError) and (m := re.match(r"name '(\w+)' is not defined", said)):
        return f'工具箱里没有 {m[1]}' + (f'，像的有：{"、".join(_like(m[1]))}' if _like(m[1]) else '')
    if isinstance(e, AttributeError) and (m := re.match(r"'(\w+)' object has no attribute '(\w+)'", said)) and m[1] in every:
        return f'{m[1]} 能做的：' + '、'.join(n for n, _ in _doings(every[m[1]]))
    return ''
