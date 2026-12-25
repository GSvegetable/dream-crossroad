#!/usr/bin/env python3
"""patch_imports.py —— 统一改贴图导入参数（Godot 生成 .import 之后跑）。
反照率/粗糙度：WebP 有损 + mipmap；法线：无损 + mipmap（WebP 的 4:2:0 会毁掉法线）；
光照/炉火图：无损、不开 mipmap（mipmap 会让相邻 UV 岛的亮度互相渗）。
"""
import os, re, sys

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'textures')


def patch(path, mode, mip, lossy=0.9):
    s = open(path).read()
    s = re.sub(r'compress/mode=\d+', 'compress/mode=%d' % mode, s)
    s = re.sub(r'mipmaps/generate=\w+', 'mipmaps/generate=%s' % ('true' if mip else 'false'), s)
    s = re.sub(r'compress/lossy_quality=[\d.]+', 'compress/lossy_quality=%.2f' % lossy, s)
    s = re.sub(r'detect_3d/compress_to=\d+', 'detect_3d/compress_to=0', s)
    s = re.sub(r'process/fix_alpha_border=\w+', 'process/fix_alpha_border=false', s)
    open(path, 'w').write(s)


n = 0
for f in sorted(os.listdir(D)):
    if not f.endswith('.png.import'):
        continue
    p = os.path.join(D, f)
    base = f[:-len('.import')]
    if base.startswith('lightmap_') or base.startswith('firemap_'):
        patch(p, 0, False)
    elif base.endswith('_n'):
        patch(p, 0, True)
    elif base.endswith('_r'):
        patch(p, 1, True, 0.85)
    else:
        patch(p, 1, True, 0.90)
    n += 1
print('patched', n)
