"""声音：几样合成的乐器、几样合成的音效、混音、定响度。

有现成的曲子就用 load() 读进来，按小节表剪；没有，就用这里的琴和弦自己写一段。score.py 里写一个 score(film)，返回 Mix。

    m = Mix(film.seconds)
    m.play(piano('D4', 2.0), at=film.at(3), db=-6)                 # 曲子
    m.hit('表盖合上', click(1900), at=film.at(22.5), peak=-8)       # 音效：对准画面上动的那一下
    m.voice(load('旁白/01.wav'), at=film.at(0))                    # 旁白：要有就放，曲子自己会让开

定下来的几个数：整片 -15 LUFS，真峰值不过 -1 dB。最要紧的那几下音效峰值 -4 到 -7，其余 -8 到 -16。
看得见的动作才配声音，动作在哪一格，声音就在哪一格。同一声闷响别反复用。
"""
import functools
import math
import re
import subprocess
import wave

import cv2
import numpy as np

from .tools import ffmpeg

SR = 48000
LUFS, PEAK = -15.0, -1.0
_NOTE = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}


def hz(n):
    """'D4'、'Bb2'、'F#3' 变成赫兹。"""
    if not isinstance(n, str):
        return float(n)
    a, b, c = re.fullmatch(r'([A-G])([#b]?)(-?\d)', n).groups()
    return 440 * 2 ** ((_NOTE[a] + (b == '#') - (b == 'b') + 12 * (int(c) + 1) - 69) / 12)


def _t(seconds):
    return np.arange(int(seconds * SR), dtype=np.float32) / SR


def _fade(x, a=.004, b=.03):
    n, m = max(1, int(a * SR)), max(1, int(b * SR))
    x = x.copy()
    x[:n] *= np.linspace(0, 1, n, dtype=np.float32)
    x[-m:] *= np.linspace(1, 0, m, dtype=np.float32) ** 2
    return x


def band(x, lo=0.0, hi=20000.0, soft=.25):
    """只留 lo 到 hi 之间的声音，边上是缓的。"""
    f = np.fft.rfftfreq(len(x), 1 / SR)
    g = np.ones_like(f)
    if lo:
        g *= 1 / (1 + (lo / np.maximum(f, 1e-3)) ** (2 / soft))
    if hi < 20000:
        g *= 1 / (1 + (f / hi) ** (2 / soft))
    return np.fft.irfft(np.fft.rfft(x) * g, len(x)).astype(np.float32)


def noise(seconds, seed=0):
    return np.random.RandomState(seed).randn(int(seconds * SR)).astype(np.float32)


# ---------- 乐器 ----------


@functools.lru_cache(maxsize=512)
def piano(n, seconds=2.4, touch=.6):
    """touch 是弹得多重：重的更亮，不只是更响。"""
    f, t = hz(n), _t(seconds)
    o = np.zeros_like(t)
    rs = np.random.RandomState(int(f * 7) % 9973)
    for k in range(1, 15):
        fk = f * k * math.sqrt(1 + 3.2e-4 * k * k * (f / 260))
        if fk > 9000:
            break
        a = k ** (-1.9 + touch * .9) * (1 if k > 1 else .8)
        slow, fast = .34 * (f / 220) ** .45 + .16 * k, 2.2 + .9 * k
        for det in (-.35, .4):
            die = .62 * np.exp(-t * slow) + .38 * np.exp(-t * fast)
            o += a * np.sin(2 * math.pi * (fk + det * (1 + .12 * k)) * t + rs.rand() * 6.28) * die
    knock = band(noise(.05, int(f)), 180, 2600) * np.exp(-_t(.05) * 95)
    o[:len(knock)] += knock * .10 * touch
    return _fade(o * .17, .002, .12)


@functools.lru_cache(maxsize=256)
def strings(n, seconds=4.0, bright=.5, attack=.5, release=.7):
    """一组弦：五把琴各差一点点，揉弦各揉各的。"""
    f, t = hz(n), _t(seconds + release)
    o = np.zeros_like(t)
    rs = np.random.RandomState(int(f * 13) % 9967)
    for _ in range(5):
        sway = .0026 * np.sin(2 * math.pi * (4.6 + rs.rand() * 1.3) * t + rs.rand() * 6.28) * np.clip(t / 1.1, 0, 1)
        vib = 1 + sway + (rs.rand() - .5) * .0055
        ph = 2 * math.pi * f * np.cumsum(vib) / SR + rs.rand() * 6.28
        for k in range(1, 13):
            if f * k > 6500:
                break
            o += np.sin(k * ph + rs.rand() * 6.28) * k ** (-1.75 + bright * .6)
    e = np.clip(t / attack, 0, 1) ** 1.4 * np.clip((seconds + release - t) / release, 0, 1) ** 1.3
    return (o * e * .035).astype(np.float32)


