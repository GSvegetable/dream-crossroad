#!/usr/bin/env python3
"""程序化贴图生成（numpy，全部可平铺）。
输出：/workspace/tools/tavern1888/textures/
约定：木纹/拉丝沿 U（图像 x 方向）；法线为 OpenGL 约定（Godot 直接可用）。
"""
import numpy as np, os
from PIL import Image

OUT = '/workspace/tools/tavern1888/textures'
os.makedirs(OUT, exist_ok=True)
_D = np.random.default_rng(1888)


def fbm(n, beta=2.0, seed=0, aniso=(1.0, 1.0), lo=1.0, hi=None):
    """频谱合成的可平铺 fbm（各向异性：aniso[0]>1 让纹理沿 x 拉长）。"""
    rng = np.random.default_rng(seed)
    fy = np.fft.fftfreq(n)[:, None] * n
    fx = np.fft.fftfreq(n)[None, :] * n
    f = np.sqrt((fx * aniso[0]) ** 2 + (fy * aniso[1]) ** 2)
    amp = np.zeros_like(f)
    m = f >= lo
    if hi is not None:
        m &= f <= hi
    amp[m] = f[m] ** (-beta / 2.0)
    ph = rng.uniform(0, 2 * np.pi, (n, n))
    img = np.fft.ifft2(amp * np.exp(1j * ph)).real
    img -= img.mean()
    img /= (img.std() + 1e-9)
    return img.astype(np.float32)


def n01(x, lo=1.0, hi=99.0):
    a, b = np.percentile(x, [lo, hi])
    return np.clip((x - a) / (b - a + 1e-9), 0, 1).astype(np.float32)


def sstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0 + 1e-9), 0, 1)
    return (t * t * (3 - 2 * t)).astype(np.float32)


def save_rgb(name, arr, dither=True):
    a = np.clip(arr, 0, 1) * 255.0
    if dither:
        a = a + (_D.random(a.shape) - 0.5)
    Image.fromarray(np.clip(a + 0.5, 0, 255).astype(np.uint8), 'RGB').save(
        os.path.join(OUT, name), optimize=True)
    print('  ', name, arr.shape)


def save_gray(name, arr):
    a = np.clip(arr, 0, 1) * 255.0 + 0.5
    Image.fromarray(a.astype(np.uint8), 'L').save(os.path.join(OUT, name), optimize=True)
    print('  ', name, arr.shape)


def save_rgba(name, rgb, alpha):
    a = np.concatenate([np.clip(rgb, 0, 1), np.clip(alpha, 0, 1)[..., None]], -1) * 255.0 + 0.5
    Image.fromarray(a.astype(np.uint8), 'RGBA').save(os.path.join(OUT, name), optimize=True)
    print('  ', name, rgb.shape)


def normal_from_height(h_m, texel_m, strength=1.0):
    """h_m：米制高度；texel_m：每像素米数。行 0 = 图像顶部。"""
    dx = (np.roll(h_m, -1, 1) - np.roll(h_m, 1, 1)) * 0.5 / texel_m
    dy = (np.roll(h_m, -1, 0) - np.roll(h_m, 1, 0)) * 0.5 / texel_m
    nx = -dx * strength
    ny = dy * strength
    nz = np.ones_like(h_m)
    l = np.sqrt(nx * nx + ny * ny + nz * nz)
    return np.stack([nx / l, ny / l, nz / l], -1) * 0.5 + 0.5


def col(c):
    return np.array(c, np.float32)[None, None, :]


# ------------------------------------------------------------------ 木
def wood_set(name, n, seed, base, dark, rings=7.0, rough0=0.46, tile=1.0, streak=0.5):
    v = (np.arange(n)[:, None] / n).astype(np.float32)
    g1 = fbm(n, 1.8, seed, aniso=(10, 1))
    g2 = fbm(n, 1.3, seed + 1, aniso=(26, 1), lo=5)
    g3 = fbm(n, 0.7, seed + 2, aniso=(48, 1), lo=24)
    t = v * rings + streak * g1 + 0.05 * g2
    ring = (0.5 + 0.5 * np.sin(2 * np.pi * t)) ** 1.6
    fib = n01(g2)
    pore = np.clip((g3 - 1.0) * 1.4, 0, 1)
    m = np.clip(0.16 + 0.42 * ring + 0.22 * (fib - 0.5) + 0.30 * pore, 0, 1)
    alb = col(base) * (1 - m[..., None]) + col(dark) * m[..., None]
    hgt = -(0.30 * ring + 0.5 * pore) * 0.0005 + 0.00012 * g1
    rgh = rough0 + 0.22 * m + 0.08 * n01(g1)
    save_rgb(f'{name}.png', alb)
    save_rgb(f'{name}_n.png', normal_from_height(hgt, tile / n, 1.6), dither=False)
    save_gray(f'{name}_r.png', rgh)


