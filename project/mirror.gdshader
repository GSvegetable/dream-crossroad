shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_back, specular_schlick_ggx;
// 镜面：平面反射（镜像相机渲染到 SubViewport，按屏幕坐标横向翻转采样）+ 旧镜面的锈斑。
// 背景柜那几面镜子不在反射相机能正确还原的平面上（x > -4.0），退化成暗玻璃。

uniform sampler2D refl_tex : source_color, filter_linear, repeat_disable;
uniform sampler2D lightmap : filter_linear, repeat_disable;
uniform sampler2D firemap : filter_linear, repeat_disable;
uniform sampler2D tarnish_tex : source_color, filter_linear_mipmap, repeat_enable;
uniform float lm_k = 0.01;
uniform float lm_log = 6.686;
uniform float fire_k = 0.01;
uniform float fire_log = 6.686;
uniform float refl_strength = 0.9;
uniform float tarnish = 0.55;
uniform vec3 fire_color : source_color = vec3(1.917, 0.805, 0.230);
global uniform float fire_flicker;

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec3 lt = texture(lightmap, UV2).rgb;
	vec3 lm = lm_k * (exp(lt * lm_log) - 1.0);
	float ft = texture(firemap, UV2).r;
	float f = fire_k * (exp(ft * fire_log) - 1.0) * fire_flicker;
	vec3 irr = lm + fire_color * f;
	vec4 tr = texture(tarnish_tex, UV);
	float t = clamp(tarnish * tr.r, 0.0, 0.9);
	vec3 glass = irr * 0.035 * (0.4 + tr.rgb);
	if (wpos.x < -4.0 && refl_strength > 0.001) {
		vec2 suv = vec2(1.0 - SCREEN_UV.x, SCREEN_UV.y);
		vec3 refl = texture(refl_tex, suv).rgb;
		glass = refl * refl_strength * (1.0 - t) + glass * (0.5 + t);
	} else {
		glass = irr * 0.10 * (0.35 + 0.65 * tr.rgb) + vec3(0.010, 0.011, 0.013);
	}
	ALBEDO = vec3(0.0);
	EMISSION = glass;
	ROUGHNESS = 0.08;
	METALLIC = 0.0;
	SPECULAR = 0.35;
}
