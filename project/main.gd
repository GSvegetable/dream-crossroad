extends Node3D
## 1888 · 东伦敦白教堂区 —— 工人阶层 public bar
## 几何与光照由 Blender 生成：tavern.glb（带两套 UV）+ Cycles 路径追踪烘焙的光照贴图。
## 这里只做：按材质名套着色器、只贡献高光的实时灯、粒子、机位与后期。

# 光照贴图的对数编码参数（由 blender/encode_lightmap.py 打印，烘焙后要同步过来）
const MIRROR_X := -4.145
const LM := {
	"main": {"k": 0.01, "log": 6.2626, "fk": 0.01, "flog": 6.6859},
	"props": {"k": 0.01, "log": 5.5860, "fk": 0.01, "flog": 6.6859},
}
# 估「主导光方向」用的光源（世界坐标 xyz + 权重 w）：4 盏煤气灯、炉火、窗外街灯
const LDOM := [
	Vector4(-1.6, 2.50, -2.40, 1.0), Vector4(0.6, 2.50, -2.40, 1.0),
	Vector4(-1.2, 2.50, 0.60, 1.0), Vector4(2.0, 2.50, 0.40, 1.0),
	Vector4(-4.30, 0.36, 0.30, 2.0), Vector4(-4.60, 1.85, -2.20, 1.2),
]

const CFG := {
	"floor": {"sh": "floor", "alb": "floor_wood", "nrm": "floor_wood_n", "rgh": "floor_wood_r", "detail": 0.5},
	"ceiling": {"alb": "plaster", "nrm": "plaster_n", "rgh": "plaster_r", "tint": Color(0.78, 0.72, 0.62), "detail": 0.3},
	"plaster": {"alb": "plaster", "nrm": "plaster_n", "rgh": "plaster_r", "detail": 0.35},
	"panel": {"alb": "darkwood", "nrm": "darkwood_n", "rgh": "darkwood_r"},
	"beam": {"alb": "darkwood", "nrm": "darkwood_n", "rgh": "darkwood_r", "tint": Color(0.62, 0.58, 0.55)},
	"mahogany": {"alb": "mahogany", "nrm": "mahogany_n", "rgh": "mahogany_r"},
	"oak": {"alb": "oak", "nrm": "oak_n", "rgh": "oak_r"},
	"slate": {"alb": "slate", "nrm": "slate_n", "rgh": "slate_r"},
	"stone": {"alb": "slate", "nrm": "slate_n", "rgh": "slate_r", "tint": Color(1.6, 1.5, 1.4), "radd": 0.30},
	"brick": {"alb": "brick", "nrm": "brick_n", "rgh": "brick_r", "detail": 0.35},
	"soot": {"alb": "brick", "nrm": "brick_n", "rgh": "brick_r", "tint": Color(0.13, 0.12, 0.115), "detail": 0.3},
	"brass": {"alb": "brass", "nrm": "brass_n", "rgh": "brass_r", "tint": Color(0.92, 0.66, 0.26), "metal": 1.0, "emu": 0.35, "spec": 0.9},
	"iron": {"alb": "metal", "nrm": "metal_n", "rgh": "metal_r", "tint": Color(0.20, 0.19, 0.185), "metal": 0.9, "radd": 0.25, "emu": 0.5, "spec": 0.7},
	"pewter": {"alb": "brass", "nrm": "brass_n", "rgh": "brass_r", "tint": Color(0.60, 0.61, 0.63), "metal": 1.0, "emu": 0.40, "spec": 0.8},
	"gilt": {"tint": Color(0.95, 0.72, 0.28), "metal": 1.0, "rmu": 0.30, "emu": 0.5, "spec": 0.9},
	"mirror": {"alb": "mirror", "rgh": "mirror_r", "metal": 1.0, "emu": 0.12, "spec": 1.0},
	"coal": {"alb": "coal", "nrm": "coal_n", "rgh": "coal_r"},
	"china": {"tint": Color(0.66, 0.64, 0.58), "rmu": 0.55, "spec": 0.6},
	"candle": {"tint": Color(0.86, 0.80, 0.64), "rmu": 0.55},
	"beer": {"tint": Color(0.32, 0.16, 0.04), "rmu": 0.08, "spec": 0.8},
	"cloth": {"alb": "cloth", "nrm": "cloth_n", "rgh": "cloth_r", "tint": Color(0.16, 0.15, 0.14)},
	"dart": {"tint": Color(0.30, 0.14, 0.09), "rmu": 0.85},
	"dart2": {"tint": Color(0.75, 0.70, 0.60), "rmu": 0.85},
	"paper_news": {"alb": "paper_news"},
	"paper_notice": {"alb": "paper_notice"},
	"paper_print": {"alb": "paper_print"},
	"glass_green": {"sh": "bottle", "liquid": Color(0.055, 0.105, 0.045), "glass": Color(0.42, 0.52, 0.38)},
	"glass_amber": {"sh": "bottle", "liquid": Color(0.170, 0.075, 0.022), "glass": Color(0.66, 0.50, 0.30)},
	"glass_clear": {"sh": "bottle", "liquid": Color(0.130, 0.135, 0.120), "glass": Color(0.62, 0.64, 0.60)},
}

