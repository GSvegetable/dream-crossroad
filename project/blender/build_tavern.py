"""build_tavern.py —— 建场景、展光照 UV、存 .blend、导出 glb；可选出 Cycles 预览图。
用法：
  blender -b --python build_tavern.py -- [--preview] [--samples N] [--no-export]
"""
import bpy, sys, os, math, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bl_lib, bl_scene
from mathutils import Vector
from math import radians

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.normpath(os.path.join(HERE, '..', 'textures'))
OUT_BLEND = os.path.join(HERE, 'tavern.blend')
OUT_GLB = os.path.normpath(os.path.join(HERE, '..', 'tavern.glb'))
OUT_PREV = '/workspace/output'

ARGV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
DO_PREVIEW = '--preview' in ARGV
NO_EXPORT = '--no-export' in ARGV
SAMPLES = int(ARGV[ARGV.index('--samples') + 1]) if '--samples' in ARGV else 96

MATDEF = {
    'floor':        dict(tex='floor_wood', bevel=0.0),
    'ceiling':      dict(tex='plaster', tint=(0.78, 0.72, 0.62), bevel=0.0),
    'plaster':      dict(tex='plaster', bevel=0.0),
    'panel':        dict(tex='darkwood', bevel=0.004),
    'beam':         dict(tex='darkwood', tint=(0.62, 0.58, 0.55), bevel=0.006),
    'mahogany':     dict(tex='mahogany', bevel=0.004),
    'oak':          dict(tex='oak', bevel=0.004),
    'slate':        dict(tex='slate', bevel=0.008, bevel_seg=2),
    'stone':        dict(tex='slate', tint=(1.6, 1.5, 1.4), bevel=0.006),
    'brick':        dict(tex='brick', bevel=0.0),
    'soot':         dict(tex='brick', tint=(0.35, 0.33, 0.32), bevel=0.0),
    'brass':        dict(tex='brass', tint=(0.92, 0.66, 0.26), metal=1.0, rough=0.28, bevel=0.002),
    'iron':         dict(tex='metal', tint=(0.20, 0.19, 0.185), metal=0.9, bevel=0.002),
    'pewter':       dict(tex='brass', tint=(0.60, 0.61, 0.63), metal=1.0, rough=0.34, bevel=0.002),
    'gilt':         dict(color=(0.95, 0.72, 0.28), metal=1.0, rough=0.30, bevel=0.0),
    # 背景柜的镜子要能反出整间屋子：金属镜面 + 极低粗糙度
    'mirror':       dict(color=(0.90, 0.90, 0.88), metal=1.0, rough=0.035, bevel=0.0),
    'coal':         dict(tex='coal', bevel=0.0),
    'china':        dict(color=(0.66, 0.64, 0.58), rough=0.38, bevel=0.002),
    'candle':       dict(color=(0.86, 0.80, 0.64), rough=0.55, bevel=0.0),
    'beer':         dict(color=(0.32, 0.16, 0.04), rough=0.08, bevel=0.0),
    'cloth':        dict(tex='cloth', tint=(0.16, 0.15, 0.14), bevel=0.012, bevel_seg=2),
    'dart':         dict(color=(0.30, 0.14, 0.09), rough=0.85, bevel=0.0),
    'dart2':        dict(color=(0.75, 0.70, 0.60), rough=0.85, bevel=0.0),
    'paper_news':   dict(tex='paper_news', bevel=0.0),
    'paper_notice': dict(tex='paper_notice', bevel=0.0),
    'paper_print':  dict(tex='paper_print', bevel=0.0),
    # 酒瓶：老玻璃有杂质、颜色不艳，边缘发暗
    'glass_green':  dict(bottle=True, color=(0.085, 0.150, 0.075), rough=0.07, bevel=0.0),
    'glass_amber':  dict(bottle=True, color=(0.230, 0.115, 0.045), rough=0.06, bevel=0.0),
    'glass_clear':  dict(bottle=True, color=(0.400, 0.420, 0.390), rough=0.09, bevel=0.0),
        # 夜里从屋里看窗，窗玻璃主要是「屋内的镜像」——粗糙度调低，反射才立得住
    'glass_window': dict(pane=True, color=(0.52, 0.58, 0.66), rough=0.12),
    'glass_frost':  dict(pane=True, color=(0.70, 0.70, 0.68), rough=0.45),
    'glass_snob':   dict(glass=True),
    'glass_door':   dict(glass=True),
    'lamp':         dict(emit=(1.0, 0.62, 0.28), power=6.5),
    'fire':         dict(emit=(1.0, 0.38, 0.08), power=13.0),
    'ember':        dict(emit=(1.0, 0.30, 0.05), power=11.0),
    'flame':        dict(emit=(1.0, 0.75, 0.35), power=15.0),
    'street':       dict(emit=(0.85, 0.90, 1.0), power=10.0),
    'backdrop':     dict(color=(0.012, 0.014, 0.02), rough=1.0),
    'winlight':     dict(emit=(0.50, 0.66, 1.0), power=0.55),
}

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
_cache = {}


