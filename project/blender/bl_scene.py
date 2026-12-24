"""bl_scene.py —— 1888 白教堂区工人酒馆（public bar）的全部几何。
布局依据见 ../HISTORY.md：北墙长吧台 + 镶镜背景柜、西墙砖砌烟囱墙垛与壁炉、
西墙北端一扇蚀刻玻璃窗、吧台东端磨砂玻璃隔断、地上撒锯末。
"""
import math, random
from math import radians, sin, cos, pi, tau
from mathutils import Vector, Matrix
from bl_lib import MAIN, PROPS

GLASS, EMIT, BAKE = 'glass', 'emit', 'bake'
font = None  # 由 build_tavern.py 注入（描金招牌用）

RX, RY, CZ = 4.6, 3.7, 3.1
WAIN = 1.06
BAR_X0, BAR_X1 = -3.5, 2.2
BAR_YF, BAR_YB = 2.10, 2.70
BACK_Y = 3.40
CH = 1.02
FP_Y0, FP_Y1 = -1.3, 0.7
FP_YC = (FP_Y0 + FP_Y1) / 2
WIN_Y0, WIN_Y1 = 1.5, 2.9
WIN_Z0, WIN_Z1 = 1.10, 2.60
PART_X = 2.35
PART_Y0, PART_Y1 = 0.6, 3.40

SKIRT = [(0, 0), (0.024, 0), (0.024, 0.09), (0.015, 0.11), (0.015, 0.15), (0, 0.15)]
PLINTH = [(0, 0), (0.018, 0), (0.018, 0.07), (0.008, 0.10), (0, 0.10)]
DADO = [(0, -0.04), (0.014, -0.04), (0.03, -0.022), (0.03, 0.022), (0.014, 0.04), (0, 0.04)]
APRON = [(0, 0), (0.016, 0), (0.026, 0.02), (0.026, 0.06), (0, 0.06)]
PICRAIL = [(0, -0.022), (0.012, -0.022), (0.022, 0.0), (0.012, 0.022), (0, 0.022)]
CORNICE = [(0, -0.13), (0.02, -0.13), (0.03, -0.10), (0.055, -0.065), (0.09, -0.03),
           (0.11, -0.01), (0.11, 0.0), (0, 0.0)]
SHELF_EDGE = [(0, -0.03), (0.012, -0.03), (0.02, -0.02), (0.02, -0.002), (0.012, 0.012), (0, 0.012)]
MIRROR_FRAME = [(0, 0), (0.024, 0), (0.024, 0.018), (0.012, 0.034), (0.012, 0.05), (0, 0.05)]
PICT_FRAME = [(0, 0), (0.03, 0), (0.03, 0.022), (0.014, 0.04), (0.014, 0.06), (0, 0.06)]
MANTEL = [(0, -0.08), (0.03, -0.08), (0.05, -0.05), (0.07, -0.02), (0.10, -0.005), (0.10, 0.0), (0, 0.0)]
BAR_CORNICE = [(0, -0.12), (0.025, -0.12), (0.04, -0.085), (0.07, -0.05), (0.10, -0.02), (0.12, 0.0), (0, 0.0)]


def frame_rect(S, atlas, mat, c, w, h, out, prof, tile=1.0):
    """绕一个矩形（中心 c，宽高 w×h，法线 out）走一圈线脚。"""
    o = Vector(out).normalized()
    up = Vector((0, 0, 1))
    r = up.cross(o).normalized()
    c = Vector(c)
    cs = [c - r * w / 2 - up * h / 2, c + r * w / 2 - up * h / 2,
          c + r * w / 2 + up * h / 2, c - r * w / 2 + up * h / 2]
    ups = [up, -r, -up, r]
    for i in range(4):
        S.sweep(atlas, mat, prof, tuple(cs[i]), tuple(cs[(i + 1) % 4]), out=o, up=tuple(ups[i]), tile=tile)


# ================================================================ 房间壳体
def shell(S):
    S.quad(MAIN, 'floor', [(-RX, -RY, 0), (RX, -RY, 0), (RX, BAR_YF, 0), (-RX, BAR_YF, 0)], tile=3.0, grain=0)
    S.quad(MAIN, 'floor', [(-RX, BAR_YF, 0), (RX, BAR_YF, 0), (RX, RY, 0), (-RX, RY, 0)], tile=3.0, grain=0)
    S.quad(MAIN, 'ceiling', [(-RX, -RY, CZ), (-RX, RY, CZ), (RX, RY, CZ), (RX, -RY, CZ)], tile=2.5)
    # 北墙：吧台背景柜挡住的中段不建
    S.vquad(MAIN, 'plaster', (-RX, RY), (BAR_X0, RY), WAIN, CZ, (0, -1, 0), tile=2.5)
    S.vquad(MAIN, 'plaster', (BAR_X1, RY), (RX, RY), WAIN, CZ, (0, -1, 0), tile=2.5)
    S.vquad(MAIN, 'plaster', (BAR_X0, RY), (BAR_X1, RY), 2.76, CZ, (0, -1, 0), tile=2.5)
    S.vquad(MAIN, 'plaster', (-RX, -RY), (RX, -RY), WAIN, CZ, (0, 1, 0), tile=2.5)
    S.vquad(MAIN, 'plaster', (RX, -RY), (RX, RY), WAIN, CZ, (-1, 0, 0), tile=2.5)
    # 西墙：烟囱墙垛挡住的中段不建
    S.vquad(MAIN, 'plaster', (-RX, -RY), (-RX, FP_Y0), WAIN, CZ, (1, 0, 0), tile=2.5)
    S.vquad(MAIN, 'plaster', (-RX, FP_Y1), (-RX, WIN_Y0), WAIN, CZ, (1, 0, 0), tile=2.5)
    S.vquad(MAIN, 'plaster', (-RX, WIN_Y1), (-RX, RY), WAIN, CZ, (1, 0, 0), tile=2.5)
    S.vquad(MAIN, 'plaster', (-RX, WIN_Y0), (-RX, WIN_Y1), WAIN, WIN_Z0, (1, 0, 0), tile=2.5)
    S.vquad(MAIN, 'plaster', (-RX, WIN_Y0), (-RX, WIN_Y1), WIN_Z1, CZ, (1, 0, 0), tile=2.5)

    runs = [
        ((-RX, RY), (BAR_X0, RY), (0, -1, 0)),
        ((BAR_X1, RY), (RX, RY), (0, -1, 0)),
        ((-RX, -RY), (-0.5, -RY), (0, 1, 0)),
        ((0.4, -RY), (RX, -RY), (0, 1, 0)),
        ((RX, -RY), (RX, RY), (-1, 0, 0)),
        ((-RX, -RY), (-RX, FP_Y0), (1, 0, 0)),
        ((-RX, FP_Y1), (-RX, RY), (1, 0, 0)),
    ]
    for (a, b, o) in runs:
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        n = max(1, round(L / 0.62))
        S.panel_run(MAIN, 'panel', a, b, 0.0, WAIN, n, o, tile=1.6)
        S.sweep(MAIN, 'panel', SKIRT, (a[0], a[1], 0.0), (b[0], b[1], 0.0), out=o, tile=1.6)
        S.sweep(MAIN, 'panel', DADO, (a[0], a[1], WAIN), (b[0], b[1], WAIN), out=o, tile=1.6)
        S.sweep(MAIN, 'panel', PICRAIL, (a[0], a[1], 2.52), (b[0], b[1], 2.52), out=o, tile=1.6)
        S.sweep(MAIN, 'plaster', CORNICE, (a[0], a[1], CZ), (b[0], b[1], CZ), out=o, tile=2.5)
    bx = -RX + 0.45
    for (a, b, o) in [((-RX, FP_Y0), (bx, FP_Y0), (0, -1, 0)), ((bx, FP_Y0), (bx, FP_Y1), (1, 0, 0)),
                      ((bx, FP_Y1), (-RX, FP_Y1), (0, 1, 0))]:
        S.sweep(MAIN, 'plaster', CORNICE, (a[0], a[1], CZ), (b[0], b[1], CZ), out=o, tile=2.5)
        S.sweep(MAIN, 'plaster', PICRAIL, (a[0], a[1], 2.52), (b[0], b[1], 2.52), out=o, tile=2.5)
    for x in (-3.68, -1.84, 0.0, 1.84, 3.68):
        S.bbox(MAIN, 'beam', (x - 0.11, -RY, CZ - 0.26), (x + 0.11, RY, CZ), tile=1.6, grain=1)


