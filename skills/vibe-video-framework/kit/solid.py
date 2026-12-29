"""先捏成立体的，再按镜头的角度画。人和手都走这里。

为什么不直接画：照着一个角度手画的手和人，换个角度就靠转、翻面去凑，手心手背会反、手指摊在东西上而不是握着、
脖子接不上脑袋、远近两条胳膊前后颠倒。先有一副骨架和粗细，谁挡住谁就是算出来的，不会错。

坐标：x 往右，y 往上，z 朝我们。每一块是一串椭球扫出来的（两头粗细不同的圆锥、上宽下窄的身子都是它）。
"""
import math

import cv2
import numpy as np

from .draw import rgb, sheet, to_array
from .light import relight

FAR = -1e6


def turn_x(a):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def turn_y(a):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def turn_z(a):
    """正数是画面上顺时针。"""
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    return np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])


def unit(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v) + 1e-9)


class Solid:
    def __init__(self):
        self.parts = []

    def tube(self, group, points, blend=0.0, soft=False, basis=None):
        """points=[(x, y, z, 粗), …] 或 [(x, y, z, 半宽, 半高, 半厚), …]，从头扫到尾。

        group 是哪一样东西（皮肤、外套、裤子……），同一组的接头用 blend 融成一片。soft 把折线磨圆，身子用它。
        """
        p = np.array([(*q[:3], *((q[3],) * 3 if len(q) == 4 else q[3:6])) for q in points], float)
        self.parts.append((group, p, float(blend), soft, np.eye(3) if basis is None else np.asarray(basis, float)))
        return self

    def ball(self, group, center, r, blend=0.0, basis=None):
        r = (r,) * 3 if np.isscalar(r) else tuple(r)
        return self.tube(group, [(*center, *r)], blend, basis=basis)

    def render(self, view=None, scale=1.0, ss=2, pad=16, window=None):
        """window=(左, 上, 右, 下)：只算画面里看得见的那一块（相对原点，像素）。大特写省很多时间。"""
        return Relief(self, np.eye(3) if view is None else view, scale, ss, pad, window)


def _samples(p, soft, step):
    if len(p) == 1:
        return p
    length = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p[:, :3], axis=0), axis=1) + 1e-6)]
    n = int(np.clip(length[-1] / min(step, p[:, 3:].min() * .2), 6, 600))      # 扁的要排得密，不然表面一道一道的棱
    u = np.linspace(0, length[-1], n)
    q = np.stack([np.interp(u, length, p[:, i]) for i in range(6)], 1)
    if soft and len(p) > 2:
        k = max(1, int(n / len(p) * .8))
        ker = np.hanning(2 * k + 3)
        ker /= ker.sum()
        m = len(ker) // 2
        ends = np.r_[np.repeat(2 * q[:1] - q[m:0:-1], 1, 0), q, 2 * q[-1:] - q[-2:-m - 2:-1]]
        q2 = np.stack([np.convolve(ends[:, i], ker, 'valid') for i in range(6)], 1)
        q = q2[:n]
        q[:, 3:] = np.maximum(q[:, 3:], .5)
    return q