def _add_lm_node(m, atlas, N):
    """给 main/props 材质挂一个 LM 贴图节点，烘焙脚本按名字找它。"""
    lm = N.new('ShaderNodeTexImage')
    lm.name = 'LM'
    img = bpy.data.images.get('LM_' + atlas)
    if img is None:
        img = bpy.data.images.new('LM_' + atlas, 64, 64, float_buffer=True)
    lm.image = img
    N.active = lm


def get_mat(mat, atlas):
    name = f'{atlas}.{mat}'
    if name in _cache:
        return _cache[name]
    d = MATDEF[mat]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    N = nt.nodes
    L = nt.links
    out = N['Material Output']
    if 'emit' in d:
        em = N.new('ShaderNodeEmission')
        em.inputs['Color'].default_value = (*d['emit'], 1.0)
        em.inputs['Strength'].default_value = d['power']
        L.new(em.outputs[0], out.inputs['Surface'])
    elif d.get('bottle'):
        # 真玻璃：透射 + IOR，瓶身是实心旋成，壁厚自然产生
        bsdf = N['Principled BSDF']
        bsdf.inputs['Base Color'].default_value = (*d['color'], 1.0)
        bsdf.inputs['Roughness'].default_value = d.get('rough', 0.04)
        bsdf.inputs['IOR'].default_value = 1.52
        for key in ('Transmission Weight', 'Transmission'):
            if key in bsdf.inputs:
                bsdf.inputs[key].default_value = 1.0
                break
        if atlas in ('main', 'props'):
            _add_lm_node(m, atlas, N)
    elif d.get('pane'):
        # 磨砂玻璃：透射 + 高粗糙度 + 轻微泛蓝，夜里看是「发亮的一块」
        bsdf = N['Principled BSDF']
        bsdf.inputs['Base Color'].default_value = (*d['color'], 1.0)
        bsdf.inputs['Roughness'].default_value = d.get('rough', 0.3)
        bsdf.inputs['IOR'].default_value = 1.5
        for key in ('Transmission Weight', 'Transmission'):
            if key in bsdf.inputs:
                bsdf.inputs[key].default_value = 1.0
                break
        if atlas in ('main', 'props'):
            _add_lm_node(m, atlas, N)
    elif d.get('glass'):
        tr = N.new('ShaderNodeBsdfTransparent')
        L.new(tr.outputs[0], out.inputs['Surface'])
    else:
        bsdf = N['Principled BSDF']
        if 'tex' in d:
            img = bpy.data.images.load(os.path.join(TEX, d['tex'] + '.png'), check_existing=True)
            tn = N.new('ShaderNodeTexImage')
            tn.image = img
            uv = N.new('ShaderNodeUVMap')
            uv.uv_map = 'UVMap'
            L.new(uv.outputs[0], tn.inputs[0])
            # AO：只压暗缝隙和积灰，权重不高，别把直接光也压死
            ao_path = os.path.join(TEX, d['tex'] + '_ao.png')
            color_out = tn.outputs['Color']
            if os.path.exists(ao_path):
                ao_img = bpy.data.images.load(ao_path, check_existing=True)
                ao = N.new('ShaderNodeTexImage')
                ao.image = ao_img
                L.new(uv.outputs[0], ao.inputs[0])
                mr = N.new('ShaderNodeMixRGB')
                mr.blend_type = 'MULTIPLY'
                mr.inputs['Fac'].default_value = 0.55
                L.new(tn.outputs['Color'], mr.inputs['Color1'])
                L.new(ao.outputs['Color'], mr.inputs['Color2'])
                color_out = mr.outputs['Color']
            if 'tint' in d:
                mx = N.new('ShaderNodeMixRGB')
                mx.blend_type = 'MULTIPLY'
                mx.inputs['Fac'].default_value = 1.0
                L.new(color_out, mx.inputs['Color1'])
                mx.inputs['Color2'].default_value = (*d['tint'], 1.0)
                L.new(mx.outputs['Color'], bsdf.inputs['Base Color'])
            else:
                L.new(color_out, bsdf.inputs['Base Color'])
            # 法线：真实扫描的凹凸，不用它就没有高光细节
            n_path = os.path.join(TEX, d['tex'] + '_n.png')
            if os.path.exists(n_path):
                n_img = bpy.data.images.load(n_path, check_existing=True)
                tn2 = N.new('ShaderNodeTexImage')
                tn2.image = n_img
                L.new(uv.outputs[0], tn2.inputs[0])
                nm = N.new('ShaderNodeNormalMap')
                nm.inputs['Strength'].default_value = d.get('nstr', 1.0)
                L.new(tn2.outputs['Color'], nm.inputs['Color'])
                L.new(nm.outputs['Normal'], bsdf.inputs['Normal'])
            # 粗糙度
            r_path = os.path.join(TEX, d['tex'] + '_r.png')
            if os.path.exists(r_path):
                r_img = bpy.data.images.load(r_path, check_existing=True)
                tr2 = N.new('ShaderNodeTexImage')
                tr2.image = r_img
                L.new(uv.outputs[0], tr2.inputs[0])
                rmix = N.new('ShaderNodeMixRGB')
                rmix.blend_type = 'MULTIPLY'
                rmix.inputs['Fac'].default_value = 1.0
                _rv = float(d.get('rough', 0.6))
                rmix.inputs['Color1'].default_value = (_rv, _rv, _rv, 1.0)
                L.new(tr2.outputs['Color'], rmix.inputs['Color2'])
                L.new(rmix.outputs['Color'], bsdf.inputs['Roughness'])
            else:
                bsdf.inputs['Roughness'].default_value = d.get('rough', 0.6)
        else:
            bsdf.inputs['Base Color'].default_value = (*d['color'], 1.0)
            bsdf.inputs['Roughness'].default_value = d.get('rough', 0.6)
        bsdf.inputs['Metallic'].default_value = d.get('metal', 0.0)
        if atlas in ('main', 'props'):
            _add_lm_node(m, atlas, N)
    _cache[name] = m
    return m


