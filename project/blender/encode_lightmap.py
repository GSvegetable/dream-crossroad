#!/usr/bin/env python3
"""encode_lightmap.py —— 把烘焙出的 float 光照图编码成 8 位 PNG。

这间屋子的动态范围极大（灯下 30+，墙角 0.01），开方或 sRGB 编码都会在暗部留下色带，
所以用对数编码：t = log(1 + L/K) / log(1 + RANGE/K)，着色器里 L = K * (exp(t * LOGR) - 1)。
RANGE 取覆盖区 99.9 百分位并封顶，避免个别贴脸亮斑吃掉全部精度；随机舍入把残余色带变成细颗粒。
降噪只在 UV 岛内做（3x3 覆盖区中值 + 轻微高斯），岛外的空隙用邻域平均自己扩张，
不会像烘焙 margin 那样把相邻岛的亮度糊进来。
炉火单独存成一张灰度图（单色），着色器里乘以火色与闪烁系数。
"""
import numpy as np, os, sys, json
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, 'bake')
OUT = os.path.normpath(os.path.join(HERE, '..', 'textures'))
RES = {'main': 2048, 'props': 1024}
RANGE_CAP = 8.0
K = 0.01
FIRE_LUM = 1.0          # 着色器里 fire_color 归一化到了亮度 1.0
BLUR = 0.85
LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)
rng = np.random.default_rng(7)


def conv(a, k, axis):
    r = (len(k) - 1) // 2
    pad = [(0, 0)] * a.ndim
    pad[axis] = (r, r)
    p = np.pad(a, pad)
    out = np.zeros_like(a)
    n = a.shape[axis]
    for i, wgt in enumerate(k):
        sl = [slice(None)] * a.ndim
        sl[axis] = slice(i, i + n)
        out += wgt * p[tuple(sl)]
    return out


def shifts(a, r):
    h, w = a.shape[:2]
    p = np.pad(a, ((r, r), (r, r)) + ((0, 0),) * (a.ndim - 2))
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            yield p[r + dy:r + dy + h, r + dx:r + dx + w]


def masked_median(a, cov):
    """3x3 覆盖区内中值：干掉萤火虫噪点，且不会跨到别的 UV 岛。逐通道做，省内存。"""
    out = np.empty_like(a)
    for c in range(a.shape[2]):
        ch = np.where(cov, a[..., c], np.nan).astype(np.float32)
        st = np.stack(list(shifts(ch, 1)), 0)
        out[..., c] = np.nanmedian(st, axis=0)
    # 岛外是全 NaN 切片：必须清零，否则 NaN*0 会在后面的模糊里污染整片
    return np.nan_to_num(out, nan=0.0, posinf=0.0, neginf=0.0)


def masked_blur(a, cov, sigma):
    r = max(1, int(round(sigma * 2.5)))
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    k /= k.sum()
    c = cov.astype(np.float32)
    num = conv(conv(a * c[..., None], k, 0), k, 1)
    den = conv(conv(c, k, 0), k, 1)
    return num / np.maximum(den, 1e-6)[..., None]


def down_masked(a, cov, res):
    h = a.shape[0]
    k = h // res
    if k <= 1:
        return a, cov
    a4 = a.reshape(res, k, res, k, -1)
    c4 = cov.reshape(res, k, res, k).astype(np.float32)
    num = (a4 * c4[..., None]).sum(axis=(1, 3))
    den = c4.sum(axis=(1, 3))
    ok = den > 0
    out = np.where(ok[..., None], num / np.maximum(den, 1e-6)[..., None], 0.0)
    return out.astype(np.float32), ok


def dilate(a, cov, iters=16):
    a = a.copy()
    cov = cov.copy()
    for _ in range(iters):
        if cov.all():
            break
        acc = np.zeros_like(a)
        cnt = np.zeros(cov.shape, np.float32)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dy == 0 and dx == 0:
                    continue
                acc += np.roll(a * cov[..., None], (dy, dx), axis=(0, 1))
                cnt += np.roll(cov, (dy, dx), axis=(0, 1))
        new = (~cov) & (cnt > 0)
        a[new] = acc[new] / cnt[new][:, None]
        cov |= new
    return a, cov


def enc(a, rng_v):
    t = np.log1p(np.clip(a, 0.0, None) / K) / np.log1p(rng_v / K)
    return np.clip(t * 255.0 + rng.random(t.shape), 0, 255).astype(np.uint8)


def step_report(rng_v):
    out = []
    for L in (0.005, 0.02, 0.1, 0.5, 2.0):
        t = np.log1p(L / K) / np.log1p(rng_v / K)
        dL = K * np.expm1(t * np.log1p(rng_v / K) + np.log1p(rng_v / K) / 255.0) - L
        out.append('L=%.3f t=%3d step=%.1f%%' % (L, int(t * 255), 100.0 * dL / L))
    return '  '.join(out)


info = {}
for atlas, res in RES.items():
    st = np.load(os.path.join(D, 'lm_%s_static.npy' % atlas)).astype(np.float32)
    fi = np.load(os.path.join(D, 'lm_%s_fire.npy' % atlas)).astype(np.float32)
    cov_s = st[..., 3] > 0.5
    cov_f = fi[..., 3] > 0.5
    st = st[..., :3]
    lum = ((fi[..., :3] @ LUMA) / FIRE_LUM)[..., None]
    res = min(res, st.shape[0])
    st = masked_blur(masked_median(st, cov_s), cov_s, BLUR)
    lum = masked_blur(masked_median(lum, cov_f), cov_f, BLUR)
    st, cov_s = down_masked(st, cov_s, res)
    lum, cov_l = down_masked(lum, cov_f, max(res // 2, 256))
    lum = lum[..., 0]
    rs = min(float(np.percentile(st[cov_s], 99.9)) * 1.05, RANGE_CAP)
    rf = min(float(np.percentile(lum[cov_l], 99.9)) * 1.05, RANGE_CAP)
    st, _ = dilate(st, cov_s)
    lum, _ = dilate(lum[..., None], cov_l)
    lum = lum[..., 0]
    Image.fromarray(enc(st, rs), 'RGB').save(os.path.join(OUT, 'lightmap_%s.png' % atlas), optimize=True)
    Image.fromarray(enc(lum, rf), 'L').save(os.path.join(OUT, 'firemap_%s.png' % atlas), optimize=True)
    info[atlas] = dict(lm=rs, fire=rf, k=K,
                       lm_log=float(np.log1p(rs / K)), fire_log=float(np.log1p(rf / K)),
                       cover=float(cov_s.mean()), p50=float(np.percentile(st[cov_s], 50)))
    print('%-6s lightmap %dx%d cover=%.3f range=%.3f p50=%.4f | firemap %dx%d range=%.3f' %
          (atlas, st.shape[1], st.shape[0], float(cov_s.mean()), rs, info[atlas]['p50'],
           lum.shape[1], lum.shape[0], rf))
    print('   step: ' + step_report(rs))
with open(os.path.join(D, 'scales.json'), 'w') as f:
    json.dump(info, f, indent=1)
print(json.dumps(info))