def tex_floor(n=2048, seed=3, planks=14, tile=3.0):
    v = (np.arange(n)[:, None] / n).astype(np.float32)
    u = (np.arange(n)[None, :] / n).astype(np.float32)
    pv = v * planks
    pi = np.floor(pv).astype(int) % planks
    fv = pv - np.floor(pv)
    rng = np.random.default_rng(seed)
    offs = rng.uniform(0, 1, planks)
    seg_tone = np.ones((n, n), np.float32)
    joint = np.zeros((n, n), np.float32)
    uj = np.zeros((n, n), np.float32)
    for p in range(planks):
        rows = np.where(pi[:, 0] == p)[0]
        nj = int(rng.integers(1, 3))
        js = np.sort(rng.uniform(0, 1, nj))
        tones = rng.uniform(0.74, 1.22, nj)
        si = np.searchsorted(js, u[0]) % nj
        dj = np.min(np.abs(u[0][:, None] - js[None, :]), axis=1)
        seg_tone[rows, :] = tones[si][None, :]
        joint[rows, :] = dj[None, :]
    # 板缝（世界尺寸 4mm）
    edge = np.minimum(fv, 1 - fv) * (tile / planks)
    gap = 1 - sstep(0.0015, 0.0045, edge)
    jgap = 1 - sstep(0.0012, 0.0035, joint * tile)
    gapm = np.maximum(gap, jgap)
    g1 = fbm(n, 1.8, seed + 1, aniso=(12, 1))
    g2 = fbm(n, 1.3, seed + 2, aniso=(30, 1), lo=5)
    g3 = fbm(n, 0.7, seed + 3, aniso=(48, 1), lo=24)
    t = (fv + offs[pi]) * 9.0 + 0.45 * g1 + 0.05 * g2
    ring = (0.5 + 0.5 * np.sin(2 * np.pi * t)) ** 1.6
    fib = n01(g2)
    pore = np.clip((g3 - 1.0) * 1.4, 0, 1)
    m = np.clip(0.18 + 0.40 * ring + 0.22 * (fib - 0.5) + 0.28 * pore, 0, 1)
    base = col([0.34, 0.225, 0.13])
    dark = col([0.13, 0.085, 0.05])
    alb = base * (1 - m[..., None]) + dark * m[..., None]
    alb = alb * seg_tone[..., None]
    wear = sstep(0.42, 0.80, n01(fbm(n, 2.3, seed + 4)))
    alb = alb * (1 + 0.30 * wear[..., None]) + 0.012 * wear[..., None]
    stain = sstep(0.74, 0.92, n01(fbm(n, 2.1, seed + 5)))
    alb = alb * (1 - 0.45 * stain[..., None])
    alb = alb * (1 - 0.80 * gapm[..., None])
    cup = np.sin(np.pi * fv) * 0.0012
    hgt = cup - 0.00035 * ring - 0.0005 * pore - 0.0035 * gapm
    rgh = 0.74 - 0.24 * wear - 0.10 * stain + 0.18 * gapm + 0.06 * m
    save_rgb('floor_wood.png', alb)
    save_rgb('floor_wood_n.png', normal_from_height(hgt, tile / n, 1.5), dither=False)
    save_gray('floor_wood_r.png', rgh)