def add_light(name, kind, loc, color, power, radius=0.1, rot=None, size=None, cam_visible=True):
    ld = bpy.data.lights.new(name, kind)
    ld.color = color
    ld.energy = power
    if kind == 'POINT':
        ld.shadow_soft_size = radius
    if kind == 'AREA' and size:
        ld.shape = 'RECTANGLE'
        ld.size = size[0]
        ld.size_y = size[1]
    ob = bpy.data.objects.new(name, ld)
    ob.location = loc
    if rot:
        ob.rotation_euler = rot
    # 灯本身不让相机看见：窗户该是「发亮的磨砂玻璃」，不是一块白光板
    ob.visible_camera = cam_visible
    # 透射射线也不许看见它 —— 否则相机隔着磨砂玻璃照样看见那块发光板，窗口就死白
    ob.visible_transmission = cam_visible
    scene.collection.objects.link(ob)
    return ob


def uv_stats(ob):
    me = ob.data
    me.calc_loop_triangles()
    uv = np.zeros(len(me.loops) * 2, np.float32)
    me.uv_layers['LM'].data.foreach_get('uv', uv)
    uv = uv.reshape(-1, 2)
    tl = np.zeros(len(me.loop_triangles) * 3, np.int32)
    me.loop_triangles.foreach_get('loops', tl)
    tl = tl.reshape(-1, 3)
    a = uv[tl[:, 0]]; b = uv[tl[:, 1]]; c = uv[tl[:, 2]]
    ua = np.abs((b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])) * 0.5
    v = np.zeros(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get('co', v)
    v = v.reshape(-1, 3)
    tv = np.zeros(len(me.loop_triangles) * 3, np.int32)
    me.loop_triangles.foreach_get('vertices', tv)
    tv = tv.reshape(-1, 3)
    p = v[tv]
    wa = np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1) * 0.5
    return float(ua.sum()), float(wa.sum()), len(tl)


