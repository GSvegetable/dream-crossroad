shader_type spatial;
render_mode unshaded, cull_back;
// 自发光（煤气灯罩、烛火、余烬、街灯、窗外背景）。
// 必须单面：窗外那块巨大的夜空背景板在平面反射相机（站在墙外）看来必须被背面剔除，
// 否则会把整个反射画面挡成全黑。
// 注意火苗/烛火面片都朝屋里，灯罩是闭合球体，所以单面不会丢东西。

uniform vec3 color : source_color = vec3(1.0);
uniform float energy = 1.0;
uniform float flicker = 0.0;
global uniform float fire_flicker;

void fragment() {
	ALBEDO = color * energy * mix(1.0, fire_flicker, flicker);
}