const SHOTS := [
	{"n": "hero", "p": Vector3(4.2, 1.55, 3.0), "t": Vector3(-1.2, 1.15, -1.4)},
	{"n": "bar", "p": Vector3(1.6, 1.55, -0.6), "t": Vector3(-2.6, 1.25, -2.9)},
	{"n": "fire", "p": Vector3(-1.6, 1.45, 1.0), "t": Vector3(-4.2, 0.75, 0.3)},
	{"n": "window", "p": Vector3(-1.2, 1.55, -0.4), "t": Vector3(-4.6, 1.6, -2.2)},
]
const LAMPS := [Vector3(-1.6, 2.50, -2.40), Vector3(0.6, 2.50, -2.40), Vector3(-1.2, 2.50, 0.6), Vector3(2.0, 2.50, 0.4)]

var cam: Camera3D
var walker: CharacterBody3D
var hud: CanvasLayer
var _refl_debug := false
var _mirror_mats: Array[ShaderMaterial] = []
var _ft_sum := 0.0
var _ft_n := 0
var _quality_done := false
var _refl_vp: SubViewport
var _refl_cam: Camera3D
var _refl_tex: Texture2D
var _shafts: Array[MeshInstance3D] = []
var _shot := ""
var _cshot := ""
var _shot_frames := 0
var _shot_idx := -1
var _saved := {}
var _t := 0.0
var _fire_mat: ShaderMaterial
var _white_tex: Texture2D
var _flat_tex: Texture2D
var _flicker_lights: Array[Light3D] = []

func _ready() -> void:
	randomize()
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--shot="):
			_shot = a.substr(7)
		if a.begins_with("--cshot="):
			_cshot = a.substr(8)
			_shot = _cshot
		if a == "--refl-debug":
			_refl_debug = true
	# 网页版没有命令行参数，基准机位走 URL 查询串：?cshot=hero
	var uq: String = _url_arg("cshot")
	if uq != "":
		_cshot = uq
		_shot = _cshot
	var packed: PackedScene = load("res://tavern.glb")
	var root: Node3D = packed.instantiate()
	add_child(root)
	_build_reflection()
	_apply_materials(root)
	_build_env()
	_build_lights()
	_build_particles()
	_build_shafts()
	_build_camera()
	_build_post()
	print("SCENE_READY")

# ================================================================ 材质
func _white() -> Texture2D:
	if _white_tex == null:
		var img: Image = Image.create(4, 4, false, Image.FORMAT_RGB8)
		img.fill(Color(1, 1, 1))
		_white_tex = ImageTexture.create_from_image(img)
	return _white_tex

func _flat() -> Texture2D:
	if _flat_tex == null:
		var img: Image = Image.create(4, 4, false, Image.FORMAT_RGB8)
		img.fill(Color(0.5, 0.5, 1.0))
		_flat_tex = ImageTexture.create_from_image(img)
	return _flat_tex

func _tex(n: String) -> Texture2D:
	if n == "":
		return _white()
	var p: String = "res://textures/%s.png" % n
	if ResourceLoader.exists(p):
		var t: Texture2D = load(p)
		return t
	push_warning("缺贴图 " + p)
	return _white()

func _ntex(n: String) -> Texture2D:
	if n == "":
		return _flat()
	return _tex(n)

func _lm(atlas: String) -> Texture2D:
	var p: String = "res://textures/lightmap_%s.png" % atlas
	if ResourceLoader.exists(p):
		var t: Texture2D = load(p)
		return t
	return _white()

