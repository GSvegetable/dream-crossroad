extends Node3D
## 1888 · 东伦敦白教堂区 —— 工人阶层 public bar 内景
## 布局依据见 HISTORY.md：中央吧台服务多个隔间、地上撒锯末、私座用磨砂玻璃隔断、
## 吧台背景墙是镶镜桃花心木、煤气灯照明。

const ROOM_X := 4.6
const ROOM_Z := 3.7
const CEIL := 3.1
const BAR_X0 := -3.7
const BAR_X1 := 1.9
const BAR_Z := -3.45
const COUNTER_H := 1.06

var cam: Camera3D
var _shot := ""
var _shot_frames := 0
var _shot_idx := -1
var _saved := {}

const SHOTS := [
	{"n": "bar", "p": Vector3(1.85, 1.62, -1.15), "t": Vector3(-3.4, 1.15, -3.0)},
	{"n": "fire", "p": Vector3(-1.4, 1.55, -0.2), "t": Vector3(-4.3, 0.75, -1.5)},
	{"n": "room", "p": Vector3(2.9, 1.70, 3.0), "t": Vector3(-2.6, 1.05, -1.8)},
	{"n": "window", "p": Vector3(0.6, 1.60, 2.4), "t": Vector3(4.4, 1.35, 0.9)},
]
var _flicker_lights: Array[Light3D] = []
var _flame_mat: ShaderMaterial
var _t: float = 0.0

func _ready() -> void:
	randomize()
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--shot="):
			_shot = a.substr(7)
	_build_env()
	_build_room()
	_build_bar()
	_build_partition()
	_build_fireplace()
	_build_window()
	_build_furniture()
	_build_lights()
	_build_particles()
	_build_camera()
	_build_post()
	print("SCENE_READY")

# ================================================================ 工具
func _tex(path: String) -> Texture2D:
	if ResourceLoader.exists(path):
		var t: Texture2D = load(path)
		if t != null:
			return t
	return null

func _pbr(alb: String, nrm: String, rgh: String, uv: Vector2, tint: Color, rough_mul: float = 1.0) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	var a := _tex(alb)
	if a != null:
		m.albedo_texture = a
	m.albedo_color = tint
	var n := _tex(nrm)
	if n != null:
		m.normal_enabled = true
		m.normal_texture = n
		m.normal_scale = 1.0
	var r := _tex(rgh)
	if r != null:
		m.roughness_texture = r
	m.roughness = rough_mul
	m.metallic = 0.0
	m.uv1_scale = Vector3(uv.x, uv.y, 1.0)
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	return m

func _plain(c: Color, rough: float, metal: float) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.roughness = rough
	m.metallic = metal
	return m

func _box(size: Vector3, pos: Vector3, mat: Material, rot_y: float = 0.0) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = size
	mi.mesh = bm
	mi.material_override = mat
	mi.position = pos
	mi.rotation.y = rot_y
	add_child(mi)
	return mi

func _plane(size: Vector2, pos: Vector3, mat: Material, rot: Vector3 = Vector3.ZERO) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var pm := PlaneMesh.new()
	pm.size = size
	mi.mesh = pm
	mi.material_override = mat
	mi.position = pos
	mi.rotation = rot
	add_child(mi)
	return mi

func _cyl(rt: float, rb: float, h: float, pos: Vector3, mat: Material, seg: int = 12) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var cm := CylinderMesh.new()
	cm.top_radius = rt
	cm.bottom_radius = rb
	cm.height = h
	cm.radial_segments = seg
	cm.rings = 1
	mi.mesh = cm
	mi.material_override = mat
	mi.position = pos
	add_child(mi)
	return mi

# ================================================================ 环境
func _build_env() -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.010, 0.009, 0.008)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.27, 0.25, 0.26)
	env.ambient_light_energy = 0.10
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = 1.02
	env.tonemap_white = 4.0
	env.glow_enabled = true
	env.glow_intensity = 1.25
	env.glow_bloom = 0.18
	env.glow_hdr_threshold = 0.85
	env.glow_blend_mode = Environment.GLOW_BLEND_MODE_ADDITIVE
	env.fog_enabled = true
	env.fog_mode = Environment.FOG_MODE_EXPONENTIAL
	env.fog_light_color = Color(0.075, 0.050, 0.030)
	env.fog_density = 0.052
	env.fog_sky_affect = 0.0
	env.ssao_enabled = true
	env.ssao_radius = 1.1
	env.ssao_intensity = 2.2
	env.adjustment_enabled = true
	env.adjustment_contrast = 1.12
	env.adjustment_saturation = 0.92
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)