@functools.lru_cache(maxsize=64)
def bass(n, seconds=2.0):
    f, t = hz(n), _t(seconds)
    w = 2 * math.pi * f * t
    o = np.sin(w) + .34 * np.sin(2 * w) * np.exp(-t * 2.4) + .16 * np.sin(3 * w) * np.exp(-t * 4)
    return _fade(o * np.exp(-t * .8) * .30, .006, .15)


@functools.lru_cache(maxsize=32)
def bell(n, seconds=6.0, bright=1.0):
    """大钟。钟的声音不是一排整齐的泛音：低八度的嗡、小三度、五度，各有各的长短。"""
    f, t = hz(n), _t(seconds)
    o = np.zeros_like(t)
    for ratio, a, d in ((.5, .55, .30), (1, 1.0, .55), (1.19, .75, .75), (1.5, .35, 1.0), (2, .80, 1.3), (2.52, .30 * bright, 2.2),
                        (3.01, .34 * bright, 2.6), (4.03, .24 * bright, 3.8), (5.4, .16 * bright, 5.5), (6.8, .10 * bright, 7.5)):
        for det in (-.0011, .0013):
            o += a * np.sin(2 * math.pi * f * ratio * (1 + det) * t) * np.exp(-t * d)
    hit = band(noise(.08, 5), 900, 7000) * np.exp(-_t(.08) * 60)
    o[:len(hit)] += hit * .5 * bright
    return _fade(o * .16, .001, .3)


# ---------- 音效 ----------


def ring(freqs, decay, seconds, seed=0, knock=.5):
    """敲一下硬东西：几个共振频率，各自很快没掉。钟表、金属、木头都从这里调。"""
    t = _t(seconds)
    rs = np.random.RandomState(seed)
    o = sum(np.sin(2 * math.pi * f * t + rs.rand() * 6.28) * np.exp(-t * d) for f, d in zip(freqs, decay))
    k = band(noise(min(.02, seconds), seed), 800, 12000) * np.exp(-_t(min(.02, seconds)) * 420)
    o[:len(k)] += k * knock
    return _fade((o / len(freqs)).astype(np.float32), .0005, .01)


def tick(high=True, seed=0):
    """怀表、座钟走一下。"""
    base = 1.0 if high else .80
    return ring([2350 * base, 3900 * base, 6100 * base, 1180 * base], [260, 330, 420, 190], .06, seed, .9)


def tock(seed=0):
    """大钟的钟摆：木头箱子里低一点的一声。"""
    return ring([410, 690, 1240, 2100], [38, 55, 110, 220], .16, seed, .45)


def click(f=1500, seed=0):
    """合上、按下、扣住：表盖、开关、搭扣。"""
    a = ring([f, f * 1.62, f * 2.7], [120, 170, 260], .10, seed, .8)
    b = np.zeros(int(.13 * SR), np.float32)
    b[:len(a)] += a
    c = ring([f * .55, f * .9], [70, 90], .09, seed + 1, .3)
    b[int(.022 * SR):int(.022 * SR) + len(c)] += c[:len(b) - int(.022 * SR)] * .7
    return b


def boom(f=52, seconds=1.8, seed=0):
    """一下很低的落地。再加一点能在手机上听见的身子，不然小喇叭里什么都没有。"""
    t = _t(seconds)
    sweep = f * (1 + 1.1 * np.exp(-t * 16))
    o = np.sin(2 * math.pi * np.cumsum(sweep) / SR) * np.exp(-t * 2.6)
    body = band(noise(seconds, seed), 90, 900) * np.exp(-t * 13)
    return _fade((o * .8 + body * .5).astype(np.float32), .002, .2)