# ================================================================ 吧台
def bar(S):
    X0, X1 = BAR_X0, BAR_X1
    L = X1 - X0
    S.bbox(MAIN, 'mahogany', (X0, BAR_YF + 0.022, 0.0), (X1, BAR_YB, CH), tile=1.2, grain=0)
    S.panel_run(MAIN, 'mahogany', (X0, BAR_YF), (X1, BAR_YF), 0.10, CH - 0.06, 9, (0, -1, 0),
                stile=0.10, rail_b=0.02, rail_t=0.02, tile=1.2)
    S.sweep(MAIN, 'mahogany', PLINTH, (X0, BAR_YF, 0.0), (X1, BAR_YF, 0.0), out=(0, -1, 0), tile=1.2)
    S.sweep(MAIN, 'mahogany', APRON, (X0, BAR_YF, CH - 0.06), (X1, BAR_YF, CH - 0.06), out=(0, -1, 0), tile=1.2)
    S.bbox(MAIN, 'slate', (X0 - 0.05, BAR_YF - 0.08, CH), (X1 + 0.05, BAR_YB + 0.06, CH + 0.06), tile=1.0)
    for i in range(10):
        x = X0 + 0.06 + i * (L - 0.12) / 9
        S.box(MAIN, 'mahogany', (x, BAR_YF - 0.04, CH - 0.13), (0.05, 0.08, 0.14),
              tile=1.2, grain=2, taper=(1.0, 0.5))
    # 脚踏铜栏
    S.tube(MAIN, 'brass', (X0 + 0.12, 1.94, 0.20), (X1 - 0.12, 1.94, 0.20), 0.022, seg=12, tile=0.5)
    for i in range(5):
        x = X0 + 0.35 + i * (L - 0.70) / 4
        S.tube(MAIN, 'brass', (x, 1.94, 0.0), (x, 1.94, 0.20), 0.016, seg=10, tile=0.5)
        S.tube(MAIN, 'brass', (x, 1.94, 0.20), (x, BAR_YF + 0.01, 0.20), 0.014, seg=10, tile=0.5)
        S.sphere(MAIN, 'brass', (x, 1.94, 0.20), 0.03, seg=10, rings=6, tile=0.5)
        S.lathe(MAIN, 'brass', (x, 1.94, 0.0), [(0.0, 0.0), (0.045, 0.0), (0.045, 0.008), (0.03, 0.02), (0.018, 0.03)],
                seg=12, tile=0.5, caps=(False, False))

    # ---- 背景柜
    S.bbox(MAIN, 'mahogany', (X0, BACK_Y + 0.022, 0.0), (X1, RY, 1.05), tile=1.2, grain=0)
    S.panel_run(MAIN, 'mahogany', (X0, BACK_Y), (X1, BACK_Y), 0.10, 0.99, 9, (0, -1, 0),
                stile=0.10, rail_b=0.02, rail_t=0.02, tile=1.2)
    S.sweep(MAIN, 'mahogany', PLINTH, (X0, BACK_Y, 0.0), (X1, BACK_Y, 0.0), out=(0, -1, 0), tile=1.2)
    S.bbox(MAIN, 'slate', (X0 - 0.03, BACK_Y - 0.04, 1.05), (X1 + 0.03, RY, 1.09), tile=1.0)
    S.bbox(MAIN, 'mahogany', (X0, 3.62, 1.09), (X1, RY, 2.76), tile=1.2, grain=2)
    px = [X0 + 0.06, -1.6, 0.3, X1 - 0.06]
    for x in px:
        S.bbox(MAIN, 'mahogany', (x - 0.06, 3.42, 1.09), (x + 0.06, 3.62, 2.58), tile=1.2, grain=2)
        S.bbox(MAIN, 'mahogany', (x - 0.075, 3.405, 1.09), (x + 0.075, 3.62, 1.16), tile=1.2, grain=2)
        S.bbox(MAIN, 'mahogany', (x - 0.075, 3.405, 2.50), (x + 0.075, 3.62, 2.58), tile=1.2, grain=2)
    bays = [(px[i] + 0.06, px[i + 1] - 0.06) for i in range(3)]
    shelves = (1.45, 1.82, 2.19)
    for (bx0, bx1) in bays:
        S.vquad(MAIN, 'mirror', (bx0, 3.612), (bx1, 3.612), 1.15, 2.56, (0, -1, 0), tile=1.5)
        frame_rect(S, MAIN, 'mahogany', ((bx0 + bx1) / 2, 3.612, 1.855), bx1 - bx0, 1.41, (0, -1, 0), MIRROR_FRAME, tile=1.2)
        for sz in shelves:
            S.bbox(MAIN, 'mahogany', (bx0, 3.42, sz - 0.03), (bx1, 3.62, sz), tile=1.2, grain=0)
            S.sweep(MAIN, 'mahogany', SHELF_EDGE, (bx0, 3.42, sz - 0.015), (bx1, 3.42, sz - 0.015),
                    out=(0, -1, 0), tile=1.2)
            for bxx in (bx0 + 0.22, bx1 - 0.22):
                S.box(MAIN, 'mahogany', (bxx, 3.52, sz - 0.09), (0.03, 0.18, 0.12), tile=1.2, grain=1, taper=(1.0, 0.45))
    S.bbox(MAIN, 'mahogany', (X0, 3.40, 2.58), (X1, 3.62, 2.76), tile=1.2, grain=0)
    S.sweep(MAIN, 'mahogany', BAR_CORNICE, (X0 - 0.04, 3.40, 2.76), (X1 + 0.04, 3.40, 2.76), out=(0, -1, 0), tile=1.2)
    S.text(PROPS, 'gilt', 'THE WHITE HART', ((X0 + X1) / 2, 3.394, 2.665), 0.115, out=(0, -1, 0), font=font)

    # ---- 酒瓶
    rng = random.Random(4242)
    kinds = ['wine', 'wine', 'spirit', 'case', 'flask']
    cols = ['glass_green', 'glass_amber', 'glass_clear', 'glass_amber', 'glass_green']

    def bottle(kind, mat, c):
        prof = {
            'wine': [(0, 0), (0.036, 0), (0.036, 0.17), (0.033, 0.20), (0.014, 0.245), (0.012, 0.30), (0.015, 0.305), (0.015, 0.315), (0, 0.315)],
            'spirit': [(0, 0), (0.042, 0), (0.042, 0.15), (0.038, 0.17), (0.016, 0.21), (0.014, 0.26), (0.018, 0.265), (0.018, 0.28), (0, 0.28)],
            'case': [(0, 0), (0.046, 0), (0.046, 0.14), (0.042, 0.16), (0.018, 0.19), (0.016, 0.225), (0.02, 0.23), (0.02, 0.245), (0, 0.245)],
            'flask': [(0, 0), (0.032, 0), (0.036, 0.02), (0.036, 0.10), (0.028, 0.125), (0.012, 0.15), (0.012, 0.175), (0, 0.175)],
        }[kind]
        S.lathe(PROPS, mat, c, prof, seg=12, tile=0.3, rz=rng.uniform(0, tau), bev=0)

    def row(x0, x1, y, z, dens=0.86):
        x = x0 + 0.06
        while x < x1 - 0.06:
            if rng.random() > dens:
                x += rng.uniform(0.10, 0.24)
                continue
            bottle(rng.choice(kinds), rng.choice(cols), (x, y + rng.uniform(-0.035, 0.035), z))
            x += rng.uniform(0.088, 0.125)

    for (bx0, bx1) in bays:
        for sz in shelves:
            row(bx0, bx1, 3.50, sz)
        row(bx0, bx1 - 0.35, 3.47, 1.09, dens=0.7)
        for i in range(7):
            gx = bx1 - 0.30 + i * 0.042
            glass(S, (gx, 3.44, 1.09))
    for i in range(4):
        tankard(S, (X0 + 0.55 + i * 0.16, 3.50, shelves[2]), rz=rng.uniform(0, tau), beer=False)
    # 钱箱
    S.bbox(MAIN, 'mahogany', (1.45, 3.42, 1.09), (1.75, 3.66, 1.30), tile=1.2, grain=0)
    S.bbox(MAIN, 'brass', (1.47, 3.405, 1.11), (1.73, 3.42, 1.19), tile=0.5)
    S.bbox(MAIN, 'brass', (1.50, 3.44, 1.30), (1.70, 3.64, 1.33), tile=0.5)

    # ---- 手拉酒泵
    for x in (-2.7, -1.5, -0.3, 0.9):
        y = 2.44
        z0 = CH + 0.06
        S.box(MAIN, 'mahogany', (x, y, z0 + 0.02), (0.16, 0.16, 0.04), tile=1.2, grain=0)
        S.lathe(MAIN, 'brass', (x, y, z0 + 0.04),
                [(0.05, 0), (0.05, 0.02), (0.042, 0.03), (0.042, 0.30), (0.05, 0.31), (0.05, 0.33), (0.03, 0.36), (0.0, 0.37)],
                seg=14, tile=0.5)
        S.tube(MAIN, 'brass', (x, y, z0 + 0.36), (x, y - 0.02, z0 + 0.46), 0.012, seg=8, tile=0.5)
        S.tube(MAIN, 'brass', (x, y - 0.02, z0 + 0.46), (x, y - 0.10, z0 + 0.50), 0.012, seg=8, tile=0.5)
        S.tube(MAIN, 'brass', (x, y - 0.10, z0 + 0.50), (x, y - 0.13, z0 + 0.44), 0.012, seg=8, tile=0.5)
        S.tube(MAIN, 'brass', (x, y + 0.02, z0 + 0.33), (x, y + 0.16, z0 + 0.50), 0.009, seg=8, tile=0.5)
        S.lathe(MAIN, 'oak', (x, y + 0.16, z0 + 0.50), [(0.0, 0), (0.018, 0.01), (0.02, 0.05), (0.014, 0.09), (0.0, 0.10)],
                seg=10, tile=1.4)
    # ---- Snob screen
    for sx in (1.25, 1.80):
        S.bbox(MAIN, 'brass', (sx - 0.27, 2.50, CH + 0.06), (sx + 0.27, 2.54, CH + 0.085), tile=0.5)
        for dx in (-0.25, 0.25):
            S.bbox(MAIN, 'brass', (sx + dx - 0.012, 2.51, CH + 0.085), (sx + dx + 0.012, 2.53, CH + 0.36), tile=0.5)
        S.bbox(MAIN, 'brass', (sx - 0.27, 2.51, CH + 0.345), (sx + 0.27, 2.53, CH + 0.37), tile=0.5)
        S.vquad(GLASS, 'glass_snob', (sx - 0.25, 2.52), (sx + 0.25, 2.52), CH + 0.085, CH + 0.345, (0, -1, 0))
    # ---- 台面杂物
    zt = CH + 0.06
    tankard(S, (-2.15, 2.28, zt), rz=0.6)
    tankard(S, (-1.95, 2.36, zt), rz=2.4)
    glass(S, (-0.75, 2.30, zt))
    glass(S, (0.25, 2.26, zt))
    S.pic(PROPS, 'paper_news', (0.62, 2.30, zt + 0.002), 0.34, 0.24, (0, 0, 1), up=(0.9, 0.44, 0))
    for i in range(6):
        S.lathe(PROPS, 'brass', (1.02 + rng.uniform(-0.03, 0.03), 2.24 + rng.uniform(-0.03, 0.03), zt + i * 0.002),
                [(0, 0), (0.011, 0), (0.011, 0.002), (0, 0.002)], seg=10, tile=0.3, bev=0)
    pipe(S, (-0.45, 2.22, zt), rz=0.9)
    S.lathe(PROPS, 'china', (-3.15, 2.34, zt), [(0, 0), (0.085, 0), (0.095, 0.02), (0.09, 0.03), (0.07, 0.012), (0, 0.012)],
            seg=16, tile=0.5, bev=0)
    # 地上痰盂
    S.lathe(PROPS, 'china', (-1.0, 1.70, 0.0),
            [(0, 0), (0.12, 0), (0.13, 0.02), (0.14, 0.20), (0.19, 0.25), (0.19, 0.26), (0.13, 0.24), (0.11, 0.04), (0, 0.04)],
            seg=18, tile=0.5, bev=0)