# ================================================================ 房间壳体
func _build_room() -> void:
	var floor_mat := _pbr("res://textures/floor_wood.png", "res://textures/floor_wood_n.png", "res://textures/floor_wood_r.png", Vector2(2.2, 1.6), Color(1, 1, 1), 1.0)
	_plane(Vector2(ROOM_X * 2.0, ROOM_Z * 2.0), Vector3(0, 0, 0), floor_mat)

	var plaster := _pbr("res://textures/plaster.png", "res://textures/plaster_n.png", "res://textures/plaster_r.png", Vector2(3.0, 2.0), Color(1, 1, 1), 1.0)
	var panel := _pbr("res://textures/panel_wood.png", "res://textures/panel_wood_n.png", "res://textures/panel_wood_r.png", Vector2(3.0, 1.4), Color(1, 1, 1), 1.0)
	var beam_mat := _plain(Color(0.105, 0.068, 0.040), 0.78, 0.0)

	# 墙：四面
	# PlaneMesh 法线是 +Y，必须绕 X 轴转 90 度才是竖墙
	_plane(Vector2(ROOM_X * 2.0, CEIL), Vector3(0, CEIL * 0.5, -ROOM_Z), plaster, Vector3(PI * 0.5, 0, 0))
	_plane(Vector2(ROOM_X * 2.0, CEIL), Vector3(0, CEIL * 0.5, ROOM_Z), plaster, Vector3(-PI * 0.5, 0, 0))
	_plane(Vector2(ROOM_Z * 2.0, CEIL), Vector3(-ROOM_X, CEIL * 0.5, 0), plaster, Vector3(PI * 0.5, PI * 0.5, 0))
	_plane(Vector2(ROOM_Z * 2.0, CEIL), Vector3(ROOM_X, CEIL * 0.5, 0), plaster, Vector3(PI * 0.5, -PI * 0.5, 0))

	# 护墙板（下半截木墙板）
	var wain := 1.06
	for cfg in [
		{"pos": Vector3(0, wain * 0.5, -ROOM_Z + 0.03), "rot": Vector3(PI * 0.5, 0, 0), "size": Vector2(ROOM_X * 2.0, wain)},
		{"pos": Vector3(0, wain * 0.5, ROOM_Z - 0.03), "rot": Vector3(-PI * 0.5, 0, 0), "size": Vector2(ROOM_X * 2.0, wain)},
		{"pos": Vector3(-ROOM_X + 0.03, wain * 0.5, 0), "rot": Vector3(PI * 0.5, PI * 0.5, 0), "size": Vector2(ROOM_Z * 2.0, wain)},
		{"pos": Vector3(ROOM_X - 0.03, wain * 0.5, 0), "rot": Vector3(PI * 0.5, -PI * 0.5, 0), "size": Vector2(ROOM_Z * 2.0, wain)},
	]:
		_plane(cfg["size"], cfg["pos"], panel, cfg["rot"])
	# 护墙板压条
	var rail := _plain(Color(0.12, 0.075, 0.045), 0.6, 0.0)
	for cfg in [
		{"pos": Vector3(0, wain, -ROOM_Z + 0.05), "rot": 0.0, "size": Vector3(ROOM_X * 2.0, 0.07, 0.05)},
		{"pos": Vector3(0, wain, ROOM_Z - 0.05), "rot": 0.0, "size": Vector3(ROOM_X * 2.0, 0.07, 0.05)},
		{"pos": Vector3(-ROOM_X + 0.05, wain, 0), "rot": 0.0, "size": Vector3(0.05, 0.07, ROOM_Z * 2.0)},
		{"pos": Vector3(ROOM_X - 0.05, wain, 0), "rot": 0.0, "size": Vector3(0.05, 0.07, ROOM_Z * 2.0)},
	]:
		_box(cfg["size"], cfg["pos"], rail)

	# 天花板 + 木梁
	_plane(Vector2(ROOM_X * 2.0, ROOM_Z * 2.0), Vector3(0, CEIL, 0), _plain(Color(0.085, 0.060, 0.042), 0.9, 0.0), Vector3(PI, 0, 0))
	for i in 5:
		var x := -ROOM_X + 0.9 + float(i) * 1.85
		_box(Vector3(0.22, 0.24, ROOM_Z * 2.0), Vector3(x, CEIL - 0.13, 0), beam_mat)
	_box(Vector3(ROOM_X * 2.0, 0.20, 0.20), Vector3(0, CEIL - 0.12, -ROOM_Z + 0.25), beam_mat)

	# 地上的锯末（public bar 的标志）：边缘用着色器淡出，不能像铺了张台布
	var dust := ShaderMaterial.new()
	dust.shader = load("res://sawdust.gdshader")
	dust.set_shader_parameter("grain", _tex("res://textures/sawdust.png"))
	dust.set_shader_parameter("tint", Color(0.64, 0.52, 0.33))
	_plane(Vector2(7.6, 5.0), Vector3(-0.8, 0.010, 0.4), dust)

