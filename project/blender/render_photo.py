"""照片级静帧：在 build_tavern.py 生成的 tavern.blend 上升级材质后用 Cycles 渲染。
blender -b tavern.blend --python render_photo.py -- --out DIR [--samples N] [--width W]
"""
import bpy, os, sys, math
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.normpath(os.path.join(HERE, '..', 'textures'))
ARGV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []


def arg(name, default):
    return ARGV[ARGV.index(name) + 1] if name in ARGV else default


OUT = os.path.abspath(arg('--out', 'render'))
SAMPLES = int(arg('--samples', 384))
WIDTH = int(arg('--width', 1920))


def image_node(nt, path):
    n = nt.nodes.new('ShaderNodeTexImage')
    n.image = bpy.data.images.load(path, check_existing=True)
    n.image.colorspace_settings.name = 'Non-Color'
    uv = nt.nodes.new('ShaderNodeUVMap')
    uv.uv_map = 'UVMap'
    nt.links.new(uv.outputs[0], n.inputs[0])
    return n


def noise(nt, scale, detail=6.0):
    tc = nt.nodes.new('ShaderNodeTexCoord')
    n = nt.nodes.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value = scale
    n.inputs['Detail'].default_value = detail
    nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
    return n.outputs['Fac']


def remap(nt, src, lo, hi):
    n = nt.nodes.new('ShaderNodeMapRange')
    n.inputs['From Min'].default_value = 0.3
    n.inputs['From Max'].default_value = 0.7
    n.inputs['To Min'].default_value = lo
    n.inputs['To Max'].default_value = hi
    nt.links.new(src, n.inputs['Value'])
    return n.outputs['Result']


def multiply(nt, color, factor):
    n = nt.nodes.new('ShaderNodeVectorMath')
    n.operation = 'SCALE'
    nt.links.new(color, n.inputs[0])
    nt.links.new(factor, n.inputs['Scale'])
    return n.outputs[0]


def multiply_value(nt, a, b):
    n = nt.nodes.new('ShaderNodeMath')
    n.operation = 'MULTIPLY'
    n.use_clamp = True
    nt.links.new(a, n.inputs[0])
    nt.links.new(b, n.inputs[1])
    return n.outputs[0]


def upgrade_textured(m, bsdf):
    nt = m.node_tree
    L = nt.links
    base = bsdf.inputs['Base Color']
    imgs = [n for n in nt.nodes if n.type == 'TEX_IMAGE' and n.name != 'LM' and n.image]
    if not base.is_linked or not imgs:
        return
    tex = os.path.splitext(os.path.basename(imgs[0].image.filepath))[0]

    # 大尺度色差 + 墙角积垢
    color = multiply(nt, base.links[0].from_socket, remap(nt, noise(nt, 1.7), 0.72, 1.12))
    ao = nt.nodes.new('ShaderNodeAmbientOcclusion')
    ao.inputs['Distance'].default_value = 0.22
    color = multiply(nt, color, remap(nt, ao.outputs['AO'], 0.6, 1.0))
    L.new(color, base)

    # 粗糙度贴图（原脚本没接）+ 指纹/磨损感的扰动
    rpath = os.path.join(TEX, tex + '_r.png')
    if os.path.exists(rpath):
        r = image_node(nt, rpath).outputs['Color']
        sep = nt.nodes.new('ShaderNodeSeparateColor')
        L.new(r, sep.inputs[0])
        rough = multiply_value(nt, sep.outputs[0], remap(nt, noise(nt, 9.0), 0.65, 1.25))
        L.new(rough, bsdf.inputs['Roughness'])

    # 法线贴图（原脚本没接）+ 细微凹凸
    normal = None
    npath = os.path.join(TEX, tex + '_n.png')
    if os.path.exists(npath):
        nm = nt.nodes.new('ShaderNodeNormalMap')
        nm.uv_map = 'UVMap'
        L.new(image_node(nt, npath).outputs['Color'], nm.inputs['Color'])
        normal = nm.outputs['Normal']
    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.25
    bump.inputs['Distance'].default_value = 0.004
    L.new(noise(nt, 60.0), bump.inputs['Height'])
    if normal:
        L.new(normal, bump.inputs['Normal'])
    L.new(bump.outputs['Normal'], bsdf.inputs['Normal'])


GLASS = {
    'glass_green':  ((0.22, 0.50, 0.16), 0.04),
    'glass_amber':  ((0.62, 0.30, 0.07), 0.04),
    'glass_clear':  ((0.90, 0.95, 0.92), 0.03),
    'beer':         ((0.70, 0.36, 0.06), 0.06),
    'glass_window': ((0.82, 0.86, 0.84), 0.20),
    'glass_snob':   ((0.90, 0.92, 0.90), 0.30),
    'glass_frost':  ((0.90, 0.92, 0.90), 0.35),
    'glass_door':   ((0.85, 0.88, 0.86), 0.25),
}