func _fm(atlas: String) -> Texture2D:
	var p: String = "res://textures/firemap_%s.png" % atlas
	if ResourceLoader.exists(p):
		var t: Texture2D = load(p)
		return t
	var img: Image = Image.create(4, 4, false, Image.FORMAT_RGB8)
	img.fill(Color(0, 0, 0))
	return ImageTexture.create_from_image(img)

func _pano() -> Texture2D:
	var p: String = "res://textures/room_reflect.png"
	if ResourceLoader.exists(p):
		var t: Texture2D = load(p)
		return t
	push_warning("缺室内全景贴图 " + p)
	return _white()

func _apply_materials(n: Node) -> void:
	if n is MeshInstance3D:
		var mi: MeshInstance3D = n
		# 镜子平面后面的砖墙垛：反射相机（站在墙外）不能看见它
		if mi.name == "TavernBack":
			mi.layers = 2
		var mesh: Mesh = mi.mesh
		if mesh != null:
			for i in mesh.get_surface_count():
				var src: Material = mesh.surface_get_material(i)
				var nm: String = src.resource_name if src != null else ""
				var m: Material = _build_material(nm)
				if m != null:
					mi.set_surface_override_material(i, m)
				else:
					push_warning("未处理材质: " + nm)
	for c in n.get_children():
		_apply_materials(c)

func _build_material(mat_name: String) -> Material:
	var parts: PackedStringArray = mat_name.split(".")
	if parts.size() < 2:
		return null
	var atlas: String = parts[0]
	var key: String = parts[1]
	if key == "mirror":
		return _build_mirror(atlas)
	if atlas == "emit":
		return _build_emit(key)
	if atlas == "glass":
		return _build_glass(key)
	if not CFG.has(key):
		return null
	var cfg: Dictionary = CFG[key]
	var m: ShaderMaterial = ShaderMaterial.new()
	var sh: String = cfg.get("sh", "baked")
	m.shader = load("res://%s.gdshader" % sh)
	m.set_shader_parameter("albedo_tex", _tex(cfg.get("alb", "")))
	m.set_shader_parameter("normal_tex", _ntex(cfg.get("nrm", "")))
	m.set_shader_parameter("rough_tex", _tex(cfg.get("rgh", "")))
	m.set_shader_parameter("lightmap", _lm(atlas))
	m.set_shader_parameter("firemap", _fm(atlas))
	m.set_shader_parameter("tint", cfg.get("tint", Color(1, 1, 1)))
	m.set_shader_parameter("rough_mul", cfg.get("rmu", 1.0))
	m.set_shader_parameter("rough_add", cfg.get("radd", 0.0))
	m.set_shader_parameter("metallic", cfg.get("metal", 0.0))
	m.set_shader_parameter("specular", cfg.get("spec", 0.5))
	m.set_shader_parameter("normal_scale", cfg.get("nsc", 1.0))
	m.set_shader_parameter("emit_mul", cfg.get("emu", 1.0))
	m.set_shader_parameter("rim", cfg.get("rim", 0.0))
	var e: Dictionary = LM.get(atlas, LM["main"])
	m.set_shader_parameter("lm_k", e["k"])
	m.set_shader_parameter("lm_log", e["log"])
	m.set_shader_parameter("fire_k", e["fk"])
	m.set_shader_parameter("fire_log", e["flog"])
	for i in 6:
		m.set_shader_parameter("lp%d" % i, LDOM[i])
	m.set_shader_parameter("detail", cfg.get("detail", 0.6))
	m.set_shader_parameter("pano_tex", _pano())
	if sh == "bottle":
		m.set_shader_parameter("liquid", cfg.get("liquid", Color(0.09, 0.05, 0.02)))
		m.set_shader_parameter("glass_tint", cfg.get("glass", Color(0.6, 0.66, 0.55)))
	if sh == "floor":
		m.set_shader_parameter("sawdust_tex", _tex("sawdust"))
		m.set_shader_parameter("sawdust_mask", _tex("sawdust_mask"))
	return m

