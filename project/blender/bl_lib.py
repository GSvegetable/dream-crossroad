"""bl_lib.py —— 酒馆建模的几何工具（Blender 4.2 / bmesh）

约定：Blender 坐标 X=东、Y=北、Z=上；导出 glTF 后 Godot 里 x=X, y=Z, z=-Y。
所有图元先在局部坐标里算 UV0（按真实尺寸平铺，木纹沿 grain 轴），再变换到世界坐标，
按 (atlas, 材质名) 塞进各自的 bmesh；最后统一倒角 + 平滑 + 加权法线。
"""
import bpy, bmesh, math, random
from contextlib import contextmanager
from mathutils import Vector, Matrix
from math import radians, sin, cos, pi, tau

MAIN, PROPS = 'main', 'props'


def _fn(vl, f):
    a = Vector(vl[f[0]]); b = Vector(vl[f[1]]); c = Vector(vl[f[2]])
    n = (b - a).cross(c - a)
    return n.normalized() if n.length > 1e-12 else Vector((0, 0, 1))


def box_uv(vl, faces, tile, grain):
    """盒式投影：U 沿 grain 轴（若 grain 就是法线轴则退化为相邻轴）。"""
    out = []
    for f in faces:
        n = _fn(vl, f)
        ax = max(range(3), key=lambda i: abs(n[i]))
        u_ax = grain if grain != ax else (ax + 1) % 3
        v_ax = 3 - ax - u_ax
        out.append([(vl[i][u_ax] / tile, vl[i][v_ax] / tile) for i in f])
    return out


