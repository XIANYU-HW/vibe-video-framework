"""两样小东西：ffmpeg 在哪，写错了怎么说。

压片子、读曲子、量响度都靠 ffmpeg。装库的时候 imageio-ffmpeg 会带一份来，不用另外装；没有它，就用电脑里自己装的那份。
想指定用哪一份，设环境变量 IMAGEIO_FFMPEG_EXE。
"""
import functools
import os
import shutil
import sys

PY = 'py' if os.name == 'nt' else 'python3'                                     # Windows 上没有 python3 这个命令


class Mistake(ValueError):
    """小节表、镜头里写错了一处。make.py 接住它，只打印这一句话，不吐一屏报错。"""


@functools.lru_cache(None)
def ffmpeg():
    """ffmpeg 的位置。找不到就停下来，说怎么装。"""
    try:
        from imageio_ffmpeg import get_ffmpeg_exe
        return get_ffmpeg_exe()
    except (ImportError, RuntimeError):
        got = os.environ.get('IMAGEIO_FFMPEG_EXE') or shutil.which('ffmpeg')
    if not got:
        sys.exit(f'没有 ffmpeg。跑这一句就有了："{sys.executable}" -m pip install imageio-ffmpeg')
    return got