func _build_emit(key: String) -> Material:
	if key == "fire":
		_fire_mat = ShaderMaterial.new()
		_fire_mat.shader = load("res://fire.gdshader")
		_fire_mat.set_shader_parameter("intensity", 0.45)
		return _fire_mat
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = load("res://emis.gdshader")
	match key:
		"lamp":
			m.set_shader_parameter("color", Color(1.0, 0.72, 0.42))
			m.set_shader_parameter("energy", 3.6)
		"ember":
			m.set_shader_parameter("color", Color(1.0, 0.30, 0.05))
			m.set_shader_parameter("energy", 2.0)
			m.set_shader_parameter("flicker", 1.0)
		"flame":
			m.set_shader_parameter("color", Color(1.0, 0.78, 0.40))
			m.set_shader_parameter("energy", 2.6)
			m.set_shader_parameter("flicker", 0.8)
		"street":
			m.set_shader_parameter("color", Color(0.85, 0.90, 1.0))
			m.set_shader_parameter("energy", 8.0)
		_:
			m.set_shader_parameter("color", Color(0.012, 0.014, 0.02))
			m.set_shader_parameter("energy", 1.0)
	return m

func _build_mirror(atlas: String) -> Material:
	var m := ShaderMaterial.new()
	m.shader = load("res://mirror.gdshader")
	var e: Dictionary = LM.get(atlas, LM["main"])
	m.set_shader_parameter("lightmap", _lm(atlas))
	m.set_shader_parameter("firemap", _fm(atlas))
	m.set_shader_parameter("lm_k", e["k"])
	m.set_shader_parameter("lm_log", e["log"])
	m.set_shader_parameter("fire_k", e["fk"])
	m.set_shader_parameter("fire_log", e["flog"])
	m.set_shader_parameter("tarnish_tex", _tex("mirror"))
	m.set_shader_parameter("refl_tex", _refl_tex)
	m.set_shader_parameter("refl_strength", 0.9)
	m.set_shader_parameter("pano_tex", _pano())
	_mirror_mats.append(m)
	return m

# ================================================================ 平面反射
func _build_reflection() -> void:
	var vp := SubViewport.new()
	vp.size = Vector2i(640, 360)
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(vp)
	vp.world_3d = get_viewport().find_world_3d()
	_refl_vp = vp
	var c := Camera3D.new()
	c.cull_mask = 1
	c.fov = 62.0
	c.near = 0.05
	c.far = 60.0
	c.keep_aspect = Camera3D.KEEP_WIDTH
	vp.add_child(c)
	c.make_current()
	_refl_cam = c
	_refl_tex = vp.get_texture()

func _update_reflection() -> void:
	if cam == null or _refl_cam == null:
		return
	var vs: Vector2i = get_viewport().size
	var want := Vector2i(maxi(320, vs.x / 2), maxi(180, vs.y / 2))
	if _refl_vp.size != want:
		_refl_vp.size = want
	# 相机关于镜面（x = MIRROR_X 的竖直平面）镜像；镜像后是左手系，
	# 用 look_at 重建的右手系相机画面会左右翻转，着色器里采样时翻回来。
	var p: Vector3 = cam.global_position
	var t: Vector3 = p - cam.global_transform.basis.z * 4.0
	if _refl_debug:
		_refl_cam.global_transform = cam.global_transform
	else:
		_refl_cam.global_position = Vector3(2.0 * MIRROR_X - p.x, p.y, p.z)
		_refl_cam.look_at(Vector3(2.0 * MIRROR_X - t.x, t.y, t.z), Vector3.UP)
	_refl_cam.fov = cam.fov
	_orient_shafts()

# ================================================================ 窗光光柱
func _build_shafts() -> void:
	var dir := Vector3(0.94, -0.33, 0.04).normalized()
	var pts := [
		Vector3(-4.52, 2.35, -2.60), Vector3(-4.52, 1.95, -2.15),
		Vector3(-4.52, 2.20, -1.80), Vector3(-4.52, 1.60, -2.40),
	]
	for i in pts.size():
		var m := ShaderMaterial.new()
		m.shader = load("res://shaft.gdshader")
		m.set_shader_parameter("seed", float(i) * 1.7)
		m.set_shader_parameter("energy", 0.17 + 0.03 * float(i % 3))
		var q := MeshInstance3D.new()
		var qm := QuadMesh.new()
		qm.size = Vector2(0.78, 2.7)
		q.mesh = qm
		q.material_override = m
		q.set_meta("start", pts[i])
		q.set_meta("dir", dir)
		add_child(q)
		_shafts.append(q)
	_orient_shafts()

