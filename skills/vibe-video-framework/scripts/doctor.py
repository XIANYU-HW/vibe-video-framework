"""查一查这台电脑能不能跑：Python、要装的库、压片子的 ffmpeg、中文字体、几个核。

    python3 doctor.py            只查
    python3 doctor.py --install  缺的库顺手装上，ffmpeg 也在里头

有的 Python 归系统管，不让直接装库（Mac 上 Homebrew 的、新一点的 Ubuntu 的）。那就在 ~/film-env 单独建一个环境装进去，make.py 会自己去找它。
"""
import importlib.metadata as meta
import os
import shutil
import subprocess
import sys
import sysconfig
from pathlib import Path

for out in (sys.stdout, sys.stderr):                                             # Windows 的窗口默认不是 UTF-8，中文会打不出来
    if hasattr(out, 'reconfigure'):
        out.reconfigure(encoding='utf-8', errors='replace')
sys.path[:0] = [str(p) for p in Path(__file__).resolve().parents if (p / 'kit' / 'draw.py').exists()][:1]      # 工具箱在技能文件夹里，或者在片子里
NEED = {'skia-python': '138', 'numpy': '1.24', 'opencv-python-headless': '4.8', 'imageio-ffmpeg': '0.4'}
PIP = '-m pip install --only-binary :all:'                                       # 只要编译好的，不在这台电脑上从头编译
ENV = Path.home() / 'film-env'
OURS = ENV / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python3')         # 和 make.py 里写的是同一个地方


def locked():
    """这个 Python 不让直接装库。"""
    return sys.prefix == sys.base_prefix and Path(sysconfig.get_path('stdlib'), 'EXTERNALLY-MANAGED').exists()


def newer(a, b):
    n = lambda v: [int(''.join(c for c in p if c.isdigit()) or 0) for p in v.split('.')[:3]]
    return n(a) >= n(b)


def version(name):
    try:
        return meta.version(name)
    except meta.PackageNotFoundError:
        return None


def main():
    if locked() and OURS.exists():
        return subprocess.run([str(OURS), __file__, *sys.argv[1:]]).returncode
    bad, py = [], Path(sys.executable).name

    def say(ok, text, fix=''):
        print(('  好  ' if ok else '  缺  ') + text + ('' if ok or not fix else f'\n        {fix}'))
        if not ok:
            bad.append(text)

    say(sys.version_info >= (3, 10), f'Python {sys.version.split()[0]}', '要 3.10 以上，python.org 下载')
    lack = []
    for name, least in NEED.items():
        have = next((v for n in ([name, 'opencv-python', 'opencv-contrib-python'] if 'opencv' in name else [name]) if (v := version(n))), None)
        if name == 'imageio-ffmpeg' and not have and shutil.which('ffmpeg'):
            continue                                                             # 电脑里自己装了 ffmpeg，就用那份
        if not have or not newer(have, least):
            lack.append(f'{name}>={least}')
        say(bool(have) and newer(have, least), f'{name} {have or ""}', f'{py} {PIP} "{name}>={least}"')
    if lack and '--install' in sys.argv:
        if locked():
            print(f'这个 Python 归系统管，不让直接装库。单独建一个环境 {ENV}，装在那里，make.py 会自己用它。\n', flush=True)
            if subprocess.run([sys.executable, '-m', 'venv', str(ENV)]).returncode:
                print(f'没建成。Ubuntu 上先跑 sudo apt install python3-venv；{ENV} 要是早就在，先挪开；再来一次')
                return 1
            return subprocess.run([str(OURS), __file__, '--install']).returncode
        if subprocess.run([sys.executable, *PIP.split(), *lack]).returncode:
            print('没装上。有的 AI 工具默认不让联网、不让往外面写，请用户点一次允许，再跑一遍。'
                  f'国内网络慢就换个源：{py} {PIP} {" ".join(lack)} -i https://pypi.tuna.tsinghua.edu.cn/simple')
            return 1
        print('装好了，再查一遍：\n', flush=True)
        return subprocess.run([sys.executable, __file__]).returncode
    if not lack:
        try:
            from kit.draw import font_name
        except ImportError as e:
            say(False, f'skia 载入不了（{e}）', 'Ubuntu：sudo apt install libegl1 libgl1 libfontconfig1；'
                'Windows：装微软的 VC++ 运行库，https://aka.ms/vc14/vc_redist.x64.exe')
        else:
            rest(say, font_name)
    print('都齐了。' if not bad else f'还差 {len(bad)} 样，照上面说的补。Python 的库不用一个个装，后面加 --install 就行。')
    return 1 if bad else 0


def rest(say, font_name):
    """库都有了，再看字体、ffmpeg、能同时开几个。"""
    from kit.render import EACH, memory, workers
    from kit.tools import ffmpeg

    own = []
    for kind, cn in (('sans', '黑体'), ('serif', '宋体')):
        found = font_name(kind)
        say(bool(found), f'中文{cn} {found or ""}', 'Ubuntu：sudo apt install fonts-noto-cjk；别的系统装思源黑体、思源宋体（都免费）')
        if found and not found.startswith(('Noto', 'Source Han', '思源')):
            own.append(found)
    if own:
        print(f'  看  {"、".join(own)} 是系统自带的字体，能用；片子要拿去赚钱，最好装一套思源黑体、思源宋体（开源、能商用、不要钱），装上会自动先用')
    got = subprocess.run([ffmpeg(), '-hide_banner', '-encoders'], capture_output=True).stdout.decode('utf-8', 'replace')
    say('libx264' in got, f'压片子的 ffmpeg：{ffmpeg()}', f'这份压不了 H.264，换一份：{Path(sys.executable).name} -m pip install imageio-ffmpeg')
    n = workers()
    print(f'  {os.cpu_count()} 个核、{memory():.0f} GB 内存，渲染时会同时开 {n} 个进程。'
          f'样片那样的画面，一分钟的片子正式尺寸大约 {max(1, round(1800 * EACH / n / 60))} 分钟，半尺寸快一倍多')


if __name__ == '__main__':
    sys.exit(main())
