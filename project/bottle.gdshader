shader_type spatial;
render_mode depth_draw_opaque, cull_back, specular_schlick_ggx;
// 酒瓶：里面是深色酒液，外面是玻璃。
// 菲涅尔边缘把灯拉成一条高光边；背光时酒液透出一点颜色；玻璃面本身有锐利高光。

uniform sampler2D lightmap : filter_linear, repeat_disable;
uniform sampler2D firemap : filter_linear, repeat_disable;
uniform vec3 liquid : source_color = vec3(0.09, 0.045, 0.02);
uniform vec3 glass_tint : source_color = vec3(0.62, 0.70, 0.58);
uniform float lm_k = 0.01;
uniform float lm_log = 6.686;
uniform float fire_k = 0.01;
uniform float fire_log = 6.686;
uniform float rim_strength = 1.0;
uniform float liquid_gain = 1.0;
uniform vec3 fire_color : source_color = vec3(1.917, 0.805, 0.230);
uniform sampler2D pano_tex : source_color, filter_linear_mipmap, repeat_enable;
uniform float pano_strength = 0.55;
global uniform float fire_flicker;

// 等距柱状全景采样（u 常数由 calib_pano.py 标定）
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

	vec3 n = normalize(NORMAL);
	vec3 v = normalize(VIEW);
	float ndv = clamp(dot(n, v), 0.0, 1.0);
	float fres = pow(1.0 - ndv, 3.2);
	float back = clamp(-dot(n, v), 0.0, 1.0);

	// 酒液：暗、带吸收，背后的光穿过一点点
	// 玻璃面把屋里反下来：按菲涅尔加权，越 glancing 越强
	vec3 r = reflect(-v, n);
	vec3 env = pano_lookup(pano_tex, r);

	ALBEDO = liquid;
	EMISSION = liquid * irr * liquid_gain * (0.10 + 0.34 * back)
			+ glass_tint * irr * fres * 0.75 * rim_strength
			+ env * glass_tint * fres * pano_strength;
	ROUGHNESS = 0.045;
	SPECULAR = 0.9;
	METALLIC = 0.0;
}