# ================================================================ 吧台
func _build_bar() -> void:
	var mahog := _pbr("res://textures/mahogany.png", "res://textures/mahogany_n.png", "res://textures/mahogany_r.png", Vector2(1.6, 1.0), Color(1, 1, 1), 1.0)
	var mahogany_dark := _pbr("res://textures/mahogany.png", "res://textures/mahogany_n.png", "res://textures/mahogany_r.png", Vector2(2.2, 1.2), Color(0.72, 0.68, 0.66), 1.0)
	var slate := _plain(Color(0.088, 0.085, 0.082), 0.22, 0.0)
	var brass := _pbr("res://textures/brass.png", "", "res://textures/brass_r.png", Vector2(2.0, 2.0), Color(1, 1, 1), 1.0)
	brass.metallic = 0.92
	brass.metallic_specular = 0.6
	var len_bar := BAR_X1 - BAR_X0
	var mid := (BAR_X0 + BAR_X1) * 0.5

	# 柜台主体 + 大理石台面
	_box(Vector3(len_bar, COUNTER_H, 0.62), Vector3(mid, COUNTER_H * 0.5, BAR_Z + 0.31), mahogany_dark)
	_box(Vector3(len_bar + 0.08, 0.06, 0.72), Vector3(mid, COUNTER_H + 0.03, BAR_Z + 0.31), slate)
	# 吧台正面的镶板线条
	var panel_line := _plain(Color(0.115, 0.052, 0.028), 0.62, 0.0)
	for i in 9:
		var px2 := BAR_X0 + 0.38 + float(i) * (len_bar - 0.76) / 8.0
		_box(Vector3(0.05, COUNTER_H - 0.26, 0.035), Vector3(px2, COUNTER_H * 0.48, BAR_Z + 0.638), panel_line)
	_box(Vector3(len_bar, 0.06, 0.045), Vector3(mid, COUNTER_H - 0.16, BAR_Z + 0.638), panel_line)
	_box(Vector3(len_bar, 0.05, 0.04), Vector3(mid, 0.12, BAR_Z + 0.635), panel_line)

	# 脚踏铜栏
	var rail := _cyl(0.028, 0.028, len_bar, Vector3(mid, 0.26, BAR_Z + 0.70), brass, 10)
	rail.rotation.z = PI * 0.5
	for x in [BAR_X0 + 0.25, mid, BAR_X1 - 0.25]:
		_cyl(0.022, 0.022, 0.30, Vector3(x, 0.13, BAR_Z + 0.70), brass, 8)
		var br := _cyl(0.022, 0.022, 0.30, Vector3(x, 0.13, BAR_Z + 0.70), brass, 8)
		br.rotation.z = PI * 0.5

	# 吧台背景墙：桃花心木框 + 镜 + 搁板 + 瓶子
	var back_z := BAR_Z + 0.06
	var back_mat := mahogany_dark
	_box(Vector3(len_bar + 0.3, 1.9, 0.10), Vector3(mid, 1.05 + 0.95, back_z), back_mat)
	var mirror_mat := _pbr("res://textures/mirror.png", "", "res://textures/mirror_r.png", Vector2(1.4, 1.0), Color(1, 1, 1), 1.0)
	mirror_mat.metallic = 0.55
	mirror_mat.metallic_specular = 0.72
	mirror_mat.emission_enabled = true
	mirror_mat.emission = Color(0.26, 0.17, 0.09)
	mirror_mat.emission_energy_multiplier = 0.6
	# 镜面三块
	for i in 3:
		var mx := BAR_X0 + 0.95 + float(i) * 1.85
		_plane(Vector2(1.5, 1.05), Vector3(mx, 1.92, back_z + 0.055), mirror_mat, Vector3(PI * 0.5, 0, 0))
		_box(Vector3(1.62, 0.09, 0.06), Vector3(mx, 1.92 + 0.57, back_z + 0.06), back_mat)
		_box(Vector3(1.62, 0.09, 0.06), Vector3(mx, 1.92 - 0.57, back_z + 0.06), back_mat)
	# 搁板
	for sy in [1.35, 1.72, 2.09]:
		_box(Vector3(len_bar + 0.2, 0.045, 0.26), Vector3(mid, sy, back_z + 0.16), back_mat)
	# 瓶子
	_bottles(mid, back_z + 0.16, [1.37, 1.74, 2.11])

	# 手拉酒泵（黄铜）
	for i in 4:
		var px := BAR_X0 + 1.15 + float(i) * 0.92
		_cyl(0.05, 0.06, 0.42, Vector3(px, COUNTER_H + 0.25, BAR_Z + 0.26), brass, 10)
		var handle := _box(Vector3(0.05, 0.20, 0.05), Vector3(px, COUNTER_H + 0.52, BAR_Z + 0.19), brass)
		handle.rotation.x = 0.35
		_box(Vector3(0.26, 0.05, 0.05), Vector3(px, COUNTER_H + 0.60, BAR_Z + 0.16), brass)

	# Snob screen：私座用的可转动小玻璃窗
	var glass := StandardMaterial3D.new()
	glass.albedo_color = Color(0.62, 0.66, 0.60, 0.35)
	glass.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	glass.roughness = 0.25
	glass.metallic = 0.2
	for i in 2:
		var sx := BAR_X1 - 1.35 + float(i) * 0.62
		_box(Vector3(0.62, 0.05, 0.07), Vector3(sx, COUNTER_H + 0.10, BAR_Z + 0.30), brass)
		_plane(Vector2(0.54, 0.26), Vector3(sx, COUNTER_H + 0.22, BAR_Z + 0.31), glass, Vector3(0, 0, 0))

	# 吧台上的杂物：啤酒杯、烟灰缸、账单夹
	var china := _plain(Color(0.62, 0.60, 0.55), 0.35, 0.0)
	var beer := _plain(Color(0.34, 0.16, 0.03), 0.15, 0.0)
	beer.emission_enabled = true
	beer.emission = Color(0.30, 0.13, 0.02)
	beer.emission_energy_multiplier = 0.25
	for cfg in [
		{"p": Vector3(-2.55, COUNTER_H + 0.09, BAR_Z + 0.42)},
		{"p": Vector3(-2.30, COUNTER_H + 0.09, BAR_Z + 0.46)},
		{"p": Vector3(0.35, COUNTER_H + 0.09, BAR_Z + 0.40)},
	]:
		_cyl(0.055, 0.048, 0.14, cfg["p"], china, 10)
		_cyl(0.046, 0.046, 0.012, cfg["p"] + Vector3(0, 0.062, 0), beer, 10)
	var ash := _cyl(0.09, 0.075, 0.035, Vector3(-1.1, COUNTER_H + 0.08, BAR_Z + 0.44), china, 12)
	ash.rotation.y = 0.3