# ================================================================ 壁炉
def fireplace(S):
    x0, x1 = -RX, -RX + 0.45
    oy0, oy1 = FP_YC - 0.45, FP_YC + 0.45
    S.bbox(MAIN, 'brick', (x0, FP_Y0, 0.0), (x1, oy0, CZ), tile=1.2)
    S.bbox(MAIN, 'brick', (x0, oy1, 0.0), (x1, FP_Y1, CZ), tile=1.2)
    S.bbox(MAIN, 'brick', (x0, oy0, 0.80), (x1, oy1, CZ), tile=1.2)
    S.vquad(MAIN, 'soot', (x0 + 0.06, oy0), (x0 + 0.06, oy1), 0.0, 0.80, (1, 0, 0), tile=1.2)
    S.vquad(MAIN, 'soot', (x0 + 0.06, oy0), (x1, oy0), 0.0, 0.80, (0, 1, 0), tile=1.2)
    S.vquad(MAIN, 'soot', (x0 + 0.06, oy1), (x1, oy1), 0.0, 0.80, (0, -1, 0), tile=1.2)
    S.quad(MAIN, 'soot', [(x0 + 0.06, oy0, 0.80), (x0 + 0.06, oy1, 0.80), (x1, oy1, 0.80), (x1, oy0, 0.80)], tile=1.2)
    # 炉台
    S.bbox(MAIN, 'mahogany', (x1, FP_Y0 - 0.06, 1.02), (x1 + 0.30, FP_Y1 + 0.06, 1.08), tile=1.2, grain=1)
    S.sweep(MAIN, 'mahogany', MANTEL, (x1, FP_Y0 - 0.06, 1.02), (x1, FP_Y1 + 0.06, 1.02), out=(1, 0, 0), tile=1.2)
    for y in (FP_Y0 + 0.25, FP_Y1 - 0.25):
        S.box(MAIN, 'mahogany', (x1 + 0.10, y, 0.94), (0.20, 0.07, 0.16), tile=1.2, grain=2, taper=(0.5, 1.0))
    # 铸铁炉口
    S.bbox(MAIN, 'iron', (x1 - 0.02, oy0 - 0.05, 0.0), (x1 + 0.03, oy0, 0.86), tile=0.5)
    S.bbox(MAIN, 'iron', (x1 - 0.02, oy1, 0.0), (x1 + 0.03, oy1 + 0.05, 0.86), tile=0.5)
    S.bbox(MAIN, 'iron', (x1 - 0.02, oy0 - 0.05, 0.80), (x1 + 0.03, oy1 + 0.05, 0.86), tile=0.5)
    # 炉篦
    gx = x1 - 0.20; gy = FP_YC
    S.bbox(MAIN, 'iron', (gx - 0.15, gy - 0.24, 0.10), (gx + 0.15, gy + 0.24, 0.115), tile=0.5)
    for (dx, dy) in [(-0.13, -0.22), (0.13, -0.22), (-0.13, 0.22), (0.13, 0.22)]:
        S.bbox(MAIN, 'iron', (gx + dx - 0.012, gy + dy - 0.012, 0.0), (gx + dx + 0.012, gy + dy + 0.012, 0.10), tile=0.5)
    for i in range(7):
        y = gy - 0.21 + i * 0.07
        S.tube(MAIN, 'iron', (gx + 0.15, y, 0.115), (gx + 0.15, y, 0.27), 0.007, seg=6, tile=0.5)
    S.tube(MAIN, 'iron', (gx + 0.15, gy - 0.24, 0.27), (gx + 0.15, gy + 0.24, 0.27), 0.009, seg=6, tile=0.5)
    for sy in (-0.24, 0.24):
        S.tube(MAIN, 'iron', (gx - 0.15, gy + sy, 0.27), (gx + 0.15, gy + sy, 0.27), 0.009, seg=6, tile=0.5)
        S.tube(MAIN, 'iron', (gx - 0.15, gy + sy, 0.115), (gx - 0.15, gy + sy, 0.27), 0.009, seg=6, tile=0.5)
    rng = random.Random(77)
    for i in range(18):
        S.lump(PROPS, 'coal', (gx + rng.uniform(-0.11, 0.11), gy + rng.uniform(-0.2, 0.2), 0.14 + rng.uniform(0, 0.07)),
               rng.uniform(0.07, 0.13), 100 + i)
    for i in range(6):
        S.lump(EMIT, 'ember', (gx + rng.uniform(-0.08, 0.08), gy + rng.uniform(-0.16, 0.16), 0.12 + rng.uniform(0, 0.03)),
               rng.uniform(0.06, 0.10), 200 + i)
    for (dy, w) in [(-0.15, 0.34), (0.0, 0.40), (0.15, 0.34)]:
        y = gy + dy
        S.quad(EMIT, 'fire', [(gx + 0.02, y - w / 2, 0.13), (gx + 0.02, y + w / 2, 0.13),
                              (gx + 0.02, y + w / 2, 0.62), (gx + 0.02, y - w / 2, 0.62)],
               uvs=[[(0, 0), (1, 0), (1, 1), (0, 1)]])
    # 炉前石板 + 铜围栏
    S.bbox(MAIN, 'stone', (x1, FP_YC - 0.70, 0.0), (x1 + 0.62, FP_YC + 0.70, 0.035), tile=1.0)
    S.bbox(MAIN, 'brass', (x1 + 0.60, FP_YC - 0.70, 0.035), (x1 + 0.62, FP_YC + 0.70, 0.13), tile=0.5)
    S.bbox(MAIN, 'brass', (x1, FP_YC - 0.70, 0.035), (x1 + 0.62, FP_YC - 0.68, 0.13), tile=0.5)
    S.bbox(MAIN, 'brass', (x1, FP_YC + 0.68, 0.035), (x1 + 0.62, FP_YC + 0.70, 0.13), tile=0.5)
    # 炉台上的钟、烛台
    zt = 1.08
    S.bbox(MAIN, 'mahogany', (x1 + 0.06, FP_YC - 0.10, zt), (x1 + 0.20, FP_YC + 0.10, zt + 0.20), tile=1.2, grain=2)
    S.lathe(MAIN, 'mahogany', (x1 + 0.13, FP_YC, zt + 0.20), [(0.10, 0), (0.10, 0.03), (0.07, 0.06), (0, 0.065)], seg=16, tile=1.2)
    S.pic(PROPS, 'paper_print', (x1 + 0.201, FP_YC, zt + 0.12), 0.13, 0.13, (1, 0, 0))
    candlestick(S, (x1 + 0.13, FP_YC - 0.62, zt))
    candlestick(S, (x1 + 0.13, FP_YC + 0.62, zt), lit=False)
    # 炉台上方的大镜子
    S.pic(MAIN, 'mirror', (x1 + 0.005, FP_YC, 1.76), 1.30, 0.95, (1, 0, 0))
    frame_rect(S, MAIN, 'mahogany', (x1 + 0.005, FP_YC, 1.76), 1.34, 0.99, (1, 0, 0), PICT_FRAME, tile=1.2)
    # 煤斗
    S.lathe(PROPS, 'iron', (x1 + 0.28, FP_Y1 + 0.42, 0.0),
            [(0, 0), (0.13, 0), (0.15, 0.02), (0.17, 0.26), (0.19, 0.27), (0.165, 0.27), (0.14, 0.04), (0, 0.04)],
            seg=16, tile=0.5, bev=0)
    for i in range(7):
        S.lump(PROPS, 'coal', (x1 + 0.28 + rng.uniform(-0.08, 0.08), FP_Y1 + 0.42 + rng.uniform(-0.08, 0.08), 0.24 + rng.uniform(0, 0.04)),
               rng.uniform(0.07, 0.11), 300 + i)


