extends SceneTree
## 烘焙全部程序化贴图成 PNG。运行：godot --headless --path <proj> --script res://bake.gd

func _init() -> void:
	var dir := ProjectSettings.globalize_path("res://textures")
	DirAccess.make_dir_recursive_absolute(dir)

	# 地板：裸木板（public bar 常见做法）
	var floor_w := Tex.gen_wood(512, 7, Color(0.30, 0.185, 0.105), 11, 0.9, 0.55, 0.85)
	Tex._save(floor_w["albedo"], dir + "/floor_wood.png")
	Tex._save(Tex.normal_from_height(floor_w["height"], 2.2), dir + "/floor_wood_n.png")
	Tex._save(floor_w["rough"], dir + "/floor_wood_r.png")

	# 吧台 / 家具：桃花心木
	var mahog := Tex.gen_wood(512, 3, Color(0.22, 0.098, 0.055), 23, 1.0, 0.35, 0.30)
	Tex._save(mahog["albedo"], dir + "/mahogany.png")
	Tex._save(Tex.normal_from_height(mahog["height"], 1.3), dir + "/mahogany_n.png")
	Tex._save(mahog["rough"], dir + "/mahogany_r.png")

	# 墙板（竖条木板）
	var panel := Tex.gen_wood(512, 5, Color(0.175, 0.105, 0.062), 37, 0.85, 0.40, 0.22)
	Tex._save(panel["albedo"], dir + "/panel_wood.png")
	Tex._save(Tex.normal_from_height(panel["height"], 1.8), dir + "/panel_wood_n.png")
	Tex._save(panel["rough"], dir + "/panel_wood_r.png")

	# 灰泥墙
	var pl := Tex.gen_plaster(512, Color(0.40, 0.345, 0.275), 53)
	Tex._save(pl["albedo"], dir + "/plaster.png")
	Tex._save(Tex.normal_from_height(pl["height"], 1.6), dir + "/plaster_n.png")
	Tex._save(pl["rough"], dir + "/plaster_r.png")

	# 砖（壁炉）
	var br := Tex.gen_brick(512, 67, 0.85)
	Tex._save(br["albedo"], dir + "/brick.png")
	Tex._save(Tex.normal_from_height(br["height"], 2.6), dir + "/brick_n.png")
	Tex._save(br["rough"], dir + "/brick_r.png")

	# 锯末
	var sd := Tex.gen_sawdust(256, 71)
	Tex._save(sd["albedo"], dir + "/sawdust.png")
	Tex._save(Tex.normal_from_height(sd["height"], 1.4), dir + "/sawdust_n.png")

	# 煤
	var co := Tex.gen_coal(256, 83)
	Tex._save(co["albedo"], dir + "/coal.png")
	Tex._save(Tex.normal_from_height(co["height"], 2.0), dir + "/coal_n.png")

	# 黄铜
	var brs := Tex.gen_brass(256, 89)
	Tex._save(brs["albedo"], dir + "/brass.png")
	Tex._save(brs["rough"], dir + "/brass_r.png")

	# 老镜子
	var mi := Tex.gen_mirror(256, 97)
	Tex._save(mi["albedo"], dir + "/mirror.png")
	Tex._save(mi["rough"], dir + "/mirror_r.png")

	# 报纸 / 告示
	var pp := Tex.gen_paper(256, 101)
	Tex._save(pp["albedo"], dir + "/paper.png")

	# 蚀刻玻璃
	Tex._save(Tex.gen_etched_glass(512), dir + "/etched_glass.png")

	print("BAKE_DONE ", dir)
	quit()