def rush(seconds, lo=250, hi=3200, seed=0, peak=.55):
    """一阵风：光扫过去、东西飞过去。peak 是最响的地方在几成。"""
    t = _t(seconds)
    u = t / seconds
    x, o = noise(seconds, seed), np.zeros_like(t)
    for i in range(6):
        c = lo * (hi / lo) ** (i / 5)
        o += band(x, c * .75, c * 1.35) * np.exp(-((u - peak * (.55 + i * .16)) / .24) ** 2)
    return _fade(o * .6, .05, .1)


def steam(seconds, rate=3.4, seed=0):
    """火车头一下一下喷汽。rate 是一秒几下。"""
    t = _t(seconds)
    puff = np.zeros_like(t)
    for i in range(int(seconds * rate) + 1):
        s = t - i / rate
        puff += np.where(s > 0, np.minimum(s / .018, 1) * np.exp(-s * (9 + rate)), 0) * (1.0 if i % 4 == 0 else .72)
    return _fade((band(noise(seconds, seed), 130, 2300) * puff * .8).astype(np.float32), .02, .25)


# ---------- 混音 ----------


def load(path, start=0.0, seconds=None):
    """读一段现成的曲子（任何 ffmpeg 认得的格式），两声道。"""
    cut = ['-ss', str(start)] + (['-t', str(seconds)] if seconds else [])
    raw = subprocess.run([ffmpeg(), '-v', 'error', *cut, '-i', str(path), '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()


def room(x, seconds=2.0, wet=.22, seed=3):
    """放进一间屋子里。"""
    n = int(seconds * SR)
    t = np.arange(n) / SR
    o = x.copy()
    for ch in (0, 1):
        ir = np.random.RandomState(seed + ch).randn(n) * np.exp(-t * 6.9 / seconds) * np.clip(t / .012, 0, 1)
        ir = band(ir.astype(np.float32), 180, 5200)
        ir /= np.sqrt((ir ** 2).sum())
        m = 1 << math.ceil(math.log2(len(x) + n))
        o[:, ch] += np.fft.irfft(np.fft.rfft(x[:, ch], m) * np.fft.rfft(ir, m), m)[:len(x)].astype(np.float32) * wet
    return o


class Mix:
    def __init__(self, seconds):
        self.n = int(seconds * SR)
        self.music, self.fx, self.say = (np.zeros((self.n, 2), np.float32) for _ in range(3))
        self.hits = []

    def _put(self, bus, x, at, gain, pan):
        if x.ndim == 1:
            a = (pan + 1) * math.pi / 4
            x = np.stack([x * math.cos(a), x * math.sin(a)], 1) * 1.2
        i = int(at * SR)
        s = max(0, -i)
        e = min(len(x), self.n - i)
        if e > s:
            bus[i + s:i + e] += x[s:e] * gain

    def play(self, x, at, db=0.0, pan=0.0):
        self._put(self.music, x, at, 10 ** (db / 20), pan)
        return self

    def hit(self, name, x, at, peak=-10.0, pan=0.0):
        """一下音效。peak 是它自己最高的那一点有多响。"""
        n = int(.05 * SR)
        loud = np.convolve(np.abs(x if x.ndim == 1 else x.mean(1))[::16], np.ones(n // 16), 'same').argmax() * 16 / SR
        self.hits.append((name, at + max(0, loud - .05), min(len(x) / SR, .3)))      # 记下它最响的那一会儿，回头好量
        self._put(self.fx, x, at, 10 ** (peak / 20) / (np.abs(x).max() + 1e-9), pan)
        return self

    def voice(self, x, at, peak=-3.0):
        """旁白，一句一段。它不进屋子里那层回声，说话的时候曲子会自己让开。"""
        self._put(self.say, x, at, 10 ** (peak / 20) / (np.abs(x).max() + 1e-9), 0)
        return self

    def level(self, points):
        """曲子的音量走势：[(秒, 分贝), …]，中间直线走。骤停就写两个挨着的点。"""
        s, d = zip(*points)
        self.music *= (10 ** (np.interp(np.arange(self.n) / SR, s, d) / 20)).astype(np.float32)[:, None]
        return self


def make_way(music, say, db=9.0):
    """有人说话的地方，曲子往下让几个分贝，前后各留一点时间慢慢起落。"""
    k = SR // 100
    loud = np.abs(say[:len(say) // k * k]).max(1).reshape(-1, k).max(1) > .01
    if not loud.any():
        return music
    on = np.convolve(loud, np.ones(45), 'same') > 0                             # 句子里短短的停顿不算停
    on = np.convolve(on, np.hanning(37) / np.hanning(37).sum(), 'same')
    return music * (10 ** (-db / 20 * np.interp(np.arange(len(music)) / k, np.arange(len(on)), on))).astype(np.float32)[:, None]


def measure(x):
    """响度和真峰值，用 ffmpeg 量。"""
    p = subprocess.run([ffmpeg(), '-hide_banner', '-nostats', '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-i', '-', '-af',
                        'ebur128=peak=true', '-f', 'null', '-'],
                       input=x.astype(np.float32).tobytes(), capture_output=True)
    s = p.stderr.decode('utf-8', 'replace')
    s = s[s.rindex('Summary:'):]
    return float(re.search(r'I:\s+(-?[\d.]+) LUFS', s)[1]), float(re.search(r'Peak:\s+(-?[\d.]+|-inf) dBFS', s)[1])


def limit(x, top):
    """限住最高的地方。先看采样点之间会不会冒出来，再提前几毫秒把音量让下去，听不出来。"""
    ceil = 10 ** (top / 20)
    n = len(x)
    peak = np.zeros(n, np.float32)
    for ch in (0, 1):
        f = np.fft.rfft(x[:, ch])
        up = np.fft.irfft(np.concatenate([f, np.zeros(n * 2 + 1 - len(f), f.dtype)]), n * 4) * 4
        peak = np.maximum(peak, np.abs(up).reshape(n, 4).max(1))
    g = np.minimum(1, ceil / np.maximum(peak, 1e-9)).astype(np.float32)
    k = int(.004 * SR) * 2 + 1
    g = cv2.erode(g[:, None], np.ones((k, 1), np.uint8))
    g = cv2.blur(g, (1, k))
    return x * g


def heard(m):
    """每种音效第一次出现、最响的那一小会儿，在它自己最亮的那段频率里，比曲子高出多少分贝。

    整条轨的响度看不出来：低沉的闷响数字很大，却被同样低沉的曲子盖住；滴答声数字很小，反而听得清。
    """
    bands = ((60, 250), (250, 900), (900, 3000), (3000, 10000))

    def power(x, i, j):
        f = np.abs(np.fft.rfft(x[i:j].mean(1))) ** 2
        k = (j - i) / SR
        return [float(f[int(lo * k):int(hi * k) + 1].sum()) + 1e-9 for lo, hi in bands]

    seen, rows = set(), []
    for name, at, dur in sorted(m.hits, key=lambda q: q[1]):
        i, j = int(at * SR), int((at + max(dur, .08)) * SR)
        if name in seen or i < 0 or j >= m.n:
            continue
        seen.add(name)
        fx, music = power(m.fx, i, j), power(m.music, i, j)
        rows.append((name, at, max(10 * math.log10(a / b) for a, b in zip(fx, music) if a > max(fx) * .03)))
    return rows


def build(film, score, out):
    m = score.score(film)
    x = make_way(room(m.music, 2.2, .20), m.say) + room(m.fx, 1.3, .12) + m.say
    gain = 0.0
    y = x
    for _ in range(4):
        y = limit(x * 10 ** (gain / 20), PEAK - 1.0)         # 压成 AAC 以后峰值会冒高大半分贝，先留出来
        loud, peak = measure(y)
        if abs(loud - LUFS) < .1:
            break
        gain += LUFS - loud
    out.mkdir(parents=True, exist_ok=True)
    dither = (np.random.RandomState(1).rand(*y.shape) - np.random.RandomState(2).rand(*y.shape)) / 32768
    with wave.open(str(out / 'sound.wav'), 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(y + dither, -1, 1) * 32767).astype('<i2').tobytes())
    print(f'{out / "sound.wav"}  {loud:.1f} LUFS，真峰值 {peak:.1f} dB（整体调了 {gain:+.1f} dB）')
    for name, at, over in heard(m):
        mark = '  ← 被曲子盖住了，听不清' if over < 2 else '  ← 可能太跳' if over > 32 else ''
        print(f'  {at:6.2f} 秒  高出曲子 {over:3.0f} dB  {name}{mark}')
    return y
