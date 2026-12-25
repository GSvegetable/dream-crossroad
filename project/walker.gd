extends CharacterBody3D
## 第一人称走动 + 一条精选巡览路线。
##
## 坐标是 Godot 空间（y 向上）。Blender 的 (x, y, z) 导出到 Godot 后是 (x, z, -y)，
## 所以这里所有位置都跟 blender/bl_scene.py 的常量对得上，改场景时要同步改这里。
##
## 走路要像人：起步有加速度、停下有减速、走路有轻微的上下起伏和侧摆、
## 停下来之后呼吸式地微微浮动。巡览路线在每站之间自然减速，停下停留并慢慢转头。

signal mode_changed(touring: bool)

const EYE := 1.62
const WALK_SPEED := 1.12
const ACCEL := 6.0
const DECEL := 9.0
const RADIUS := 0.28
const STEP_LEN := 0.72
const TOUCH_LOOK_SENS := 0.0032
const MOUSE_LOOK_SENS := 0.0026
const PITCH_MIN := -1.12
const PITCH_MAX := 1.02
const ARRIVE := 0.14
const BRAKE_MARGIN := 0.04
const JOY_RADIUS := 64.0

## 巡览路线。p = 站位 (x, z)，look / look2 = 看向的世界坐标，dwell = 停留秒数。
## 这条线是从门口推进吧台 → 壁炉 → 窗 → 回到门口的闭环。
const TOUR := [
	# 0 · 东南角：推门进来的第一眼，整间屋子 + 亮着的吧台
	{
		"p": Vector2(4.05, 2.60),
		"look": Vector3(-0.60, 1.45, -2.70),
		"dwell": 2.6,
	},
	# 1 · 穿过房间中间
	{
		"p": Vector2(3.00, 1.60),
		"look": Vector3(-1.20, 1.50, -1.60),
		"dwell": 0.0,
	},
	# 2 · 吧台前：酒瓶墙 → 黄铜酒泵
	{
		"p": Vector2(1.70, -0.80),
		"look": Vector3(0.35, 1.62, -3.05),
		"look2": Vector3(1.85, 1.15, -2.72),
		"dwell": 4.8,
	},
	# 3 · 转向壁炉
	{
		"p": Vector2(0.10, -1.50),
		"look": Vector3(-4.10, 0.90, 0.30),
		"dwell": 0.0,
	},
	# 4 · 壁炉前：炉火 → 炉台
	{
		"p": Vector2(-2.30, -0.80),
		"look": Vector3(-4.28, 0.60, 0.30),
		"look2": Vector3(-4.30, 1.45, -0.30),
		"dwell": 5.0,
	},
	# 5 · 窗边：街灯与光柱 → 屋里深处
	{
		"p": Vector2(-3.30, -2.00),
		"look": Vector3(-4.60, 1.80, -2.25),
		"look2": Vector3(-3.55, 1.05, -1.15),
		"dwell": 4.8,
	},
	# 6 · 往回走
	{
		"p": Vector2(-2.00, 0.10),
		"look": Vector3(2.50, 1.30, -1.20),
		"dwell": 0.0,
	},
	# 7 · 房间中央：望向隔断后的雅座
	{
		"p": Vector2(0.50, -0.20),
		"look": Vector3(3.30, 1.20, -1.60),
		"dwell": 2.2,
	},
	# 8 · 绕开主桌
	{
		"p": Vector2(2.80, 0.20),
		"look": Vector3(0.60, 1.45, -2.60),
		"dwell": 0.0,
	},
	# 9 · 东侧，回望整间屋子
	{
		"p": Vector2(4.05, 1.10),
		"look": Vector3(-0.60, 1.50, -2.60),
		"dwell": 0.0,
	},
	# 10 · 回到东南角，闭环
	{
		"p": Vector2(4.05, 2.20),
		"look": Vector3(-0.60, 1.45, -2.70),
		"dwell": 1.4,
	},
]

var camera: Camera3D
var touring := true
var solid_labels: Array[String] = []

var _tour_index := 0
var _tour_state := "move"
var _dwell_t := 0.0
var _yaw := 0.0
var _pitch := 0.0
var _yaw_target := 0.0
var _pitch_target := 0.0
var _bob_phase := 0.0
var _bob_amount := 0.0
var _idle_t := 0.0
var _touch_mode := false
var _look_id := -1
var _move_id := -1
var _move_origin := Vector2.ZERO
var _move_now := Vector2.ZERO
var _move_vec := Vector2.ZERO
var _gravity := 9.8
var _tick := 0


