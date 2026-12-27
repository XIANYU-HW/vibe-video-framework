"""在这台机器上画样片的总览图和封面，缩小以后印在日志里，拿回来看字体和画面对不对。"""
import base64
import pathlib
import subprocess
import sys

import cv2

root = pathlib.Path('skills/vibe-video-framework').resolve()
py = sys.executable
subprocess.run([py, str(root / 'scripts' / 'new_film.py'), 'look', '--example'], check=True)
subprocess.run([py, 'make.py', 'sheet'], cwd='look', check=True)
subprocess.run([py, 'make.py', 'cover'], cwd='look', check=True)
subprocess.run([py, 'make.py', 'still', 'title', '2.4'], cwd='look', check=True)
subprocess.run([py, 'make.py', 'still', 'watch', '2.4'], cwd='look', check=True)
for p, w in (('look/out/sheet.jpg', 1800), ('look/out/cover.jpg', 960), ('look/out/still/title_2.4.jpg', 1280), ('look/out/still/watch_2.4.jpg', 1280)):
    im = cv2.imread(p)
    im = cv2.resize(im, (w, round(im.shape[0] * w / im.shape[1])), interpolation=cv2.INTER_AREA)
    b = base64.b64encode(cv2.imencode('.jpg', im, [cv2.IMWRITE_JPEG_QUALITY, 84])[1].tobytes()).decode()
    print(f'@@BEGIN {pathlib.Path(p).name} {len(b)}')
    for i in range(0, len(b), 4000):
        print('@@' + b[i:i + 4000])
    print('@@END', flush=True)
