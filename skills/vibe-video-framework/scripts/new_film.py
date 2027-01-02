"""建一部新片子：把空模板、工具箱和说明放进一个新文件夹。以后只靠这个文件夹就能接着做，换一个 AI 也行。

    python3 new_film.py 我的片子               横屏 1920×1080
    python3 new_film.py 我的片子 --portrait    竖屏 1080×1920
    python3 new_film.py 样片 --example         把样片《没人选过的键盘》整个拷出来，改着玩。--example two_noons 是另一部
"""
import argparse
import os
import pathlib
import shutil
import sys

for out in (sys.stdout, sys.stderr):                                             # Windows 的窗口默认不是 UTF-8，中文会打不出来
    if hasattr(out, 'reconfigure'):
        out.reconfigure(encoding='utf-8', errors='replace')
HERE = pathlib.Path(__file__).resolve().parent.parent
PY = 'py' if os.name == 'nt' else 'python3'


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('folder', help='片子放在哪个文件夹')
    a.add_argument('--portrait', action='store_true', help='竖屏 1080×1920')
    a.add_argument('--example', nargs='?', const='keyboard', choices=('keyboard', 'two_noons'), help='从样片开始')
    a = a.parse_args()
    to = pathlib.Path(a.folder).expanduser().resolve()
    if to.exists() and any(to.iterdir()):
        raise SystemExit(f'{to} 里已经有东西了，换个名字。')
    if a.example and a.portrait:
        raise SystemExit('样片是照横屏摆的。竖屏从空模板开始：去掉 --example。')
    skip = shutil.ignore_patterns('__pycache__', 'out', '*.pyc')
    shutil.copytree(HERE / (f'examples/{a.example}' if a.example else 'template'), to, dirs_exist_ok=True, ignore=skip)
    shutil.copytree(HERE / 'kit', to / 'kit', ignore=skip)
    for note in ('AGENTS.md', 'GEMINI.md', 'style.md'):                          # Gemini CLI 只认中间那个，里头就一行，指到前一个
        shutil.copy(HERE / 'template' / note, to)
    for part in ('SKILL.md', 'references', 'examples', 'scripts/doctor.py'):     # 说明照原来的位置放，里头的链接都还对得上
        whole = (HERE / part).is_dir()
        (to / 'guide' / part).parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(HERE / part, to / 'guide' / part, ignore=skip) if whole else shutil.copy(HERE / part, to / 'guide' / part)
    if a.portrait:
        p = to / 'kit' / 'draw.py'
        s = p.read_text(encoding='utf-8')
        size = 'W, H = 1920, 1080'
        assert size in s, 'kit/draw.py 里没有找到画面尺寸'
        p.write_text(s.replace(size, 'W, H = 1080, 1920', 1), encoding='utf-8')
    print(f'''建好了：{to}

  facts.md   每一句话的出处
  film.py    小节表：第几小节、哪个镜头、哪句字幕
  shots.py   镜头
  style.md   画风卡，每一镜都照它画。现在填的是我们的，有自己的画风就换掉
  score.py   配乐和音效
  kit/       工具箱，是这部片子自己的一份，随便改
  guide/     说明和样片，照着做的
  AGENTS.md  给接手的 AI 看的，用户定过的事也记在里面

接下来：
  cd "{to}"
  {PY} make.py next      做到哪了、下一步做什么
  {PY} make.py           列出所有命令''')


if __name__ == '__main__':
    main()