func _ready() -> void:
	# 从路线第一站开始
	var p0: Vector2 = TOUR[0]["p"]
	global_position = Vector3(p0.x, 0.0, p0.y)
	camera = Camera3D.new()
	camera.fov = 55.0
	camera.near = 0.03
	camera.far = 60.0
	camera.keep_aspect = Camera3D.KEEP_WIDTH
	camera.position = Vector3(0.0, EYE, 0.0)
	add_child(camera)
	var shape := CollisionShape3D.new()
	var cap := CapsuleShape3D.new()
	cap.radius = RADIUS
	cap.height = 1.76
	shape.shape = cap
	shape.position = Vector3(0.0, 0.88, 0.0)
	add_child(shape)
	# 从第一站开始，视线的初始朝向直接对上那个看点
	var st: Dictionary = TOUR[0]
	var look: Vector3 = st["look"]
	var d := look - global_position
	_yaw = atan2(-d.x, -d.z)
	_pitch = asin(clampf(d.normalized().y, -1.0, 1.0))
	_yaw_target = _yaw
	_pitch_target = _pitch
	rotation.y = _yaw


func get_camera() -> Camera3D:
	return camera


func joy_origin() -> Vector2:
	return _move_origin


func joy_now() -> Vector2:
	return _move_now


func joy_active() -> bool:
	return _move_id != -1


## 从头再走一遍路线
func restart_tour() -> void:
	_tour_index = 0
	_tour_state = "move"
	var p0: Vector2 = TOUR[0]["p"]
	global_position = Vector3(p0.x, 0.0, p0.y)
	var d := (TOUR[0]["look"] as Vector3) - global_position
	var n := d.normalized()
	_yaw = atan2(-n.x, -n.z)
	_pitch = asin(clampf(n.y, -1.0, 1.0))
	_yaw_target = _yaw
	_pitch_target = _pitch


## 碰撞盒：房间壳 + 主要家具。形状取自 blender/bl_scene.py 的布局常量。
func build_solids() -> StaticBody3D:
	var body := StaticBody3D.new()
	var boxes := [
		{"p": Vector3(-4.70, 1.55, 0.0), "n": "西墙", "s": Vector3(0.20, 3.10, 7.60)},
		{"p": Vector3(4.70, 1.55, 0.0), "n": "东墙", "s": Vector3(0.20, 3.10, 7.60)},
		{"p": Vector3(0.0, 1.55, -3.80), "n": "北墙", "s": Vector3(9.60, 3.10, 0.20)},
		{"p": Vector3(0.0, 1.55, 3.80), "n": "南墙", "s": Vector3(9.60, 3.10, 0.20)},
		{"p": Vector3(0.0, -0.10, 0.0), "n": "地板", "s": Vector3(9.60, 0.20, 7.60)},
		{"p": Vector3(-0.65, 0.53, -2.40), "n": "吧台", "s": Vector3(5.70, 1.06, 0.60)},
		{"p": Vector3(-4.375, 1.55, 0.30), "n": "壁炉", "s": Vector3(0.45, 3.10, 2.00)},
		{"p": Vector3(2.35, 1.06, -2.00), "n": "隔断", "s": Vector3(0.09, 2.12, 2.80)},
		{"p": Vector3(0.95, 0.375, 1.55), "n": "主桌", "s": Vector3(1.90, 0.75, 0.80), "y": 24.0},
		{"p": Vector3(0.649, 0.225, 0.874), "n": "长凳A", "s": Vector3(1.90, 0.45, 0.30), "y": 24.0},
		{"p": Vector3(1.251, 0.225, 2.226), "n": "长凳B", "s": Vector3(1.90, 0.45, 0.30), "y": 24.0},
		{"p": Vector3(-3.25, 0.375, 2.55), "n": "窗边桌", "s": Vector3(1.70, 0.75, 0.80), "y": 90.0},
		{"p": Vector3(-2.51, 0.225, 2.55), "n": "窗凳A", "s": Vector3(1.70, 0.45, 0.30), "y": 90.0},
		{"p": Vector3(-3.99, 0.225, 2.55), "n": "窗凳B", "s": Vector3(1.70, 0.45, 0.30), "y": 90.0},
		{"p": Vector3(3.45, 0.375, -1.60), "n": "隔断桌", "s": Vector3(1.60, 0.75, 0.70), "y": 90.0},
		{"p": Vector3(2.83, 0.45, -1.35), "n": "椅A", "s": Vector3(0.46, 0.90, 0.46), "y": 90.0},
		{"p": Vector3(4.07, 0.45, -1.85), "n": "椅B", "s": Vector3(0.46, 0.90, 0.46), "y": -90.0},
		{"p": Vector3(3.30, 0.45, 1.20), "n": "椅C", "s": Vector3(0.46, 0.90, 0.46), "y": 200.0},
		{"p": Vector3(-4.05, 0.40, -1.55), "n": "桶A", "s": Vector3(0.62, 0.80, 0.62), "y": 17.0},
		{"p": Vector3(-4.05, 0.40, -2.25), "n": "桶B", "s": Vector3(0.62, 0.80, 0.62), "y": 63.0},
		{"p": Vector3(-4.05, 1.20, -1.90), "n": "桶C", "s": Vector3(0.56, 0.80, 0.56), "y": 30.0},
	]
	var labels: Array[String] = []
	for b: Dictionary in boxes:
		var nm := String(b.get("n", "?"))
		labels.append(nm)
		# 每个盒子单独一个 StaticBody，名字就是它的身份，调试时一眼看出撞到了谁
		var one := StaticBody3D.new()
		one.name = nm
		var cs := CollisionShape3D.new()
		var bs := BoxShape3D.new()
		bs.size = b["s"]
		cs.shape = bs
		cs.position = b["p"]
		cs.rotation.y = deg_to_rad(float(b.get("y", 0.0)))
		one.add_child(cs)
		body.add_child(one)
	solid_labels = labels
	return body


