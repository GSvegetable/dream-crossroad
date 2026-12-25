shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_back, specular_schlick_ggx;
// 镜面：平面反射（镜像相机渲染到 SubViewport，按屏幕坐标横向翻转采样）+ 旧镜面的锈斑。
// 背景柜那几面镜子不在反射相机能正确还原的平面上（x > -4.0），退化成暗玻璃。

uniform sampler2D refl_tex : source_color, filter_linear, repeat_disable;
uniform sampler2D pano_tex : source_color, filter_linear_mipmap, repeat_enable;
uniform float pano_strength = 0.85;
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

// 等距柱状全景采样：dir 是世界空间方向
// u 的 +0.75 是标定出来的：calib_pano.py 用 6 个彩色标记球反解了
// Blender 全景图与 Godot 世界方向的确切对应关系（见 README）。
vec3 pano_lookup(sampler2D tex, vec3 dir) {
	float u = fract(atan(dir.z, dir.x) * 0.15915494 + 0.75);
	float v = acos(clamp(dir.y, -1.0, 1.0)) * 0.31830989;
	return texture(tex, vec2(u, v)).rgb;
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
		// 背景柜那几面镜子：采样室内全景当反射，比暗玻璃真实得多
		vec3 n = normalize(NORMAL);
		vec3 vdir = normalize(VIEW);
		vec3 r = reflect(-vdir, n);
		vec3 env = pano_lookup(pano_tex, r);
		float fres = pow(1.0 - clamp(dot(n, vdir), 0.0, 1.0), 3.0);
		glass = env * pano_strength * (1.0 - t) * (0.25 + 0.75 * fres)
				+ irr * 0.05 * (0.35 + 0.65 * tr.rgb) + vec3(0.008, 0.009, 0.011);
	}
	ALBEDO = vec3(0.0);
	EMISSION = glass;
	ROUGHNESS = 0.08;
	METALLIC = 0.0;
	SPECULAR = 0.35;
}
