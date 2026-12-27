"""出图、出声音、出片子。不带参数跑一次，会列出能做什么。"""
import pathlib
import sys

here = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(here), *(str(p) for p in here.parents if (p / 'kit' / 'draw.py').exists())]
for out in (sys.stdout, sys.stderr):                                             # Windows 的窗口默认不是 UTF-8，中文会打不出来
    if hasattr(out, 'reconfigure'):
        out.reconfigure(encoding='utf-8', errors='replace')

if __name__ == '__main__':
    try:
        from kit.render import main
    except ModuleNotFoundError as e:
        if e.name not in ('skia', 'cv2', 'numpy'):
            raise
        sys.exit(f'少装了一个库：{e.name}。先跑技能文件夹里的 scripts/doctor.py --install')
    main()