class _Clay:
    """一团橡皮泥：几块圆的捏在一起，接头是真的融开（在立体里算离表面多远，不是把两张图叠起来抹）。脸、手、头发用它。"""

    def __init__(self, parts):
        self.parts = parts                                          # [(points[n, 6], 融多宽, 三根轴)]，单位像素，y 往下

    @staticmethod
    def _part(p, axes, x, y, z):
        if len(p) == 1:                                             # 一个椭球
            dx, dy, dz = x - p[0, 0], y - p[0, 1], z - p[0, 2]
            k0 = k1 = 0
            for j in range(3):
                q = (axes[0, j] * dx + axes[1, j] * dy + axes[2, j] * dz) / p[0, 3 + j]
                k0, k1 = k0 + q * q, k1 + (q / p[0, 3 + j]) ** 2
            k0, k1 = np.sqrt(k0), np.sqrt(k1)
            return k0 * (k0 - 1) / np.maximum(k1, 1e-6)
        out = None
        for a, b in zip(p[:-1], p[1:]):                             # 一节一节两头粗细不同的圆棍
            v = b[:3] - a[:3]
            px, py, pz = x - a[0], y - a[1], z - a[2]
            h = np.clip((px * v[0] + py * v[1] + pz * v[2]) / (v @ v + 1e-6), 0, 1)
            d = np.sqrt((px - v[0] * h) ** 2 + (py - v[1] * h) ** 2 + (pz - v[2] * h) ** 2) - (a[3] + (b[3] - a[3]) * h)
            out = d if out is None else np.minimum(out, d)
        return out

    def distance(self, x, y, z, boxes):
        d = np.full(z.shape, 1e4, np.float32)
        for (p, blend, axes), (ys, xs) in zip(self.parts, boxes):
            if ys.start >= min(ys.stop, z.shape[0]) or xs.start >= min(xs.stop, z.shape[1]):
                continue
            new = self._part(p, axes, x[:, xs], y[ys], z[ys, xs]).astype(np.float32)
            old = d[ys, xs]
            low = np.minimum(old, new)
            if blend:
                e = np.clip(blend - np.abs(old - new), 0, None) / blend
                low = low - e * e * blend / 4
            d[ys, xs] = low
        return d

    def surface(self, start, steps=5):
        """从比表面高一点的地方往下找。start 是每个像素从多高开始（没东西的地方是 FAR）。"""
        h, w = start.shape
        x = (np.arange(w, dtype=np.float32) + .5)[None]
        y = (np.arange(h, dtype=np.float32) + .5)[:, None]
        boxes = []
        for p, blend, _ in self.parts:
            r = p[:, 3:].max(1) + blend * 1.3 + 2
            x0, x1 = (p[:, 0] - r).min(), (p[:, 0] + r).max()
            y0, y1 = (p[:, 1] - r).min(), (p[:, 1] + r).max()
            boxes.append((slice(max(0, int(y0)), max(0, int(y1) + 1)), slice(max(0, int(x0)), max(0, int(x1) + 1))))
        z = start.copy()
        d = self.distance(x, y, z, boxes)
        last_z, last_d = z, d
        z = z - np.clip(d, -4, 60)
        for _ in range(steps):
            d = self.distance(x, y, z, boxes)
            slope = (d - last_d) / np.where(np.abs(z - last_z) < 1e-3, 1e-3, z - last_z)
            step = d / np.clip(slope, .16, 1)
            last_z, last_d = z, d
            z = z - np.clip(step, -8, 60)
        return z, self.distance(x, y, z, boxes)

    def far(self, x, y, z):
        """一串点各离表面多远。"""
        d = np.full(len(z), 1e4, np.float32)
        for p, blend, axes in self.parts:
            new = self._part(p, axes, x, y, z).astype(np.float32)
            e = np.clip(blend - np.abs(d - new), 0, None) / max(blend, 1e-6)
            d = np.minimum(d, new) - e * e * blend / 4
        return d

    def between(self, x, y, low, high, steps=11):
        """知道表面夹在 low 和 high 之间，对半找。上面那个快，但贴着看过去的地方会一步跨穿；跨穿的交给这个。"""
        for _ in range(3):
            inside = self.far(x, y, high) < 0                       # 起点还埋在里面，往上抬
            high = np.where(inside, high + (high - low) + 1, high)
        for _ in range(steps):
            mid = (low + high) / 2
            inside = self.far(x, y, mid) < 0
            low, high = np.where(inside, mid, low), np.where(inside, high, mid)
        return (low + high) / 2

    def rim(self, x, y, low, high, n=14):
        """外形边上的点：从前往后一格一格找，先碰到谁就是谁；一路都没碰到，这一点就是空的。返回碰没碰到、多深。"""
        gap = (high - low) / (n - 1)
        z = high - gap * np.arange(n, dtype=np.float32)[:, None]
        d = np.stack([self.far(x, y, q) for q in z])
        me = np.arange(len(x))
        first = np.where((d < 0).any(0), (d < 0).argmax(0), d.argmin(0))
        best, least = z[first, me], d[first, me]
        near = (least >= 0) & (least < gap * .6)                    # 差一点没踩中的，前后再细找一遍
        if near.any():
            b, e, a, c = best[near], least[near], x[near], y[near]
            for r in (.5, .25, .12, .06):
                for sign in (-1, 1):
                    q = b + sign * r * gap[near]
                    new = self.far(a, c, q)
                    b, e = np.where(new < e, q, b), np.minimum(new, e)
            best[near], least[near] = b, e
        hit = least < 0
        if hit.any():
            best[hit] = self.between(x[hit], y[hit], best[hit], best[hit] + gap[hit])
        return hit, best


