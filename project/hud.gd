extends CanvasLayer
## 触控 HUD：左手虚拟摇杆（按哪儿摇杆就出现在哪儿）+ 右手拖动转头 + 巡览/自由切换。
## 桌面端用 WASD 走、鼠标拖动转头，按钮同样可用。

var walker: CharacterBody3D

var _joy: Control
var _hint: Label
var _btn: Button
var _btn2: Button
var _hint_t := 0.0
var _font: Font


func _ready() -> void:
	layer = 10
	# Godot 自带字体没有中文字形，HUD 单独用一个切好的中文子集（9.5 KB）
	if ResourceLoader.exists("res://fonts/hud_cjk.woff2"):
		_font = load("res://fonts/hud_cjk.woff2") as Font
	_joy = Control.new()
	_joy.set_anchors_preset(Control.PRESET_FULL_RECT)
	_joy.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_joy.draw.connect(_draw_joy)
	add_child(_joy)

	_hint = Label.new()
	_hint.text = "左手按住拖动走路 · 右手拖动转头"
	_hint.add_theme_font_size_override("font_size", 15)
	_hint.add_theme_color_override("font_color", Color(0.92, 0.86, 0.74, 0.85))
	_hint.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.75))
	_hint.add_theme_constant_override("outline_size", 4)
	_hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_hint.set_anchors_preset(Control.PRESET_TOP_WIDE)
	_hint.offset_top = 18.0
	_hint.offset_bottom = 44.0
	_hint.offset_right = -116.0
	if _font != null:
		_hint.add_theme_font_override("font", _font)
	_hint.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_hint)

	_btn = _make_button("巡览中")
	_btn.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	_btn.offset_left = -112.0
	_btn.offset_right = -14.0
	_btn.offset_top = 14.0
	_btn.offset_bottom = 52.0
	_btn.pressed.connect(_toggle_tour)
	add_child(_btn)

	_btn2 = _make_button("从头走")
	_btn2.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT)
	_btn2.offset_left = -112.0
	_btn2.offset_right = -14.0
	_btn2.offset_top = -58.0
	_btn2.offset_bottom = -16.0
	_btn2.pressed.connect(_restart)
	add_child(_btn2)


func _make_button(txt: String) -> Button:
	var b := Button.new()
	b.text = txt
	b.focus_mode = Control.FOCUS_NONE
	b.add_theme_font_size_override("font_size", 15)
	if _font != null:
		b.add_theme_font_override("font", _font)
	b.add_theme_color_override("font_color", Color(0.94, 0.88, 0.76, 0.92))
	b.add_theme_color_override("font_hover_color", Color(1.0, 0.92, 0.76, 1.0))
	b.add_theme_color_override("font_pressed_color", Color(1.0, 0.88, 0.66, 1.0))
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.05, 0.04, 0.035, 0.55)
	sb.border_color = Color(0.78, 0.60, 0.32, 0.55)
	sb.set_border_width_all(1)
	sb.set_corner_radius_all(3)
	sb.content_margin_left = 10.0
	sb.content_margin_right = 10.0
	sb.content_margin_top = 6.0
	sb.content_margin_bottom = 6.0
	b.add_theme_stylebox_override("normal", sb)
	var sb2 := sb.duplicate() as StyleBoxFlat
	sb2.bg_color = Color(0.12, 0.09, 0.05, 0.75)
	b.add_theme_stylebox_override("hover", sb2)
	b.add_theme_stylebox_override("pressed", sb2)
	b.add_theme_stylebox_override("focus", StyleBoxEmpty.new())
	return b


func _toggle_tour() -> void:
	if walker == null:
		return
	if walker.get("touring"):
		walker.call("set_tour", false)
	else:
		walker.call("set_tour", true)


func _restart() -> void:
	if walker == null:
		return
	walker.call("set_tour", false)
	walker.call("set_tour", true)
	walker.call("restart_tour")


func _process(delta: float) -> void:
	if _hint == null:
		return
	_hint_t += delta
	if _hint_t > 7.0:
		var a := clampf(1.0 - (_hint_t - 7.0) / 1.5, 0.0, 1.0)
		_hint.modulate.a = a
	if walker != null and _btn != null:
		var touring: bool = walker.get("touring")
		var want := "巡览中" if touring else "自由走动"
		if _btn.text != want:
			_btn.text = want
	_joy.queue_redraw()


func _draw_joy() -> void:
	if walker == null:
		return
	if not walker.call("joy_active"):
		return
	var o: Vector2 = walker.call("joy_origin")
	var n: Vector2 = walker.call("joy_now")
	var d := n - o
	if d.length() > 64.0:
		d = d.normalized() * 64.0
	var warm := Color(0.98, 0.84, 0.58)
	_joy.draw_arc(o, 64.0, 0.0, TAU, 48, Color(warm.r, warm.g, warm.b, 0.22), 2.0, true)
	_joy.draw_circle(o + d, 22.0, Color(warm.r, warm.g, warm.b, 0.16))
	_joy.draw_arc(o + d, 22.0, 0.0, TAU, 32, Color(warm.r, warm.g, warm.b, 0.55), 2.0, true)