# ------------------------------------------------------------------ 砖 / 灰泥 / 石
def tex_brick(n=1024, seed=21, rows=14, cols=5, tile=1.2):
    v = (np.arange(n)[:, None] / n).astype(np.float32)
    u = (np.arange(n)[None, :] / n).astype(np.float32)
    pv = v * rows
    row = np.floor(pv).astype(int)
    fv = pv - row
    cu = u * cols + (row % 2) * 0.5
    col_i = np.floor(cu).astype(int) % cols
    fu = cu - np.floor(cu)
    hsh = (row * 7 + col_i * 13 + seed) % 97
    r1 = (hsh * 0.6180339) % 1.0
    wob = fbm(n, 1.6, seed + 1) * 0.0025
    du = np.minimum(fu, 1 - fu) * (tile / cols)
    dv = np.minimum(fv, 1 - fv) * (tile / rows)
    edge = np.minimum(du, dv) + wob
    solid = sstep(0.004, 0.011, edge)
    pal = np.array([[0.40, 0.24, 0.15], [0.33, 0.19, 0.13], [0.47, 0.33, 0.21],
                    [0.27, 0.17, 0.12], [0.36, 0.22, 0.16]], np.float32)
    base = pal[hsh % 5]
    grain = n01(fbm(n, 1.4, seed + 2))
    pit = np.clip((fbm(n, 0.8, seed + 3, lo=20) - 1.2) * 1.5, 0, 1)
    tone = (0.72 + 0.5 * r1) * (0.84 + 0.32 * grain)
    brick = base * tone[..., None] * (1 - 0.5 * pit[..., None])
    mortar = col([0.40, 0.38, 0.34]) * (0.8 + 0.4 * n01(fbm(n, 1.2, seed + 4)))[..., None]
    alb = mortar * (1 - solid[..., None]) + brick * solid[..., None]
    soot = sstep(0.45, 0.95, n01(fbm(n, 2.4, seed + 5))) * 0.55
    alb = alb * (1 - soot[..., None]) + col([0.05, 0.045, 0.04]) * soot[..., None]
    hgt = solid * 0.006 + grain * 0.0012 * solid - pit * 0.002
    rgh = 0.93 - 0.18 * solid * (1 - soot) + 0.05 * grain
    save_rgb('brick.png', alb)
    save_rgb('brick_n.png', normal_from_height(hgt, tile / n, 1.0), dither=False)
    save_gray('brick_r.png', rgh)


def tex_plaster(n=1024, seed=31, tile=2.5):
    b = n01(fbm(n, 2.0, seed))
    stain = sstep(0.5, 0.95, n01(fbm(n, 2.6, seed + 1)))
    cr = np.abs(fbm(n, 2.2, seed + 2, lo=2, hi=14))
    crack = 1 - sstep(0.0, 0.022, cr)
    fine = n01(fbm(n, 1.0, seed + 3, lo=12))
    alb = col([0.70, 0.62, 0.48]) * (0.80 + 0.34 * b)[..., None]
    alb = alb * (1 - 0.45 * stain[..., None]) + col([0.42, 0.31, 0.19]) * (0.45 * stain[..., None])
    alb = alb * (1 - 0.24 * crack[..., None])
    hgt = b * 0.0015 + fine * 0.0006 - crack * 0.0022
    rgh = 0.92 - 0.10 * stain + 0.04 * fine
    save_rgb('plaster.png', alb)
    save_rgb('plaster_n.png', normal_from_height(hgt, tile / n, 1.2), dither=False)
    save_gray('plaster_r.png', rgh)


def tex_slate(n=512, seed=41, tile=1.0):
    vv = n01(fbm(n, 2.2, seed, aniso=(1.0, 2.5)))
    vein = np.abs(fbm(n, 2.0, seed + 1, lo=2, hi=10))
    vline = 1 - sstep(0.0, 0.03, vein)
    fine = n01(fbm(n, 1.0, seed + 2, lo=10))
    alb = col([0.075, 0.082, 0.09]) * (0.7 + 0.7 * vv)[..., None] + col([0.10, 0.10, 0.11]) * (0.35 * vline[..., None])
    hgt = vv * 0.0004 + fine * 0.0002 - vline * 0.0003
    rgh = 0.20 + 0.18 * vv + 0.10 * fine
    save_rgb('slate.png', alb)
    save_rgb('slate_n.png', normal_from_height(hgt, tile / n, 1.0), dither=False)
    save_gray('slate_r.png', rgh)


# ------------------------------------------------------------------ 金属 / 纸 / 煤 / 布 / 镜
def tex_metal(n=512, seed=51, tile=0.5):
    t = n01(fbm(n, 2.2, seed))
    s1 = n01(fbm(n, 1.0, seed + 1, aniso=(30, 1), lo=10))
    s2 = n01(fbm(n, 1.0, seed + 2, aniso=(1, 30), lo=10))
    alb = 0.88 - 0.30 * sstep(0.45, 0.9, t) + 0.06 * (s1 - 0.5)
    hgt = 0.00018 * (s1 - 0.5) + 0.00018 * (s2 - 0.5)
    rgh = 0.26 + 0.30 * sstep(0.4, 0.9, t) + 0.10 * (s1 - 0.5)
    save_rgb('metal.png', np.repeat(alb[..., None], 3, -1))
    save_rgb('metal_n.png', normal_from_height(hgt, tile / n, 1.0), dither=False)
    save_gray('metal_r.png', rgh)