func _bottles(center_x: float, z: float, shelves: Array) -> void:
	# 三种玻璃分开做：绿玻璃、琥珀玻璃、透明玻璃
	var kinds := [
		Color(0.085, 0.165, 0.055),
		Color(0.215, 0.095, 0.030),
		Color(0.300, 0.270, 0.200),
	]
	for ki in kinds.size():
		var mat := StandardMaterial3D.new()
		mat.albedo_color = kinds[ki]
		mat.roughness = 0.10
		mat.metallic = 0.0
		mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		mat.emission_enabled = true
		mat.emission = kinds[ki]
		mat.emission_energy_multiplier = 0.22
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		var cm := CylinderMesh.new()
		cm.top_radius = 0.032
		cm.bottom_radius = 0.042
		cm.height = 0.26
		cm.radial_segments = 8
		cm.rings = 1
		cm.material = mat
		mm.mesh = cm
		var per := 6
		mm.instance_count = shelves.size() * per
		var n := 0
		for sy in shelves:
			for i in per:
				var x := center_x - 2.25 + float(i) * 0.40 + randf_range(-0.02, 0.02) + float(ki) * 0.13
				mm.set_instance_transform(n, Transform3D(Basis(Vector3.UP, randf() * TAU), Vector3(x, sy + 0.14, z)))
				n += 1
		var mi := MultiMeshInstance3D.new()
		mi.multimesh = mm
		add_child(mi)

# ================================================================ 私座隔断（磨砂玻璃 + 传菜口）
func _build_partition() -> void:
	var frame := _plain(Color(0.10, 0.065, 0.042), 0.7, 0.0)
	var frost := StandardMaterial3D.new()
	frost.albedo_color = Color(0.44, 0.46, 0.42, 0.22)
	frost.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	frost.roughness = 0.9
	frost.cull_mode = BaseMaterial3D.CULL_DISABLED
	var px := BAR_X1 + 0.22
	var z0 := BAR_Z + 0.3
	var z1 := 1.1
	# 立柱与横档
	for z in [z0, (z0 + z1) * 0.5, z1]:
		_box(Vector3(0.09, 1.95, 0.09), Vector3(px, 0.975, z), frame)
	_box(Vector3(0.09, 0.09, z1 - z0 + 0.09), Vector3(px, 1.95, (z0 + z1) * 0.5), frame)
	_box(Vector3(0.08, 0.10, z1 - z0), Vector3(px, 1.10, (z0 + z1) * 0.5), frame)
	for i in 2:
		var zc := z0 + (z1 - z0) * (0.25 + 0.5 * float(i))
		_plane(Vector2(z1 - z0, 1.0), Vector3(px, 1.55, zc), frost, Vector3(PI * 0.5, -PI * 0.5, 0))
		_plane(Vector2(z1 - z0, 0.78), Vector3(px, 0.50, zc), frost, Vector3(PI * 0.5, -PI * 0.5, 0))

# ================================================================ 壁炉
func _build_fireplace() -> void:
	var brick := _pbr("res://textures/brick.png", "res://textures/brick_n.png", "res://textures/brick_r.png", Vector2(2.6, 2.2), Color(0.92, 0.92, 0.94), 1.0)
	var stone := _plain(Color(0.135, 0.125, 0.112), 0.85, 0.0)
	var x := -ROOM_X + 0.10
	var cz := -1.3
	# 壁炉做成有开口的框体，火才看得见
	var hearth_mat := _plain(Color(0.055, 0.045, 0.040), 0.95, 0.0)
	_box(Vector3(0.46, 2.30, 0.42), Vector3(x + 0.23, 1.15, cz - 0.79), brick)
	_box(Vector3(0.46, 2.30, 0.42), Vector3(x + 0.23, 1.15, cz + 0.79), brick)
	_box(Vector3(0.46, 1.32, 2.00), Vector3(x + 0.23, 1.64, cz), brick)
	_box(Vector3(0.12, 0.95, 1.16), Vector3(x - 0.02, 0.50, cz), hearth_mat)
	# 炉台
	_box(Vector3(0.62, 0.09, 1.45), Vector3(x + 0.40, 1.00, cz), stone)
	# 壁炉台上的座钟与蜡烛
	var brass := _pbr("res://textures/brass.png", "", "res://textures/brass_r.png", Vector2(2.0, 2.0), Color(1, 1, 1), 1.0)
	brass.metallic = 0.92
	var clock := _box(Vector3(0.14, 0.30, 0.20), Vector3(x + 0.42, 1.20, cz - 0.42), brass)
	clock.rotation.y = PI * 0.5
	_cyl(0.045, 0.055, 0.22, Vector3(x + 0.42, 1.16, cz + 0.40), brass, 10)
	# 煤堆
	var coal := _pbr("res://textures/coal.png", "res://textures/coal_n.png", "", Vector2(3.0, 3.0), Color(1, 1, 1), 1.0)
	for i in 14:
		var c := MeshInstance3D.new()
		var s := BoxMesh.new()
		var sz := randf_range(0.06, 0.15)
		s.size = Vector3(sz, sz * 0.7, sz * randf_range(0.7, 1.2))
		c.mesh = s
		c.material_override = coal
		c.position = Vector3(x + randf_range(0.42, 0.80), 0.04 + randf() * 0.12, cz + randf_range(-0.95, 0.95))
		c.rotation = Vector3(randf(), randf() * TAU, randf())
		add_child(c)
	# 炉火
	_flame_mat = ShaderMaterial.new()
	_flame_mat.shader = load("res://fire.gdshader")
	for i in 2:
		var f := MeshInstance3D.new()
		var q := QuadMesh.new()
		q.size = Vector2(0.62, 0.52)
		f.mesh = q
		f.material_override = _flame_mat
		f.position = Vector3(x + 0.50, 0.32 + float(i) * 0.05, cz - 0.16 + float(i) * 0.32)
		f.rotation.y = PI * 0.5
		add_child(f)
	# 炉膛里的余烬
	var ember := _plain(Color(0.9, 0.25, 0.05), 0.8, 0.0)
	ember.emission_enabled = true
	ember.emission = Color(1.0, 0.32, 0.05)
	ember.emission_energy_multiplier = 2.4
	_plane(Vector2(0.95, 0.62), Vector3(x + 0.44, 0.03, cz), ember, Vector3(0, PI * 0.5, 0))