func set_tour(on: bool) -> void:
	if on == touring:
		return
	touring = on
	if touring:
		_tour_state = "move"
		# 从离得最近的那一站接上，不瞬移
		var best := 0
		var bestd := 1e9
		for i in TOUR.size():
			var pp: Vector2 = TOUR[i]["p"]
			var d := Vector2(global_position.x - pp.x, global_position.z - pp.y).length()
			if d < bestd:
				bestd = d
				best = i
		_tour_index = best
	# 接管时保持当前视线，不跳
	_yaw_target = _yaw
	_pitch_target = _pitch
	mode_changed.emit(touring)


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventScreenTouch:
		_touch_mode = true
		var t := event as InputEventScreenTouch
		if t.pressed:
			var half := get_viewport().get_visible_rect().size.x * 0.45
			if t.position.x < half and _move_id < 0:
				_move_id = t.index
				_move_origin = t.position
				_move_now = t.position
				_move_vec = Vector2.ZERO
			elif _look_id < 0:
				_look_id = t.index
			break_tour()
		else:
			if t.index == _move_id:
				_move_id = -1
				_move_vec = Vector2.ZERO
			if t.index == _look_id:
				_look_id = -1
	elif event is InputEventScreenDrag:
		var d := event as InputEventScreenDrag
		if d.index == _move_id:
			_move_now = d.position
			var off := _move_now - _move_origin
			if off.length() > JOY_RADIUS:
				off = off.normalized() * JOY_RADIUS
			_move_vec = off / JOY_RADIUS
		elif d.index == _look_id:
			_apply_look(d.relative * TOUCH_LOOK_SENS)
			break_tour()
	elif event is InputEventMouseButton and not _touch_mode:
		var m := event as InputEventMouseButton
		if m.button_index == MOUSE_BUTTON_LEFT:
			if m.pressed:
				# 左半屏按住当摇杆，右半屏按住转头 —— 和触屏一套逻辑
				var half := get_viewport().get_visible_rect().size.x * 0.45
				if m.position.x < half:
					_move_id = -3
					_move_origin = m.position
					_move_now = m.position
					_move_vec = Vector2.ZERO
				else:
					_look_id = -2
			else:
				if _move_id == -3:
					_move_id = -1
					_move_vec = Vector2.ZERO
				if _look_id == -2:
					_look_id = -1
			break_tour()
	elif event is InputEventMouseMotion and not _touch_mode:
		var mm := event as InputEventMouseMotion
		if _move_id == -3:
			_move_now = mm.position
			var off := _move_now - _move_origin
			if off.length() > JOY_RADIUS:
				off = off.normalized() * JOY_RADIUS
			_move_vec = off / JOY_RADIUS
			break_tour()
		elif _look_id == -2:
			_apply_look(mm.relative * MOUSE_LOOK_SENS)


func _apply_look(rel: Vector2) -> void:
	_yaw_target -= rel.x
	_pitch_target = clampf(_pitch_target - rel.y, PITCH_MIN, PITCH_MAX)


func break_tour() -> void:
	if touring:
		set_tour(false)


func _keyboard_vec() -> Vector2:
	var v := Vector2.ZERO
	if Input.is_physical_key_pressed(KEY_W) or Input.is_physical_key_pressed(KEY_UP):
		v.y -= 1.0
	if Input.is_physical_key_pressed(KEY_S) or Input.is_physical_key_pressed(KEY_DOWN):
		v.y += 1.0
	if Input.is_physical_key_pressed(KEY_D) or Input.is_physical_key_pressed(KEY_RIGHT):
		v.x += 1.0
	if Input.is_physical_key_pressed(KEY_A) or Input.is_physical_key_pressed(KEY_LEFT):
		v.x -= 1.0
	return v