def _text_block(ink, u, v, u0, u1, v0, v1, lpi=46, dens=0.55, freq=240.0):
    lv = v * lpi
    line = ((lv % 1.0) > 0.22) & ((lv % 1.0) < 0.82)
    word = np.sin(u * freq + np.floor(lv) * 12.9898) > -0.35
    ink[(v >= v0) & (v <= v1) & line & word & (u >= u0) & (u <= u1)] = dens


def tex_paper(kind, n=512, seed=61):
    v = (np.arange(n)[:, None] / n).astype(np.float32)
    u = (np.arange(n)[None, :] / n).astype(np.float32)
    stain = n01(fbm(n, 2.2, seed))
    paper = col([0.78, 0.72, 0.58]) * (0.82 + 0.24 * stain)[..., None]
    ink = np.zeros((n, n), np.float32)
    if kind == 'news':
        ink[(v > 0.05) & (v < 0.13) & (u > 0.08) & (u < 0.92)] = 0.8
        ink[(v > 0.145) & (v < 0.150) & (u > 0.06) & (u < 0.94)] = 0.6
        for c in range(4):
            cu0 = 0.07 + c * 0.22
            _text_block(ink, u, v, cu0, cu0 + 0.19, 0.17, 0.94)
        ink[(v > 0.17) & (v < 0.30) & (u > 0.07) & (u < 0.26)] = 0.35
    elif kind == 'notice':
        b = 0.045
        border = ((u > b) & (u < 1 - b) & (v > b) & (v < 1 - b)) & ~(
            (u > b + 0.012) & (u < 1 - b - 0.012) & (v > b + 0.012) & (v < 1 - b - 0.012))
        ink[border] = 0.8
        ink[(v > 0.10) & (v < 0.20) & (u > 0.14) & (u < 0.86)] = 0.85
        ink[(v > 0.22) & (v < 0.235) & (u > 0.25) & (u < 0.75)] = 0.6
        _text_block(ink, u, v, 0.12, 0.88, 0.28, 0.74, lpi=34, dens=0.6)
        _text_block(ink, u, v, 0.40, 0.86, 0.80, 0.90, lpi=40, dens=0.6)
    else:  # print：一张带白边的版画
        img = 0.5 + 0.5 * np.sin(v * 5.0) * 0.2 + 0.35 * (n01(fbm(n, 1.8, seed + 3)) - 0.5)
        land = (v > 0.56 + 0.05 * np.sin(u * 9.0)).astype(np.float32)
        img = img * (1 - land) * 0.8 + land * (0.25 + 0.3 * n01(fbm(n, 1.5, seed + 4)))
        img = np.clip(img, 0, 1)
        m = (u > 0.10) & (u < 0.90) & (v > 0.10) & (v < 0.90)
        ink = np.where(m, 0.85 - 0.75 * img, 0.0).astype(np.float32)
    alb = paper * (1 - ink[..., None])
    save_rgb(f'paper_{kind}.png', alb)


def tex_coal(n=512, seed=71, tile=0.4):
    c = fbm(n, 1.4, seed, lo=3, hi=40)
    dx = np.roll(c, -1, 1) - np.roll(c, 1, 1)
    dy = np.roll(c, -1, 0) - np.roll(c, 1, 0)
    f = n01(np.abs(dx) + np.abs(dy))
    alb = col([0.035, 0.033, 0.035]) * (0.5 + 1.6 * f)[..., None]
    hgt = f * 0.004
    rgh = 0.55 - 0.35 * f
    save_rgb('coal.png', alb)
    save_rgb('coal_n.png', normal_from_height(hgt, tile / n, 1.0), dither=False)
    save_gray('coal_r.png', rgh)


def tex_cloth(n=256, seed=81, tile=0.25):
    v = (np.arange(n)[:, None] / n).astype(np.float32)
    u = (np.arange(n)[None, :] / n).astype(np.float32)
    w = 0.5 + 0.5 * np.sin(2 * np.pi * u * 40) * np.sin(2 * np.pi * v * 40)
    nz = n01(fbm(n, 1.6, seed))
    alb = 0.72 + 0.2 * w + 0.12 * (nz - 0.5)
    hgt = 0.0004 * w
    save_rgb('cloth.png', np.repeat(alb[..., None], 3, -1))
    save_rgb('cloth_n.png', normal_from_height(hgt, tile / n, 1.0), dither=False)
    save_gray('cloth_r.png', 0.86 + 0.1 * nz)