# ================================================================ 窗
func _build_window() -> void:
	var frame := _plain(Color(0.13, 0.085, 0.05), 0.72, 0.0)
	var x := ROOM_X - 0.06
	var cz := 0.9
	var w := 1.55
	var h := 1.65
	var sill := 0.95
	# 窗洞
	var hole := _plain(Color(0.012, 0.014, 0.020), 0.9, 0.0)
	_plane(Vector2(w, h), Vector3(x - 0.02, sill + h * 0.5, cz), hole, Vector3(PI * 0.5, -PI * 0.5, 0))
	# 蚀刻玻璃
	var glass := StandardMaterial3D.new()
	var gt := _tex("res://textures/etched_glass.png")
	if gt != null:
		glass.albedo_texture = gt
	glass.albedo_color = Color(0.50, 0.58, 0.64, 0.55)
	glass.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	glass.roughness = 0.35
	glass.emission_enabled = true
	glass.emission = Color(0.42, 0.56, 0.82)
	glass.emission_energy_multiplier = 0.55
	_plane(Vector2(w - 0.12, h - 0.12), Vector3(x - 0.035, sill + h * 0.5, cz), glass, Vector3(PI * 0.5, -PI * 0.5, 0))
	# 窗框
	_box(Vector3(0.10, 0.09, w + 0.16), Vector3(x - 0.02, sill - 0.045, cz), frame)
	_box(Vector3(0.10, 0.09, w + 0.16), Vector3(x - 0.02, sill + h + 0.045, cz), frame)
	for z in [cz - w * 0.5, cz, cz + w * 0.5]:
		_box(Vector3(0.10, h, 0.08), Vector3(x - 0.02, sill + h * 0.5, z), frame)
		_box(Vector3(0.06, h - 0.1, 0.05), Vector3(x - 0.02, sill + h * 0.5, z), frame)
	# 窗台
	_box(Vector3(0.22, 0.06, w + 0.3), Vector3(x - 0.08, sill - 0.09, cz), frame)

	# 街对面的墙 + 煤气路灯，窗外不能是虚空
	var backdrop := _plain(Color(0.026, 0.032, 0.044), 0.95, 0.0)
	_plane(Vector2(5.0, 3.6), Vector3(ROOM_X + 2.7, 1.8, 0.6), backdrop, Vector3(PI * 0.5, -PI * 0.5, 0))
	var lamp_glow := StandardMaterial3D.new()
	lamp_glow.albedo_color = Color(1.0, 0.94, 0.76)
	lamp_glow.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	lamp_glow.emission_enabled = true
	lamp_glow.emission = Color(1.0, 0.90, 0.66)
	lamp_glow.emission_energy_multiplier = 7.0
	_cyl(0.070, 0.095, 0.22, Vector3(ROOM_X + 1.15, 2.45, 0.30), lamp_glow, 10)
	_cyl(0.032, 0.042, 2.5, Vector3(ROOM_X + 1.15, 1.25, 0.30), _plain(Color(0.022, 0.022, 0.026), 0.7, 0.4), 8)