# ================================================================ 窗
def window(S):
    wx = -RX
    y0, y1, z0, z1 = WIN_Y0, WIN_Y1, WIN_Z0, WIN_Z1
    d = 0.28
    S.bbox(MAIN, 'panel', (wx - d, y0 - 0.06, z0 - 0.04), (wx + 0.06, y1 + 0.06, z0), tile=1.6, grain=1)
    S.quad(MAIN, 'plaster', [(wx, y0, z1), (wx - d, y0, z1), (wx - d, y1, z1), (wx, y1, z1)], tile=2.5)
    S.vquad(MAIN, 'plaster', (wx, y0), (wx - d, y0), z0, z1, (0, 1, 0), tile=2.5)
    S.vquad(MAIN, 'plaster', (wx, y1), (wx - d, y1), z0, z1, (0, -1, 0), tile=2.5)
    fx = wx - d + 0.04
    fw = 0.07
    S.bbox(MAIN, 'panel', (fx - 0.03, y0, z0), (fx + 0.03, y0 + fw, z1), tile=1.6, grain=2)
    S.bbox(MAIN, 'panel', (fx - 0.03, y1 - fw, z0), (fx + 0.03, y1, z1), tile=1.6, grain=2)
    S.bbox(MAIN, 'panel', (fx - 0.03, y0, z0), (fx + 0.03, y1, z0 + fw), tile=1.6, grain=1)
    S.bbox(MAIN, 'panel', (fx - 0.03, y0, z1 - fw), (fx + 0.03, y1, z1), tile=1.6, grain=1)
    zc = (z0 + z1) / 2
    S.bbox(MAIN, 'panel', (fx - 0.035, y0, zc - 0.03), (fx + 0.035, y1, zc + 0.03), tile=1.6, grain=1)
    for i in (1, 2):
        y = y0 + (y1 - y0) * i / 3
        S.bbox(MAIN, 'panel', (fx - 0.02, y - 0.018, z0 + fw), (fx + 0.02, y + 0.018, z1 - fw), tile=1.6, grain=2)
    S.pic(GLASS, 'glass_window', (fx, (y0 + y1) / 2, (z0 + zc) / 2), y1 - y0 - 2 * fw, zc - z0 - fw, (1, 0, 0))
    S.pic(GLASS, 'glass_window', (fx, (y0 + y1) / 2, (z1 + zc) / 2), y1 - y0 - 2 * fw, z1 - zc - fw, (1, 0, 0))
    # 窗外
    S.quad(EMIT, 'backdrop', [(-9.0, -3.0, -0.5), (-9.0, 5.0, -0.5), (-9.0, 5.0, 4.5), (-9.0, -3.0, 4.5)],
           uvs=[[(0, 0), (1, 0), (1, 1), (0, 1)]])
    S.tube(EMIT, 'backdrop', (-6.2, 2.2, -0.5), (-6.2, 2.2, 2.3), 0.035, seg=8)
    S.sphere(EMIT, 'street', (-6.2, 2.2, 2.42), 0.09, seg=10, rings=6)
    S.quad(BAKE, 'winlight', [(wx - d - 0.05, y0 - 0.3, z0 - 0.3), (wx - d - 0.05, y1 + 0.3, z0 - 0.3),
                              (wx - d - 0.05, y1 + 0.3, z1 + 0.3), (wx - d - 0.05, y0 - 0.3, z1 + 0.3)])


