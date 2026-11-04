"""Generate the wireframe gear illustrations: img/gear/*.svg and img/gear-editorial.svg.

Run: python tools/gen_gear_art.py [name ...]   (needs numpy and opencv-python)
Objects are generic shapes, never a copy of a real product. Rules: docs/DESIGN.md.
"""
import gzip
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gear_wire import Model, Scene, grid, lathe, plate, rbox, render, render_stage, rx, ry, rz, tube  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
FRONT = rx(math.pi / 2)  # Lathe axis Y -> +Z, facing the viewer.


def arc(cx, cy, cz, rx_, ry_, a0, a1, n=64):
    t = np.radians(np.linspace(a0, a1, n))
    return np.stack([cx + rx_ * np.cos(t), cy + ry_ * np.sin(t), np.full(n, cz)], 1)


def knob(r, h, ridges=12, hot=False):
    return lathe([(r, 0, "s"), (r, h * .8), (r * .82, h, "s"), (0, h, "s")], n=48, meridians=ridges, per=3, hot=hot)


def foot(r, h):
    return lathe([(r * .85, -h, "s"), (r, -h * .7), (r, 0, "s")], n=40, meridians=8, per=3)


# ---- Reusable objects -------------------------------------------------------------------------

def headphones(oval=1.24, cup=1.0, band=(3.6, 15), ears=False):
    m = Model()
    cx, cy = 104, -58
    m.add(tube(arc(0, cy + 26, 0, 122, 136, 6, 174, n=96), a=band[0], b=band[1], n=20, rings=26, long=4))
    pad_scale = np.minimum(1, np.minimum(np.linspace(0, 1, 64), np.linspace(1, 0, 64)) * 8 + .25)
    m.add(tube(arc(0, cy + 26, 0, 112, 126, 42, 138), a=7.5, b=band[1] - 2, n=20, rings=14, long=6, scale=pad_scale))
    for side in (-1, 1):
        shell = lathe([(0, 22, "s"), (14, 22), (27, 20.5), (37, 15), (43, 7), (45, -2, "s")], meridians=24)
        ring = lathe([(45, -2, "s"), (47, -7), (47, -13, "s")], meridians=0, per=3)
        cushion = lathe([(47, -13, "s"), (50, -18), (50, -28), (45, -35), (36, -37), (28, -34), (25, -27), (25, -20, "s")], meridians=24, per=5)
        baffle = lathe([(25, -20, "s"), (24, -13, "s")], meridians=0, per=2)
        driver = lathe([(24, -13, "s"), (12, -13), (0, -13, "s")], meridians=12, per=4, hot=True)
        for p in (shell, ring, cushion, baffle, driver):
            p.xf(s=(cup, cup, cup)).xf(M=rz(-side * math.pi / 2)).xf(s=(1, oval, 1)).xf(t=(side * cx, cy, 0))
            m.add(p)
        # Sleeve where the band enters the cup.
        sleeve = np.linspace([side * 119.5, cy + 58 * cup, 0], [side * 121.5, cy + 58 * cup + 28, 0], 14)
        m.add(tube(sleeve, a=5, b=18, n=20, rings=4, long=4))
    if ears:
        for side in (-1, 1):
            a = math.radians(90 - side * 34)
            pos = (122 * math.cos(a), cy + 26 + 136 * math.sin(a), 0)
            M = rz(a - math.pi / 2)
            m.add(lathe([(30, 0, "s"), (24, 14), (10, 44), (0, 52, "s")], n=48, meridians=12, per=4).xf(s=(1, 1, .34)).xf(M=M, t=pos))
            m.add(lathe([(17, 0, "s"), (13, 12), (5, 29), (0, 34, "s")], n=40, meridians=6, per=3, hot=True).xf(s=(1, 1, .2)).xf(M=M, t=pos).xf(t=(0, 0, 7)))
    return m