# ================================================================ 家具与杂物
func _build_furniture() -> void:
	var oak := _pbr("res://textures/panel_wood.png", "res://textures/panel_wood_n.png", "res://textures/panel_wood_r.png", Vector2(1.4, 1.0), Color(1.05, 0.98, 0.92), 1.0)
	var dark := _plain(Color(0.095, 0.062, 0.038), 0.75, 0.0)
	var china := _plain(Color(0.60, 0.58, 0.53), 0.35, 0.0)
	var paper_mat := _pbr("res://textures/paper.png", "", "", Vector2(1.0, 1.0), Color(1, 1, 1), 1.0)

	# 长桌 + 长凳
	var table_pos := [Vector3(-0.9, 0, 0.55), Vector3(1.5, 0, 2.15)]
	for tp in table_pos:
		_box(Vector3(1.9, 0.06, 0.78), tp + Vector3(0, 0.74, 0), oak)
		for sx in [-0.78, 0.78]:
			for sz in [-0.28, 0.28]:
				_box(Vector3(0.08, 0.74, 0.08), tp + Vector3(sx, 0.37, sz), dark)
		_box(Vector3(1.7, 0.05, 0.05), tp + Vector3(0, 0.30, 0), dark)
		for sz in [-0.72, 0.72]:
			_box(Vector3(1.9, 0.06, 0.30), tp + Vector3(0, 0.44, sz), oak)
			for sx in [-0.78, 0.78]:
				_box(Vector3(0.08, 0.44, 0.26), tp + Vector3(sx, 0.22, sz), dark)
		# 桌上：蜡烛、烟灰缸、报纸、啤酒
		_cyl(0.035, 0.045, 0.06, tp + Vector3(0.2, 0.80, 0.0), china, 8)
		var candle := _cyl(0.018, 0.020, 0.20, tp + Vector3(0.2, 0.93, 0.0), _plain(Color(0.80, 0.76, 0.66), 0.5, 0.0), 8)
		candle.rotation.z = randf_range(-0.1, 0.1)
		_cyl(0.075, 0.065, 0.03, tp + Vector3(-0.35, 0.79, 0.10), china, 10)
		var np := _plane(Vector2(0.42, 0.30), tp + Vector3(0.55, 0.775, 0.18), paper_mat, Vector3(0, 0.3, 0))
		np.position.y = 0.778
		var beer := _plain(Color(0.32, 0.15, 0.03), 0.15, 0.0)
		beer.emission_enabled = true
		beer.emission = Color(0.28, 0.12, 0.02)
		beer.emission_energy_multiplier = 0.3
		_cyl(0.055, 0.048, 0.13, tp + Vector3(-0.05, 0.84, -0.18), china, 10)
		_cyl(0.046, 0.046, 0.01, tp + Vector3(-0.05, 0.90, -0.18), beer, 10)

	# 痰盂（白瓷）
	var sp := _cyl(0.16, 0.13, 0.28, Vector3(-2.0, 0.14, -1.55), china, 14)
	sp.rotation.y = 0.4

	# 酒桶
	var barrel_wood := _pbr("res://textures/mahogany.png", "res://textures/mahogany_n.png", "", Vector2(2.0, 1.0), Color(0.85, 0.78, 0.70), 1.0)
	var iron := _plain(Color(0.045, 0.042, 0.040), 0.55, 0.75)
	for cfg in [
		{"p": Vector3(3.7, 0.42, 2.55), "r": 0.0},
		{"p": Vector3(3.7, 0.42, 3.05), "r": 0.3},
		{"p": Vector3(3.55, 1.12, 2.8), "r": 0.15},
	]:
		var b := _cyl(0.30, 0.30, 0.80, cfg["p"], barrel_wood, 14)
		b.rotation.y = cfg["r"]
		for yy in [-0.24, 0.24]:
			var hoop := _cyl(0.312, 0.312, 0.045, cfg["p"] + Vector3(0, yy, 0), iron, 14)
			hoop.rotation.y = cfg["r"]
		var top := _cyl(0.285, 0.285, 0.03, cfg["p"] + Vector3(0, 0.41, 0), iron, 14)
		top.rotation.y = cfg["r"]

	# 墙上的飞镖靶与告示
	var dart := _cyl(0.26, 0.26, 0.03, Vector3(ROOM_X - 0.10, 2.15, -1.5), _plain(Color(0.28, 0.12, 0.08), 0.85, 0.0), 16)
	dart.rotation.z = PI * 0.5
	var dart_ring := _cyl(0.17, 0.17, 0.012, Vector3(ROOM_X - 0.12, 2.15, -1.5), _plain(Color(0.06, 0.06, 0.06), 0.9, 0.0), 16)
	dart_ring.rotation.z = PI * 0.5
	var notice := _plane(Vector2(0.62, 0.86), Vector3(ROOM_X - 0.11, 1.85, 2.4), paper_mat, Vector3(PI * 0.5, -PI * 0.5, 0))
	notice.rotation.z = randf_range(-0.06, 0.06)

	# 墙上的相片与镜框、酒馆的老规矩
	var frame_mat := _plain(Color(0.075, 0.048, 0.030), 0.65, 0.0)
	# 左墙上的两幅相框
	for cfg in [
		{"p": Vector3(-ROOM_X + 0.07, 1.95, 1.35), "w": 0.52, "h": 0.66},
		{"p": Vector3(-ROOM_X + 0.07, 1.86, 2.15), "w": 0.44, "h": 0.36},
	]:
		_box(Vector3(0.05, cfg["h"] + 0.08, cfg["w"] + 0.08), cfg["p"], frame_mat)
		_plane(Vector2(cfg["w"], cfg["h"]), Vector3(cfg["p"].x + 0.03, cfg["p"].y, cfg["p"].z), paper_mat, Vector3(PI * 0.5, PI * 0.5, 0))
	# 前墙上的一幅
	_box(Vector3(0.66, 0.54, 0.05), Vector3(-0.6, 2.05, ROOM_Z - 0.07), frame_mat)
	_plane(Vector2(0.58, 0.46), Vector3(-0.6, 2.05, ROOM_Z - 0.10), paper_mat, Vector3(-PI * 0.5, 0, 0))
	# 煤铲与扫帚，靠在墙角
	_box(Vector3(0.05, 1.25, 0.05), Vector3(ROOM_X - 0.22, 0.62, -2.6), _plain(Color(0.10, 0.075, 0.045), 0.85, 0.0)).rotation.z = 0.22
	_cyl(0.13, 0.16, 0.26, Vector3(ROOM_X - 0.30, 0.13, -2.62), _plain(Color(0.075, 0.070, 0.062), 0.8, 0.4), 12)
	_box(Vector3(0.04, 1.45, 0.04), Vector3(-3.9, 0.72, 3.2), _plain(Color(0.115, 0.085, 0.050), 0.88, 0.0)).rotation.z = -0.14
	_box(Vector3(0.34, 0.10, 0.10), Vector3(-4.02, 0.06, 3.24), _plain(Color(0.135, 0.105, 0.055), 0.95, 0.0))

	# 衣帽钩与外套
	var hook := _plain(Color(0.05, 0.045, 0.04), 0.6, 0.5)
	_box(Vector3(0.06, 0.06, 1.2), Vector3(ROOM_X - 0.12, 1.70, -0.2), hook)
	for z in [-0.65, -0.25, 0.2]:
		_cyl(0.012, 0.012, 0.10, Vector3(ROOM_X - 0.18, 1.66, z), hook, 6)
	var coat := _box(Vector3(0.16, 0.92, 0.42), Vector3(ROOM_X - 0.24, 1.20, -0.25), _plain(Color(0.085, 0.075, 0.062), 0.92, 0.0))
	coat.rotation.y = 0.12
	var hat := _cyl(0.15, 0.16, 0.11, Vector3(ROOM_X - 0.22, 1.78, -0.65), _plain(Color(0.11, 0.085, 0.065), 0.9, 0.0), 14)

