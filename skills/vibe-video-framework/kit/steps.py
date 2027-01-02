"""做到哪一步了，下一步做什么。片子文件夹里有什么、哪样比哪样新，一看就知道。

    python3 make.py next

隔了几天再打开、对话太长前面的忘了、换了一个 AI 接着做，都先跑它。一路照它做到成片，中间不用停下来等用户；他另有打算，就按他的来。
"""
import importlib
import re

from . import level, render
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
        return 'facts.md 还空着', '定题、查证：每个数字、年份、原话都找到出处，记进 facts.md，顶上写五六句话，这个故事怎么讲。用户不在，就自己定', '', ['story']
    film, shots = importlib.import_module('film').FILM, importlib.import_module('shots')
    if film.title == '片名' or any(r.text == '第一句，十来个字最好读' for r in film.rows):
        return 'film.py 还是空模板', '先定一样管全片的东西、两个颜色，再一句一行排进 film.py，一句一个画面，三秒上下；每行的 plan= 写清楚画什么、什么在动', 'time', ['ideas', 'timing']
    long = [str(i + 1) for i, r in enumerate(film.rows) if r.kind == 'line' and not fits(r.text)]
    if long:
        return f'第 {"、".join(long)} 句一行放不下', '把这几句改短，或者在中间加个逗号', 'time', ['timing']
    bare = [r.text for r in film.rows if r.kind == 'line' and len(r.plan) < 12]
    if len(bare) > len(film.rows) * .3:
        return f'有 {len(bare)} 句还没想好画面', '给每一句写 plan=：画什么，凭什么只有这个故事有，什么在动。换到别人的故事里也成立的，重想。先想的是：' + '、'.join(f'“{w}”' for w in bare[:3]), 'time', ['ideas']
    lost, names = render.missing(film, shots), dict.fromkeys(s[0] for s in film.shots)
    own = film.skin.look.done                                # 写了 skin=，用的是自己的画风
    draw = ['ideas', 'picture', 'people-and-hands'] + ['style'] * own
    if len(lost) == len(names):
        first = ('挑最要紧的那一镜画一张样张给用户看，再画别的' if own else
                 '先画最要紧的那一镜，拿搭景件把地方、人群拼出来，再画这个故事才有的那一样')
        return '小节表排好了，画面还没画', f'照 style.md 那张卡，{first}。镜头有：{"、".join(names)}', f'still {lost[0]} 1', draw
    if lost:
        return f'{len(names)} 个镜头画好了 {len(names) - len(lost)} 个，还差：{"、".join(lost)}', \
            '接着画下一镜，照 style.md 那张卡，画完看一张大图；每画完三四镜拼起来看一遍', f'still {lost[0]} 1', draw
    code = (here / 'shots.py').read_text(encoding='utf-8')
    if '占位的杯子' in code:
        return 'shots.py 里那只占位的杯子还在', '把 thing 换成这个故事里的那样东西，模板那几镜换成自己的，用不上的删掉', f'still {next(iter(names))} 1', draw
    drawn = max(_new(p) for p in here.glob('*.py') if p.name not in ('make.py', 'score.py', 'film.py'))
    heard = max(_new(here / 'score.py'), _new(here / 'film.py'))
    done = _new(out / 'film.mp4')
    if 0 < done < heard or 0 < done < drawn and render.undrawn(film, shots):
        return '出过整片以后又改了', '只重画改过的镜头，出一版新的', 'all', ['finish']
    fresh = _new(out / 'film_half.mp4') > max(drawn, heard)                                 # 半尺寸的整片就是照现在的画法出的，不用再拼总览
    if not done and not fresh and _new(out / 'sheet.jpg') < drawn:
        return '每一镜都画好了', '拼起来看一遍：哪一镜掉队、哪里穿帮', 'sheet', ['ideas']
    known, good, turn, weak = level.state(out)
    if not done and known and not good and turn < 3 and not fresh:
        return f'总览拼了 {turn} 遍，还不够看', f'重画最弱的几镜：{"、".join(weak)}。换一个只有这个故事才有的点子，让画面动起来，别只是加东西。改完再拼一次，来回两三遍', 'sheet', ['ideas', 'picture']
    score = (here / 'score.py').read_text(encoding='utf-8') if (here / 'score.py').exists() else ''
    if '占位的曲子' in score:
        return '画面齐了，score.py 还是空模板', '挑曲子的情绪、高潮放在哪一小节（tune），再配音效：谁动谁响，对准动的那一格', 'sound', ['sound']
    if not done and _new(out / 'sound.wav') < heard:
        return '画面齐了，声音还没出' if not (out / 'sound.wav').exists() else '小节表或者 score.py 改过，声音是旧的', '出配乐和音效', 'sound', ['sound']
    if not done and _new(out / 'film_half.mp4') < max(drawn, heard):
        return '画面和声音都有了', '先出一版半尺寸的，快', 'all --half', ['finish']
    if not done and _new(out / 'checked.txt') < _new(out / 'film_half.mp4'):
        return '半尺寸的整片出来了，在 out/film_half.mp4', '先拿它查一遍，自己从头到尾看一遍，该改的现在改', 'check', ['finish']
    if not done:
        return '半尺寸的查过了，没有要改的' if '有 0 处要改' in (out / 'checked.txt').read_text(encoding='utf-8') else '半尺寸的查过了，有要改的，在 out/checked.txt', '改完的话，出正式尺寸的；用户说半尺寸就够，直接去做封面（make.py cover），就能交了', 'all', ['finish']
    if _new(out / 'checked.txt') < done:
        return '整片出来了，在 out/film.mp4', '交片之前查一遍，再一刀一刀自己看', 'check', ['finish']
    if '有 0 处要改' not in (out / 'checked.txt').read_text(encoding='utf-8'):
        return '查出来有要改的，在 out/checked.txt', '改掉，重新出片，再查一遍', 'all', ['finish']
    if _new(out / 'cover.jpg') < _new(here / 'shots.py') or "['封面', '大字']" in (here / 'shots.py').read_text(encoding='utf-8'):
        return '片子查过了，封面还没定', '在 shots.py 里写 shot_cover，挑全片最好看的那一镜，配四到八个大字', 'cover', ['finish']
    return '都做完了', 'out/film.mp4、out/cover.jpg、三个标题、facts.md 一起交给用户，说清楚哪几处是示意，问他想改哪里', '', ['finish']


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
