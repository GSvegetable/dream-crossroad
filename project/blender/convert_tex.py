#!/usr/bin/env python3
"""把 ambientcg 的 CC0 扫描 PBR 转成本项目用的贴图命名。
输入：/workspace/tex/<AssetID>/<AssetID>_<res>-JPG_{Color,NormalGL,Roughness,AmbientOcclusion}.jpg
输出：/workspace/repo/project/textures/<name>.png + <name>_n.png + <name>_r.png + <name>_ao.png
约定：法线用 OpenGL（Godot/Blender 通用），行 0 = 图像顶部。
"""
import os, glob, sys
from PIL import Image
import numpy as np

TEX = '/workspace/tex'
OUT = '/workspace/repo/project/textures'
os.makedirs(OUT, exist_ok=True)

# 项目材质名 -> (ambientcg 资产, 输出分辨率, 反照率调节)
PLAN = [
    ('brick',      'Bricks062',     2048, dict(mul=(1.00, 0.92, 0.80), sat=0.88, lift=0.00)),
    ('mahogany',   'Wood062',       2048, dict(mul=(1.06, 0.82, 0.70), sat=0.80, lift=0.00)),
    ('oak',        'Wood095',       1024, dict(mul=(0.72, 0.56, 0.40), sat=0.72, lift=0.00)),
    ('floor_wood', 'WoodFloor051',  2048, dict(mul=(0.80, 0.66, 0.52), sat=0.75, lift=0.00)),
    ('plaster',    'Concrete034',   1024, dict(mul=(0.92, 0.86, 0.74), sat=0.70, lift=0.02)),
    ('metal',      'Metal036',      1024, dict(mul=(1.00, 1.00, 1.00), sat=0.80, lift=0.00)),
    ('brass',      'Metal049A',     1024, dict(mul=(1.00, 1.00, 1.00), sat=0.85, lift=0.00)),
]


def find(asset, res, kind):
    pats = [f'{asset}/{asset}_{res}-JPG_{kind}.jpg', f'{asset}/{asset}_{res}-JPG_{kind}.JPG']
    for p in pats:
        if os.path.exists(os.path.join(TEX, p)):
            return os.path.join(TEX, p)
    hits = sorted(glob.glob(os.path.join(TEX, asset, f'*{kind}*')))
    return hits[0] if hits else None


def load(asset, res, kind):
    p = find(asset, res, kind)
    if p is None:
        print('  ! 缺', asset, kind)
        return None
    return Image.open(p).convert('RGB')


def save(name, im):
    im.save(os.path.join(OUT, name + '.png'), optimize=True)
    print('  ', name + '.png', im.size)


for name, asset, res, grade in PLAN:
    print(name, '<-', asset, res)
    col = load(asset, res, 'Color')
    if col is None:
        continue
    col = col.resize((res, res), Image.LANCZOS)
    a = np.asarray(col).astype(np.float32) / 255.0
    # 反照率调色：整体乘 + 降饱和（照片贴图普遍偏艳）
    m = np.array(grade['mul'], np.float32)[None, None, :]
    a = a * m
    lum = (a * np.array([0.2126, 0.7152, 0.0722], np.float32)).sum(-1, keepdims=True)
    a = lum + (a - lum) * grade['sat']
    if grade['lift']:
        a = a * (1.0 - grade['lift']) + grade['lift']
    a = np.clip(a, 0, 1)
    save(name, Image.fromarray((a * 255 + 0.5).astype(np.uint8), 'RGB'))

    nrm = load(asset, res, 'NormalGL')
    if nrm is not None:
        nrm = nrm.resize((res, res), Image.LANCZOS)
        save(name + '_n', nrm)
    else:
        nrm = load(asset, res, 'NormalDX')
        if nrm is not None:
            nrm = nrm.resize((res, res), Image.LANCZOS)
            a = np.asarray(nrm).astype(np.float32) / 255.0
            a[..., 1] = 1.0 - a[..., 1]
            save(name + '_n', Image.fromarray((a * 255 + 0.5).astype(np.uint8), 'RGB'))

    rgh = load(asset, res, 'Roughness')
    if rgh is not None:
        rgh = rgh.resize((res, res), Image.LANCZOS)
        save(name + '_r', rgh)
    ao = load(asset, res, 'AmbientOcclusion')
    if ao is not None:
        ao = ao.resize((res, res), Image.LANCZOS)
        save(name + '_ao', ao)
print('CONVERT DONE')