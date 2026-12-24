extends Camera3D
## 固定机位：像一张会呼吸的照片。缓慢自动漂移 + 拖动临时环视，松手后回到构图。

@export var base_pos := Vector3(2.55, 1.62, 1.05)
@export var base_target := Vector3(-3.0, 1.05, -2.3)
@export var drift_amount := 0.085
@export var drift_period := 26.0
@export var breathe := 0.012

var _t := 0.0
var _drag := false
var _yaw_off := 0.0
var _pitch_off := 0.0
var _target_yaw := 0.0
var _target_pitch := 0.0
var _frozen := false

func _ready() -> void:
	apply_base()

func apply_base() -> void:
	global_position = base_pos
	look_at(base_target, Vector3.UP)

func freeze() -> void:
	_frozen = true

func _process(delta: float) -> void:
	if _frozen:
		return
	_t += delta
	var drift := sin(_t * TAU / drift_period) * drift_amount
	var drift2 := sin(_t * TAU / (drift_period * 0.61) + 1.3) * drift_amount * 0.45
	# 拖动后缓慢回到构图
	_yaw_off = lerp(_yaw_off, _target_yaw, 1.0 - pow(0.02, delta))
	_pitch_off = lerp(_pitch_off, _target_pitch, 1.0 - pow(0.02, delta))
	if not _drag:
		_target_yaw = lerp(_target_yaw, 0.0, 1.0 - pow(0.35, delta))
		_target_pitch = lerp(_target_pitch, 0.0, 1.0 - pow(0.35, delta))
	var b := Basis(Vector3.UP, _yaw_off + drift)
	var off := b * Vector3(0, 0, 0)
	global_position = base_pos + Vector3(drift2 * 0.5, sin(_t * 0.9) * breathe, drift2 * 0.3)
	look_at(base_target + off + Vector3(0, sin(_t * 0.7) * breathe * 0.6, 0), Vector3.UP)
	rotation.x += _pitch_off

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventScreenTouch:
		_drag = event.pressed
	elif event is InputEventScreenDrag:
		_target_yaw = clampf(_target_yaw - event.relative.x * 0.006, -0.85, 0.85)
		_target_pitch = clampf(_target_pitch - event.relative.y * 0.005, -0.45, 0.45)
	elif event is InputEventMouseButton:
		_drag = event.pressed
	elif event is InputEventMouseMotion and _drag:
		_target_yaw = clampf(_target_yaw - event.relative.x * 0.005, -0.85, 0.85)
		_target_pitch = clampf(_target_pitch - event.relative.y * 0.004, -0.45, 0.45)