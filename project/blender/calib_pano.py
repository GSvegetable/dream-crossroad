"""calib_pano.py —— 标定全景探针的朝向映射。

Blender 的 world_to_camera_view 对全景相机是退化的（恒返回 0.5），
所以改用「标记点法」：在探针周围放 6 个不同颜色的小发光球，
把场景其余物体对相机隐藏，渲一张 512x256 的诊断全景，
再用像素质心反解出 u/v 相对于世界方位角的常数偏移。

用法：blender -b tavern.blend --python calib_pano.py
输出：/workspace/output/calib_pano.png  +  /workspace/output/calib_marks.json
"""
import bpy, sys, os, json, math
from math import radians

ARGV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
PROBE = (0.0, 0.0, 1.50)
RES = 512

HERE = os.path.dirname(os.path.abspath(__file__))
PNG = '/workspace/output/calib_pano.png'
JSN = '/workspace/output/calib_marks.json'

scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 1
scene.cycles.max_bounces = 1
scene.cycles.diffuse_bounces = 0
scene.cycles.glossy_bounces = 0
scene.cycles.transmission_bounces = 0
scene.cycles.use_denoising = False

# --- 诊断全景相机：局部 -Z 指向世界 +Y（吧台方向），局部 +Y 朝上
cam_d = bpy.data.cameras.new('pano_cal')
cam_d.type = 'PANO'
cam_d.panorama_type = 'EQUIRECTANGULAR'
cam = bpy.data.objects.new('pano_cal', cam_d)
cam.location = PROBE
cam.rotation_euler = (radians(90.0), 0.0, 0.0)
scene.collection.objects.link(cam)
scene.camera = cam

# --- 其余物体对相机隐藏（标记点不会被遮挡）
for ob in scene.objects:
    if ob.type == 'MESH':
        ob.visible_camera = False

# --- 6 个标记球：正上/正下/+X/-X/+Y/-Y
DIRS = [
    ('UP',   (0.0,  0.0,  1.0), (1.0, 0.0, 0.0)),
    ('DOWN', (0.0,  0.0, -1.0), (0.0, 1.0, 0.0)),
    ('PX',   (1.0,  0.0,  0.0), (0.0, 0.0, 1.0)),
    ('NX',   (-1.0, 0.0,  0.0), (1.0, 1.0, 0.0)),
    ('PY',   (0.0,  1.0,  0.0), (1.0, 0.0, 1.0)),
    ('NY',   (0.0, -1.0,  0.0), (0.0, 1.0, 1.0)),
]
D = 1.20
marks = []
for name, d, col in DIRS:
    p = (PROBE[0] + d[0] * D, PROBE[1] + d[1] * D, PROBE[2] + d[2] * D)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.05, location=p)
    ob = bpy.context.active_object
    ob.name = 'CAL_' + name
    m = bpy.data.materials.new('em_' + name)
    ob.data.materials.append(m)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = (col[0], col[1], col[2], 1.0)
    em.inputs['Strength'].default_value = 60.0
    nt.links.new(em.outputs['Emission'], out.inputs['Surface'])
    marks.append({'name': name, 'pos': list(p), 'color': list(col)})

scene.render.resolution_x = RES * 2
scene.render.resolution_y = RES
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.film_transparent = False
scene.view_settings.view_transform = 'Standard'
scene.view_settings.exposure = 0.0
scene.render.filepath = PNG
bpy.ops.render.render(write_still=True)

with open(JSN, 'w') as f:
    json.dump({'probe': list(PROBE), 'marks': marks, 'png': PNG,
               'res': [RES * 2, RES]}, f, indent=1)
print('CALIB_RENDER_DONE')