# ================================================================ 隔断
def partition(S):
    x = PART_X
    y0, y1 = PART_Y0, PART_Y1
    ym = (y0 + y1) / 2
    for y in (y0, ym, y1):
        S.bbox(MAIN, 'panel', (x - 0.045, y - 0.045, 0.0), (x + 0.045, y + 0.045, 2.12), tile=1.6, grain=2)
    S.bbox(MAIN, 'panel', (x - 0.045, y0, 2.03), (x + 0.045, y1, 2.12), tile=1.6, grain=1)
    S.bbox(MAIN, 'panel', (x - 0.04, y0, 0.98), (x + 0.04, y1, 1.08), tile=1.6, grain=1)
    S.bbox(MAIN, 'panel', (x - 0.04, y0, 0.10), (x + 0.04, y1, 0.20), tile=1.6, grain=1)
    S.bbox(MAIN, 'panel', (x - 0.015, y0 + 0.045, 0.20), (x + 0.015, y1 - 0.045, 0.98), tile=1.6, grain=2)
    for y in (y0 + (y1 - y0) * 0.25, y0 + (y1 - y0) * 0.75):
        S.bbox(MAIN, 'panel', (x - 0.02, y - 0.015, 1.08), (x + 0.02, y + 0.015, 2.03), tile=1.6, grain=2)
    for (a, b) in [(y0 + 0.045, ym - 0.045), (ym + 0.045, y1 - 0.045)]:
        S.vquad(GLASS, 'glass_frost', (x, a), (x, b), 1.08, 2.03, (1, 0, 0), tile=1.0)


