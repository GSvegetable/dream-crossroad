class_name Tex
extends RefCounted
## 1888 酒馆内景的程序化贴图集。运行时优先加载已烘焙 PNG，没有才现生成。
## 全部按 1880 年代英国酒馆（public bar）的真实材质逻辑做：裸木地板、桃花心木吧台、
## 灰泥墙、砖砌壁炉、蚀刻玻璃、烟熏煤灰。

static func _baked(path: String) -> Texture2D:
	if ResourceLoader.exists(path):
		var t: Texture2D = load(path)
		if t != null:
			return t
	return null

static func _noise2(seed_val: int, freq: float, octaves: int) -> FastNoiseLite:
	var n := FastNoiseLite.new()
	n.seed = seed_val
	n.frequency = freq
	n.fractal_type = FastNoiseLite.FRACTAL_FBM
	n.fractal_octaves = octaves
	return n

static func _save(img: Image, path: String) -> void:
	img.generate_mipmaps()
	var t := ImageTexture.create_from_image(img)
	t.get_image().save_png(path)

# ============================================================ 木板（地板 / 桌面）
## planks: 横向分几块板；tone: 基色；grain: 木纹强度；gap: 板缝深度；wear: 磨损斑
static func gen_wood(size: int, planks: int, tone: Color, seed_val: int, grain: float, gap: float, wear: float) -> Dictionary:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_val
	var n_grain := _noise2(seed_val + 1, 0.055, 4)
	var n_fine := _noise2(seed_val + 2, 0.42, 3)
	var n_wear := _noise2(seed_val + 3, 0.022, 3)
	var alb := Image.create(size, size, false, Image.FORMAT_RGB8)
	var hgt := Image.create(size, size, false, Image.FORMAT_RGB8)
	var rgh := Image.create(size, size, false, Image.FORMAT_RGB8)
	var plank_tone: Array[float] = []
	var plank_off: Array[float] = []
	for i in planks:
		plank_tone.append(rng.randf_range(0.74, 1.26))
		plank_off.append(rng.randf_range(0, 100.0))
	for y in size:
		var v := float(y) / float(size)
		for x in size:
			var u := float(x) / float(size)
			var pf: float = u * float(planks)
			var pi: int = int(floorf(pf)) % planks
			var fu: float = pf - floorf(pf)
			var gv := v
			# 木纹：沿板长方向拉长
			var g: float = n_grain.get_noise_2d(fu * 2.2 + plank_off[pi], gv * 26.0) * 0.5 + 0.5
			var f: float = n_fine.get_noise_2d(u * 90.0 + plank_off[pi], v * 6.0) * 0.5 + 0.5
			var gr: float = g * grain + f * grain * 0.35
			# 板缝
			var edge: float = minf(fu, 1.0 - fu)
			var seam: float = smoothstep(0.0, 0.022, edge)
			var h: float = 0.55 + gr * 0.30 - (1.0 - seam) * gap
			# 磨损：踩出来的亮斑
			var w: float = n_wear.get_noise_2d(u * 3.0, v * 3.0) * 0.5 + 0.5
			var worn: float = clampf((w - 0.45) * 2.2, 0.0, 1.0) * wear
			var shade: float = plank_tone[pi] * (0.86 + gr * 0.30)
			var c := Color(tone.r * shade, tone.g * shade, tone.b * shade)
			c = c.lerp(c * 1.22 + Color(0.02, 0.015, 0.008), worn)
			c = c.darkened((1.0 - seam) * 0.72)
			alb.set_pixel(x, y, c)
			hgt.set_pixel(x, y, Color(h, h, h))
			var r: float = lerpf(0.92, 0.42, worn) - (1.0 - seam) * 0.06
			rgh.set_pixel(x, y, Color(r, r, r))
	return {"albedo": alb, "height": hgt, "rough": rgh}

# ============================================================ 灰泥墙（起皮、裂纹、烟熏）
static func gen_plaster(size: int, tone: Color, seed_val: int) -> Dictionary:
	var n_base := _noise2(seed_val + 1, 0.05, 4)
	var n_stain := _noise2(seed_val + 2, 0.012, 3)
	var n_crack := _noise2(seed_val + 3, 0.018, 2)
	var alb := Image.create(size, size, false, Image.FORMAT_RGB8)
	var hgt := Image.create(size, size, false, Image.FORMAT_RGB8)
	var rgh := Image.create(size, size, false, Image.FORMAT_RGB8)
	for y in size:
		var v := float(y) / float(size)
		for x in size:
			var u := float(x) / float(size)
			var b: float = n_base.get_noise_2d(u * 9.0, v * 9.0) * 0.5 + 0.5
			var s: float = n_stain.get_noise_2d(u * 2.6, v * 2.6) * 0.5 + 0.5
			var cr: float = absf(n_crack.get_noise_2d(u * 4.0, v * 4.0))
			var crack: float = 1.0 - smoothstep(0.0, 0.018, cr)
			var stain: float = clampf((s - 0.42) * 1.9, 0.0, 1.0)
			var c := tone * (0.82 + b * 0.36)
			c = c.lerp(tone * Color(0.42, 0.36, 0.30), stain * 0.55)
			c = c.darkened(crack * 0.62)
			alb.set_pixel(x, y, c)
			var h := 0.6 + b * 0.12 - crack * 0.45 - stain * 0.05
			hgt.set_pixel(x, y, Color(h, h, h))
			var r := 0.90 - stain * 0.12
			rgh.set_pixel(x, y, Color(r, r, r))
	return {"albedo": alb, "height": hgt, "rough": rgh}