# ---------------------------------------------------------------- 建模
t0 = time.time()
S = bl_lib.Scene()
S.matdef = MATDEF
try:
    bl_scene.font = bpy.data.fonts.load('/usr/share/fonts/truetype/baskerville/GFSBaskerville.otf')
except Exception as e:
    print('font load failed:', e)
    bl_scene.font = None
bl_scene.build(S)
parts = S.finalize(get_mat)
print('built %d material groups in %.1fs' % (len(parts), time.time() - t0))


# ---------------------------------------------------------------- 外部道具
PUMP_MODEL = os.path.normpath(os.path.join(HERE, '..', 'models', 'beer_pump.glb'))


def add_pumps(places):
    """摆外部啤酒泵：导入 → 材质换成项目材质 → 复制摆位。

    外部模型没有 UV（接不上扫描贴图）、面数也超了，所以 asset 准备脚本
    prepare_pump.py 已经降面到 2 万并用立方体投影贴好 UV。
    """
    if not os.path.exists(PUMP_MODEL):
        print('!! 缺啤酒泵模型，跳过：' + PUMP_MODEL)
        return []
    pre = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=PUMP_MODEL)
    src = [o for o in bpy.data.objects if o.type == 'MESH' and o not in pre]
    bpy.ops.object.select_all(action='DESELECT')
    for o in src:
        o.select_set(True)
    bpy.context.view_layer.objects.active = src[0]
    if len(src) > 1:
        bpy.ops.object.join()
    proto = bpy.context.view_layer.objects.active
    # 把节点变换烘进网格，原型就落在原点（底面 z=0，中心 x=y=0）
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for i, sl in enumerate(proto.data.materials):
        if sl is not None:
            proto.data.materials[i] = get_mat(sl.name, 'main')
    out = []
    for (x, y, z, rz) in places:
        o = proto.copy()
        o.data = proto.data
        scene.collection.objects.link(o)
        o.location = (x, y, z)
        o.rotation_euler = (0, 0, rz)
        out.append(o)
    bpy.data.objects.remove(proto, do_unlink=True)
    print('pumps placed: %d' % len(out))
    return out


for _p in add_pumps([(x, bl_scene.PUMP_Y, bl_scene.PUMP_Z, -radians(90))
                     for x in bl_scene.PUMP_XS]):
    parts.append(('main', 'brass', _p))

groups = {}
for (atlas, mat, ob) in parts:
    groups.setdefault(atlas, []).append(ob)
NAMES = {'main': 'Tavern', 'props': 'Props', 'emit': 'Emit', 'glass': 'Glass', 'bake': 'BakeOnly'}
joined = {}
for atlas, obs in groups.items():
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    if len(obs) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = NAMES[atlas]
    ob.data.name = ob.name
    joined[atlas] = ob