def turntable():
    m = Model()
    W, D, H = 300, 226, 36
    top = H / 2
    m.add(rbox(W, H, D, r=14, chamfer=5))
    for x in np.arange(-W / 2 + 25, W / 2, 25):
        m.decals.append(np.array([[x, top + .2, -D / 2 + 3], [x, top + .2, D / 2 - 3]]))
        m.decals.append(np.array([[x, -H / 2 + 3, D / 2 + .2], [x, H / 2 - 4, D / 2 + .2]]))
    for z in np.arange(-D / 2 + 25, D / 2 - 14, 25):
        m.decals.append(np.array([[-W / 2 + 3, top + .2, z], [W / 2 - 3, top + .2, z]]))
        m.decals.append(np.array([[W / 2 + .2, -H / 2 + 3, z], [W / 2 + .2, H / 2 - 4, z]]))
    for x, z in ((-W / 2 + 30, D / 2 - 26), (W / 2 - 30, D / 2 - 26), (-W / 2 + 30, -D / 2 + 26), (W / 2 - 30, -D / 2 + 26)):
        m.add(foot(15, 12).xf(t=(x, -H / 2, z)))
    # Platter and record.
    px, pz = -38, 2
    m.add(lathe([(100, top, "s"), (102, top + 3), (102, top + 12), (99, top + 14, "s"), (92, top + 14, "s")], n=144, meridians=36, per=3).xf(t=(px, 0, pz)))
    grooves = lathe([(92, top + 15, "s"), (31, top + 15, "s")], n=144, meridians=0, per=10, rings=list(range(0, 11)))
    grooves.hard_j = [0]
    m.add(grooves.xf(t=(px, 0, pz)))
    m.add(lathe([(31, top + 15.6, "s"), (16, top + 15.6), (0, top + 15.6, "s")], n=72, meridians=8, per=3, hot=True).xf(t=(px, 0, pz)))
    m.add(lathe([(3.4, top + 15.6, "s"), (3.4, top + 22), (0, top + 24, "s")], n=20, meridians=0, per=3).xf(t=(px, 0, pz)))
    # Tonearm: base, S-shaped tube, counterweight, headshell.
    ax, az = 112, -66
    m.add(lathe([(22, top, "s"), (22, top + 6, "s"), (15, top + 8), (10, top + 12), (8, top + 26), (0, top + 28, "s")], n=56, meridians=12, per=3).xf(t=(ax, 0, az)))
    ay = top + 25
    head = np.array([-4.0, ay - 6, 62.0])
    base = np.array([ax, ay, az], float)
    t = np.linspace(0, 1, 48)[:, None]
    mid1, mid2 = base + np.array([-16, 0, 74]), head + np.array([24, 0, -38])
    curve = (1 - t) ** 3 * base + 3 * (1 - t) ** 2 * t * mid1 + 3 * (1 - t) * t ** 2 * mid2 + t ** 3 * head
    m.add(tube(curve, a=3.1, n=12, rings=20, long=3, up=(0, 1, 0)))
    back_dir = (mid1 - base) / np.linalg.norm(mid1 - base)
    m.add(tube(np.linspace(base, base - back_dir * 12, 8), a=2.8, n=10, rings=3, long=0, up=(0, 1, 0)))
    m.add(tube(np.linspace(base - back_dir * 12, base - back_dir * 46, 14), a=10.5, n=28, rings=6, long=8, up=(0, 1, 0)))
    d = (head - mid2) / np.linalg.norm(head - mid2)
    m.add(tube(np.linspace(head, head + d * 30, 14), a=2.4, b=10, n=16, rings=5, long=4, up=(0, 1, 0)))
    drop = np.array([0, -6, 0])
    m.add(tube(np.linspace(head + d * 12 + drop, head + d * 27 + drop, 8), a=5, b=6.2, n=12, rings=3, long=4, up=(0, 1, 0)))
    # Controls.
    m.add(knob(13, 9).xf(t=(-122, top, 92)))
    m.add(knob(7, 6, ridges=6, hot=True).xf(t=(118, top, 92)))
    return m