# ============================================================ 砖（壁炉）
static func gen_brick(size: int, seed_val: int, soot: float) -> Dictionary:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_val
	var n_grain := _noise2(seed_val + 5, 0.35, 4)
	var n_soot := _noise2(seed_val + 6, 0.02, 3)
	var alb := Image.create(size, size, false, Image.FORMAT_RGB8)
	var hgt := Image.create(size, size, false, Image.FORMAT_RGB8)
	var rgh := Image.create(size, size, false, Image.FORMAT_RGB8)
	var rows := 14
	var cols := 5
	var base := Color(0.30, 0.145, 0.105)
	for y in size:
		var v := float(y) / float(size)
		var row: int = int(floorf(v * float(rows)))
		var fv: float = v * float(rows) - float(row)
		var offset := 0.5 if row % 2 == 1 else 0.0
		for x in size:
			var u := float(x) / float(size)
			var cu := u * float(cols) + offset
			var col: int = int(floorf(cu)) % cols
			var fu: float = cu - floorf(cu)
			var mortar_v: float = smoothstep(0.0, 0.055, minf(fv, 1.0 - fv))
			var mortar_u: float = smoothstep(0.0, 0.030, minf(fu, 1.0 - fu))
			var solid: float = mortar_v * mortar_u
			var tint: float = 0.74 + 0.5 * (float((col * 7 + row * 13) % 11) / 11.0)
			var gr: float = n_grain.get_noise_2d(u * 60.0, v * 60.0) * 0.5 + 0.5
			var c := base * tint * (0.74 + gr * 0.5)
			var mc := Color(0.30, 0.28, 0.25) * (0.8 + gr * 0.3)
			c = c.lerp(mc, 1.0 - solid)
			var so: float = clampf((n_soot.get_noise_2d(u * 2.2, v * 2.2) * 0.5 + 0.5 - 0.35) * 1.6, 0.0, 1.0) * soot
			c = c.lerp(Color(0.035, 0.032, 0.030), so * 0.75)
			alb.set_pixel(x, y, c)
			var h: float = 0.42 + solid * 0.45 + gr * 0.06
			hgt.set_pixel(x, y, Color(h, h, h))
			var r: float = lerpf(0.95, 0.70, solid) - so * 0.1
			rgh.set_pixel(x, y, Color(r, r, r))
	return {"albedo": alb, "height": hgt, "rough": rgh}

# ============================================================ 蚀刻玻璃（酒馆门／窗的标准做法）
## 酸蚀 + 金字：既透光，又从外面看不见里面
static func gen_etched_glass(size: int) -> Image:
	var img := Image.create(size, size, false, Image.FORMAT_RGBA8)
	var n := _noise2(31, 0.35, 3)
	var n2 := _noise2(77, 0.04, 2)
	for y in size:
		for x in size:
			var u := float(x) / float(size)
			var v := float(y) / float(size)
			var dirt: float = n.get_noise_2d(u * 26.0, v * 26.0) * 0.5 + 0.5
			var grime: float = n2.get_noise_2d(u * 3.0, v * 3.0) * 0.5 + 0.5
			var a: float = 0.20 + dirt * 0.22 + grime * 0.14
			# 金色描边装饰线（蚀刻金箔）
			var bx: float = absf(fmod(u * 3.0, 1.0) - 0.5)
			var by: float = absf(fmod(v * 2.0, 1.0) - 0.5)
			var line: float = 1.0 - smoothstep(0.0, 0.035, minf(bx, by))
			var gold := Color(0.62, 0.48, 0.18)
			var c := Color(0.70, 0.74, 0.72).lerp(Color(0.34, 0.36, 0.34), grime)
			c = c.lerp(gold, line * 0.75)
			a = a + line * 0.42
			img.set_pixel(x, y, Color(c.r, c.g, c.b, clampf(a, 0.0, 1.0)))
	return img

# ============================================================ 其它小图
static func gen_sawdust(size: int, seed_val: int) -> Dictionary:
	var n := _noise2(seed_val, 0.12, 4)
	var nf := _noise2(seed_val + 9, 0.6, 3)
	var alb := Image.create(size, size, false, Image.FORMAT_RGB8)
	var hgt := Image.create(size, size, false, Image.FORMAT_RGB8)
	for y in size:
		for x in size:
			var u := float(x) / float(size)
			var v := float(y) / float(size)
			var a: float = n.get_noise_2d(u * 30.0, v * 30.0) * 0.5 + 0.5
			var b: float = nf.get_noise_2d(u * 110.0, v * 110.0) * 0.5 + 0.5
			var c := Color(0.40, 0.31, 0.19) * (0.62 + a * 0.5 + b * 0.22)
			alb.set_pixel(x, y, c)
			hgt.set_pixel(x, y, Color(b, b, b))
	return {"albedo": alb, "height": hgt}

