"""出图、出声音、出片子。不带参数跑一次，会列出能做什么。"""
import pathlib
import sys

here = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(here), *(str(p) for p in here.parents if (p / 'kit' / 'draw.py').exists())]

from kit.render import main

if __name__ == '__main__':
    main()
