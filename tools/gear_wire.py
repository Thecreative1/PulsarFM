"""3D wireframe renderer for the gear illustrations: real geometry to a compact, animated SVG.

Surfaces are parameter grids (lathes, tubes, rounded boxes). A depth buffer removes hidden lines,
silhouettes come from the zero crossings of n.v so curves stay smooth, mesh lines are iso-parameter
curves, and solid areas are traced from an id buffer. Needs numpy and opencv-python; only
tools/gen_gear_art.py uses it, the site itself just serves the resulting SVG files.
"""
import math

import cv2
import numpy as np

SS = 4  # Depth buffer pixels per canvas unit.

# Palette chosen by the owner on 2026-11-04 (docs/DESIGN.md, "Creating a new illustration").
BG = "#0F1115"
FRAME = "#2A3442"
FILL = "#0A1A30"
MESH = "#1F8FFF"
CONTOUR = "#EAF4FF"
HOT = "#1FA2FF"
HOT_LINE = "#9FD8FF"


def rx(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def ry(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rz(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def transform(V, M=None, t=(0, 0, 0), s=None):
    if s is not None:
        V = V * np.asarray(s, float)
    if M is not None:
        V = V @ np.asarray(M).T
    return V + np.asarray(t, float)


def smooth(pts, per=6):
    """Catmull-Rom through pts; a third element 's' marks a sharp point. Returns samples, original indices, sharp indices."""
    P = [np.array(p[:2], float) for p in pts]
    sharp = [len(p) > 2 for p in pts]
    out, orig, crease = [], [], []
    n = len(P)
    for k in range(n - 1):
        p1, p2 = P[k], P[k + 1]
        p0 = p1 if (k == 0 or sharp[k]) else P[k - 1]
        p3 = p2 if (k + 2 >= n or sharp[k + 1]) else P[k + 2]
        orig.append(len(out))
        if sharp[k]:
            crease.append(len(out))
        for t in np.linspace(0, 1, per, endpoint=False):
            t2, t3 = t * t, t * t * t
            out.append(.5 * (2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    orig.append(len(out))
    if sharp[-1]:
        crease.append(len(out))
    out.append(P[-1])
    return np.array(out), orig, crease


class Part:
    def __init__(self, V, wrap_i=False, iso_i=(), iso_j=(), hard_i=(), hard_j=(), hot=False, iso_i_range=None):
        self.V, self.wrap_i = np.asarray(V, float), wrap_i
        self.iso_i, self.iso_j = list(iso_i), list(iso_j)
        self.hard_i, self.hard_j = list(hard_i), list(hard_j)
        self.hot, self.iso_i_range = hot, iso_i_range
        self.lines_extra = []

    def xf(self, M=None, t=(0, 0, 0), s=None):
        self.V = transform(self.V, M, t, s)
        self.lines_extra = [transform(line, M, t, s) for line in self.lines_extra]
        return self


class Model:
    """Parts plus loose 3D lines, moved together so objects can be composed into a scene."""

    def __init__(self):
        self.parts, self.decals, self.hot_decals = [], [], []

    def add(self, *items):
        for item in items:
            if isinstance(item, Model):
                self.parts += item.parts
                self.decals += item.decals
                self.hot_decals += item.hot_decals
            else:
                self.parts.append(item)
        return self

    def xf(self, M=None, t=(0, 0, 0), s=None):
        for part in self.parts:
            part.xf(M, t, s)
        self.decals = [transform(np.asarray(d, float), M, t, s) for d in self.decals]
        self.hot_decals = [transform(np.asarray(d, float), M, t, s) for d in self.hot_decals]
        return self


def lathe(profile, n=96, meridians=24, per=6, rings=None, hot=False):
    """Surface of revolution around Y. profile = [(r, h[, 's']), ...]."""
    S, orig, crease = smooth(profile, per)
    th = np.linspace(0, 2 * np.pi, n, endpoint=False)
    V = np.zeros((n, len(S), 3))
    V[:, :, 0] = np.outer(np.cos(th), S[:, 0])
    V[:, :, 1] = S[:, 1]
    V[:, :, 2] = np.outer(np.sin(th), S[:, 0])
    iso_j = orig if rings is None else rings
    iso_i = list(range(0, n, max(1, n // meridians))) if meridians else []
    hard = list(crease)
    if S[0, 0] > .01:
        hard.append(0)
    if S[-1, 0] > .01:
        hard.append(len(S) - 1)
    return Part(V, wrap_i=True, iso_i=iso_i, iso_j=iso_j, hard_j=hard, hot=hot)


def tube(path, a=4, b=None, n=20, up=(0, 0, 1), rings=8, long=6, caps=True, hot=False, scale=None):
    """Sweep an ellipse (a along the normal, b along the binormal) along path."""
    path = np.asarray(path, float)
    b = a if b is None else b
    m = len(path)
    T = np.gradient(path, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
    N = np.zeros_like(path)
    n0 = np.cross(T[0], up)
    if np.linalg.norm(n0) < 1e-3:
        n0 = np.cross(T[0], (0, 1, 0))
    N[0] = n0 / np.linalg.norm(n0)
    for k in range(1, m):
        v = N[k - 1] - T[k] * np.dot(N[k - 1], T[k])
        N[k] = v / (np.linalg.norm(v) + 1e-9)
    B = np.cross(T, N)
    th = np.linspace(0, 2 * np.pi, n, endpoint=False)
    sc = np.ones(m) if scale is None else np.asarray(scale, float)
    V = np.stack([path[k] + sc[k] * (np.outer(np.cos(th), N[k]) * a + np.outer(np.sin(th), B[k]) * b) for k in range(m)], axis=1)
    if caps:
        V = np.concatenate([np.repeat(path[0][None, None, :], n, 0), V, np.repeat(path[-1][None, None, :], n, 0)], axis=1)
        hard = [1, m]
        iso_j = list(np.linspace(1, m, rings, dtype=int))
    else:
        hard = [0, m - 1]
        iso_j = list(np.linspace(0, m - 1, rings, dtype=int))
    iso_i = list(range(0, n, max(1, n // long))) if long else []
    return Part(V, wrap_i=True, iso_i=iso_i, iso_j=iso_j, hard_j=hard, hot=hot)


def rbox(w, h, d, r=12, chamfer=4, n_side=10, spacing=0, side_rings=0, hot=False):
    """Rounded box centred on the origin. Grid: i walks the perimeter, j goes bottom centre, side, top centre.
    spacing draws vertical mesh lines on the sides, side_rings horizontal ones."""
    per, starts = [], []
    k = 48

    def edge(p, q, length):
        starts.append((len(per), length))
        for t in np.linspace(0, 1, k, endpoint=False):
            per.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))

    def arc(cx, cz, a0):
        for t in np.linspace(0, np.pi / 2, n_side, endpoint=False):
            per.append((cx + r * math.cos(a0 + t), cz + r * math.sin(a0 + t)))

    x, z = w / 2 - r, d / 2 - r
    edge((x + r, -z), (x + r, z), 2 * z); arc(x, z, 0)
    edge((x, z + r), (-x, z + r), 2 * x); arc(-x, z, np.pi / 2)
    edge((-x - r, z), (-x - r, -z), 2 * z); arc(-x, -z, np.pi)
    edge((-x, -z - r), (x, -z - r), 2 * x); arc(x, -z, 3 * np.pi / 2)
    per = np.array(per)
    prof = [(0.0, -h / 2), (.5, -h / 2), (.9, -h / 2)]
    for t in np.linspace(0, np.pi / 2, 5)[1:]:
        prof.append((.9 + .1 * math.sin(t), -h / 2 + chamfer * (1 - math.cos(t))))
    j_side_start = len(prof) - 1
    for t in np.linspace(-h / 2 + chamfer, h / 2 - chamfer, 8)[1:]:
        prof.append((1.0, t))
    j_side_end = len(prof) - 1
    for t in np.linspace(0, np.pi / 2, 5)[1:]:
        prof.append((1 - chamfer / max(w, d) * 2 * (1 - math.cos(t)), h / 2 - chamfer + chamfer * math.sin(t)))
    prof += [(.5, h / 2), (0.0, h / 2)]
    prof = np.array(prof)
    V = np.zeros((len(per), len(prof), 3))
    V[:, :, 0] = np.outer(per[:, 0], prof[:, 0])
    V[:, :, 1] = prof[:, 1]
    V[:, :, 2] = np.outer(per[:, 1], prof[:, 0])
    iso_i = []
    if spacing:
        for start, length in starts:
            count = max(1, round(length / spacing))
            iso_i += [start + int(k * q / count) for q in range(1, count)]
    iso_j = list(np.linspace(j_side_start, j_side_end, side_rings + 2, dtype=int)[1:-1]) if side_rings else []
    return Part(V, wrap_i=True, iso_i=iso_i, iso_j=iso_j, iso_i_range=(j_side_start, j_side_end), hot=hot)


def plate(u, v, origin=(0, 0, 0), nu=0, nv=0, hot=False):
    """Flat rectangle from origin along the full vectors u and v, optional inner mesh lines."""
    o, u, v = np.asarray(origin, float), np.asarray(u, float), np.asarray(v, float)
    V = np.array([[o, o + v], [o + u, o + u + v]])
    part = Part(V, hard_i=[0, 1], hard_j=[0, 1], hot=hot)
    part.lines_extra = [np.array([o + u * q / nu, o + u * q / nu + v]) for q in range(1, nu)] + \
                       [np.array([o + v * q / nv, o + v * q / nv + u]) for q in range(1, nv)]
    return part


def grid(origin, u, v, nu, nv):
    """Inner lines of a grid on a flat face, returned as decals."""
    o, u, v = np.asarray(origin, float), np.asarray(u, float), np.asarray(v, float)
    return [np.array([o + u * q / nu, o + u * q / nu + v]) for q in range(1, nu)] + \
           [np.array([o + v * q / nv, o + v * q / nv + u]) for q in range(1, nv)]


class Scene(Model):
    def __init__(self, yaw=-30, pitch=20, dist=1000, center=(0, 0, 0), w=480, h=360, box=(64, 36, 416, 306)):
        super().__init__()
        self.R = rx(math.radians(pitch)) @ ry(math.radians(yaw))
        self.yaw, self.pitch = yaw, pitch
        self.c = np.array(center, float)
        self.D, self.f = dist, float(dist)
        self.w, self.h, self.box = w, h, box
        self.sc = (w / 2, h / 2)

    def turn(self, dyaw=0, dpitch=0):
        """Same object from another angle."""
        self.yaw += dyaw
        self.pitch += dpitch
        self.R = rx(math.radians(self.pitch)) @ ry(math.radians(self.yaw))
        return self

    def view(self, P):
        # Camera sits on +Z looking at the origin, so +Z is towards the viewer.
        Q = (np.asarray(P) - self.c) @ self.R.T
        return Q * np.array([1, 1, -1]) + np.array([0, 0, self.D])

    def proj(self, Q):
        z = Q[..., 2]
        return np.stack([self.sc[0] + self.f * Q[..., 0] / z, self.sc[1] - self.f * Q[..., 1] / z, z], axis=-1)

    def fit(self):
        """Scale and centre the projection so the whole object lands inside the box."""
        pts = np.concatenate([self.proj(self.view(p.V)).reshape(-1, 3) for p in self.parts])
        x0, y0, x1, y1 = pts[:, 0].min(), pts[:, 1].min(), pts[:, 0].max(), pts[:, 1].max()
        b = self.box
        k = min((b[2] - b[0]) / (x1 - x0), (b[3] - b[1]) / (y1 - y0))
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        self.f *= k
        self.sc = ((b[0] + b[2]) / 2 - (cx - self.sc[0]) * k, (b[1] + b[3]) / 2 - (cy - self.sc[1]) * k)

    # ---- depth + id buffer
    def raster(self):
        zb = np.full((self.h * SS, self.w * SS), np.inf, np.float32)
        ids = np.zeros((self.h * SS, self.w * SS), np.int16)
        for pid, part in enumerate(self.parts, 1):
            S = self.proj(self.view(part.V))
            S[..., :2] *= SS
            ni, nj = S.shape[:2]
            imax = ni if part.wrap_i else ni - 1
            for i in range(imax):
                i2 = (i + 1) % ni
                for j in range(nj - 1):
                    a, b, c, d = S[i, j], S[i2, j], S[i2, j + 1], S[i, j + 1]
                    self._tri(zb, ids, a, b, c, pid)
                    self._tri(zb, ids, a, c, d, pid)
        self.zb, self.ids = zb, ids
        self.zb_soft = cv2.dilate(np.where(np.isinf(zb), 1e6, zb), np.ones((5, 5), np.uint8))

    @staticmethod
    def _tri(zb, ids, a, b, c, pid):
        x0, x1 = int(max(min(a[0], b[0], c[0]), 0)), int(min(max(a[0], b[0], c[0]) + 1, zb.shape[1] - 1))
        y0, y1 = int(max(min(a[1], b[1], c[1]), 0)), int(min(max(a[1], b[1], c[1]) + 1, zb.shape[0] - 1))
        if x1 < x0 or y1 < y0:
            return
        den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(den) < 1e-6:
            return
        X, Y = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5)
        l1 = ((b[1] - c[1]) * (X - c[0]) + (c[0] - b[0]) * (Y - c[1])) / den
        l2 = ((c[1] - a[1]) * (X - c[0]) + (a[0] - c[0]) * (Y - c[1])) / den
        l3 = 1 - l1 - l2
        m = (l1 >= -1e-3) & (l2 >= -1e-3) & (l3 >= -1e-3)
        if not m.any():
            return
        z = 1 / (l1 / a[2] + l2 / b[2] + l3 / c[2])
        sub = zb[y0:y1 + 1, x0:x1 + 1]
        upd = m & (z < sub)
        sub[upd] = z[upd]
        ids[y0:y1 + 1, x0:x1 + 1][upd] = pid

    # ---- visibility
    def runs(self, P3, step=1.0, bias=1.6, soft=False, gap=0):
        """Split a 3D polyline into visible 2D runs; gaps up to `gap` samples are bridged."""
        Q = self.proj(self.view(np.asarray(P3)))
        buf = self.zb_soft if soft else self.zb
        pts = []
        for k in range(len(Q) - 1):
            a, b = Q[k], Q[k + 1]
            n = max(1, int(np.hypot(*(b[:2] - a[:2])) / step))
            for t in np.linspace(0, 1, n, endpoint=False):
                # Depth is only linear in screen space as 1/z.
                z = 1 / (1 / a[2] + (1 / b[2] - 1 / a[2]) * t)
                pts.append(np.array([a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, z]))
        pts.append(Q[-1])
        vis = []
        for p in pts:
            x, y = int(p[0] * SS), int(p[1] * SS)
            vis.append(0 <= x < self.w * SS and 0 <= y < self.h * SS and p[2] <= buf[y, x] + bias)
        k, n = 0, len(pts)
        while k < n and gap:
            if vis[k]:
                k += 1
                continue
            e = k
            while e < n and not vis[e]:
                e += 1
            if e - k <= gap and k > 0 and e < n:
                vis[k:e] = [True] * (e - k)
            k = e
        out, cur = [], []
        for p, v in zip(pts, vis):
            if v:
                cur.append(p[:2].copy())
            elif cur:
                out.append(cur)
                cur = []
        if cur:
            out.append(cur)
        return [np.array(r) for r in out if len(r) > 1]

    # ---- smooth silhouettes
    def silhouette(self, part):
        Q = self.view(part.V)
        ni, nj = Q.shape[:2]
        du = np.roll(Q, -1, 0) - np.roll(Q, 1, 0) if part.wrap_i else np.gradient(Q, axis=0)
        dv = np.gradient(Q, axis=1)
        Nrm = np.cross(du, dv)
        f = -np.sum(Nrm * Q, axis=-1)  # Camera at the origin.
        norm = np.linalg.norm(Nrm, axis=-1) * np.linalg.norm(Q, axis=-1)
        f = np.where(norm > 1e-6, f / (norm + 1e-9), np.nan)
        imax = ni if part.wrap_i else ni - 1
        crossing, graph = {}, {}

        def edge_pt(i1, j1, i2, j2):
            key = tuple(sorted(((i1, j1), (i2, j2))))
            if key not in crossing:
                f1, f2 = f[i1, j1], f[i2, j2]
                crossing[key] = part.V[i1, j1] + (part.V[i2, j2] - part.V[i1, j1]) * (f1 / (f1 - f2))
            return key

        for i in range(imax):
            i2 = (i + 1) % ni
            for j in range(nj - 1):
                corners = [(i, j), (i2, j), (i2, j + 1), (i, j + 1)]
                if any(np.isnan(f[c]) for c in corners):
                    continue
                pts = []
                for k in range(4):
                    c1, c2 = corners[k], corners[(k + 1) % 4]
                    if (f[c1] > 0) != (f[c2] > 0):
                        pts.append(edge_pt(*c1, *c2))
                if len(pts) == 2:
                    pairs = [(0, 1)]
                elif len(pts) == 4:
                    pairs = [(0, 1), (2, 3)]
                else:
                    continue
                for a, b in pairs:
                    graph.setdefault(pts[a], []).append(pts[b])
                    graph.setdefault(pts[b], []).append(pts[a])
        chains, used = [], set()
        for s in [k for k, v in graph.items() if len(v) == 1] + list(graph):
            if s in used:
                continue
            chain, cur = [s], s
            used.add(s)
            while True:
                nxt = [v for v in graph[cur] if v not in used]
                if not nxt:
                    break
                cur = nxt[0]
                used.add(cur)
                chain.append(cur)
            if len(chain) > 2 and chain[0] in graph[chain[-1]]:
                chain.append(chain[0])
            if len(chain) > 1:
                chains.append(np.array([crossing[c] for c in chain]))
        return chains

    # ---- line collection
    def lines(self):
        mesh, hot, contour = [], [], []
        for part in self.parts:
            target = hot if part.hot else mesh
            j0, j1 = part.iso_i_range or (0, part.V.shape[1] - 1)
            for i in part.iso_i:
                target += self.runs(part.V[i, j0:j1 + 1, :])
            for j in part.iso_j:
                line = part.V[:, j, :]
                target += self.runs(np.concatenate([line, line[:1]]) if part.wrap_i else line)
            for extra in part.lines_extra:
                target += self.runs(extra)
            for j in part.hard_j:
                line = part.V[:, j, :]
                contour += self.runs(np.concatenate([line, line[:1]]) if part.wrap_i else line, bias=2.2, soft=True, gap=3)
            for i in part.hard_i:
                contour += self.runs(part.V[i, :, :], bias=2.2, soft=True, gap=3)
            for chain in self.silhouette(part):
                contour += self.runs(chain, bias=2.6, soft=True, gap=4)
        for d in self.decals:
            mesh += self.runs(d)
        for d in self.hot_decals:
            hot += self.runs(d)
        return mesh, hot, contour

    @staticmethod
    def mask_path(mask, tol=.25):
        contours, _ = cv2.findContours(mask.astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
        out = []
        for c in contours:
            if cv2.contourArea(c) >= (SS * 3) ** 2:
                out.append(rdp_closed(c[:, 0, :].astype(float) / SS, tol))
        return out


def rdp(P, tol):
    if len(P) < 3:
        return P
    keep = np.zeros(len(P), bool)
    keep[0] = keep[-1] = True
    stack = [(0, len(P) - 1)]
    while stack:
        a, b = stack.pop()
        if b <= a + 1:
            continue
        seg = P[b] - P[a]
        L = np.hypot(*seg)
        d = P[a + 1:b] - P[a]
        dist = np.hypot(*d.T) if L < 1e-9 else np.abs(seg[0] * d[:, 1] - seg[1] * d[:, 0]) / L
        k = int(np.argmax(dist))
        if dist[k] > tol:
            k += a + 1
            keep[k] = True
            stack += [(a, k), (k, b)]
    return P[keep]


def rdp_closed(P, tol):
    n = len(P)
    if n < 8:
        return P
    return np.concatenate([rdp(P[: n // 2 + 1], tol), rdp(P[n // 2:], tol)[1:]])


def fmt(v):
    s = f"{v:.1f}"
    if s.endswith(".0"):
        s = s[:-2]
    if s.startswith("0."):
        s = s[1:]
    elif s.startswith("-0."):
        s = "-" + s[2:]
    return "0" if s in ("-0", "") else s


def join(nums):
    out = ""
    for n in nums:
        # A space is only needed when the next number could be read as part of the previous one.
        if out and not n.startswith("-") and not (n.startswith(".") and "." in out.split(" ")[-1].split("-")[-1]):
            out += " "
        out += n
    return out


def path_d(polys, tol=.18, closed=False, min_len=2.0):
    parts = []
    for P in polys:
        P = np.asarray(P)
        if not closed:
            if np.sum(np.hypot(*np.diff(P, axis=0).T)) < min_len:
                continue
            P = rdp(P, tol)
        R = np.round(P, 1)
        cur = R[0]
        nums = []
        for q in R[1:]:
            d = np.round(q - cur, 1)
            if d[0] == 0 and d[1] == 0:
                continue
            nums += [fmt(d[0]), fmt(d[1])]
            cur = q
        if nums:
            parts.append(f"M{fmt(R[0][0])} {fmt(R[0][1])}l{join(nums)}" + ("z" if closed else ""))
    return "".join(parts)


def clip_segment(a, b, w, h):
    """Liang-Barsky: the part of segment ab inside the canvas, or None."""
    t0, t1 = 0.0, 1.0
    dx, dy = b[0] - a[0], b[1] - a[1]
    for p, q in ((-dx, a[0]), (dx, w - a[0]), (-dy, a[1]), (dy, h - a[1])):
        if p == 0:
            if q < 0:
                return None
            continue
        r = q / p
        if p < 0:
            t0 = max(t0, r)
        else:
            t1 = min(t1, r)
        if t0 > t1:
            return None
    return (a[0] + dx * t0, a[1] + dy * t0), (a[0] + dx * t1, a[1] + dy * t1)


def tron_floor(w, h, yaw, horizon=.27, spacing=44, height=100, focal=1.17, far=2200):
    """Floor grid under a wide-angle camera of its own, for depth the object's long lens can't give.
    It shares the object's yaw so the grid runs along the object's edges. Returns (path, horizon y)."""
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    yh, F, near = h * horizon, h * focal, 40.0
    cx = w / 2

    def proj(x, z):
        return cx + F * (c * x + s * z) / (s * x - c * z), yh + F * height / (s * x - c * z)

    def segment(p, q):
        # Clip to the near and far planes in depth before projecting.
        dp, dq = s * p[0] - c * p[1], s * q[0] - c * q[1]
        if (dp < near and dq < near) or (dp > far and dq > far):
            return None
        for lim, below in ((near, True), (far, False)):
            for end in (0, 1):
                depth = dp if end == 0 else dq
                if (depth < lim) == below and depth != lim:
                    t = (lim - dp) / (dq - dp)
                    m = (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
                    if end == 0:
                        p, dp = m, lim
                    else:
                        q, dq = m, lim
        return clip_segment(proj(*p), proj(*q), w, h)

    d, R = [], far * 1.5
    offs = [(k + .5) * spacing for k in range(-int(R / spacing), int(R / spacing) + 1)]
    for o in offs:
        for seg in (segment((o, -R), (o, R)), segment((-R, o), (R, o))):
            if seg:
                (x0, y0), (x1, y1) = seg
                if abs(x1 - x0) + abs(y1 - y0) > 2:
                    d.append(f"M{x0:.0f} {y0:.0f}L{x1:.0f} {y1:.0f}")
    return "".join(d), yh


def render_stage(scene, title):
    """The object alone on a transparent canvas: the guide pages draw the floor behind it in CSS."""
    scene.box = (10, 10, 470, 350)
    scene.fit()
    scene.raster()
    mesh, hot, contour = scene.lines()
    fill = scene.mask_path(scene.ids > 0)
    hot_ids = [k for k, p in enumerate(scene.parts, 1) if p.hot]
    hot_fill = scene.mask_path(np.isin(scene.ids, hot_ids)) if hot_ids else []
    css = (f".m{{stroke:{MESH};stroke-width:.6;stroke-opacity:.62}}.c{{stroke:{CONTOUR};stroke-width:1.05}}"
           f".h{{stroke:{HOT_LINE};stroke-width:.6;stroke-opacity:.9}}"
           ".p{animation:p 2.8s ease-in-out infinite}@keyframes p{50%{opacity:.45}}"
           "@media (prefers-reduced-motion:reduce){*{animation:none!important}}")
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{scene.w}" height="{scene.h}" viewBox="0 0 {scene.w} {scene.h}" fill="none" stroke-linecap="round" stroke-linejoin="round">',
         "<!-- Generated by tools/gen_gear_art.py. Do not edit by hand. -->",
         f"<title>{title}</title><style>{css}</style>",
         f'<path fill="{FILL}" fill-rule="evenodd" d="{path_d(fill, closed=True)}"/>',
         f'<path class="m" d="{path_d(mesh)}"/>']
    if hot_fill:
        s.append(f'<path class="p" fill="{HOT}" fill-opacity=".5" fill-rule="evenodd" d="{path_d(hot_fill, closed=True)}"/>')
    if hot:
        s.append(f'<path class="h" d="{path_d(hot)}"/>')
    s.append(f'<path class="c" d="{path_d(contour)}"/></svg>')
    return "".join(s) + "\n"


def render(scene, title, floor_yaw=None):
    """floor_yaw overrides the grid's direction; 0 points it straight at the horizon."""
    scene.fit()
    scene.raster()
    mesh, hot, contour = scene.lines()
    fill = scene.mask_path(scene.ids > 0)
    hot_ids = [k for k, p in enumerate(scene.parts, 1) if p.hot]
    hot_fill = scene.mask_path(np.isin(scene.ids, hot_ids)) if hot_ids else []
    w, h = scene.w, scene.h
    floor, yh = tron_floor(w, h, scene.yaw if floor_yaw is None else floor_yaw)
    ys, xs = np.where(scene.ids > 0)
    gx, gy = (xs.min() + xs.max()) / 2 / SS, ys.max() / SS - 2
    grx = (xs.max() - xs.min()) / SS * .56
    css = (f".m{{stroke:{MESH};stroke-width:.6;stroke-opacity:.62}}.c{{stroke:{CONTOUR};stroke-width:1.15}}"
           f".h{{stroke:{HOT_LINE};stroke-width:.6;stroke-opacity:.9}}"
           ".p{animation:p 2.8s ease-in-out infinite}@keyframes p{50%{opacity:.45}}"
           "@media (prefers-reduced-motion:reduce){*{animation:none!important}}")
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none" stroke-linecap="round" stroke-linejoin="round">',
         "<!-- Generated by tools/gen_gear_art.py. Do not edit by hand. -->",
         f"<title>{title}</title><style>{css}</style>",
         f'<defs><clipPath id="r"><rect width="{w}" height="{h}" rx="20"/></clipPath>'
         f'<linearGradient id="f" gradientUnits="userSpaceOnUse" x1="0" y1="{yh:.0f}" x2="0" y2="{h}"><stop stop-color="{MESH}" stop-opacity="0"/><stop offset=".3" stop-color="{MESH}" stop-opacity=".3"/><stop offset="1" stop-color="{MESH}" stop-opacity=".62"/></linearGradient>'
         f'<linearGradient id="z" x1="0" y1="0" x2="0" y2="1"><stop stop-color="{MESH}" stop-opacity="0"/><stop offset=".6" stop-color="{MESH}" stop-opacity=".2"/><stop offset="1" stop-color="{MESH}" stop-opacity="0"/></linearGradient>'
         f'<linearGradient id="l"><stop stop-color="{HOT_LINE}" stop-opacity="0"/><stop offset=".5" stop-color="{HOT_LINE}" stop-opacity=".75"/><stop offset="1" stop-color="{HOT_LINE}" stop-opacity="0"/></linearGradient>'
         f'<radialGradient id="o"><stop stop-color="{HOT}" stop-opacity=".42"/><stop offset="1" stop-color="{HOT}" stop-opacity="0"/></radialGradient></defs>',
         f'<rect width="{w}" height="{h}" rx="20" fill="{BG}"/>',
         '<g clip-path="url(#r)">',
         f'<rect y="{yh - h * .2:.0f}" width="{w}" height="{h * .32:.0f}" fill="url(#z)"/>',
         f'<path id="g" stroke="url(#f)" stroke-width=".7" d="{floor}"/>',
         '<use href="#g" stroke-width="2.6" opacity=".22"/>',
         f'<rect y="{yh - .5:.1f}" width="{w}" height="1" fill="url(#l)"/>',
         f'<ellipse cx="{gx:.0f}" cy="{gy:.0f}" rx="{grx:.0f}" ry="{max(12, grx * .17):.0f}" fill="url(#o)"/>',
         "</g>"]
    s.append(f'<path fill="{FILL}" fill-rule="evenodd" d="{path_d(fill, closed=True)}"/>')
    s.append(f'<path class="m" d="{path_d(mesh)}"/>')
    if hot_fill:
        s.append(f'<path class="p" fill="{HOT}" fill-opacity=".5" fill-rule="evenodd" d="{path_d(hot_fill, closed=True)}"/>')
    if hot:
        s.append(f'<path class="h" d="{path_d(hot)}"/>')
    s.append(f'<path class="c" d="{path_d(contour)}"/>')
    s.append(f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="19.5" stroke="{FRAME}"/>')
    s.append("</svg>")
    return "".join(s) + "\n"
