"""用现成的曲子：量它多快、第一拍在哪，看哪一段响哪一段静，再按小节剪。

    python3 make.py song 曲子.mp3                     量一遍，再出一段叠了滴答声的试听

    song = Song('曲子.mp3', bpm=104.12, first=.38)     # 把量出来的两个数写进 score.py，film.py 里也用这个 bpm
    m.play(song.cut((0, 8), (24, 40)), at=0)          # 第 0–8 小节，接着放第 24–40 小节
"""
import subprocess

import numpy as np

from .sound import SR, load, tick
from .tools import ffmpeg

RATE = 100                                                                     # 一秒看一百次
NAMES = 'C C# D Eb E F F# G Ab A Bb B'.split()


def _spectrum(x, n=2048):
    hop = SR // RATE
    w = np.hanning(n).astype(np.float32)
    x = np.pad(x, (n // 2, n // 2))
    return np.concatenate([np.abs(np.fft.rfft(np.stack([x[i * hop:i * hop + n] for i in range(k, min(k + 1000, (len(x) - n) // hop))]) * w))
                           for k in range(0, (len(x) - n) // hop, 1000)]).astype(np.float32)


def _onsets(x):
    """每一刻冒出来多少新的声音。返回整个的，和只有低音鼓那一段的。"""
    s = _spectrum(x)
    f = np.arange(s.shape[1]) * SR / 2048
    edge = np.geomspace(30, 12000, 28)
    band = np.log1p(np.stack([s[:, (f >= a) & (f < b)].sum(1) if ((f >= a) & (f < b)).any() else s[:, np.abs(f - a).argmin()]
                              for a, b in zip(edge, edge[1:])], 1))
    up = np.maximum(np.diff(band, axis=0, prepend=band[:1]), 0)
    flat = lambda e: np.maximum(e - np.convolve(e, np.ones(RATE) / RATE, 'same'), 0)
    every, kick = flat(up.sum(1)), flat(up[:, :7].sum(1))
    return every / (every.max() + 1e-9), kick / (kick.max() + 1e-9)


def _fold(on, bpm, bins):
    """整首歌折成一拍长。速度猜对了，新的声音就都堆在同一个地方。"""
    u = (np.arange(len(on)) * bpm / 60 / RATE % 1 * bins).astype(int)
    return np.bincount(u, on, bins) / np.maximum(np.bincount(u, minlength=bins), 1)


def tempo(path, low=70, high=165):
    """每分钟几拍、第一小节从第几秒开始。假定整首是一个速度：现场录音、中间变速的曲子不准。"""
    x = load(path).mean(1)
    every, kick = _onsets(x)
    seconds = len(every) / RATE

    def profile(bpm, bins):
        """整首歌折成一拍长。低音鼓踩在拍子上，镲和吉他常常在半拍上，所以低音算得重。"""
        a, b = _fold(every, bpm, bins), _fold(kick, bpm, bins)
        p = a / (every.mean() + 1e-9) + 2 * b / (kick.mean() + 1e-9)
        return p + .6 * (np.roll(p, 1) + np.roll(p, -1))

    fine = min(.05, 6 / seconds)
    rough = np.arange(low, high, fine)
    bpm = rough[np.argmax([profile(b, 20).max() for b in rough])]
    near = np.arange(bpm - fine * 2, bpm + fine * 2, fine / 12)
    bpm = float(near[np.argmax([profile(b, 50).max() for b in near])])
    beat, p = 60 / bpm, profile(bpm, 50)
    k = int(p.argmax())
    w = np.array([p[(k + d) % 50] for d in range(-2, 3)])
    phase = ((k + .5 + (w * np.arange(-2, 3)).sum() / w.sum()) / 50 + .008 / beat) % 1      # 量到的比真的早 8 毫秒
    phase -= phase > .93                                                       # 曲子一开头就是第一拍
    quarter = [int((_fold(kick * (np.arange(len(kick)) * 4 // len(kick) == q), bpm, 25)).argmax()) for q in range(4)]
    if max(min((a - b) % 25, (b - a) % 25) for a in quarter for b in quarter) > 3:
        print('注意：前后的拍子对不齐，这首曲子中间可能变过速度，或者被剪过。按段落分开量，或者换一首。')
    beats = np.arange(phase * beat, seconds - .1, beat)                         # 每一拍在第几秒
    at = lambda e, t: e[np.clip((t * RATE).astype(int)[:, None] + np.arange(-3, 4), 0, len(e) - 1)].max(1)
    one = max(range(4), key=lambda j: 2 * at(kick, beats[j::4]).mean() + at(every, beats[j::4]).mean())   # 最重的那一拍，多半是第一拍
    return bpm, float(beats[one])


class Song:
    def __init__(self, path, bpm, first):
        self.x, self.bpm, self.first = load(path), bpm, first
        self.bar = 240 / bpm
        self.bars = int((len(self.x) / SR - first) / self.bar)

    def cut(self, *parts, join=.04, tail=0.0):
        """按小节取几段接起来。tail 是最后一段放完以后再响几秒，慢慢收掉。

        鼓真正敲下去比拍子早一点点，所以接缝放在每段第一拍前面 30 毫秒：新的那一下重音是完整的，旧的那一下不会漏出来。
        """
        early, j, tail = int(.03 * SR), int(join * SR), int(tail * SR)
        x = np.pad(self.x, ((SR, SR + tail), (0, 0)))                          # 前后垫一秒，曲子头尾也能剪
        up = np.sin(np.linspace(0, np.pi / 2, j, dtype=np.float32))[:, None]
        long = [int(round((b - a) * self.bar * SR)) for a, b in parts]
        out = np.zeros((sum(long) + tail, 2), np.float32)
        pos = 0
        for i, ((a, _), n) in enumerate(zip(parts, long)):
            head, end = (early + j if i else 0), (tail if i == len(parts) - 1 else -early)
            s = int((self.first + a * self.bar + 1) * SR)
            y = x[s - head:s + n + end].copy()
            if i:
                y[:j] *= up
            if i < len(parts) - 1:
                y[-j:] *= up[::-1]
            elif tail:
                y[-tail:] *= np.linspace(1, 0, tail, dtype=np.float32)[:, None] ** 1.5
            out[pos - head:pos - head + len(y)] += y[:len(out) - pos + head]
            pos += n
        return out

    def chord(self, bar, beats=4):
        """这一小节大概是什么和弦。猜的，只用来找两处像不像。"""
        i = int((self.first + bar * self.bar) * SR)
        y = self.x[i:i + int(self.bar * beats / 4 * SR)].mean(1)
        if len(y) < SR // 4:
            return '-'
        s = np.abs(np.fft.rfft(y * np.hanning(len(y)), 1 << 18))
        f = np.arange(len(s)) * SR / (1 << 18)
        use = (f > 60) & (f < 1400)
        pitch = (np.round(12 * np.log2(f[use] / 261.63)) % 12).astype(int)
        c = np.bincount(pitch, np.sqrt(s[use]), 12)
        c = c / c.max()
        fit = {NAMES[r] + kind: c[r] * 1.1 + c[(r + third) % 12] + c[(r + 7) % 12]
               for r in range(12) for kind, third in (('', 4), ('m', 3))}
        return max(fit, key=fit.get)

    def table(self):
        """每四小节一行：多响、什么和弦。挑段子、找接口用。"""
        def loud(a, b):
            y = self.x[int((self.first + a * self.bar) * SR):int((self.first + b * self.bar) * SR)]
            return 10 * np.log10((y ** 2).mean() + 1e-9)
        rows = [(a, min(a + 4, self.bars)) for a in range(0, self.bars, 4)]
        db = [loud(*r) for r in rows]
        top = max(db)
        print('  小节      时间    响度')
        for i, (a, b) in enumerate(rows):
            t = self.first + a * self.bar
            jump = db[i] - db[i - 1] if i else 0
            note = '  ← 从这里响起来' if jump > 2.5 else '  ← 从这里静下去' if jump < -2.5 else ''
            print(f'{a:4d}–{b:<4d} {int(t // 60)}:{t % 60:04.1f}  {"█" * max(1, int(14 + db[i] - top)):<14} {db[i] - top:5.1f}  '
                  f'{" ".join(f"{self.chord(k):<3}" for k in range(a, b))}{note}')


def study(path, out):
    bpm, first = tempo(path)
    song = Song(path, bpm, first)
    print(f'每分钟 {bpm:.2f} 拍，第一小节从 {first:.3f} 秒开始，一共 {song.bars} 小节，一小节 {song.bar:.3f} 秒')
    print(f'听着要是快一倍或者慢一倍，速度就写 {bpm / 2:.2f} 或 {bpm * 2:.2f}')
    song.table()
    y = song.x * .7
    for i in range(song.bars * 4):
        a = int((first + i * song.bar / 4) * SR)
        c = tick(i % 4 == 0) * (.9 if i % 4 == 0 else .4)
        if 0 <= a < len(y) - len(c):
            y[a:a + len(c)] += c[:, None]
    out.mkdir(parents=True, exist_ok=True)
    p = out / 'song_click.mp3'
    subprocess.run([ffmpeg(), '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-b:a', '192k', str(p)],
                   input=np.clip(y, -1, 1).astype('<f4').tobytes(), check=True)
    print(f'{p}  滴答声叠在曲子上了，请用户听一遍：对不对得上，重的那一声是不是每小节的第一拍')
    print(f'重音错了一拍，就把 first 加上 {60 / bpm:.3f}')