class Relief:
    """立体的东西从某个角度看过去的样子：每个像素多深、朝哪、是哪一块。"""

    def __init__(self, solid, view, scale, ss, pad, window=None):
        self.view, self.scale, self.ss = np.asarray(view, float), scale, ss
        k = scale * ss
        items, lo, hi = [], np.array([1e9, 1e9]), np.array([-1e9, -1e9])
        flip = np.diag([1.0, -1.0, 1.0])
        for group, p, blend, soft, basis in solid.parts:
            q = _samples(p, soft, 2.2 / max(k, .2))
            c = (q[:, :3] @ self.view.T @ flip) * k
            ax = np.einsum('ij,jk,nk->nik', flip @ self.view, basis, q[:, 3:]) * k      # 三根半轴
            s = np.einsum('nik,njk->nij', ax, ax)
            ext = np.sqrt(np.stack([s[:, 0, 0], s[:, 1, 1]], 1))
            lo, hi = np.minimum(lo, (c[:, :2] - ext).min(0)), np.maximum(hi, (c[:, :2] + ext).max(0))
            items.append((group, c, np.linalg.inv(s + np.eye(3) * 1e-6), ext, blend * k, basis))
        pad *= ss
        if window:
            lo = np.maximum(lo, np.array(window[:2]) * ss)
            hi = np.maximum(np.minimum(hi, np.array(window[2:]) * ss), lo + 4 * ss)
        w = (int(math.ceil((hi[0] - lo[0]) / ss)) + 1) * ss + 2 * pad
        h = (int(math.ceil((hi[1] - lo[1]) / ss)) + 1) * ss + 2 * pad
        self.org = np.array([pad - lo[0], pad - lo[1]])
        self.groups = list(dict.fromkeys(g for g, *_ in items))
        self.depth = np.full((h, w), FAR, np.float32)
        self.part = np.full((h, w), -1, np.int16)
        self.group = np.full((h, w), -1, np.int16)
        layer = {g: np.full((h, w), FAR, np.float32) for g in self.groups}
        which = {g: np.full((h, w), -1, np.int16) for g in self.groups}
        clay = {g: [] for g in self.groups if all(len(p) == 1 or np.ptp(p[:, 3:], 1).max() < 1e-6 for g2, p, *_ in solid.parts if g2 == g)
                and any(b for g2, _, b, *_ in solid.parts if g2 == g)}
        for group, p, blend, soft, basis in solid.parts:
            if group in clay:
                q = _samples(p, soft, 7.0) if soft and len(p) > 2 else p
                c = (q[:, :3] @ self.view.T @ flip) * k + np.array([self.org[0], self.org[1], 0])
                clay[group].append((np.hstack([c, q[:, 3:] * k]).astype(np.float32), blend * k,
                                    (flip @ self.view @ basis).astype(np.float32)))
        for i, (group, c, m, ext, blend, _) in enumerate(items):
            c = c + np.array([self.org[0], self.org[1], 0])
            x0, y0 = np.maximum(np.floor((c[:, :2] - ext).min(0)).astype(int), 0)
            x1, y1 = np.minimum(np.ceil((c[:, :2] + ext).max(0)).astype(int) + 1, (w, h))
            if x1 <= x0 or y1 <= y0:
                continue
            z = np.full((y1 - y0, x1 - x0), FAR, np.float32)
            for (cx, cy, cz), q, (ex, ey) in zip(c, m, ext):
                a0, a1 = max(x0, int(cx - ex)), min(x1, int(cx + ex) + 2)
                b0, b1 = max(y0, int(cy - ey)), min(y1, int(cy + ey) + 2)
                if a1 <= a0 or b1 <= b0:
                    continue
                dx = np.arange(a0, a1, dtype=np.float32) + .5 - cx
                dy = (np.arange(b0, b1, dtype=np.float32) + .5 - cy)[:, None]
                b = (q[0, 2] * dx + q[1, 2] * dy)
                d = b * b - q[2, 2] * (q[0, 0] * dx * dx + 2 * q[0, 1] * dx * dy + q[1, 1] * dy * dy - 1)
                ok = d > 0
                val = np.where(ok, cz + (np.sqrt(np.where(ok, d, 0)) - b) / q[2, 2], FAR).astype(np.float32)
                sub = z[b0 - y0:b1 - y0, a0 - x0:a1 - x0]
                np.maximum(sub, val, out=sub)
            old, idx = layer[group][y0:y1, x0:x1], which[group][y0:y1, x0:x1]
            idx[z > old] = i
            top = np.maximum(old, z)
            if blend and group not in clay:
                e = np.clip(blend - np.abs(old - z), 0, None) / blend
                top = np.where((old > FAR / 2) & (z > FAR / 2), top + e * e * blend / 4, top)
            old[...] = top
        for g, parts in clay.items():
            layer[g] = self._melt(layer[g], parts)
        for j, g in enumerate(self.groups):
            m = layer[g] > self.depth
            self.depth[m], self.part[m], self.group[m] = layer[g][m], which[g][m], j
        self.on = self.group >= 0
        self.basis = [it[5] for it in items]
        # 又宽又扁的一片片叠出来的（身子、裙子），表面会有细横纹，多抹一点
        flat = {g for g, p, _, soft, _ in solid.parts if soft and len(p) > 2 and p[:, 3:].max() > 3 * p[:, 3:].min()}
        self.normal = self._normals(flat)

    @staticmethod
    def _melt(hard, parts):
        """没融的样子已经有了，从它上面一点点往下找真正的表面；离得远的几团（两只手、一个头）各算各的。"""
        wide = max(b for _, b, _ in parts)
        out = hard.copy()
        on = (hard > FAR / 2).astype(np.uint8)
        r = max(1, int(wide * .75))
        disk = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
        near = cv2.dilate(on, disk)
        q = max(1, int(wide * .4))
        inner = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * q + 1, 2 * q + 1))
        n, _, box, _ = cv2.connectedComponentsWithStats(near)
        for x0, y0, w, h, _ in box[1:]:
            z = hard[y0:y0 + h, x0:x0 + w]
            ok = z > FAR / 2
            if not ok.any():
                continue
            some = []
            for p, b, axes in parts:
                rr = p[:, 3:].max() + wide
                if (p[:, 0].max() + rr > x0 and p[:, 0].min() - rr < x0 + w and p[:, 1].max() + rr > y0 and p[:, 1].min() - rr < y0 + h):
                    some.append((p - np.array([x0, y0, 0, 0, 0, 0], np.float32), b, axes))
            around = cv2.dilate(z, disk)
            start = np.where(ok, z + wide * .4, around)
            blob = _Clay(some)
            got, left = blob.surface(np.where(start > FAR / 2, start, z[ok].min()))
            lost = ok & ((np.abs(left) > .5) | (got < z - .5))                   # 没融之前的面一定在里面，拿它和起点夹住
            if lost.any():
                yy, xx = np.nonzero(lost)
                got[lost] = blob.between(xx.astype(np.float32) + .5, yy.astype(np.float32) + .5, z[lost], start[lost])
            keep = ok.copy()
            front = cv2.dilate(z, inner)
            edge = front > np.where(ok, z + wide, FAR / 2)                       # 紧挨着近处的东西：填平以后会往外长出一圈，从前往后找
            if edge.any():
                yy, xx = np.nonzero(edge)
                back = np.where(ok, z, -cv2.dilate(np.where(ok, -z, FAR), disk))
                hit, deep = blob.rim(xx.astype(np.float32) + .5, yy.astype(np.float32) + .5, back[edge], front[edge] + wide * .2)
                keep[yy[hit], xx[hit]] = True
                got[yy[hit], xx[hit]] = deep[hit]
            sub = out[y0:y0 + h, x0:x0 + w]
            sub[keep] = np.where(ok, np.maximum(got, z), got)[keep]
            calm = cv2.medianBlur(sub, 5)                                    # 接缝里偶尔有一两个点没找准，照旁边的抹平
            stray = (np.abs(sub - calm) > 2.5) & (sub > FAR / 2) & (calm > FAR / 2)
            sub[stray] = calm[stray]
        return out

    def _normals(self, flat=()):
        z = np.where(self.on, self.depth, np.nan)

        def slope(axis):
            d = np.diff(z, axis=axis)
            zero = np.full_like(np.take(z, [0], axis), np.nan)
            f, b = np.concatenate([d, zero], axis), np.concatenate([zero, d], axis)
            use = np.where(np.isnan(f) | (np.abs(b) < np.abs(f)), b, f)      # 挑平的那一边：在前后两样东西的交界上不串
            return np.nan_to_num(use)

        gx, gy = slope(1), slope(0)
        n = np.dstack([-gx, -gy, np.ones_like(gx)]).astype(np.float32)
        n /= np.linalg.norm(n, axis=2, keepdims=True)

        def calm(m, s):
            m = m.astype(np.float32)
            return cv2.GaussianBlur(n * m[..., None], (0, 0), s) / np.maximum(cv2.GaussianBlur(m, (0, 0), s), .05)[..., None]

        o = calm(self.on, 1.1 * self.ss)
        for g in flat:
            m = self.where(g)
            o[m] = calm(m, 2.6 * self.ss)[m]
        return o / np.maximum(np.linalg.norm(o, axis=2, keepdims=True), 1e-6)

    # ---------- 位置 ----------

    def xy(self, p):
        """立体坐标里的一点，落在画面的哪里（相对原点，像素）。"""
        q = np.asarray(p, float) @ self.view.T * self.scale
        return q[..., 0], -q[..., 1]

    def facing(self, n):
        """这个方向朝不朝我们：1 正对，0 侧着，负的在背面。"""
        return float((self.view @ unit(n))[2])

    def local(self):
        """每个像素在立体坐标里的位置。画指甲、发际线、料子的纹路用。"""
        h, w = self.depth.shape
        x = (np.arange(w, dtype=np.float32) + .5 - self.org[0])[None].repeat(h, 0)
        y = -(np.arange(h, dtype=np.float32) + .5 - self.org[1])[:, None].repeat(w, 1)
        return np.dstack([x, y, np.where(self.on, self.depth, 0)]) / (self.scale * self.ss) @ self.view.astype(np.float32)

    def where(self, *groups):
        return np.isin(self.group, [self.groups.index(g) for g in groups if g in self.groups])

    # ---------- 上色 ----------

    def color(self, palette):
        """每一组一个底色，得到一张没打光的彩图（0–1）。"""
        out = np.zeros((*self.depth.shape, 3), np.float32)
        for j, g in enumerate(self.groups):
            out[self.group == j] = rgb(palette[g])
        self.albedo = out
        return self

    def decal(self, draw, *groups):
        """往某几组的面上画细节：翻领、扣子、眉眼。draw(pen) 里用 self.xy 找位置，画出去的部分自动裁掉。"""
        h, w = self.depth.shape
        sf, pen = sheet(w, h)
        pen.c.translate(*self.org)
        pen.c.scale(self.ss, self.ss)
        draw(pen)
        a = to_array(sf).astype(np.float32) / 255
        m = self.where(*groups).astype(np.float32)[..., None]
        self.albedo = self.albedo * (1 - a[..., 3:] * m) + a[..., :3] * m
        return self

    def hollow(self, reach=5.0):
        """缝里、指头之间、领子底下照不到光：0 是深缝，1 是敞着的面。"""
        z = np.where(self.on, self.depth, np.nan)
        base = np.nanmin(z) if self.on.any() else 0
        z = np.where(self.on, self.depth, base).astype(np.float32)
        s = reach * self.scale * self.ss
        m = self.on.astype(np.float32)
        f = max(1, int(s / 3))
        small = lambda a: cv2.resize(a, (max(4, a.shape[1] // f), max(4, a.shape[0] // f)), interpolation=cv2.INTER_AREA)
        b = cv2.GaussianBlur(small(z * m), (0, 0), s / f) / np.maximum(cv2.GaussianBlur(small(m), (0, 0), s / f), .06)
        b = cv2.resize(b, (z.shape[1], z.shape[0]), interpolation=cv2.INTER_LINEAR)
        return 1 - np.clip((b - z) / (s * 1.6), 0, 1)

    def form(self, lamp, wrap=.0):
        """按灯的方向算明暗，0–1。"""
        l = unit((lamp.dx, lamp.dy, lamp.z)).astype(np.float32)
        q = self.normal @ l
        k = np.clip((q - lamp.lo + lamp.sw + wrap) / (2 * lamp.sw), 0, 1)
        k = k * k * (3 - 2 * k)
        return k * (1 - lamp.soft) + lamp.soft * np.clip(q * .5 + .45, 0, 1)

    def contour(self, width=1.0, jump=2.2):
        """前后两样东西交界的地方，一道细的暗线。"""
        z = np.where(self.on, self.depth, np.nan).astype(np.float32)
        z = np.where(self.on, z, FAR)
        r = max(1, int(round(width * self.ss)))
        near = cv2.dilate(z, np.ones((2 * r + 1,) * 2, np.uint8))
        d = np.where(self.on, near - z, 0)
        return np.clip((d - jump * self.scale * self.ss) / (3 * self.scale * self.ss), 0, 1)

    def _inked(self, o, lamp, shrink):
        """描线：外轮廓、前后两样交界的地方、两种颜色交界的地方。人画得小，里头的线就跟着细，脸上最细，才不会糊成一团黑。"""
        ring = lambda w: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * w + 1,) * 2)
        w = max(1, int(round(lamp.inkw * self.ss * .5)))
        fine, mid = (max(1, min(w, int(round(self.scale * self.ss * k)))) for k in (.55, 1.3))
        on = self.on.astype(np.uint8)
        out = on - cv2.erode(on, ring(w), borderType=cv2.BORDER_CONSTANT, borderValue=0)
        tone = (self.albedo * 255).clip(0, 255).astype(np.uint8)
        inner = lambda w, step: np.maximum((cv2.morphologyEx(tone, cv2.MORPH_GRADIENT, ring(w)).max(2) > step) * on, self.contour(w / self.ss) > .5)
        skin = cv2.erode(self.where('skin').astype(np.uint8), ring(w))
        e = shrink(np.maximum(out, np.where(skin > 0, inner(fine, 60), inner(mid, 26))).astype(np.float32))[..., None]
        a = o[..., 3:].astype(np.float32) / 255
        o[..., :3] = (o[..., :3] * (1 - e) + np.array(rgb(lamp.ink), np.float32) * 255 * e * a).clip(0, 255).astype(np.uint8)
        return o

    def lit(self, lamp, ao=.55, line=.55, wrap=.0, mask=None, skin=('skin',)):
        """打好光的一张小图。返回 (RGBA uint8, 左, 上)：贴的时候原点落在你给的那一点上。"""
        if lamp.cel:
            ao = line = 0.0
        k = self.form(lamp, wrap) * (1 - ao * (1 - self.hollow()))
        c = self.albedo * (1 - .35 * ao * (1 - self.hollow(9.0)))[..., None] * (1 - line * self.contour())[..., None]
        # 皮肤的暗处往暖里走，不发灰；明暗交界那一带透一点红
        m = self.where(*skin)[..., None]
        edge = np.exp(-((k - .45) / .22) ** 2)[..., None]
        dark = (1 - k)[..., None]
        if not lamp.cel:
            c = np.where(m, c * (1 + dark * np.array([.12, -.02, -.10], np.float32) + edge * np.array([.04, -.03, -.04], np.float32)), c)
        a = self.on.astype(np.float32)
        a_all = a
        if mask is not None:
            a = a * mask
        s = self.ss
        h, w = self.depth.shape
        size = (w // s, h // s)
        shrink = lambda q: cv2.resize(q, size, interpolation=cv2.INTER_AREA)
        cover = shrink(a_all)
        rgba = np.dstack([shrink(c * a_all[..., None]) * 255, cover * 255]).clip(0, 255).astype(np.uint8)
        k = shrink(k * a_all) / np.maximum(cover, .02)
        o = relight(rgba, lamp, max(.5, self.scale), form=k)
        if lamp.ink:
            o = self._inked(o, lamp, shrink)
        if mask is not None:
            m = (shrink(a) / np.maximum(cover, .02)).clip(0, 1)[..., None]
            o = (o.astype(np.float32) * m + .5).astype(np.uint8)
        return o, -self.org[0] / s, -self.org[1] / s