# ---------------------------------------------------------------- 光照 UV
for atlas, res in (('main', 2048), ('props', 1024)):
    ob = joined[atlas]
    me = ob.data
    lm = me.uv_layers.new(name='LM')
    me.uv_layers.active = lm
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    t1 = time.time()
    bpy.ops.uv.smart_project(angle_limit=radians(66), island_margin=0.0012, area_weight=0.0,
                             correct_aspect=True, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    # 天花板离镜头远、又暗：光照 UV 缩到一半，把图集空间让给地面和吧台
    import bmesh
    mat_names = [mt.name if mt is not None else '' for mt in me.materials]
    bm = bmesh.new()
    bm.from_mesh(me)
    uvl = bm.loops.layers.uv['LM']
    for f in bm.faces:
        mn = mat_names[f.material_index]
        k = 1.0
        if mn == 'main.ceiling':
            k = 0.5
        elif mn == 'main.floor' and f.calc_center_median().y > 2.0:
            k = 0.5
        if k != 1.0:
            c = Vector((0.0, 0.0))
            for l in f.loops:
                c += l[uvl].uv
            c /= float(len(f.loops))
            for l in f.loops:
                l[uvl].uv = c + (l[uvl].uv - c) * k
    bm.to_mesh(me)
    bm.free()
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(rotate=True, rotate_method='AXIS_ALIGNED', margin_method='FRACTION',
                            margin=0.0015, shape_method='CONCAVE')
    bpy.ops.object.mode_set(mode='OBJECT')
    ua, wa, tris = uv_stats(ob)
    dens = math.sqrt(ua * res * res / max(wa, 1e-6))
    print('LM %-6s tris=%6d  world=%.1fm2  uv=%.3f  texels/m@%d=%.0f  (%.1fs)' %
          (atlas, tris, wa, ua, res, dens, time.time() - t1))

# ---------------------------------------------------------------- 灯光（烘焙用）
for i, (x, y) in enumerate(bl_scene.LAMPS):
    add_light('L_lamp%d' % i, 'POINT', (x, y, 2.50), (1.0, 0.70, 0.40), 120.0, radius=0.12)
# 炉火往炉口挪一点：贴着炉膛后壁会把那面熏黑的砖墙照到过曝，火苗反而看不见
gx = -bl_scene.RX + 0.45 - 0.05
add_light('L_fire', 'POINT', (gx, bl_scene.FP_YC, 0.36), (1.0, 0.42, 0.12), 380.0, radius=0.16)
add_light('L_win', 'AREA', (-bl_scene.RX - 0.55, (bl_scene.WIN_Y0 + bl_scene.WIN_Y1) / 2, 1.85),
          (0.50, 0.66, 1.0), 55.0, rot=(0, radians(-90), 0), size=(1.5, 1.5), cam_visible=False)
add_light('L_street', 'POINT', (-6.2, 2.2, 2.42), (0.85, 0.90, 1.0), 50.0, radius=0.1)
add_light('L_candle0', 'POINT', (0.95 + 0.02, -1.55 + 0.02, 1.07), (1.0, 0.72, 0.36), 6.0, radius=0.02)
add_light('L_candle1', 'POINT', (-bl_scene.RX + 0.58, bl_scene.FP_YC - 0.62, 1.40), (1.0, 0.72, 0.36), 6.0, radius=0.02)

# 烘焙专用的窗外面光源不导出
if 'bake' in joined:
    joined['bake'].hide_render = False

bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
print('saved', OUT_BLEND)

# ---------------------------------------------------------------- 导出 glb
if not NO_EXPORT:
    # 壁炉上那面镜子要做平面反射：反射相机在墙外，会被烟囱墙垛（砖盒）的背面挡住。
    # 所以把镜子平面后面的砖/熏黑面拆成独立物体 TavernBack，Godot 里放进单独图层，
    # 反射相机不渲染它。注意要在存 .blend 之后拆——烘焙用的还是合并后的 Tavern。
    import bmesh as _bm
    ob = joined['main']
    me = ob.data
    names = [mt.name if mt is not None else '' for mt in me.materials]
    MIRROR_X = -bl_scene.RX + 0.45 + 0.005
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode='EDIT')
    bm = _bm.from_edit_mesh(me)
    n_sel = 0
    for f in bm.faces:
        hit = names[f.material_index] in ('main.brick', 'main.soot') and f.calc_center_median().x < MIRROR_X
        f.select = hit
        n_sel += 1 if hit else 0
    _bm.update_edit_mesh(me)
    if n_sel:
        bpy.ops.mesh.separate(type='SELECTED')
    bpy.ops.object.mode_set(mode='OBJECT')
    print('split %d faces behind the mirror plane' % n_sel)
    for o in bpy.context.selected_objects:
        if o is not ob:
            o.name = 'TavernBack'
            o.data.name = 'TavernBack'
            joined['back'] = o
    bpy.ops.object.select_all(action='DESELECT')
    for k in ('main', 'props', 'emit', 'glass', 'back'):
        if k in joined:
            ob = joined[k]
            me = ob.data
            # 导出器按层顺序写 TEXCOORD_0/1，但切线是按「当前活动 UV 层」算的：
            # 导出前把活动层切回 UVMap（法线贴图用的是它），否则切线会跟着光照 UV 走。
            if 'UVMap' in me.uv_layers:
                me.uv_layers.active = me.uv_layers['UVMap']
                me.uv_layers['UVMap'].active_render = True
            ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=OUT_GLB, export_format='GLB', use_selection=True,
                              export_apply=False, export_texcoords=True, export_normals=True,
                              export_tangents=True,
                              export_materials='EXPORT', export_image_format='NONE', export_yup=True,
                              export_animations=False, export_cameras=False, export_lights=False)
    print('exported', OUT_GLB, '%.1f MB' % (os.path.getsize(OUT_GLB) / 1e6))

