"""出图、出声音、出片子。不带参数跑一次，会列出能做什么。从哪个文件夹跑都行。"""
import os
import pathlib
import subprocess
import sys

here = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(here), *(str(p) for p in here.parents if (p / 'kit' / 'draw.py').exists())]
for out in (sys.stdout, sys.stderr):                                             # Windows 的窗口默认不是 UTF-8，中文会打不出来
    if hasattr(out, 'reconfigure'):
        out.reconfigure(encoding='utf-8', errors='replace', line_buffering=True)

if __name__ == '__main__':
    sys.argv[1:] = [os.path.abspath(a) if i and sys.argv[1] == 'song' and os.path.isfile(a) else a for i, a in enumerate(sys.argv[1:])]
    os.chdir(here)                                                               # 有的工具每条命令都从项目的最外层开始跑
    try:
        from kit.render import main
    except ModuleNotFoundError as e:
        if e.name not in ('skia', 'cv2', 'numpy'):
            raise
        env = pathlib.Path.home() / 'film-env'                                   # 系统不让直接装库的时候，doctor.py 装在这里
        ours = env / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python3')
        if ours.exists() and pathlib.Path(sys.prefix) != env:
            sys.exit(subprocess.run([str(ours), __file__, *sys.argv[1:]]).returncode)
        doctor = next((p for p in (here / 'guide', *here.parents) if (p / 'scripts' / 'doctor.py').exists()), here) / 'scripts' / 'doctor.py'
        py = pathlib.Path(sys.executable).name.removesuffix('.exe')
        sys.exit(f'少装了一个库：{e.name}。跑这一句装上：{py} "{doctor}" --install')
    main()
