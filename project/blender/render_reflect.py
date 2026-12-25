"""render_reflect.py —— 烘一张室内全景（等距柱状），给引擎当环境反射探针用。

Blender 4.2 的全景相机没有 cycles.latitude/longitude 属性了，
朝向直接由相机自身旋转决定：rotation=(90°,0,0) 表示
「局部 -Z 指向世界 +Y（吧台方向），局部 +Y 朝上」。

u/v 映射已由 calib_pano.py 标定（6 个彩色标记球反解），
对应到 shader 里的常量：u = fract(atan(dz,dx)/2pi + 0.75)，v = acos(y)/pi。

用法：blender -b tavern.blend --python render_reflect.py -- [--res 1024] [--samples 32]
输出：../textures/room_reflect.png
"""
import bpy, sys, os, time
from math import radians

ARGV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
RES = int(ARGV[ARGV.index('--res') + 1]) if '--res' in ARGV else 1024
SAMPLES = int(ARGV[ARGV.index('--samples') + 1]) if '--samples' in ARGV else 32
PROBE = (0.0, 0.0, 1.50)

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, '..', 'textures', 'room_reflect.png'))

scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = SAMPLES
scene.cycles.use_adaptive_sampling = True
scene.cycles.adaptive_threshold = 0.02
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 6
scene.cycles.diffuse_bounces = 3
scene.cycles.glossy_bounces = 3
scene.cycles.transmission_bounces = 4
scene.cycles.caustics_reflective = False
scene.cycles.caustics_refractive = False

for ob in list(scene.objects):
    if ob.type == 'CAMERA':
        bpy.data.objects.remove(ob, do_unlink=True)

cam_d = bpy.data.cameras.new('pano')
cam_d.type = 'PANO'
cam_d.panorama_type = 'EQUIRECTANGULAR'
cam = bpy.data.objects.new('pano', cam_d)
cam.location = PROBE
cam.rotation_euler = (radians(90.0), 0.0, 0.0)
scene.collection.objects.link(cam)
scene.camera = cam

scene.render.resolution_x = RES * 2
scene.render.resolution_y = RES
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.film_transparent = False
scene.view_settings.view_transform = 'AgX'
scene.view_settings.exposure = 1.1
scene.render.filepath = OUT
t0 = time.time()
bpy.ops.render.render(write_still=True)
print('PANO DONE %.1fs -> %s' % (time.time() - t0, OUT))