func _orient_shafts() -> void:
	var eye: Vector3 = cam.global_position if cam != null else SHOTS[0]["p"]
	for q in _shafts:
		var st: Vector3 = q.get_meta("start")
		var d: Vector3 = q.get_meta("dir")
		var y := -d
		var z := (eye - st)
		z -= y * z.dot(y)
		z = z.normalized()
		var x := y.cross(z)
		q.global_transform = Transform3D(Basis(x, y, z), st + d * 1.35)

func _build_glass(key: String) -> Material:
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = load("res://glass.gdshader")
	m.set_shader_parameter("pano_tex", _pano())
	match key:
		"glass_window":
			m.set_shader_parameter("pattern_tex", _tex("etched_glass"))
			m.set_shader_parameter("pattern_mix", 0.0)
			m.set_shader_parameter("tint", Color(0.52, 0.58, 0.66))
			m.set_shader_parameter("glow", Color(0.36, 0.52, 0.85))
			m.set_shader_parameter("glow_energy", 0.34)
			m.set_shader_parameter("alpha", 0.55)
			m.set_shader_parameter("rough", 0.10)
		"glass_snob":
			m.set_shader_parameter("pattern_mix", 0.0)
			m.set_shader_parameter("tint", Color(0.55, 0.62, 0.58))
			m.set_shader_parameter("glow", Color(0.9, 0.55, 0.25))
			m.set_shader_parameter("glow_energy", 0.15)
			m.set_shader_parameter("alpha", 0.30)
		"glass_frost":
			m.set_shader_parameter("pattern_tex", _tex("etched_glass"))
			m.set_shader_parameter("tint", Color(0.50, 0.55, 0.52))
			m.set_shader_parameter("glow", Color(0.8, 0.5, 0.22))
			m.set_shader_parameter("glow_energy", 0.10)
			m.set_shader_parameter("alpha", 0.45)
		_:
			m.set_shader_parameter("pattern_tex", _tex("etched_glass"))
			m.set_shader_parameter("tint", Color(0.45, 0.50, 0.48))
			m.set_shader_parameter("glow", Color(0.20, 0.28, 0.45))
			m.set_shader_parameter("glow_energy", 0.25)
			m.set_shader_parameter("alpha", 0.55)
	return m

# ================================================================ 环境
func _build_env() -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.004, 0.004, 0.005)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.02, 0.02, 0.02)
	env.ambient_light_energy = 0.0
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = 4.30
	env.tonemap_white = 6.0
	env.glow_enabled = true
	env.glow_intensity = 0.55
	env.glow_bloom = 0.12
	env.glow_hdr_threshold = 1.1
	env.glow_blend_mode = Environment.GLOW_BLEND_MODE_ADDITIVE
	env.fog_enabled = true
	env.fog_mode = Environment.FOG_MODE_EXPONENTIAL
	env.fog_light_color = Color(0.09, 0.06, 0.035)
	env.fog_density = 0.028
	env.fog_sky_affect = 0.0
	env.adjustment_enabled = true
	env.adjustment_contrast = 1.06
	env.adjustment_saturation = 1.0
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)

# ================================================================ 只贡献高光的实时灯
func _build_lights() -> void:
	for p in LAMPS:
		var li := OmniLight3D.new()
		li.light_color = Color(1.0, 0.72, 0.42)
		li.light_energy = 1.4
		li.omni_range = 7.0
		li.omni_attenuation = 1.2
		li.shadow_enabled = false
		li.position = p
		add_child(li)
		_flicker_lights.append(li)
	var fire := OmniLight3D.new()
	fire.light_color = Color(1.0, 0.42, 0.12)
	fire.light_energy = 2.2
	fire.omni_range = 7.5
	fire.omni_attenuation = 1.4
	fire.shadow_enabled = false
	fire.position = Vector3(-4.30, 0.36, 0.30)
	add_child(fire)
	_flicker_lights.append(fire)
	var win := OmniLight3D.new()
	win.light_color = Color(0.50, 0.66, 1.0)
	win.light_energy = 0.9
	win.omni_range = 4.5
	win.omni_attenuation = 1.3
	win.shadow_enabled = false
	win.position = Vector3(-4.25, 1.85, -2.2)
	add_child(win)

