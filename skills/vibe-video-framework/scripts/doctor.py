"""查一查这台电脑能不能跑：Python、要装的库、ffmpeg、中文字体、几个核。

    python3 doctor.py            只查
    python3 doctor.py --install  缺的 Python 库顺手装上
"""
import importlib.metadata as meta
import os
import shutil
import subprocess
import sys
import sysconfig
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
NEED = {'skia-python': '138', 'numpy': '1.24', 'opencv-python-headless': '4.8'}


def newer(a, b):
    n = lambda v: [int(''.join(c for c in p if c.isdigit()) or 0) for p in v.split('.')[:3]]
    return n(a) >= n(b)


def main():
    bad = []

    def say(ok, text, fix=''):
        print(('  好  ' if ok else '  缺  ') + text + ('' if ok or not fix else f'\n        {fix}'))
        if not ok:
            bad.append(text)

    say(sys.version_info >= (3, 10), f'Python {sys.version.split()[0]}', '要 3.10 以上')
    lack = []
    for name, least in NEED.items():
        have = next((v for n in ([name, 'opencv-python'] if 'opencv' in name else [name]) if (v := version(n))), None)
        if not have or not newer(have, least):
            lack.append(f'{name}>={least}')
        say(bool(have) and newer(have, least), f'{name} {have or ""}', f'pip install "{name}>={least}"')
    if lack and '--install' in sys.argv:
        if sys.prefix == sys.base_prefix and Path(sysconfig.get_path('stdlib'), 'EXTERNALLY-MANAGED').exists():
            print('这个 Python 归系统管，不让直接装库。先建一个单独的环境，以后都用它：\n'
                  '  python3 -m venv ~/film-env && source ~/film-env/bin/activate\n然后再跑一次这个脚本。')
            return 1
        subprocess.run([sys.executable, '-m', 'pip', 'install', *lack], check=True)
        print('装好了，再跑一次这个脚本。')
        return 1
    for tool in ('ffmpeg', 'ffprobe'):
        say(bool(shutil.which(tool)), tool, 'Mac：brew install ffmpeg；Ubuntu：apt install ffmpeg；Windows：winget install ffmpeg')
    if shutil.which('ffmpeg'):
        codecs = subprocess.run(['ffmpeg', '-hide_banner', '-encoders'], capture_output=True, text=True).stdout
        say('libx264' in codecs, 'ffmpeg 里的 libx264', '这个 ffmpeg 压不了 H.264，换一个完整版')
    if not lack:
        try:
            from kit.draw import font_name
        except ImportError as e:
            say(False, f'skia 载入不了（{e}）', 'Ubuntu：apt install libegl1 libgl1 libfontconfig1')
        else:
            for kind, cn in (('sans', '黑体'), ('serif', '宋体')):
                found = font_name(kind)
                say(bool(found), f'中文{cn} {found or ""}', 'Ubuntu：apt install fonts-noto-cjk；别的系统装思源黑体、思源宋体')
    n = os.cpu_count() or 1
    print(f'  {n} 个核。样片那样的画面，正式尺寸一格一秒上下，一分钟的片子大约要渲 {max(1, round(1800 * 1.05 / n / 60))} 分钟，半尺寸快一半')
    print('都齐了。' if not bad else f'还差 {len(bad)} 样。')
    return 1 if bad else 0


def version(name):
    try:
        return meta.version(name)
    except meta.PackageNotFoundError:
        return None


if __name__ == '__main__':
    sys.exit(main())