# ================================================================ 家具
def table(S, c, rz=0.0, L=1.9, W=0.80, h=0.75):
    with S.at(loc=c, rz=rz):
        n = 5
        pw = W / n
        for i in range(n):
            y = -W / 2 + pw * (i + 0.5)
            S.box(MAIN, 'oak', (0, y, h - 0.02), (L, pw - 0.004, 0.04), tile=1.4, grain=0)
        for sy in (-1, 1):
            S.bbox(MAIN, 'oak', (-L / 2 + 0.10, sy * (W / 2 - 0.09) - 0.012, h - 0.13),
                   (L / 2 - 0.10, sy * (W / 2 - 0.09) + 0.012, h - 0.04), tile=1.4, grain=0)
        for sx in (-1, 1):
            S.bbox(MAIN, 'oak', (sx * (L / 2 - 0.10) - 0.012, -W / 2 + 0.09, h - 0.13),
                   (sx * (L / 2 - 0.10) + 0.012, W / 2 - 0.09, h - 0.04), tile=1.4, grain=1)
        prof = [(0, 0), (0.032, 0), (0.032, 0.05), (0.024, 0.07), (0.03, 0.12), (0.036, 0.20), (0.03, 0.30),
                (0.022, 0.36), (0.03, 0.42), (0.036, 0.46), (0.036, h - 0.04), (0, h - 0.04)]
        for sx in (-1, 1):
            for sy in (-1, 1):
                S.lathe(MAIN, 'oak', (sx * (L / 2 - 0.12), sy * (W / 2 - 0.10), 0.0), prof, seg=12, tile=1.4)
        S.bbox(MAIN, 'oak', (-L / 2 + 0.12, -0.02, 0.16), (L / 2 - 0.12, 0.02, 0.21), tile=1.4, grain=0)
        for sx in (-1, 1):
            S.bbox(MAIN, 'oak', (sx * (L / 2 - 0.12) - 0.02, -W / 2 + 0.10, 0.16),
                   (sx * (L / 2 - 0.12) + 0.02, W / 2 - 0.10, 0.21), tile=1.4, grain=1)


def bench(S, c, rz=0.0, L=1.9, h=0.45):
    with S.at(loc=c, rz=rz):
        S.box(MAIN, 'oak', (0, -0.075, h - 0.02), (L, 0.145, 0.04), tile=1.4, grain=0)
        S.box(MAIN, 'oak', (0, 0.075, h - 0.02), (L, 0.145, 0.04), tile=1.4, grain=0)
        for sx in (-1, 1):
            x = sx * (L / 2 - 0.20)
            S.box(MAIN, 'oak', (x, 0, (h - 0.04) / 2), (0.045, 0.26, h - 0.04), tile=1.4, grain=2, taper=(1.0, 0.75))
        S.bbox(MAIN, 'oak', (-L / 2 + 0.20, -0.02, 0.14), (L / 2 - 0.20, 0.02, 0.19), tile=1.4, grain=0)


def chair(S, c, rz=0.0):
    with S.at(loc=c, rz=rz):
        S.box(MAIN, 'oak', (0, 0, 0.45), (0.40, 0.40, 0.035), tile=1.4, grain=0)
        for sx in (-1, 1):
            for sy in (-1, 1):
                S.lathe(MAIN, 'oak', (sx * 0.17, sy * 0.17, 0.0),
                        [(0, 0), (0.018, 0), (0.018, 0.30), (0.022, 0.33), (0.022, 0.43), (0, 0.43)], seg=8, tile=1.4)
        for sx in (-1, 1):
            S.lathe(MAIN, 'oak', (sx * 0.17, 0.17, 0.45), [(0.018, 0), (0.018, 0.42), (0.016, 0.46), (0, 0.47)],
                    seg=8, tile=1.4)
        S.bbox(MAIN, 'oak', (-0.17, 0.155, 0.80), (0.17, 0.185, 0.88), tile=1.4, grain=0)
        S.bbox(MAIN, 'oak', (-0.17, 0.16, 0.60), (0.17, 0.18, 0.63), tile=1.4, grain=0)
        for i in range(3):
            x = -0.085 + i * 0.085
            S.tube(MAIN, 'oak', (x, 0.17, 0.47), (x, 0.17, 0.80), 0.008, seg=6, tile=1.4)


def barrel(S, c, rz=0.0, r=0.30, h=0.80):
    with S.at(loc=c, rz=rz):
        prof = [(r * (0.84 + 0.16 * sin(pi * i / 8)), h * i / 8) for i in range(9)]
        S.lathe(MAIN, 'oak', (0, 0, 0), prof, seg=20, tile=1.4, swap=True)
        for t in (0.08, 0.30, 0.70, 0.92):
            rr = r * (0.84 + 0.16 * sin(pi * t)) + 0.004
            S.lathe(MAIN, 'iron', (0, 0, t * h - 0.02), [(rr, 0), (rr + 0.004, 0.002), (rr + 0.004, 0.038), (rr, 0.04)],
                    seg=20, tile=0.5, caps=(False, False))


# ================================================================ 小物件
def tankard(S, c, rz=0.0, beer=True):
    with S.at(loc=c, rz=rz):
        S.lathe(PROPS, 'pewter', (0, 0, 0),
                [(0, 0), (0.05, 0), (0.05, 0.012), (0.044, 0.02), (0.042, 0.13), (0.046, 0.135), (0.046, 0.145),
                 (0.040, 0.145), (0.038, 0.03), (0, 0.03)], seg=14, tile=0.5)
        S.tube(PROPS, 'pewter', (0.042, 0, 0.115), (0.075, 0, 0.105), 0.006, seg=6, tile=0.5)
        S.tube(PROPS, 'pewter', (0.075, 0, 0.105), (0.075, 0, 0.05), 0.006, seg=6, tile=0.5)
        S.tube(PROPS, 'pewter', (0.075, 0, 0.05), (0.043, 0, 0.035), 0.006, seg=6, tile=0.5)
        if beer:
            S.lathe(PROPS, 'beer', (0, 0, 0.118), [(0.0, 0.0), (0.039, 0.0), (0.039, 0.004), (0.0, 0.004)],
                    seg=14, tile=0.3, bev=0)


def glass(S, c):
    S.lathe(PROPS, 'glass_clear', c,
            [(0, 0), (0.03, 0), (0.032, 0.012), (0.034, 0.09), (0.036, 0.095), (0.032, 0.095), (0.03, 0.02), (0, 0.02)],
            seg=12, tile=0.3, bev=0)