func _physics_process(delta: float) -> void:
	var desired := Vector3.ZERO
	if touring:
		desired = _tour_desired(delta)
	else:
		var v := _move_vec
		if v == Vector2.ZERO:
			v = _keyboard_vec()
		if v.length() > 1.0:
			v = v.normalized()
		var fwd := -global_transform.basis.z
		var right := global_transform.basis.x
		desired = (right * v.x + fwd * (-v.y)) * WALK_SPEED

	var flat := Vector3(velocity.x, 0.0, velocity.z)
	var target := Vector3(desired.x, 0.0, desired.z)
	var rate := ACCEL
	if target.length() < flat.length():
		rate = DECEL
	flat = flat.move_toward(target, rate * delta)
	velocity.x = flat.x
	velocity.z = flat.z
	if is_on_floor():
		velocity.y = -0.1
	else:
		velocity.y -= _gravity * delta
	move_and_slide()

	# 走路起伏：按走过的距离算，停下来就归零
	var spd_ratio := clampf(flat.length() / WALK_SPEED, 0.0, 1.2)
	_bob_amount = lerpf(_bob_amount, spd_ratio, 1.0 - pow(0.002, delta))
	_bob_phase += flat.length() * delta * (TAU / STEP_LEN)

	if touring:
		_tour_look(delta)
	else:
		_idle_t += delta

	var smooth := 1.0 - exp(-14.0 * delta)
	_yaw = lerp_angle(_yaw, _yaw_target, smooth)
	_tick += 1
	_pitch = lerpf(_pitch, _pitch_target, smooth)
	rotation.y = _yaw

	# 停下之后的呼吸：极轻微的浮动，站着不动时也有"活着"的感觉
	var breathe := sin(_idle_t * 0.9) * 0.004 * (1.0 - _bob_amount)
	var lateral := sin(_bob_phase * 0.5) * 0.022 * _bob_amount
	var dip := -absf(sin(_bob_phase)) * 0.016 * _bob_amount
	var roll := sin(_bob_phase * 0.5) * 0.009 * _bob_amount
	camera.position = Vector3(lateral, EYE + dip + breathe, 0.0)
	camera.rotation = Vector3(_pitch + breathe * 0.5, 0.0, roll)


## 巡览时想要的速度和看向的方向
func _tour_desired(delta: float) -> Vector3:
	var st: Dictionary = TOUR[_tour_index]
	var p: Vector2 = st["p"]
	var target := Vector3(p.x, 0.0, p.y)
	var to := target - global_position
	to.y = 0.0
	var dist := to.length()
	if _tour_state == "move":
		if dist < ARRIVE:
			_tour_state = "dwell"
			_dwell_t = 0.0
			return Vector3.ZERO
		var dir := to.normalized()
		# 越接近站点越慢，到点前刚好收住，剩下的由"停下"那一下的减速接管
		var brake := sqrt(2.0 * DECEL * maxf(dist - BRAKE_MARGIN, 0.0))
		var spd := minf(WALK_SPEED, brake)
		return dir * spd
	# dwell：站定。停留 0 秒的点是"路过"，立刻走下一站
	_dwell_t += delta
	var dwell_len := float(st.get("dwell", 0.0))
	if _dwell_t >= dwell_len:
		_tour_index = (_tour_index + 1) % TOUR.size()
		_tour_state = "move"
	return Vector3.ZERO


func _tour_look(_delta: float) -> void:
	var st: Dictionary = TOUR[_tour_index]
	var look: Vector3 = st["look"]
	var look2: Vector3 = st.get("look2", st["look"])
	var target := look
	if _tour_state == "dwell":
		var dwell_len := float(st.get("dwell", 0.0))
		var k := 0.0
		if dwell_len > 0.0:
			var raw := clampf((_dwell_t - 0.35) / maxf(dwell_len - 0.35, 0.001), 0.0, 1.0)
			k = raw * raw * (3.0 - 2.0 * raw)
		target = look.lerp(look2, k)
	else:
		# 走路时先看路，但被下一站的东西轻轻牵着
		var p: Vector2 = st["p"]
		var ahead := Vector3(p.x, 1.3, p.y)
		target = ahead.lerp(look, 0.45)
	var d := target - global_position
	var n := d.normalized()
	_yaw_target = atan2(-n.x, -n.z)
	_pitch_target = clampf(asin(clampf(n.y, -1.0, 1.0)), PITCH_MIN, PITCH_MAX)