# ================================================================ 粒子
func _build_particles() -> void:
	var dust := CPUParticles3D.new()
	dust.amount = 160
	dust.lifetime = 14.0
	dust.preprocess = 2.0
	dust.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	dust.emission_box_extents = Vector3(4.2, 1.4, 3.2)
	dust.position = Vector3(0, 1.7, 0)
	dust.direction = Vector3(0.3, 1, 0.1)
	dust.spread = 40.0
	dust.gravity = Vector3(0.02, 0.03, 0)
	dust.initial_velocity_min = 0.02
	dust.initial_velocity_max = 0.09
	dust.scale_amount_min = 0.006
	dust.scale_amount_max = 0.016
	dust.color = Color(1.0, 0.82, 0.55, 0.20)
	var dm := StandardMaterial3D.new()
	dm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	dm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	dm.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	dm.albedo_color = Color(1.0, 0.85, 0.60, 0.30)
	dm.vertex_color_use_as_albedo = true
	var dq := QuadMesh.new()
	dq.size = Vector2(0.02, 0.02)
	dq.material = dm
	dust.mesh = dq
	add_child(dust)

	var ember := CPUParticles3D.new()
	ember.amount = 50
	ember.lifetime = 2.6
	ember.preprocess = 1.0
	ember.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE
	ember.emission_sphere_radius = 0.18
	ember.position = Vector3(-4.30, 0.42, 0.30)
	ember.direction = Vector3(0.2, 1, 0)
	ember.spread = 26.0
	ember.gravity = Vector3(0.05, -0.6, 0)
	ember.initial_velocity_min = 0.5
	ember.initial_velocity_max = 1.5
	ember.scale_amount_min = 0.010
	ember.scale_amount_max = 0.022
	ember.color = Color(1.0, 0.45, 0.10, 1.0)
	var em := StandardMaterial3D.new()
	em.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	em.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	em.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	em.vertex_color_use_as_albedo = true
	em.albedo_color = Color(1, 0.5, 0.15)
	var eq := QuadMesh.new()
	eq.size = Vector2(0.03, 0.03)
	eq.material = em
	ember.mesh = eq
	add_child(ember)

# ================================================================ 相机与后期

# 网页版没法传命令行参数，用 URL 查询串当开关：?cshot=hero / ?cshot=bar
func _url_arg(key: String) -> String:
	if not OS.has_feature("web"):
		return ""
	var q: Variant = JavaScriptBridge.eval("window.location.search", true)
	if q == null:
		return ""
	var s: String = str(q)
	if s.length() > 0 and s.begins_with("?"):
		s = s.substr(1)
	for part in s.split("&"):
		var kv: PackedStringArray = part.split("=")
		if kv.size() == 2 and kv[0] == key:
			return kv[1]
	return ""

func _build_camera() -> void:
	if _cshot != "":
		# 对标机位：与 build_tavern.py 的 Cycles 相机逐位对应（Blender xyz → Godot x,-z,y）
		# 不加漂移、不加呼吸，保证和参考渲染是同一个视点。
		for s in SHOTS:
			if s["n"] == _cshot:
				cam = Camera3D.new()
				cam.keep_aspect = Camera3D.KEEP_WIDTH
				cam.fov = 54.0
				cam.near = 0.03
				cam.far = 60.0
				add_child(cam)
				cam.global_position = s["p"]
				cam.look_at(s["t"], Vector3.UP)
				return
	if _shot != "":
		# 截图管线：固定机位
		cam = Camera3D.new()
		cam.set_script(load("res://camrig.gd"))
		cam.keep_aspect = Camera3D.KEEP_WIDTH
		cam.fov = 54.0   # 与 Cycles 基准同一支镜头（≈35mm），这样对标才公平
		cam.near = 0.03
		cam.far = 60.0
		add_child(cam)
		cam.set("base_pos", SHOTS[0]["p"])
		cam.set("base_target", SHOTS[0]["t"])
		cam.call("apply_base")
		return
	# 玩家视角：第一人称走动 + 自动巡览路线
	walker = load("res://walker.gd").new()
	add_child(walker)
	var solids: StaticBody3D = walker.call("build_solids")
	add_child(solids)
	cam = walker.call("get_camera") as Camera3D
	hud = load("res://hud.gd").new()
	hud.set("walker", walker)
	add_child(hud)