def plate(S, c):
    S.lathe(PROPS, 'china', c, [(0, 0), (0.06, 0), (0.09, 0.012), (0.092, 0.016), (0.06, 0.006), (0, 0.006)],
            seg=16, tile=0.5, bev=0)


def candlestick(S, c, lit=True):
    with S.at(loc=c):
        S.lathe(PROPS, 'brass', (0, 0, 0),
                [(0, 0), (0.055, 0), (0.055, 0.008), (0.03, 0.02), (0.014, 0.05), (0.012, 0.12), (0.022, 0.14),
                 (0.012, 0.155), (0.012, 0.17), (0.035, 0.18), (0.035, 0.19), (0.018, 0.19), (0.018, 0.20), (0, 0.20)],
                seg=14, tile=0.5)
        S.lathe(PROPS, 'candle', (0, 0, 0.19), [(0, 0), (0.016, 0), (0.016, 0.10), (0.012, 0.105), (0, 0.105)],
                seg=10, tile=0.5, bev=0)
        if lit:
            S.quad(EMIT, 'flame', [(-0.008, 0, 0.30), (0.008, 0, 0.30), (0.008, 0, 0.335), (-0.008, 0, 0.335)],
                   uvs=[[(0, 0), (1, 0), (1, 1), (0, 1)]])
            S.quad(EMIT, 'flame', [(0, -0.008, 0.30), (0, 0.008, 0.30), (0, 0.008, 0.335), (0, -0.008, 0.335)],
                   uvs=[[(0, 0), (1, 0), (1, 1), (0, 1)]])


def pipe(S, c, rz=0.0):
    with S.at(loc=c, rz=rz):
        S.tube(PROPS, 'china', (-0.09, 0, 0.006), (0.05, 0, 0.010), 0.005, seg=6, tile=0.5)
        S.lathe(PROPS, 'china', (0.05, 0, 0.010),
                [(0, 0), (0.006, 0.0), (0.014, 0.012), (0.016, 0.035), (0.012, 0.035), (0.010, 0.014), (0, 0.012)],
                seg=8, tile=0.5, bev=0)


def framed(S, c, w, h, out, kind='paper_print'):
    S.pic(MAIN, kind, c, w, h, out)
    frame_rect(S, MAIN, 'mahogany', c, w + 0.04, h + 0.04, out, PICT_FRAME, tile=1.2)


def furniture(S):
    # 主桌（镜头前景）
    table(S, (0.95, -1.55, 0.0), rz=radians(24))
    bench(S, (0.95 - 0.74 * sin(radians(24)), -1.55 + 0.74 * cos(radians(24)), 0.0), rz=radians(24))
    bench(S, (0.95 + 0.74 * sin(radians(24)), -1.55 - 0.74 * cos(radians(24)), 0.0), rz=radians(24))
    # 窗边桌
    table(S, (-3.25, -2.55, 0.0), rz=radians(90), L=1.7)
    bench(S, (-3.25 + 0.74, -2.55, 0.0), rz=radians(90), L=1.7)
    bench(S, (-3.25 - 0.74, -2.55, 0.0), rz=radians(90), L=1.7)
    # 隔断后的桌子
    table(S, (3.45, 1.6, 0.0), rz=radians(90), L=1.6, W=0.7)
    chair(S, (3.45 - 0.62, 1.35, 0.0), rz=radians(90))
    chair(S, (3.45 + 0.62, 1.85, 0.0), rz=radians(-90))
    chair(S, (3.30, -1.2, 0.0), rz=radians(200))
    # 酒桶（西北角）
    barrel(S, (-4.05, 1.55, 0.0), rz=0.3)
    barrel(S, (-4.05, 2.25, 0.0), rz=1.1)
    barrel(S, (-4.05, 1.90, 0.80), rz=0.5, r=0.27, h=0.80)
    # 西南角：扫帚、水桶
    S.tube(PROPS, 'oak', (-4.35, -3.35, 0.0), (-4.20, -3.42, 1.35), 0.014, seg=6, tile=1.4)
    S.bbox(PROPS, 'oak', (-4.46, -3.50, 0.0), (-4.30, -3.30, 0.10), tile=1.4, grain=1)
    S.lathe(PROPS, 'iron', (-3.75, -3.35, 0.0), [(0, 0), (0.11, 0), (0.14, 0.26), (0.15, 0.265), (0.13, 0.26), (0.10, 0.02), (0, 0.02)],
            seg=14, tile=0.5, bev=0)
    # 桌上的东西
    rng = random.Random(99)
    for (c, rz) in [((0.95, -1.55, 0.75), radians(24))]:
        with S.at(loc=c, rz=rz):
            tankard(S, (0.42, 0.10, 0.0), rz=0.7)
            tankard(S, (-0.30, -0.16, 0.0), rz=2.9)
            candlestick(S, (0.02, 0.02, 0.0))
            S.pic(PROPS, 'paper_news', (-0.55, 0.12, 0.002), 0.40, 0.28, (0, 0, 1), up=(0.96, 0.28, 0))
            plate(S, (0.68, -0.14, 0.0))
            pipe(S, (-0.12, 0.22, 0.0), rz=0.4)
            for i in range(5):
                S.lathe(PROPS, 'brass', (0.30 + rng.uniform(-0.04, 0.04), -0.22 + rng.uniform(-0.04, 0.04), i * 0.002),
                        [(0, 0), (0.011, 0), (0.011, 0.002), (0, 0.002)], seg=10, tile=0.3, bev=0)
    with S.at(loc=(-3.25, -2.55, 0.75), rz=radians(90)):
        tankard(S, (0.35, 0.05, 0.0), rz=1.4)
        glass(S, (-0.25, -0.10, 0.0))
        S.pic(PROPS, 'paper_news', (0.0, 0.12, 0.002), 0.40, 0.28, (0, 0, 1), up=(0.2, 0.98, 0))
    with S.at(loc=(3.45, 1.6, 0.75), rz=radians(90)):
        tankard(S, (0.25, 0.0, 0.0), rz=0.3)
        plate(S, (-0.35, 0.05, 0.0))