def tex_mirror(n=512, seed=111, tile=1.5):
    t = n01(fbm(n, 2.4, seed))
    fox = np.clip((fbm(n, 1.0, seed + 1, lo=10) - 1.6) * 2.0, 0, 1)
    alb = col([0.72, 0.74, 0.74]) * (1 - 0.35 * sstep(0.5, 1.0, t))[..., None]
    alb = alb * (1 - fox[..., None]) + col([0.18, 0.13, 0.08]) * fox[..., None]
    rgh = 0.06 + 0.25 * sstep(0.5, 1.0, t) + 0.5 * fox
    save_rgb('mirror.png', alb)
    save_gray('mirror_r.png', rgh)


# ------------------------------------------------------------------ 蚀刻玻璃 / 锯末
def tex_etched(n=1024, seed=91):
    v = (np.arange(n)[:, None] / n).astype(np.float32)
    u = (np.arange(n)[None, :] / n).astype(np.float32)
    x = u - 0.5
    y = v - 0.5
    edge = np.minimum(np.minimum(u, 1 - u), np.minimum(v, 1 - v))
    border = 1 - sstep(0.03, 0.045, edge)
    d1 = np.abs(((u + v) * 8) % 1 - 0.5)
    d2 = np.abs(((u - v) * 8) % 1 - 0.5)
    lattice = 1 - sstep(0.0, 0.06, np.minimum(d1, d2))
    r = np.hypot(x, y)
    ang = np.arctan2(y, x)
    ring = sstep(0.02, 0.0, np.abs(r - 0.24)) + sstep(0.015, 0.0, np.abs(r - 0.20))
    star = sstep(0.0, 0.02, np.cos(ang * 8) * 0.06 + 0.13 - r)
    frost = 0.55 + 0.1 * n01(fbm(n, 1.5, seed))
    val = np.clip(frost * (1 - border) + 0.35 * lattice * (1 - border) + 0.4 * np.clip(ring + star, 0, 1), 0, 1)
    save_gray('etched_glass.png', val)


def tex_sawdust(n=512, seed=101):
    a = fbm(n, 0.6, seed, lo=8)
    b = fbm(n, 1.2, seed + 1, lo=4)
    flake = np.clip((a - 0.2) * 1.2, 0, 1)
    alb = col([0.62, 0.50, 0.30]) * (0.6 + 0.6 * n01(b))[..., None]
    save_rgba('sawdust.png', alb, np.clip(0.35 + 0.65 * flake, 0, 1))


def tex_sawdust_mask(n=512, seed=71):
    """整间屋子的锯末分布（不平铺）。u=(x+4.6)/9.2，v=(z_godot+3.7)/7.4，行 0 = v 0。"""
    vv, uu = np.mgrid[0:n, 0:n] / float(n)
    x = -4.6 + 9.2 * uu
    yb = 3.7 - 7.4 * vv
    base = n01(fbm(n, 2.2, seed))
    d_bar = np.exp(-((yb - 1.6) / 0.9) ** 2)
    d_mid = np.exp(-(((x + 0.3) / 3.2) ** 2 + ((yb + 0.5) / 2.4) ** 2))
    m = 0.12 + 0.55 * base + 0.45 * d_bar + 0.35 * d_mid
    wall = np.minimum(np.minimum(uu, 1 - uu) * 9.2, np.minimum(vv, 1 - vv) * 7.4)
    m = m * sstep(0.0, 0.5, wall)
    save_gray('sawdust_mask.png', sstep(0.35, 0.85, m))


if __name__ == '__main__':
    print('generating textures ->', OUT)
    wood_set('darkwood', 1024, 11, (0.30, 0.19, 0.10), (0.10, 0.06, 0.035), rings=7.0, rough0=0.46)
    wood_set('mahogany', 1024, 13, (0.36, 0.14, 0.075), (0.14, 0.05, 0.03), rings=9.0, rough0=0.30, streak=0.35)
    wood_set('oak', 1024, 17, (0.50, 0.34, 0.19), (0.22, 0.13, 0.07), rings=6.0, rough0=0.50)
    tex_floor()
    tex_brick()
    tex_plaster()
    tex_slate()
    tex_metal()
    for k in ('news', 'notice', 'print'):
        tex_paper(k)
    tex_coal()
    tex_cloth()
    tex_mirror()
    tex_etched()
    tex_sawdust()
    tex_sawdust_mask()
    print('done')