# ================================================================ 灯
func _build_lights() -> void:
	var brass := _pbr("res://textures/brass.png", "", "res://textures/brass_r.png", Vector2(2.0, 2.0), Color(1, 1, 1), 1.0)
	brass.metallic = 0.92
	brass.metallic_specular = 0.6
	var mantle := StandardMaterial3D.new()
	mantle.albedo_color = Color(1.0, 0.86, 0.62)
	mantle.emission_enabled = true
	mantle.emission = Color(1.0, 0.72, 0.38)
	mantle.emission_energy_multiplier = 9.0
	mantle.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED

	var lamps = [
		{"p": Vector3(-1.9, 2.42, -1.55), "e": 5.4},
		{"p": Vector3(1.0, 2.42, 1.1), "e": 5.8},
		{"p": Vector3(2.6, 2.42, -2.2), "e": 4.4},
		{"p": Vector3(-3.2, 2.42, 1.3), "e": 3.8},
	]
	for L in lamps:
		var p: Vector3 = L["p"]
		_cyl(0.012, 0.012, 0.66, Vector3(p.x, p.y + 0.33, p.z), _plain(Color(0.05, 0.045, 0.04), 0.6, 0.4), 6)
		var shade := _cyl(0.17, 0.07, 0.16, p, brass, 14)
		shade.rotation.y = 0.4
		var bulb := _cyl(0.045, 0.045, 0.07, p + Vector3(0, -0.10, 0), mantle, 10)
		bulb.rotation.y = 0.4
		var li := OmniLight3D.new()
		li.light_color = Color(1.0, 0.70, 0.36)
		li.light_energy = L["e"]
		li.omni_range = 6.2
		li.omni_attenuation = 1.4
		li.shadow_enabled = false
		li.position = p + Vector3(0, -0.12, 0)
		add_child(li)
		_flicker_lights.append(li)
		# 灯下光锥
		var cone := MeshInstance3D.new()
		var cyl := CylinderMesh.new()
		cyl.top_radius = 0.16
		cyl.bottom_radius = 1.05
		cyl.height = 1.5
		cyl.radial_segments = 14
		cyl.rings = 1
		cone.mesh = cyl
		var cm := ShaderMaterial.new()
		cm.shader = load("res://shaft.gdshader")
		cm.set_shader_parameter("tint", Color(1.0, 0.62, 0.26))
		cm.set_shader_parameter("strength", 0.028)
		cone.material_override = cm
		cone.position = p + Vector3(0, -0.82, 0)
		add_child(cone)

	# 壁炉火光
	var fire := OmniLight3D.new()
	fire.light_color = Color(1.0, 0.46, 0.13)
	fire.light_energy = 7.0
	fire.omni_range = 7.5
	fire.omni_attenuation = 1.6
	fire.position = Vector3(-ROOM_X + 0.62, 0.55, -1.3)
	add_child(fire)
	_flicker_lights.append(fire)


	# 窗外街上的冷光
	var street := SpotLight3D.new()
	street.light_color = Color(0.55, 0.68, 0.95)
	street.light_energy = 3.2
	street.spot_range = 9.0
	street.spot_angle = 52.0
	street.spot_attenuation = 1.4
	street.shadow_enabled = false
	street.position = Vector3(ROOM_X + 1.4, 2.1, 0.9)
	add_child(street)
	street.look_at(Vector3(ROOM_X - 2.0, 0.7, 0.4))

	# 街上的煤气路灯
	var sl := OmniLight3D.new()
	sl.light_color = Color(0.86, 0.90, 1.0)
	sl.light_energy = 3.2
	sl.omni_range = 7.5
	sl.position = Vector3(ROOM_X + 1.15, 2.45, 0.30)
	add_child(sl)

	# 窗外透进来的冷光（室内也要有一点冷色对比）
	var cool := OmniLight3D.new()
	cool.light_color = Color(0.48, 0.60, 0.86)
	cool.light_energy = 1.5
	cool.omni_range = 4.6
	cool.position = Vector3(ROOM_X - 0.5, 1.75, 0.90)
	add_child(cool)