# ================================================================ 墙面装饰
def decor(S):
    # 西墙烟囱南侧：两幅版画 + 告示
    framed(S, (-RX + 0.012, -2.35, 1.85), 0.52, 0.66, (1, 0, 0))
    framed(S, (-RX + 0.012, -3.05, 1.78), 0.44, 0.36, (1, 0, 0))
    S.pic(MAIN, 'paper_notice', (-RX + 0.006, -1.75, 1.72), 0.34, 0.46, (1, 0, 0))
    # 东墙：飞镖靶、版画、挂钩与外套
    from mathutils import Matrix
    dpre = Matrix.Translation((RX - 0.03, -1.6, 2.05)) @ Matrix.Rotation(radians(-90), 4, 'Y')
    S.lathe(MAIN, 'dart', (0, 0, 0), [(0, 0), (0.23, 0), (0.23, 0.03), (0.19, 0.034), (0, 0.034)],
            seg=24, tile=0.5, bev=0, pre=dpre)
    S.lathe(MAIN, 'dart2', (0, 0, 0), [(0, 0.034), (0.10, 0.034), (0.10, 0.037), (0, 0.037)],
            seg=20, tile=0.5, bev=0, pre=dpre)
    framed(S, (RX - 0.012, 0.9, 1.90), 0.60, 0.46, (-1, 0, 0))
    S.pic(MAIN, 'paper_notice', (RX - 0.006, 2.2, 1.75), 0.36, 0.50, (-1, 0, 0))
    S.bbox(MAIN, 'iron', (RX - 0.05, -0.9, 1.70), (RX - 0.02, 0.3, 1.76), tile=0.5)
    for y in (-0.75, -0.35, 0.15):
        S.tube(MAIN, 'iron', (RX - 0.04, y, 1.72), (RX - 0.11, y, 1.76), 0.008, seg=6, tile=0.5)
    S.box(MAIN, 'cloth', (RX - 0.13, -0.35, 1.26), (0.14, 0.44, 0.92), tile=0.25, grain=2, taper=(0.7, 0.8), bev=1)
    S.lathe(PROPS, 'cloth', (RX - 0.11, 0.15, 1.74), [(0, 0), (0.16, 0), (0.16, 0.012), (0.095, 0.02), (0.09, 0.10), (0, 0.105)],
            seg=16, tile=0.25, bev=0)
    # 南墙：告示板、版画、门
    S.bbox(MAIN, 'panel', (-2.6, -RY + 0.01, 1.45), (-1.6, -RY + 0.03, 2.25), tile=1.6, grain=0)
    for (dx, dz, w, h, k) in [(-0.33, 0.12, 0.28, 0.38, 'paper_notice'), (0.02, -0.05, 0.30, 0.42, 'paper_notice'),
                              (0.36, 0.10, 0.26, 0.34, 'paper_print')]:
        S.pic(MAIN, k, (-2.1 + dx, -RY + 0.034, 1.85 + dz), w, h, (0, 1, 0))
    framed(S, (1.7, -RY + 0.012, 1.85), 0.56, 0.44, (0, 1, 0))
    x0, x1 = -0.5, 0.4
    y = -RY
    S.bbox(MAIN, 'panel', (x0 - 0.08, y, 0.0), (x0, y + 0.05, 2.15), tile=1.6, grain=2)
    S.bbox(MAIN, 'panel', (x1, y, 0.0), (x1 + 0.08, y + 0.05, 2.15), tile=1.6, grain=2)
    S.bbox(MAIN, 'panel', (x0 - 0.08, y, 2.07), (x1 + 0.08, y + 0.05, 2.15), tile=1.6, grain=0)
    S.bbox(MAIN, 'panel', (x0, y + 0.01, 0.0), (x1, y + 0.044, 1.10), tile=1.6, grain=2)
    S.panel_run(MAIN, 'panel', (x0, y + 0.05), (x1, y + 0.05), 0.12, 0.98, 2, (0, 1, 0),
                stile=0.10, rail_b=0.03, rail_t=0.03, tile=1.6)
    S.bbox(MAIN, 'panel', (x0, y + 0.05, 0.98), (x1, y + 0.065, 1.10), tile=1.6, grain=0)
    S.bbox(MAIN, 'panel', (x0, y + 0.05, 1.95), (x1, y + 0.065, 2.07), tile=1.6, grain=0)
    S.bbox(MAIN, 'panel', (x0, y + 0.05, 1.10), (x0 + 0.10, y + 0.065, 1.95), tile=1.6, grain=2)
    S.bbox(MAIN, 'panel', (x1 - 0.10, y + 0.05, 1.10), (x1, y + 0.065, 1.95), tile=1.6, grain=2)
    S.pic(GLASS, 'glass_door', ((x0 + x1) / 2, y + 0.055, 1.525), x1 - x0 - 0.20, 0.85, (0, 1, 0))
    S.sphere(PROPS, 'brass', (x1 - 0.08, y + 0.10, 1.02), 0.03, seg=10, rings=6, tile=0.5)
    # 北墙吧台东侧：一幅版画
    framed(S, (3.4, RY - 0.012, 1.85), 0.50, 0.62, (0, -1, 0))


# ================================================================ 煤气吊灯
def gasolier(S, x, y):
    with S.at(loc=(x, y, 0)):
        S.lathe(MAIN, 'brass', (0, 0, CZ - 0.03), [(0, 0), (0.06, 0), (0.06, 0.01), (0.03, 0.03), (0.012, 0.05)],
                seg=14, tile=0.5, caps=(False, False))
        S.tube(MAIN, 'brass', (0, 0, 2.58), (0, 0, CZ - 0.02), 0.009, seg=8, tile=0.5)
        S.lathe(MAIN, 'brass', (0, 0, 2.44),
                [(0, 0), (0.02, 0.005), (0.035, 0.03), (0.04, 0.06), (0.03, 0.09), (0.018, 0.11), (0.012, 0.14), (0, 0.145)],
                seg=14, tile=0.5, caps=(False, False))
        for k in range(3):
            a = k * tau / 3 + 0.5
            pts = []
            for i in range(6):
                t = i / 5
                rr = 0.03 + 0.17 * sin(t * pi / 2)
                zz = 2.50 - 0.05 * cos(t * pi / 2)
                pts.append((rr * cos(a), rr * sin(a), zz))
            for i in range(5):
                S.tube(MAIN, 'brass', pts[i], pts[i + 1], 0.006, seg=6, tile=0.5)
            S.lathe(MAIN, 'brass', (pts[-1][0], pts[-1][1], pts[-1][2]),
                    [(0.006, 0), (0.02, 0.005), (0.03, 0.02), (0.02, 0.03)], seg=10, tile=0.5, caps=(False, False))
            S.sphere(EMIT, 'lamp', (pts[-1][0], pts[-1][1], pts[-1][2] + 0.075), 0.055, seg=12, rings=8)
        S.sphere(EMIT, 'lamp', (0, 0, 2.40), 0.05, seg=12, rings=8)


LAMPS = [(-1.6, 2.40), (0.6, 2.40), (-1.2, -0.6), (2.0, -0.4), (3.0, -0.9)]


def build(S):
    shell(S)
    bar(S)
    fireplace(S)
    window(S)
    partition(S)
    furniture(S)
    decor(S)
    for (x, y) in LAMPS:
        gasolier(S, x, y)