def make_glass(m, color, rough):
    """相机看到的是真玻璃；阴影光线直接穿过，灯光不会被挡黑。"""
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    g = nt.nodes.new('ShaderNodeBsdfPrincipled')
    g.inputs['Base Color'].default_value = (*color, 1.0)
    g.inputs['Roughness'].default_value = rough
    g.inputs['IOR'].default_value = 1.5
    name = 'Transmission Weight' if 'Transmission Weight' in g.inputs else 'Transmission'
    g.inputs[name].default_value = 1.0
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    tr.inputs['Color'].default_value = (*color, 1.0)
    lp = nt.nodes.new('ShaderNodeLightPath')
    mix = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(lp.outputs['Is Shadow Ray'], mix.inputs[0])
    nt.links.new(g.outputs[0], mix.inputs[1])
    nt.links.new(tr.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs['Surface'])


def make_fire(m):
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = (1.0, 0.33, 0.05, 1.0)
    em.inputs['Strength'].default_value = 30.0
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    mix = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(remap(nt, noise(nt, 14.0, 3.0), 0.0, 1.0), mix.inputs[0])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs['Surface'])


for m in list(bpy.data.materials):
    if not m.use_nodes or '.' not in m.name:
        continue
    key = m.name.split('.')[1]
    if key in GLASS:
        make_glass(m, *GLASS[key])
    elif key == 'fire':
        make_fire(m)
    elif key != 'mirror':
        bsdf = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if bsdf:
            upgrade_textured(m, bsdf)

scene = bpy.context.scene

# 空气里的薄烟
room = bpy.data.objects['Tavern']
pts = [room.matrix_world @ Vector(c) for c in room.bound_box]
lo = Vector([min(p[i] for p in pts) for i in range(3)])
hi = Vector([max(p[i] for p in pts) for i in range(3)])
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(lo + hi) / 2)
haze = bpy.context.object
haze.scale = (hi - lo) * 0.98
hm = bpy.data.materials.new('haze')
hm.use_nodes = True
hm.node_tree.nodes.remove(hm.node_tree.nodes['Principled BSDF'])
vol = hm.node_tree.nodes.new('ShaderNodeVolumePrincipled')
vol.inputs['Color'].default_value = (0.85, 0.80, 0.72, 1.0)
vol.inputs['Density'].default_value = 0.018
vol.inputs['Anisotropy'].default_value = 0.45
hm.node_tree.links.new(vol.outputs[0], hm.node_tree.nodes['Material Output'].inputs['Volume'])
haze.data.materials.append(hm)

cam_d = bpy.data.cameras.new('photo')
cam_d.sensor_fit = 'HORIZONTAL'
cam_d.angle = math.radians(62)
cam_d.clip_start = 0.03
cam = bpy.data.objects.new('photo', cam_d)
scene.collection.objects.link(cam)
scene.camera = cam
pos, target = Vector((4.2, -3.0, 1.55)), Vector((-1.2, 1.4, 1.15))
cam.location = pos
cam.rotation_euler = (target - pos).to_track_quat('-Z', 'Y').to_euler()
cam_d.dof.use_dof = True
cam_d.dof.focus_distance = (Vector((0.0, 0.0, 1.0)) - pos).length
cam_d.dof.aperture_fstop = 2.8

c = scene.cycles
scene.render.engine = 'CYCLES'
c.device = 'CPU'
c.samples = SAMPLES
c.use_adaptive_sampling = True
c.adaptive_threshold = 0.01
c.use_denoising = True
c.max_bounces = 10
c.diffuse_bounces = 5
c.glossy_bounces = 5
c.transmission_bounces = 10
c.transparent_max_bounces = 24
c.sample_clamp_indirect = 8.0
scene.render.resolution_x = WIDTH
scene.render.resolution_y = WIDTH * 9 // 16
scene.render.resolution_percentage = 100
scene.view_settings.view_transform = 'AgX'
try:
    scene.view_settings.look = 'AgX - Medium High Contrast'
except TypeError:
    pass
scene.render.image_settings.file_format = 'JPEG'
scene.render.image_settings.quality = 94
os.makedirs(OUT, exist_ok=True)
scene.render.filepath = os.path.join(OUT, 'photo_hero.jpg')
bpy.ops.render.render(write_still=True)
print('DONE', scene.render.filepath)
