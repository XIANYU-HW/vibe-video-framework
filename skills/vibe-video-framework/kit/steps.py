"""做到哪一步了，下一步做什么。片子文件夹里有什么、哪样比哪样新，一看就知道。

    python3 make.py next

隔了几天再打开、对话太长前面的忘了、换了一个 AI 接着做，都先跑它。它只是照顺序提一句，你和用户另有打算，就按你们的来。
"""
import importlib
import re

from . import render
from .text import fits
from .tools import PY


def _new(path):
    """这个文件是什么时候改的。没有就是 0。"""
    return path.stat().st_mtime if path.exists() else 0


def _checked(facts):
    """facts.md 填过没有：表里有一行写了字，或者正文里有了数字。"""
    said = facts.read_text(encoding='utf-8') if facts.exists() else ''
    rows = [[c for c in line.strip().strip('|').split('|') if c.strip(' -:')] for line in said.splitlines() if line.startswith('|')]
    return any(len(r) >= 2 for r in rows[1:]) or bool(re.search(r'\d', said))


def _pages():
    """说明在哪。新建的片子自己带着一份，在 guide/ 里；样片在技能文件夹里，往上两层。"""
    for p in (render.HERE / 'guide', *render.HERE.parents):
        if (p / 'references' / 'story.md').exists():
            return p
    return None


def todo():
    """(做到哪了, 接下来做什么, 跑哪条命令, 读哪几页)。"""
    here, out = render.HERE, render.OUT
    if not _checked(here / 'facts.md'):
        return 'facts.md 还空着', '定题、查证：每个数字、年份、原话都找到出处，记进 facts.md。然后用五六句话把故事讲给用户听，他点头再往下', '', ['story']
    film, shots = importlib.import_module('film').FILM, importlib.import_module('shots')
    if film.title == '片名' or any(r.text == '第一句，十来个字最好读' for r in film.rows):
        return 'film.py 还是空模板', '用户点头的讲法，一句一行排进 film.py，改到每一句都放得下、来得及读', 'time', ['story', 'timing']
    long = [str(i + 1) for i, r in enumerate(film.rows) if r.kind == 'line' and not fits(r.text)]
    if long:
        return f'第 {"、".join(long)} 句一行放不下', '把这几句改短，或者在中间加个逗号', 'time', ['timing']
    lost, names = render.missing(film, shots), dict.fromkeys(s[0] for s in film.shots)
    own = film.skin.look.done                                # 写了 skin=，用的是自己的画风
    draw = ['picture', 'people-and-hands'] + ['style'] * own
    if lost and _new(out / 'board.mp4') < _new(here / 'film.py'):
        return '小节表排好了，故事小样还没出' if not (out / 'board.mp4').exists() else '小节表改过，故事小样是旧的', \
            '出一版故事小样，把 out/board.mp4 发给用户，问他话顺不顺、快慢合不合适', 'board', ['timing']
    if len(lost) == len(names):
        first = ('挑最要紧的那一镜画一张样张，用户点头再画别的' if own else
                 '先画三镜：最要紧的（只有这个故事里才有的那一刻，画复杂一点）、有人有手的、最安静的，出三张大图给他看')
        return '故事小样出来了，画面还没画', f'用户看过小样，就照 style.md 那张卡，{first}。镜头有：{"、".join(names)}', f'still {lost[0]} 1', draw
    if lost:
        return f'{len(names)} 个镜头画好了 {len(names) - len(lost)} 个，还差：{"、".join(lost)}', \
            '接着画下一镜，照 style.md 那张卡，画完看一张大图；每画完三四镜拼起来看一遍', f'still {lost[0]} 1', draw
    drawn = max(_new(p) for p in here.glob('*.py') if p.name not in ('make.py', 'score.py', 'film.py'))
    heard = max(_new(here / 'score.py'), _new(here / 'film.py'))
    done = _new(out / 'film.mp4')
    if 0 < done < heard or 0 < done < drawn and render.undrawn(film, shots):
        return '出过整片以后又改了', '只重画改过的镜头，出一版新的', 'all', ['finish']
    if not done and _new(out / 'sheet.jpg') < drawn:
        return '每一镜都画好了', '拼起来看一遍：哪一镜掉队、哪里穿帮，先改好', 'sheet', ['picture']
    score = (here / 'score.py').read_text(encoding='utf-8') if (here / 'score.py').exists() else ''
    if '杯子放下' in score and '门推开' in score:
        return '画面齐了，score.py 还是空模板', '写配乐和音效：谁动谁响，对准动的那一格', 'sound', ['sound']
    if not done and _new(out / 'sound.wav') < heard:
        return '画面齐了，声音还没出' if not (out / 'sound.wav').exists() else '小节表或者 score.py 改过，声音是旧的', '出配乐和音效', 'sound', ['sound']
    if not done and _new(out / 'film_half.mp4') < max(drawn, heard):
        return '画面和声音都有了', '出粗剪，半尺寸，把 out/film_half.mp4 发给用户看', 'all --half', ['finish']
    if not done:
        return '粗剪出来了，在 out/film_half.mp4', '用户看过、没有要改的了，就出正式尺寸的', 'all', ['finish']
    if _new(out / 'checked.txt') < done:
        return '整片出来了，在 out/film.mp4', '交片之前查一遍，再一刀一刀自己看', 'check', ['finish']
    if '有 0 处要改' not in (out / 'checked.txt').read_text(encoding='utf-8'):
        return '查出来有要改的，在 out/checked.txt', '改掉，重新出片，再查一遍', 'all', ['finish']
    if _new(out / 'cover.jpg') < _new(here / 'shots.py') or "['封面', '大字']" in (here / 'shots.py').read_text(encoding='utf-8'):
        return '片子查过了，封面还没定', '在 shots.py 里写 shot_cover，出两三张不一样的让用户挑', 'cover', ['finish']
    return '都做完了', 'out/film.mp4、out/cover.jpg、三个标题、facts.md 一起交给用户，请他从头到尾看一遍', '', ['finish']


def _run(command):
    return f'{PY} make.py {command}' if command else ''


def show():
    where, do, command, pages = todo()
    print(f'做到这里：{where}。\n接下来：{do}。')
    if command:
        print(f'  命令：{_run(command)}')
    home = _pages()
    if home:
        print('  读：' + '、'.join((home / 'references' / f'{p}.md').as_posix() for p in pages) + '（做到这一步才要读）')
    notes = render.HERE / 'AGENTS.md'
    if notes.exists() and '## 定过的事' in (said := notes.read_text(encoding='utf-8')):
        kept = [line for line in said.split('## 定过的事', 1)[1].splitlines() if line.startswith('- ') and '还没有' not in line]
        if kept:
            print('用户定过的：\n  ' + '\n  '.join(kept))


def hint():
    """每条命令跑完，最后带一句。看不出来就不说。"""
    try:
        where, do, command, _ = todo()
    except Exception:
        return
    print(f'照顺序，下一步：{do}' + (f'（{_run(command)}）' if command else ''))