# ================================================================ 粒子
func _build_particles() -> void:
	# 空气里的烟尘
	var dust := CPUParticles3D.new()
	dust.amount = 140
	dust.lifetime = 12.0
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

	# 炉火飞出的火星
	var ember := CPUParticles3D.new()
	ember.amount = 60
	ember.lifetime = 2.6
	ember.preprocess = 1.0
	ember.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE
	ember.emission_sphere_radius = 0.22
	ember.position = Vector3(-ROOM_X + 0.55, 0.40, -1.3)
	ember.direction = Vector3(0.2, 1, 0)
	ember.spread = 26.0
	ember.gravity = Vector3(0.05, -0.6, 0)
	ember.initial_velocity_min = 0.5
	ember.initial_velocity_max = 1.5
	ember.scale_amount_min = 0.010
	ember.scale_amount_max = 0.024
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

	# 壁炉烟
	var smoke := CPUParticles3D.new()
	smoke.amount = 30
	smoke.lifetime = 5.5
	smoke.preprocess = 1.5
	smoke.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE
	smoke.emission_sphere_radius = 0.30
	smoke.position = Vector3(-ROOM_X + 0.52, 1.05, -1.3)
	smoke.direction = Vector3(0.1, 1, 0)
	smoke.spread = 14.0
	smoke.gravity = Vector3(0.06, 0.35, 0.02)
	smoke.initial_velocity_min = 0.15
	smoke.initial_velocity_max = 0.45
	smoke.scale_amount_min = 0.35
	smoke.scale_amount_max = 0.9
	smoke.color = Color(0.30, 0.27, 0.24, 0.10)
	var sm := StandardMaterial3D.new()
	sm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	sm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	sm.vertex_color_use_as_albedo = true
	sm.albedo_color = Color(0.32, 0.29, 0.26, 0.14)
	var sq := QuadMesh.new()
	sq.size = Vector2(0.8, 0.8)
	sq.material = sm
	smoke.mesh = sq
	add_child(smoke)

# ================================================================ 相机与后期
func _build_camera() -> void:
	cam = Camera3D.new()
	cam.set_script(load("res://camrig.gd"))
	cam.fov = 62.0
	cam.near = 0.03
	cam.far = 60.0
	add_child(cam)
	cam.set("base_pos", Vector3(2.55, 1.62, 1.05))
	cam.set("base_target", Vector3(-3.0, 1.05, -2.3))
	cam.call("apply_base")

func _build_post() -> void:
	var cl := CanvasLayer.new()
	add_child(cl)
	var rect := ColorRect.new()
	rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var m := ShaderMaterial.new()
	m.shader = load("res://post.gdshader")
	rect.material = m
	cl.add_child(rect)

# ================================================================ 每帧
func _process(delta: float) -> void:
	_t += delta
	# 煤气灯与炉火闪烁
	var base_e := [5.4, 5.8, 4.4, 3.8, 7.0]
	for i in _flicker_lights.size():
		var li := _flicker_lights[i]
		var n := sin(_t * 11.3 + float(i) * 2.1) * 0.5 + sin(_t * 23.7 + float(i)) * 0.3 + sin(_t * 4.1) * 0.2
		li.light_energy = base_e[i] * (1.0 + n * 0.055)
	if _flame_mat != null:
		_flame_mat.set_shader_parameter("intensity", 1.0 + sin(_t * 9.0) * 0.12 + sin(_t * 21.0) * 0.06)

	if _shot == "":
		return
	_shot_frames += 1
	if _shot_frames <= 14:
		print("FRAME ", _shot_frames, " t=", Time.get_ticks_msec())
	if _shot == "all":
		var slot: int = (_shot_frames - 1) / 26
		if slot != _shot_idx and slot < SHOTS.size():
			_shot_idx = slot
			_apply_shot(SHOTS[slot]["n"])
			print("SHOT_SET ", SHOTS[slot]["n"], " frame=", _shot_frames)
		if _shot_idx >= 0 and _shot_frames % 26 == 8:
			var nm: String = SHOTS[_shot_idx]["n"]
			if not _saved.has(nm):
				_saved[nm] = true
				var im := get_viewport().get_texture().get_image()
				im.save_png("/workspace/output/pub_%s.png" % nm)
				print("SHOT_SAVED ", nm)
			if _shot_idx == SHOTS.size() - 1:
				get_tree().quit()
		return
	if _shot_frames == 3:
		_apply_shot(_shot)
	if _shot_frames == 8:
		var img := get_viewport().get_texture().get_image()
		img.save_png("/workspace/output/pub_%s.png" % _shot)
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
	match n:
		"bar":
			cam.global_position = Vector3(1.85, 1.62, -1.15)
			cam.look_at(Vector3(-3.4, 1.15, -3.0), Vector3.UP)
		"fire":
			cam.global_position = Vector3(-1.4, 1.55, -0.2)
			cam.look_at(Vector3(-4.3, 0.75, -1.5), Vector3.UP)
		"room":
			cam.global_position = Vector3(3.2, 1.72, 2.3)
			cam.look_at(Vector3(-2.2, 1.15, -2.2), Vector3.UP)
		"window":
			cam.global_position = Vector3(0.6, 1.60, 2.4)
			cam.look_at(Vector3(4.4, 1.35, 0.9), Vector3.UP)