func _build_post() -> void:
	var cl := CanvasLayer.new()
	add_child(cl)
	var rect := ColorRect.new()
	rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var m := ShaderMaterial.new()
	m.shader = load("res://post.gdshader")
	# 后期的工作空间随渲染器变：Compatibility（网页版）里 screen texture 是
	# 已经色调映射过的显示值；Forward+/Mobile（安卓）里是线性 HDR。
	# 同一套滤镜在两种空间里的标定完全不同，按渲染器分开标定。
	var rm := RenderingServer.get_current_rendering_method()
	var hdr := rm != "gl_compatibility"
	m.set_shader_parameter("hdr_mode", 1 if hdr else 0)
	if hdr:
		get_viewport().msaa_3d = Viewport.MSAA_2X
	rect.material = m
	cl.add_child(rect)

# ================================================================ 每帧
func _process(delta: float) -> void:
	_t += delta
	var n: float = sin(_t * 11.3) * 0.5 + sin(_t * 23.7) * 0.3 + sin(_t * 4.1) * 0.2
	var fl: float = 1.0 + n * 0.07
	RenderingServer.global_shader_parameter_set("fire_flicker", fl)
	if _fire_mat != null:
		_fire_mat.set_shader_parameter("intensity", 0.45 + sin(_t * 9.0) * 0.06 + sin(_t * 21.0) * 0.03)
	if _flicker_lights.size() > 0:
		var fire: Light3D = _flicker_lights[_flicker_lights.size() - 1]
		fire.light_energy = 2.2 * fl

	_update_reflection()
	if _shot == "":
		# 镜面反射要把场景多渲染一遍。手机跑不动就自动关掉，退化成暗玻璃。
		if not _quality_done:
			_ft_n += 1
			if _ft_n > 30:
				_ft_sum += delta
			if _ft_n >= 150:
				var avg: float = _ft_sum / 120.0
				if avg > 0.050 and _refl_vp != null:
					_refl_vp.render_target_update_mode = SubViewport.UPDATE_DISABLED
					for mm in _mirror_mats:
						mm.set_shader_parameter("refl_strength", 0.0)
					print("帧率偏低（%.0f ms/帧）：关闭镜面反射" % (avg * 1000.0))
				_quality_done = true
		return
	_shot_frames += 1
	if _cshot != "":
		if _shot_frames == 10:
			if OS.has_feature("web"):
				print("CMP_READY ", _cshot)
			else:
				var imc: Image = get_viewport().get_texture().get_image()
				imc.save_png("/workspace/output/cmp_%s.png" % _cshot)
				print("CMP_SAVED ", _cshot)
		return
	if _shot == "all":
		var slot: int = (_shot_frames - 1) / 26
		if slot != _shot_idx and slot < SHOTS.size():
			_shot_idx = slot
			_apply_shot(SHOTS[slot]["n"])
		if _shot_idx >= 0 and _shot_frames % 26 == 8:
			var nm: String = SHOTS[_shot_idx]["n"]
			if not _saved.has(nm):
				_saved[nm] = true
				var im: Image = get_viewport().get_texture().get_image()
				im.save_png("/workspace/output/pub_%s.png" % nm)
				print("SHOT_SAVED ", nm)
			if _shot_idx == SHOTS.size() - 1:
				get_tree().quit()
		return
	if _shot_frames == 3:
		_apply_shot(_shot)
	if _shot_frames == 8:
		var img: Image = get_viewport().get_texture().get_image()
		img.save_png("/workspace/output/pub_%s.png" % _shot)
		if _refl_vp != null:
			_refl_vp.get_texture().get_image().save_png("/workspace/output/dbg_refl.png")
			print("REFL fwd=", -_refl_cam.global_transform.basis.z, " pos=", _refl_cam.global_position, " has_cam=", _refl_vp.get_camera_3d() != null,
				" same_world=", _refl_vp.find_world_3d() == get_viewport().find_world_3d(),
				" size=", _refl_vp.size, " mode=", _refl_vp.render_target_update_mode)
		print("SHOT_SAVED ", _shot)
		get_tree().quit()

func _apply_shot(n: String) -> void:
	if cam.has_method("freeze"):
		cam.call("freeze")
	for s in SHOTS:
		if s["n"] == n:
			cam.global_position = s["p"]
			cam.look_at(s["t"], Vector3.UP)
			return