# ---------------------------------------------------------------- Cycles 预览
if DO_PREVIEW:
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = SAMPLES
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 2
    scene.cycles.caustics_reflective = False
    scene.cycles.caustics_refractive = False
    PRES = int(ARGV[ARGV.index('--pres') + 1]) if '--pres' in ARGV else 1920
    scene.render.resolution_x = PRES
    scene.render.resolution_y = int(PRES * 9 / 16)
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.exposure = 1.1
    try:
        scene.view_settings.look = 'AgX - Medium High Contrast'
    except Exception:
        pass
    cam_d = bpy.data.cameras.new('cam')
    cam_d.sensor_fit = 'HORIZONTAL'
    cam_d.angle = radians(54)   # ≈35mm 镜头，固定机位原来 62° 太广
    cam_d.clip_start = 0.03
    cam = bpy.data.objects.new('cam', cam_d)
    scene.collection.objects.link(cam)
    scene.camera = cam
    SHOTS = {
        'hero': ((4.2, -3.0, 1.55), (-1.2, 1.4, 1.15)),
        'bar': ((1.6, 0.6, 1.55), (-2.6, 2.9, 1.25)),
        'fire': ((-1.6, -1.0, 1.45), (-4.2, -0.3, 0.75)),
        'window': ((-1.2, 0.4, 1.55), (-4.6, 2.2, 1.6)),
    }
    want = [a[7:] for a in ARGV if a.startswith('--shot=')]
    for name, (p, t) in SHOTS.items():
        if want and name not in want:
            continue
        cam.location = p
        cam.rotation_euler = (Vector(t) - Vector(p)).to_track_quat('-Z', 'Y').to_euler()
        # 真实镜头：35mm f/2，焦点落在看向的东西上
        cam_d.dof.use_dof = True
        cam_d.dof.aperture_fstop = 4.0   # WebGL2 兼容渲染器没有景深，f/4 让对标公平
        cam_d.dof.focus_distance = (Vector(t) - Vector(p)).length
        scene.render.filepath = os.path.join(OUT_PREV, 'cy_%s.png' % name)
        t1 = time.time()
        bpy.ops.render.render(write_still=True)
        print('rendered %s in %.1fs' % (name, time.time() - t1))
print('ALL DONE %.1fs' % (time.time() - t0))