def speaker(fine=True):
    """Bookshelf speaker, front on +Z, centred on the origin."""
    m = Model()
    W, H, D = 168, 268, 168
    m.add(rbox(W, H, D, r=10, chamfer=4))
    sp = 21 if fine else 42
    for x in np.arange(-W / 2 + sp, W / 2, sp):
        m.decals.append(np.array([[x, -H / 2 + 4, D / 2 + .2], [x, H / 2 - 4, D / 2 + .2]]))
    for y in np.arange(-H / 2 + sp, H / 2 - 8, sp):
        m.decals.append(np.array([[-W / 2 + 4, y, D / 2 + .2], [W / 2 - 4, y, D / 2 + .2]]))
        m.decals.append(np.array([[W / 2 + .2, y, -D / 2 + 4], [W / 2 + .2, y, D / 2 - 4]]))
    for z in np.arange(-D / 2 + sp, D / 2, sp):
        m.decals.append(np.array([[W / 2 + .2, -H / 2 + 4, z], [W / 2 + .2, H / 2 - 4, z]]))
    k = 1 if fine else 2
    for cy, parts in ((-52, [
        lathe([(66, 0, "s"), (66, 3), (64, 5, "s")], n=128, meridians=8, per=3),
        lathe([(64, 5, "s"), (60, 9), (54, 9), (50, 5, "s")], n=128, meridians=32 // k, per=4),
        lathe([(50, 5, "s"), (38, 4.2), (24, 3, "s")], n=128, meridians=24 // k, per=4, hot=True),
        lathe([(24, 3, "s"), (20, 6), (12, 9), (0, 10, "s")], n=72, meridians=10 // k, per=4),
    ]), (76, [
        lathe([(34, 0, "s"), (34, 3), (31, 5, "s")], n=96, meridians=8, per=3),
        lathe([(31, 5, "s"), (22, 3.4), (17, 3, "s")], n=96, meridians=16 // k, per=3),
        lathe([(17, 3, "s"), (12, 9), (6, 13), (0, 14, "s")], n=60, meridians=12 // k, per=4),
    ])):
        for p in parts:
            m.add(p.xf(M=FRONT, t=(0, cy, D / 2)))
    return m


def screen(w=320, h=190, d=12, nu=8, nv=5):
    """Flat TV or monitor on a centred foot; the panel's centre is the origin."""
    m = Model()
    # rbox builds its rounded corners around Y, so stand it up to round the screen corners.
    m.add(rbox(w, d, h, r=7, chamfer=2).xf(M=rx(math.pi / 2)))
    m.add(plate((w - 16, 0, 0), (0, h - 16, 0), (-w / 2 + 8, -h / 2 + 8, d / 2 + .6), nu=nu, nv=nv))
    return m


def stand_foot(y_top, y_floor, width):
    m = Model()
    m.add(tube(np.linspace([0, y_top, -2], [0, y_floor + 6, -2], 8), a=7, b=14, n=16, rings=3, long=4))
    m.add(rbox(width, 7, width * .46, r=9, chamfer=2, spacing=0).xf(t=(0, y_floor + 3.5, -2)))
    return m


def stereo_amp():
    m = Model()
    W, H, D = 320, 92, 230
    top, zf = H / 2, D / 2
    m.add(rbox(W, H, D, r=8, chamfer=3, side_rings=3))
    for z in np.arange(-D / 2 + 26, D / 2 - 14, 26):
        m.decals.append(np.array([[W / 2 + .2, -H / 2 + 3, z], [W / 2 + .2, H / 2 - 3, z]]))
    # Vents on top.
    for z in np.arange(-D / 2 + 22, D / 2 - 18, 13):
        m.decals.append(np.array([[-W / 2 + 26, top + .2, z], [W / 2 - 26, top + .2, z]]))
    for x, z in ((-W / 2 + 34, D / 2 - 30), (W / 2 - 34, D / 2 - 30), (-W / 2 + 34, -D / 2 + 30), (W / 2 - 34, -D / 2 + 30)):
        m.add(foot(14, 10).xf(t=(x, -H / 2, z)))
    # Front: needle meter, big volume knob, small knobs.
    mx, my, mw, mh = -46, 4, 104, 56
    m.add(plate((mw, 0, 0), (0, mh, 0), (mx - mw / 2, my - mh / 2, zf + 1), hot=True))
    scale = arc(mx, my - mh / 2 + 6, zf + 1.6, 40, 34, 40, 140, n=20)
    m.hot_decals.append(scale)
    for a in range(40, 141, 20):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        m.hot_decals.append(np.array([[mx + 40 * c, my - mh / 2 + 6 + 34 * s, zf + 1.6], [mx + 45 * c, my - mh / 2 + 6 + 39 * s, zf + 1.6]]))
    a = math.radians(72)
    m.hot_decals.append(np.array([[mx, my - mh / 2 + 6, zf + 1.6], [mx + 44 * math.cos(a), my - mh / 2 + 6 + 38 * math.sin(a), zf + 1.6]]))
    m.add(knob(31, 15, ridges=24).xf(M=FRONT, t=(84, 0, zf)))
    m.add(knob(11, 8, ridges=8).xf(M=FRONT, t=(-128, 16, zf)))
    m.add(knob(11, 8, ridges=8).xf(M=FRONT, t=(-128, -18, zf)))
    m.add(knob(7, 5, ridges=6).xf(M=FRONT, t=(138, -28, zf)))
    return m


def phono_preamp():
    m = Model()
    W, H, D = 112, 30, 84
    m.add(rbox(W, H, D, r=6, chamfer=2, spacing=20))
    m.add(knob(8, 6, ridges=8).xf(M=FRONT, t=(26, 0, D / 2)))
    m.add(knob(4, 2, ridges=4, hot=True).xf(M=FRONT, t=(-30, 0, D / 2)))
    return m


def audio_interface():
    m = Model()
    W, H, D = 214, 58, 132
    top, zf = H / 2, D / 2
    m.add(rbox(W, H, D, r=8, chamfer=3, spacing=26, side_rings=1))
    for z in np.arange(-D / 2 + 22, D / 2 - 8, 22):
        m.decals.append(np.array([[-W / 2 + 6, top + .2, z], [W / 2 - 6, top + .2, z]]))
    m.add(knob(30, 12, ridges=24).xf(t=(60, top, 2)))
    m.add(lathe([(22, top + 12.4, "s"), (0, top + 12.4, "s")], n=48, meridians=8, per=3, hot=True).xf(t=(60, 0, 2)))
    m.add(knob(13, 9, ridges=10).xf(t=(-30, top, 22)))
    m.add(knob(13, 9, ridges=10).xf(t=(-74, top, 22)))
    for k in range(6):
        m.add(plate((5, 0, 0), (0, 0, 7), (-82 + k * 9, top + 1, -38), hot=True))
    # Combo inputs on the front.
    for x in (-64, -22):
        m.add(lathe([(15, 0, "s"), (15, 2.5, "s"), (10, 2.5, "s"), (8, 1, "s")], n=48, meridians=0, per=2).xf(M=FRONT, t=(x, 0, zf)))
    return m


def portable_speaker():
    m = Model()
    prof = [(0, -128, "s"), (30, -128), (52, -124), (60, -116), (62, -104), (62, -70), (62, -35), (62, 0), (62, 35), (62, 70), (62, 104), (60, 116), (52, 124), (30, 128), (0, 128, "s")]
    body = lathe(prof, n=96, meridians=28, per=4)
    m.add(body.xf(M=rz(-math.pi / 2)))
    radiator = lathe([(42, 128.5, "s"), (32, 130.5), (18, 131), (0, 131, "s")], n=72, meridians=12, per=4, hot=True)
    m.add(radiator.xf(M=rz(-math.pi / 2)))
    trim = lathe([(44, 128, "s"), (44, 130.5), (42, 131.5, "s")], n=72, meridians=0, per=2)
    m.add(trim.xf(M=rz(-math.pi / 2)))
    strap = np.array([[x, 61 + 20 * (1 - (x / 96) ** 2) ** .6, 0] for x in np.linspace(-96, 96, 48)])
    m.add(tube(strap, a=2.4, b=12, n=14, rings=14, long=2, up=(0, 0, 1)))
    for x in (-34, 0, 34):
        m.add(knob(8, 3, ridges=4).xf(t=(x, 61.4, 42)).xf(M=rx(math.radians(36))))
    return m


def earbud():
    """Stem earbud, head at the origin, stem down, tip towards +Z."""
    m = Model()
    head = lathe([(0, -15, "s"), (10, -13.5), (15.5, -6), (16.5, 1), (14, 8), (8, 13), (0, 15, "s")], n=72, meridians=14, per=4)
    m.add(head.xf(s=(1, 1, 1.32)))
    m.add(tube(np.linspace([0, 1, 18], [0, 1, 26], 6), a=6.6, n=20, rings=2, long=4, up=(0, 1, 0)))
    m.add(lathe([(5.5, 24, "s"), (9.5, 25.5), (10.5, 29), (8, 33), (0, 34.5, "s")], n=48, meridians=6, per=3, hot=True).xf(M=FRONT, t=(0, 1, 0)))
    stem = np.array([[0, y, -7 + .0016 * (y + 8) ** 2] for y in np.linspace(-8, -60, 30)])
    m.add(tube(stem, a=7.6, b=6.4, n=20, rings=6, long=6, up=(0, 0, 1), scale=np.linspace(1.04, .9, 30)))
    return m


def earbud_case():
    m = Model()
    W, H, D = 128, 44, 70
    m.add(rbox(W, H, D, r=32, chamfer=11, spacing=14, side_rings=2))
    # Lid hinged at the back of the shell, opened past vertical.
    lid = rbox(W, 26, D, r=32, chamfer=10, spacing=14, side_rings=1)
    lid.xf(t=(0, 13, D / 2)).xf(M=rx(math.radians(-104))).xf(t=(0, H / 2, -D / 2))
    m.add(lid)
    m.add(plate((6, 0, 0), (0, 0, 4), (-3, H / 2 + .8, 21), hot=True))
    m.add(lathe([(16, H / 2 + .5, "s"), (0, H / 2 + .5, "s")], n=40, meridians=0, per=2, hot=True).xf(t=(-26, 0, -4)))
    m.add(lathe([(16, H / 2 + .5, "s"), (0, H / 2 + .5, "s")], n=40, meridians=0, per=2, hot=True).xf(t=(26, 0, -4)))
    return m


def coiled_cable():
    m = Model()
    t = np.linspace(0, 1, 240)
    turns = 4
    helix = np.stack([-74 + 148 * t, 50 + 46 * np.cos(2 * np.pi * turns * t), 46 * np.sin(2 * np.pi * turns * t)], 1)
    start, end = helix[0], helix[-1]
    dongle_back = np.array([-164.0, 2, 34])
    lead_a = np.array([dongle_back + (start - dongle_back) * q + np.array([0, -12 * math.sin(q * math.pi), 0]) for q in np.linspace(0, 1, 24, endpoint=False)])
    jack_base = np.array([162.0, -8, 22])
    lead_b = np.array([end + (jack_base - end) * q + np.array([0, -30 * math.sin(q * math.pi), 0]) for q in np.linspace(0, 1, 24)[1:]])
    m.add(tube(np.concatenate([lead_a, helix, lead_b]), a=5.6, n=12, rings=56, long=2, up=(0, 1, 0)))
    # USB-C DAC dongle lying flat.
    dongle = Model()
    dongle.add(rbox(54, 21, 112, r=10, chamfer=4, spacing=22))
    dongle.add(rbox(20, 8, 28, r=3, chamfer=1).xf(t=(0, 0, 68)))
    dongle.add(plate((20, 0, 0), (0, 0, 8), (-10, 11.4, 18), hot=True))
    m.add(dongle.xf(t=(-164, 0, 90)))
    # 3.5 mm jack, standing up at the other end.
    jack = lathe([(4, -12, "s"), (6, -2), (9, 6, "s"), (15, 10, "s"), (16, 26), (16, 58), (13, 66, "s"), (6.4, 67, "s"), (6.4, 96, "s"), (5, 97.5, "s"), (6.4, 99, "s"), (6.4, 118, "s"), (5, 119.5, "s"), (6.4, 121, "s"), (6.2, 132), (3.4, 140), (0, 142, "s")], n=48, meridians=12, per=2)
    band = lathe([(16.4, 34, "s"), (16.4, 46, "s")], n=48, meridians=8, per=2, hot=True)
    k = 1.42
    m.add(jack.xf(s=(k, k, k)).xf(t=(162, -8, 22)), band.xf(s=(k, k, k)).xf(t=(162, -8, 22)))
    return m


def gift_box():
    m = Model()
    W, H, D = 204, 122, 204
    Lw, Lh = 226, 36
    m.add(rbox(W, H, D, r=5, chamfer=2).xf(t=(0, H / 2, 0)))
    lid_y = H + Lh / 2
    m.add(rbox(Lw, Lh, Lw, r=6, chamfer=2).xf(t=(0, lid_y, 0)))
    top = H + Lh
    rib = 34
    m.decals += grid((-W / 2 + 2, 2, D / 2 + .2), (W - 4, 0, 0), (0, H - 4, 0), 8, 5)
    m.decals += grid((W / 2 + .2, 2, -D / 2 + 2), (0, 0, D - 4), (0, H - 4, 0), 8, 5)
    m.decals += grid((-Lw / 2 + 3, top + .2, -Lw / 2 + 3), (Lw - 6, 0, 0), (0, 0, Lw - 6), 9, 9)
    off = 2.4
    m.add(plate((rib, 0, 0), (0, H, 0), (-rib / 2, 0, D / 2 + off), hot=True))
    m.add(plate((0, 0, rib), (0, H, 0), (W / 2 + off, 0, -rib / 2), hot=True))
    m.add(plate((rib, 0, 0), (0, Lh, 0), (-rib / 2, H, Lw / 2 + off), hot=True))
    m.add(plate((0, 0, rib), (0, Lh, 0), (Lw / 2 + off, H, -rib / 2), hot=True))
    m.add(plate((rib, 0, 0), (0, 0, Lw), (-rib / 2, top + off, -Lw / 2), hot=True))
    m.add(plate((Lw, 0, 0), (0, 0, rib), (-Lw / 2, top + off, -rib / 2), hot=True))
    # Bow: two flat ribbon loops and a knot.
    ty = top + off
    for side in (-1, 1):
        t = np.linspace(0, 2 * np.pi, 72)
        loop = np.stack([side * (46 * (1 - np.cos(t)) + 2), ty + 8 + 46 * np.sin(t) * (.5 + .5 * (1 - np.cos(t)) / 2) + 18 * (1 - np.cos(t)) / 2, 6 * np.sin(t)], 1)
        m.add(tube(loop, a=2.2, b=13, n=12, rings=20, long=2, up=(0, 0, 1), caps=False))
    m.add(lathe([(0, ty, "s"), (12, ty + 2), (16, ty + 10), (12, ty + 18), (0, ty + 21, "s")], n=48, meridians=12, per=3, hot=True))
    return m


def record_stack():
    """Two LP sleeves and a record lying on top; floor at y=0."""
    m = Model()
    S = 170
    m.add(rbox(S, 5, S, r=3, chamfer=1).xf(M=ry(math.radians(8)), t=(0, 2.5, 0)))
    m.add(rbox(S, 5, S, r=3, chamfer=1).xf(M=ry(math.radians(-7)), t=(4, 7.5, 2)))
    m.add(lathe([(74, 10, "s"), (74, 12.4, "s"), (26, 12.4, "s")], n=120, meridians=0, per=8, rings=list(range(8, 17, 2))).xf(t=(4, 0, 2)))
    m.add(lathe([(26, 12.8, "s"), (0, 12.8, "s")], n=60, meridians=6, per=3, hot=True).xf(t=(4, 0, 2)))
    return m


# ---- Scenes -----------------------------------------------------------------------------------

def scene_auscultadores():
    return Scene(yaw=-33, pitch=9).add(headphones())


def scene_criancas():
    return Scene(yaw=-30, pitch=9).add(headphones(oval=1.05, cup=.86, band=(5, 17), ears=True))


def scene_gira_discos():
    return Scene(yaw=-24, pitch=33, dist=1100, center=(0, 8, 0)).add(turntable())


def scene_microfones():
    sc = Scene(yaw=-24, pitch=12, center=(0, 8, 0))
    tilt = rx(math.radians(-13))
    pivot = np.array([0, -8, 0])

    def cap(part):
        # Capsule tilts back around the yoke pivot, the way a studio mic sits.
        part.xf(t=-pivot).xf(M=tilt, t=pivot)
        sc.add(part)

    cap(lathe([(0, -48, "s"), (24, -48, "s"), (30, -44), (33, -32), (33, 18, "s")], meridians=24, per=4))
    cap(lathe([(33, 18, "s"), (37, 20, "s"), (37, 30, "s"), (35, 32, "s")], meridians=0, per=2, hot=True))
    grille = lathe([(35, 32, "s"), (40, 44), (44, 62), (45, 82), (44, 102), (40, 120), (33, 134), (24, 145), (14, 152), (0, 155, "s")], meridians=32)
    grille.iso_j = list(range(0, grille.V.shape[1], 4))
    cap(grille)
    # U-shaped yoke from the stem to two pivots on the can.
    t = np.radians(np.linspace(-90, 90, 56))
    fork = np.stack([54 * np.sin(t), -8 - 58 * np.cos(t), np.zeros(56)], 1)
    sc.add(tube(fork, a=3.6, b=7, n=12, rings=12, long=3))
    for side in (-1, 1):
        sc.add(tube(np.linspace([side * 30, -8, 0], [side * 62, -8, 0], 8), a=4.2, n=16, rings=2, long=4, up=(0, 1, 0)))
        sc.add(tube(np.linspace([side * 58, -8, 0], [side * 66, -8, 0], 6), a=9, n=24, rings=2, long=8, up=(0, 1, 0)))
    # Stand: stem, collar and weighted base.
    sc.add(tube(np.linspace([0, -64, 0], [0, -130, 0], 20), a=5, n=20, rings=6, long=6))
    sc.add(lathe([(9, -116, "s"), (9, -100), (6, -96, "s")], n=28, meridians=8, per=3))
    sc.add(lathe([(0, -146, "s"), (78, -146, "s"), (80, -142), (78, -137), (52, -131), (14, -127), (6, -122, "s")], n=120, meridians=30, per=4))
    return sc


def scene_colunas():
    return Scene(yaw=-28, pitch=14).add(portable_speaker())


def scene_colunas_pc():
    sc = Scene(yaw=-16, pitch=14, center=(0, 90, 0))
    sc.add(screen(270, 158, 10, nu=9, nv=5).xf(t=(0, 138, -50)))
    sc.add(stand_foot(60, 0, 118).xf(t=(0, 0, -50)))
    for side in (-1, 1):
        sc.add(speaker(fine=False).xf(s=(.52, .52, .52)).xf(M=ry(math.radians(-side * 13)), t=(side * 196, 70, -10)))
    kb = rbox(176, 7, 62, r=5, chamfer=2).xf(t=(0, 4, 48))
    sc.add(kb)
    sc.decals += grid((-84, 7.8, 21), (168, 0, 0), (0, 0, 54), 14, 4)
    return sc


def scene_soundbars():
    sc = Scene(yaw=-20, pitch=9, center=(0, 100, 0))
    sc.add(screen(360, 206, 12, nu=10, nv=6).xf(t=(0, 146, -46)))
    sc.add(stand_foot(44, 12, 150).xf(t=(0, 0, -46)))
    bar = Model()
    W, H, D = 400, 38, 58
    bar.add(rbox(W, H, D, r=14, chamfer=5, spacing=20))
    for y in (-8, 0, 8):
        bar.decals.append(np.array([[-W / 2 + 14, y, D / 2 + .2], [W / 2 - 14, y, D / 2 + .2]]))
    for x in (-132, -66, 0, 66, 132):
        bar.add(lathe([(12, 0, "s"), (12, 2.2, "s"), (9, 3, "s")], n=40, meridians=0, per=2).xf(M=FRONT, t=(x, 0, D / 2)))
        bar.add(lathe([(9, 3, "s"), (0, 3, "s")], n=40, meridians=6, per=2, hot=True).xf(M=FRONT, t=(x, 0, D / 2)))
    sc.add(bar.xf(t=(0, 19, 26)))
    return sc


def scene_televisao():
    sc = Scene(yaw=-22, pitch=10, center=(0, 90, 0))
    sc.add(screen(300, 176, 12, nu=9, nv=5).xf(t=(-74, 126, -76)))
    sc.add(stand_foot(38, 0, 128).xf(t=(-74, 0, -76)))
    # Headphones hanging on a transmitter base in the foreground.
    bx, bz = 112, 44
    sc.add(lathe([(58, 0, "s"), (60, 3), (60, 10), (56, 14, "s"), (14, 16), (9, 20, "s")], n=96, meridians=24, per=3).xf(t=(bx, 0, bz)))
    sc.add(plate((14, 0, 0), (0, 0, 5), (bx - 7, 15, bz + 30), hot=True))
    sc.add(tube(np.linspace([bx, 18, bz], [bx, 150, bz], 16), a=5, n=16, rings=5, long=4))
    sc.add(headphones().xf(s=(.62, .62, .62)).xf(M=ry(math.radians(8)), t=(bx, 92, bz)))
    return sc


def scene_amplificacao():
    sc = Scene(yaw=-27, pitch=20, center=(0, 20, 0))
    sc.add(stereo_amp())
    sc.add(phono_preamp().xf(t=(-74, 46 + 15, -22)))
    return sc


def scene_home_studio():
    sc = Scene(yaw=-26, pitch=18, center=(0, 80, 0))
    sc.add(speaker(fine=False).xf(s=(.8, .8, .8)).xf(M=ry(math.radians(10)), t=(-124, 107, -46)))
    sc.add(audio_interface().xf(t=(74, 29, 62)))
    return sc


def scene_acessorios():
    return Scene(yaw=-36, pitch=20, center=(0, 30, 20)).add(coiled_cable())


def scene_presentes():
    return Scene(yaw=-32, pitch=22, center=(0, 100, 0)).add(gift_box())


def scene_auriculares():
    sc = Scene(yaw=-16, pitch=16, center=(0, 20, 0))
    sc.add(earbud_case().xf(s=(1.5, 1.5, 1.5)).xf(t=(0, -68, -10)))
    k = 1.6
    sc.add(earbud().xf(s=(k, k, k)).xf(M=rz(math.radians(10)) @ ry(math.radians(-62)), t=(-76, 58, 40)))
    sc.add(earbud().xf(s=(k, k, k)).xf(M=rz(math.radians(-10)) @ ry(math.radians(80)), t=(76, 58, 40)))
    return sc


def scene_hero():
    sc = Scene(yaw=-18, pitch=24, dist=1400, center=(0, 40, 0), w=720, h=520, box=(40, 34, 680, 486))
    floor = -30
    for side in (-1, 1):
        sc.add(speaker(fine=False).xf(s=(.92, .92, .92)).xf(M=ry(math.radians(-side * 10)), t=(side * 212, floor + 123, -150)))
    sc.add(turntable().xf(t=(0, 0, 30)))
    sc.add(record_stack().xf(s=(.8, .8, .8)).xf(M=ry(math.radians(-14)), t=(-196, floor, 196)))
    sc.add(headphones().xf(s=(.62, .62, .62)).xf(M=ry(math.radians(-18)), t=(206, floor + 71, 172)))
    return sc


VIEWS = ((17, 5), (-21, -4))  # Extra camera angles: change in yaw and pitch.
VIEWS_FOR = {"acessorios": ((-10, 7), (-21, -4))}  # Seen more from the front, the coil reads as a wavy line.

# name: (scene, title)
ART = {
    "auscultadores": (scene_auscultadores, "Auscultadores em wireframe azul"),
    "auriculares": (scene_auriculares, "Estojo aberto com auriculares sem fios, em wireframe azul"),
    "criancas": (scene_criancas, "Auscultadores de criança com orelhas de gato, em wireframe azul"),
    "colunas": (scene_colunas, "Coluna Bluetooth portátil em wireframe azul"),
    "colunas-pc": (scene_colunas_pc, "Duas colunas de secretária ao lado de um ecrã, em wireframe azul"),
    "soundbars": (scene_soundbars, "Televisor com uma soundbar, em wireframe azul"),
    "televisao": (scene_televisao, "Televisor e auscultadores numa base transmissora, em wireframe azul"),
    "gira-discos": (scene_gira_discos, "Gira-discos em wireframe azul"),
    "amplificacao": (scene_amplificacao, "Amplificador com medidor de agulha e pré-amplificador phono, em wireframe azul"),
    "home-studio": (scene_home_studio, "Monitor de estúdio e interface de áudio, em wireframe azul"),
    "microfones": (scene_microfones, "Microfone num suporte de mesa, em wireframe azul"),
    "acessorios": (scene_acessorios, "Cabo em espiral com ficha jack e adaptador DAC, em wireframe azul"),
    "presentes": (scene_presentes, "Caixa de presente com laço, em wireframe azul"),
}


def main():
    names = sys.argv[1:] or [*ART, "gear-editorial"]
    for name in names:
        if name == "gear-editorial":
            scene, title = scene_hero, "Uma sessão de escuta: gira-discos, colunas, auscultadores e discos, em wireframe azul"
            out = ROOT / "img" / "gear-editorial.svg"
        else:
            scene, title = ART[name]
            out = ROOT / "img" / "gear" / f"{name}.svg"
        files = {out: render(scene(), title)}
        if name != "gear-editorial":
            # Guides use these without a background, over a moving floor; cards and the rail cycle through the angles.
            (out.parent / "stage").mkdir(exist_ok=True)
            files[out.parent / "stage" / out.name] = render_stage(scene(), title)
            for number, (dyaw, dpitch) in enumerate(VIEWS_FOR.get(name, VIEWS), 2):
                files[out.parent / "stage" / f"{name}-{number}.svg"] = render_stage(scene().turn(dyaw, dpitch), title)
        for path, svg in files.items():
            path.write_text(svg, encoding="utf-8", newline="\n")
            print(f"{path.name}: {len(svg.encode()) / 1024:.1f} KB, {len(gzip.compress(svg.encode(), 9)) / 1024:.1f} KB gzip")


if __name__ == "__main__":
    main()
