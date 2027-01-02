"""画面工具箱。镜头文件里写 from kit import * 就全有了。"""
import math
import sys as _sys

import numpy as np

from .draw import *
from .light import *
from .post import DAY, LAMP, NIGHT, PAPER, PLAIN, Look
from .skin import Skin
from .stage import *
from .solid import *
from .hand import *
from .figure import *
from .text import *
from .scene import *

for _out in (_sys.stdout, _sys.stderr):                      # 不是中文的 Windows，命令行一印中文就停；不经过 make.py、直接跑一个脚本时也一样
    if hasattr(_out, 'reconfigure'):
        _out.reconfigure(encoding='utf-8', errors='replace')
