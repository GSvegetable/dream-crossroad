"""bake_lightmap.py —— 用 Cycles 把光照烘焙进光照贴图（两遍：static / fire）。
用法：blender -b tavern.blend --python bake_lightmap.py -- --res 2048 --samples 64 [--atlas main|props]
输出 bake/lm_<atlas>_<pass>.npy（float32 RGBA，行 0 = 图像顶部；alpha = 真实覆盖遮罩，不带 margin）。
边缘扩张与降噪放在 encode_lightmap.py 里做，这样遮罩不会被 margin 糊掉。
"""
import bpy, sys, os, time, json
import numpy as np

ARGV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
RES = int(ARGV[ARGV.index('--res') + 1]) if '--res' in ARGV else 2048
SAMPLES = int(ARGV[ARGV.index('--samples') + 1]) if '--samples' in ARGV else 64
ONLY = ARGV[ARGV.index('--atlas') + 1] if '--atlas' in ARGV else ''
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'bake')
os.makedirs(OUT, exist_ok=True)

scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = SAMPLES
scene.cycles.use_adaptive_sampling = False
scene.cycles.use_denoising = False
scene.cycles.max_bounces = 6
scene.cycles.diffuse_bounces = 5
scene.cycles.glossy_bounces = 0
scene.cycles.transmission_bounces = 4
scene.cycles.transparent_max_bounces = 6
scene.cycles.caustics_reflective = False
scene.cycles.caustics_refractive = False
# 间接光夹一下，萤火虫噪点少很多；直接光不夹，保留灯下的真实亮度
scene.cycles.sample_clamp_indirect = 4.0
scene.cycles.sample_clamp_direct = 0.0

bk = scene.render.bake
bk.use_pass_direct = True
bk.use_pass_indirect = True
bk.use_pass_color = False
bk.margin = 0
bk.target = 'IMAGE_TEXTURES'
bk.use_clear = True

FIRE_LIGHTS = ('L_fire',)
OTHER_LIGHTS = ('L_lamp', 'L_win', 'L_street', 'L_candle')


def set_pass(name):
    """name = static：关掉炉火；fire：只留炉火。
    自发光网格（灯罩、火苗片）在烘焙里一律不发光也不挡光——照明全部交给解析灯，
    这样采样干净得多、也快得多。"""
    fire_on = (name == 'fire')
    for ob in bpy.data.objects:
        if ob.type != 'LIGHT':
            continue
        if ob.name in FIRE_LIGHTS:
            ob.hide_render = not fire_on
        elif ob.name.startswith(OTHER_LIGHTS):
            ob.hide_render = fire_on
    for m in bpy.data.materials:
        if m.node_tree is None:
            continue
        n = m.node_tree.nodes.get('Emission')
        if n is not None:
            n.inputs['Strength'].default_value = 0.0


# 自发光物体对所有间接光线不可见
for oname in ('Emit', 'BakeOnly'):
    ob = bpy.data.objects.get(oname)
    if ob is not None:
        ob.visible_diffuse = False
        ob.visible_glossy = False
        ob.visible_transmission = False
        ob.visible_shadow = False

# 酒瓶在烘焙期间按不透明处理：酒液吸光，透射光对漫反射烘焙几乎没贡献，
# 但会让路径追踪慢一个数量级。
for m in bpy.data.materials:
    if m.node_tree is None:
        continue
    bsdf = m.node_tree.nodes.get('Principled BSDF')
    if bsdf is None:
        continue
    for key in ('Transmission Weight', 'Transmission'):
        if key in bsdf.inputs:
            bsdf.inputs[key].default_value = 0.0
            break

# 金属没有漫反射分量，直接烘 DIFFUSE 会得到一片黑。光照贴图要的是「到达表面的光」，
# 所以烘焙期间把所有材质临时当成非金属（金属的漫反射由着色器用 EMISSION 伪造）。
for m in bpy.data.materials:
    if m.node_tree is None:
        continue
    bsdf = m.node_tree.nodes.get('Principled BSDF')
    if bsdf is not None:
        bsdf.inputs['Metallic'].default_value = 0.0

OBJ = {'main': 'Tavern', 'props': 'Props'}
meta = {}
for atlas, oname in OBJ.items():
    if ONLY and atlas != ONLY:
        continue
    ob = bpy.data.objects[oname]
    for pname, pres, psmp in (('static', RES, SAMPLES), ('fire', RES // 2, max(16, SAMPLES // 2))):
        img = bpy.data.images.new('LM_%s_%s' % (atlas, pname), pres, pres, float_buffer=True, alpha=True)
        for m in bpy.data.materials:
            if m.name.startswith(atlas + '.') and m.node_tree:
                node = m.node_tree.nodes.get('LM')
                if node is not None:
                    node.image = img
                    for x in m.node_tree.nodes:
                        x.select = False
                    node.select = True
                    m.node_tree.nodes.active = node
        bpy.ops.object.select_all(action='DESELECT')
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        ob.data.uv_layers.active = ob.data.uv_layers['LM']
        scene.cycles.samples = psmp
        set_pass(pname)
        t0 = time.time()
        bpy.ops.object.bake(type='DIFFUSE')
        arr = np.empty(pres * pres * 4, np.float32)
        img.pixels.foreach_get(arr)
        arr = arr.reshape(pres, pres, 4)[::-1].copy()
        np.save(os.path.join(OUT, 'lm_%s_%s.npy' % (atlas, pname)), arr)
        cov = float((arr[..., 3] > 0.5).mean())
        meta['%s_%s' % (atlas, pname)] = dict(res=pres, samples=psmp, cover=cov)
        print('BAKED %s %s res=%d samples=%d  %.1fs  cover=%.3f mean=%.4f max=%.3f' %
              (atlas, pname, pres, psmp, time.time() - t0, cov,
               float(arr[..., :3].mean()), float(arr[..., :3].max())))
        sys.stdout.flush()
        bpy.data.images.remove(img)
with open(os.path.join(OUT, 'meta.json'), 'w') as f:
    json.dump(meta, f, indent=1)
print('BAKE DONE')