static func gen_paper(size: int, seed_val: int) -> Dictionary:
	var n := _noise2(seed_val, 0.25, 3)
	var n2 := _noise2(seed_val + 3, 0.03, 2)
	var alb := Image.create(size, size, false, Image.FORMAT_RGB8)
	for y in size:
		var v := float(y) / float(size)
		for x in size:
			var u := float(x) / float(size)
			var a: float = n.get_noise_2d(u * 24.0, v * 24.0) * 0.5 + 0.5
			var b: float = n2.get_noise_2d(u * 4.0, v * 4.0) * 0.5 + 0.5
			var c := Color(0.52, 0.47, 0.38) * (0.66 + a * 0.30 + b * 0.22)
			alb.set_pixel(x, y, c)
	return {"albedo": alb}

static func gen_coal(size: int, seed_val: int) -> Dictionary:
	var n := _noise2(seed_val, 0.18, 4)
	var alb := Image.create(size, size, false, Image.FORMAT_RGB8)
	var hgt := Image.create(size, size, false, Image.FORMAT_RGB8)
	for y in size:
		for x in size:
			var u := float(x) / float(size)
			var v := float(y) / float(size)
			var a: float = n.get_noise_2d(u * 40.0, v * 40.0) * 0.5 + 0.5
			var b: float = n.get_noise_2d(u * 9.0, v * 9.0) * 0.5 + 0.5
			var c := Color(0.045, 0.042, 0.044) * (0.5 + a * 1.5 + b * 0.8)
			alb.set_pixel(x, y, c)
			hgt.set_pixel(x, y, Color(a, a, a))
	return {"albedo": alb, "height": hgt}

static func gen_brass(size: int, seed_val: int) -> Dictionary:
	var n := _noise2(seed_val, 0.5, 3)
	var alb := Image.create(size, size, false, Image.FORMAT_RGB8)
	var rgh := Image.create(size, size, false, Image.FORMAT_RGB8)
	for y in size:
		for x in size:
			var u := float(x) / float(size)
			var v := float(y) / float(size)
			var a: float = n.get_noise_2d(u * 70.0, v * 4.0) * 0.5 + 0.5
			var c := Color(0.62, 0.47, 0.20) * (0.72 + a * 0.5)
			alb.set_pixel(x, y, c)
			var r := 0.18 + a * 0.32
			rgh.set_pixel(x, y, Color(r, r, r))
	return {"albedo": alb, "rough": rgh}

static func gen_mirror(size: int, seed_val: int) -> Dictionary:
	# 老镜子：镀银斑驳，发暗
	var n := _noise2(seed_val, 0.08, 4)
	var nf := _noise2(seed_val + 2, 0.7, 2)
	var alb := Image.create(size, size, false, Image.FORMAT_RGB8)
	var rgh := Image.create(size, size, false, Image.FORMAT_RGB8)
	for y in size:
		for x in size:
			var u := float(x) / float(size)
			var v := float(y) / float(size)
			var sp: float = n.get_noise_2d(u * 7.0, v * 7.0) * 0.5 + 0.5
			var f: float = nf.get_noise_2d(u * 90.0, v * 90.0) * 0.5 + 0.5
			var tarnish: float = clampf((sp - 0.4) * 1.8, 0.0, 1.0)
			var c := Color(0.30, 0.31, 0.30).lerp(Color(0.16, 0.14, 0.12), tarnish * 0.8)
			c = c.lerp(c * 1.3, f * 0.3)
			alb.set_pixel(x, y, c)
			var r := lerpf(0.06, 0.42, tarnish) + f * 0.1
			rgh.set_pixel(x, y, Color(r, r, r))
	return {"albedo": alb, "rough": rgh}

static func normal_from_height(h: Image, strength: float) -> Image:
	var w := h.get_width()
	var hh := h.get_height()
	var out := Image.create(w, hh, false, Image.FORMAT_RGB8)
	for y in hh:
		for x in w:
			var l := h.get_pixel(clampi(x - 1, 0, w - 1), y).r
			var r := h.get_pixel(clampi(x + 1, 0, w - 1), y).r
			var d := h.get_pixel(x, clampi(y - 1, 0, hh - 1)).r
			var u := h.get_pixel(x, clampi(y + 1, 0, hh - 1)).r
			var n := Vector3((l - r) * strength, (d - u) * strength, 1.0).normalized()
			out.set_pixel(x, y, Color(n.x * 0.5 + 0.5, n.y * 0.5 + 0.5, n.z * 0.5 + 0.5))
	return out