class Scene:
    def __init__(self, seed=1888):
        self.rng = random.Random(seed)
        self.bms = {}
        self.stack = [Matrix.Identity(4)]
        self.matdef = {}

    # ------------------------------------------------------------ 变换栈
    @contextmanager
    def at(self, loc=(0, 0, 0), rz=0.0, rx=0.0, ry=0.0, scale=None):
        m = Matrix.Translation(Vector(loc))
        if rz:
            m = m @ Matrix.Rotation(rz, 4, 'Z')
        if rx:
            m = m @ Matrix.Rotation(rx, 4, 'X')
        if ry:
            m = m @ Matrix.Rotation(ry, 4, 'Y')
        if scale:
            m = m @ Matrix.Diagonal((scale[0], scale[1], scale[2], 1.0))
        self.stack.append(self.stack[-1] @ m)
        try:
            yield
        finally:
            self.stack.pop()

    def _bm(self, atlas, mat):
        key = (atlas, mat)
        bm = self.bms.get(key)
        if bm is None:
            bm = bmesh.new()
            bm.loops.layers.uv.new('UVMap')
            bm.faces.layers.int.new('bev')
            self.bms[key] = bm
        return bm

    def _emit(self, atlas, mat, vl, faces, uvs, pre=None, smooth=True, bev=1):
        bm = self._bm(atlas, mat)
        xf = self.stack[-1]
        if pre is not None:
            xf = xf @ pre
        bv = [bm.verts.new(xf @ Vector(v)) for v in vl]
        uvl = bm.loops.layers.uv.active
        bevl = bm.faces.layers.int['bev']
        for fi, f in enumerate(faces):
            try:
                face = bm.faces.new([bv[i] for i in f])
            except ValueError:
                continue
            face.smooth = smooth
            face[bevl] = bev
            for li, loop in enumerate(face.loops):
                loop[uvl].uv = uvs[fi][li]

    # ------------------------------------------------------------ 基本图元
    def quad(self, atlas, mat, pts, tile=1.0, grain=0, uvs=None, bev=0, double=False):
        faces = [(0, 1, 2, 3)]
        if double:
            faces.append((3, 2, 1, 0))
        uv = uvs if uvs is not None else box_uv(pts, faces, tile, grain)
        self._emit(atlas, mat, pts, faces, uv, bev=bev)

    def vquad(self, atlas, mat, a, b, z0, z1, out, tile=1.0, grain=0, bev=0):
        """竖直四边形：a、b 为 (x,y)，法线朝 out。"""
        d = Vector((b[0] - a[0], b[1] - a[1], 0))
        o = Vector((out[0], out[1], 0))
        if d.cross(Vector((0, 0, 1))).dot(o) < 0:
            a, b = b, a
        pts = [(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)]
        self.quad(atlas, mat, pts, tile=tile, grain=grain, bev=bev)

    def pic(self, atlas, mat, c, w, h, out, up=(0, 0, 1), uv=((0, 0), (1, 0), (1, 1), (0, 1))):
        """一张平贴图（UV 铺满 0..1），法线朝 out。"""
        o = Vector(out).normalized()
        upv = Vector(up).normalized()
        r = upv.cross(o).normalized()
        upv = o.cross(r).normalized()
        c = Vector(c)
        pts = [tuple(c - r * w / 2 - upv * h / 2), tuple(c + r * w / 2 - upv * h / 2),
               tuple(c + r * w / 2 + upv * h / 2), tuple(c - r * w / 2 + upv * h / 2)]
        self.quad(atlas, mat, pts, uvs=[[list(uv[0]), list(uv[1]), list(uv[2]), list(uv[3])]])

    def box(self, atlas, mat, c, s, tile=1.0, grain=0, rz=0.0, bev=1, taper=None, taper_top=None):
        hx, hy, hz = s[0] / 2, s[1] / 2, s[2] / 2
        vl = [(-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
              (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)]
        if taper:      # 底面收窄
            for i in range(4):
                vl[i] = (vl[i][0] * taper[0], vl[i][1] * taper[1], vl[i][2])
        if taper_top:  # 顶面收窄
            for i in range(4, 8):
                vl[i] = (vl[i][0] * taper_top[0], vl[i][1] * taper_top[1], vl[i][2])
        faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        uvs = box_uv(vl, faces, tile, grain)
        pre = Matrix.Translation(Vector(c)) @ Matrix.Rotation(rz, 4, 'Z')
        self._emit(atlas, mat, vl, faces, uvs, pre=pre, bev=bev)

    def bbox(self, atlas, mat, lo, hi, tile=1.0, grain=0, bev=1):
        c = [(lo[i] + hi[i]) / 2 for i in range(3)]
        s = [abs(hi[i] - lo[i]) for i in range(3)]
        self.box(atlas, mat, c, s, tile=tile, grain=grain, bev=bev)

    def lathe(self, atlas, mat, c, prof, seg=16, tile=1.0, rz=0.0, caps=(True, True),
              swap=False, bev=1, pre=None, flip=False, smooth=True):
        """旋转体。prof = [(r, z), ...] 自下而上 = 法线朝外；r=0 的端点自动收成三角扇。"""
        vl = []; faces = []; uvs = []
        rmax = max(p[0] for p in prof)
        cum = [0.0]
        for i in range(1, len(prof)):
            cum.append(cum[-1] + math.hypot(prof[i][0] - prof[i - 1][0], prof[i][1] - prof[i - 1][1]))
        ring = []
        for (r, z) in prof:
            ring.append(len(vl))
            if r < 1e-6:
                vl.append((0.0, 0.0, z))
            else:
                for j in range(seg):
                    a = tau * j / seg
                    vl.append((r * cos(a), r * sin(a), z))

        def uvp(i, j):
            u = (j / seg) * (tau * rmax) / tile
            v = cum[i] / tile
            return (v, u) if swap else (u, v)

        def mid(i, j):
            a = uvp(i, j); b = uvp(i, j + 1)
            return ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)

        for i in range(len(prof) - 1):
            p0 = prof[i][0] < 1e-6
            p1 = prof[i + 1][0] < 1e-6
            s0 = ring[i]; s1 = ring[i + 1]
            if p0 and p1:
                continue
            for j in range(seg):
                j2 = (j + 1) % seg
                if p0:
                    f = (s0, s1 + j2, s1 + j); uv = [mid(i, j), uvp(i + 1, j + 1), uvp(i + 1, j)]
                elif p1:
                    f = (s0 + j, s0 + j2, s1); uv = [uvp(i, j), uvp(i, j + 1), mid(i + 1, j)]
                else:
                    f = (s0 + j, s0 + j2, s1 + j2, s1 + j)
                    uv = [uvp(i, j), uvp(i, j + 1), uvp(i + 1, j + 1), uvp(i + 1, j)]
                faces.append(f); uvs.append(uv)
        for end, (r, z), s in ((0, prof[0], ring[0]), (1, prof[-1], ring[-1])):
            if not caps[end] or r < 1e-6:
                continue
            ci = len(vl); vl.append((0.0, 0.0, z))
            for j in range(seg):
                j2 = (j + 1) % seg
                if end == 0:
                    faces.append((ci, s + j2, s + j))
                    uvs.append([(0.0, 0.0), (vl[s + j2][0] / tile, vl[s + j2][1] / tile),
                                (vl[s + j][0] / tile, vl[s + j][1] / tile)])
                else:
                    faces.append((ci, s + j, s + j2))
                    uvs.append([(0.0, 0.0), (vl[s + j][0] / tile, vl[s + j][1] / tile),
                                (vl[s + j2][0] / tile, vl[s + j2][1] / tile)])
        if flip:
            faces = [tuple(reversed(f)) for f in faces]
            uvs = [list(reversed(u)) for u in uvs]
        if pre is None:
            pre = Matrix.Translation(Vector(c)) @ Matrix.Rotation(rz, 4, 'Z')
        self._emit(atlas, mat, vl, faces, uvs, pre=pre, bev=bev, smooth=smooth)

    def tube(self, atlas, mat, p0, p1, r, seg=10, tile=1.0, caps=(True, True), r1=None, bev=1):
        p0 = Vector(p0); p1 = Vector(p1)
        d = p1 - p0
        L = d.length
        rot = Vector((0, 0, 1)).rotation_difference(d.normalized()).to_matrix().to_4x4()
        pre = Matrix.Translation(p0) @ rot
        self.lathe(atlas, mat, (0, 0, 0), [(r, 0.0), (r if r1 is None else r1, L)],
                   seg=seg, tile=tile, caps=caps, bev=bev, pre=pre)

    def sphere(self, atlas, mat, c, r, seg=12, rings=8, tile=1.0, scale=None, bev=0):
        prof = []
        for i in range(rings + 1):
            t = pi * i / rings
            prof.append((r * sin(t), -r * cos(t)))
        with self.at(loc=c, scale=scale):
            self.lathe(atlas, mat, (0, 0, 0), prof, seg=seg, tile=tile, caps=(False, False), bev=bev)

    def sweep(self, atlas, mat, prof, p0, p1, out=None, up=(0, 0, 1), tile=1.0, closed=False, bev=0, caps=True):
        """线脚：把 2D 剖面 prof=[(a,b),...] 沿 p0→p1 拉伸。
        a 轴 = up × 方向（out 用来自动定左右），b 轴 = up。闭合剖面需在 (a,b) 平面内逆时针。"""
        p0 = Vector(p0); p1 = Vector(p1)
        upv = Vector(up).normalized()
        d = (p1 - p0)
        L = d.length
        d.normalize()
        side = upv.cross(d).normalized()
        if out is not None and side.dot(Vector(out)) < 0:
            p0, p1 = p1, p0
            d = -d
            side = upv.cross(d).normalized()
        upv = d.cross(side).normalized()
        n = len(prof)
        vl = []
        for t in (0.0, L):
            for (a, b) in prof:
                vl.append(tuple(p0 + d * t + side * a + upv * b))
        cum = [0.0]
        for i in range(1, n + 1):
            a0 = prof[i - 1]; a1 = prof[i % n]
            cum.append(cum[-1] + math.hypot(a1[0] - a0[0], a1[1] - a0[1]))
        faces = []; uvs = []
        for i in (range(n) if closed else range(n - 1)):
            i2 = (i + 1) % n
            faces.append((i, i2, n + i2, n + i))
            uvs.append([(0.0, cum[i] / tile), (0.0, cum[i + 1] / tile),
                        (L / tile, cum[i + 1] / tile), (L / tile, cum[i] / tile)])
        if closed and caps:
            faces.append(tuple(range(n - 1, -1, -1)))
            uvs.append([(prof[k][0] / tile, prof[k][1] / tile) for k in range(n - 1, -1, -1)])
            faces.append(tuple(range(n, 2 * n)))
            uvs.append([(prof[k][0] / tile, prof[k][1] / tile) for k in range(n)])
        self._emit(atlas, mat, vl, faces, uvs, bev=bev)

    def panel_run(self, atlas, mat, a, b, z0, z1, n, out, stile=0.085, rail_b=0.10, rail_t=0.10,
                  depth=0.014, chamfer=0.014, tile=1.0):
        """护墙板/镶板一排：外框 + 倒角 + 凹板（每格 9 个四边形）。a、b 为 (x,y)，法线朝 out。"""
        d = Vector((b[0] - a[0], b[1] - a[1], 0))
        L = d.length
        d.normalize()
        o = Vector((out[0], out[1], 0)).normalized()
        if d.cross(Vector((0, 0, 1))).dot(o) < 0:
            a, b = b, a
            d = -d
        W = L / n
        vl = []; faces = []; uvs = []; idx = {}

        def V(u, w, dp):
            k = (round(u, 5), round(w, 5), round(dp, 5))
            if k not in idx:
                idx[k] = len(vl)
                vl.append((a[0] + d.x * u + o.x * dp, a[1] + d.y * u + o.y * dp, w))
            return idx[k]

        def uvq(q, vertical):
            # vertical=True：木纹竖直（U 沿高度）
            return [(vl[i][2] / tile, (vl[i][0] * d.x + vl[i][1] * d.y) / tile) if vertical
                    else ((vl[i][0] * d.x + vl[i][1] * d.y) / tile, vl[i][2] / tile) for i in q]

        for i in range(n):
            u0 = i * W; u1 = (i + 1) * W
            iu0 = u0 + stile / 2; iu1 = u1 - stile / 2
            iw0 = z0 + rail_b; iw1 = z1 - rail_t
            cu0 = iu0 + chamfer; cu1 = iu1 - chamfer
            cw0 = iw0 + chamfer; cw1 = iw1 - chamfer
            o00 = V(u0, z0, 0); o10 = V(u1, z0, 0); o11 = V(u1, z1, 0); o01 = V(u0, z1, 0)
            n00 = V(iu0, iw0, 0); n10 = V(iu1, iw0, 0); n11 = V(iu1, iw1, 0); n01 = V(iu0, iw1, 0)
            p00 = V(cu0, cw0, -depth); p10 = V(cu1, cw0, -depth)
            p11 = V(cu1, cw1, -depth); p01 = V(cu0, cw1, -depth)
            quads = [
                ((o00, o10, n10, n00), False), ((o10, o11, n11, n10), True),
                ((o11, o01, n01, n11), False), ((o01, o00, n00, n01), True),
                ((n00, n10, p10, p00), False), ((n10, n11, p11, p10), True),
                ((n11, n01, p01, p11), False), ((n01, n00, p00, p01), True),
                ((p00, p10, p11, p01), True),
            ]
            for q, vert in quads:
                faces.append(q)
                uvs.append(uvq(q, vert))
        self._emit(atlas, mat, vl, faces, uvs, bev=0)

    def lump(self, atlas, mat, c, size, seed, tile=0.3, sub=2):
        """不规则碎块（煤块）：二十面球被若干随机平面削平。"""
        rng = random.Random(seed)
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
        planes = []
        for _ in range(9):
            nn = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized()
            planes.append((nn, rng.uniform(0.55, 0.92)))
        sc = (rng.uniform(0.8, 1.25), rng.uniform(0.7, 1.1), rng.uniform(0.55, 0.9))
        for v in bm.verts:
            p = v.co.copy()
            for (nn, dd) in planes:
                k = p.dot(nn) - dd
                if k > 0:
                    p -= nn * k
            v.co = Vector((p.x * sc[0], p.y * sc[1], p.z * sc[2])) * (size * 0.5)
        bm.verts.ensure_lookup_table()
        bm.verts.index_update()
        vl = [tuple(v.co) for v in bm.verts]
        faces = [tuple(v.index for v in f.verts) for f in bm.faces]
        bm.free()
        uvs = box_uv(vl, faces, tile, 2)
        m = (Matrix.Translation(Vector(c)) @ Matrix.Rotation(rng.uniform(0, tau), 4, 'Z')
             @ Matrix.Rotation(rng.uniform(-0.5, 0.5), 4, 'X'))
        self._emit(atlas, mat, vl, faces, uvs, pre=m, bev=0)

    def text(self, atlas, mat, s, c, size, out=(0, -1, 0), tile=1.0, font=None):
        """平面文字（描金招牌用）。"""
        cu = bpy.data.curves.new('txt', 'FONT')
        cu.body = s
        cu.size = size
        cu.align_x = 'CENTER'
        cu.align_y = 'CENTER'
        if font is not None:
            cu.font = font
        ob = bpy.data.objects.new('txt', cu)
        bpy.context.scene.collection.objects.link(ob)
        dg = bpy.context.evaluated_depsgraph_get()
        dg.update()
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
        o = Vector(out).normalized()
        r = Vector((0, 0, 1)).cross(o).normalized()
        upv = o.cross(r).normalized()
        M = Matrix(((r.x, upv.x, o.x, c[0]), (r.y, upv.y, o.y, c[1]), (r.z, upv.z, o.z, c[2]), (0, 0, 0, 1)))
        vl = [tuple(M @ v.co) for v in me.vertices]
        faces = [tuple(p.vertices) for p in me.polygons]
        uvs = [[(me.vertices[i].co.x / tile, me.vertices[i].co.y / tile) for i in f] for f in faces]
        self._emit(atlas, mat, vl, faces, uvs, bev=0)
        bpy.data.objects.remove(ob)
        bpy.data.meshes.remove(me)
        bpy.data.curves.remove(cu)

    # ------------------------------------------------------------ 收尾
    def finalize(self, mats):
        """每个 bmesh → 物体：倒角、平滑、加权法线。返回 [(atlas, mat, obj)]"""
        res = []
        for (atlas, mat), bm in sorted(self.bms.items()):
            info = self.matdef.get(mat, {})
            bw = info.get('bevel', 0.0)
            if bw > 0:
                bevl = bm.faces.layers.int['bev']
                lim = radians(info.get('bevel_angle', 40.0))
                edges = [e for e in bm.edges
                         if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > lim
                         and all(f[bevl] == 1 for f in e.link_faces)]
                if edges:
                    bmesh.ops.bevel(bm, geom=edges, offset=bw, offset_type='OFFSET',
                                    segments=info.get('bevel_seg', 1), profile=0.5,
                                    affect='EDGES', clamp_overlap=True)
            for f in bm.faces:
                f.smooth = True
            name = f'{atlas}.{mat}'
            me = bpy.data.meshes.new(name)
            bm.to_mesh(me)
            bm.free()
            me.set_sharp_from_angle(angle=radians(info.get('sharp', 62.0)))
            ob = bpy.data.objects.new(name, me)
            bpy.context.scene.collection.objects.link(ob)
            ob.data.materials.append(mats(mat, atlas))
            res.append((atlas, mat, ob))
        self.bms = {}
        return res
