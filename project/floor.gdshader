shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_back, diffuse_lambert, specular_schlick_ggx;
// 地板：烘焙光照 + 按世界坐标铺开的锯末（public bar 地上撒锯末的老规矩）。

uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D rough_tex : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D lightmap : filter_linear, repeat_disable;
uniform sampler2D firemap : filter_linear, repeat_disable;
uniform sampler2D sawdust_tex : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D sawdust_mask : filter_linear_mipmap, repeat_disable;
uniform vec2 room_min = vec2(-4.6, -3.7);
uniform vec2 room_size = vec2(9.2, 7.4);
uniform float lm_k = 0.01;
uniform float lm_log = 6.686;
uniform float fire_k = 0.01;
uniform float fire_log = 6.686;
uniform float spec_occ = 1.6;
uniform float detail = 0.6;
uniform vec4 lp0 = vec4(0.0);
uniform vec4 lp1 = vec4(0.0);
uniform vec4 lp2 = vec4(0.0);
uniform vec4 lp3 = vec4(0.0);
uniform vec4 lp4 = vec4(0.0);
uniform vec4 lp5 = vec4(0.0);
uniform vec3 fire_color : source_color = vec3(1.917, 0.805, 0.230);
global uniform float fire_flicker;

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

vec3 lcontrib(vec4 lp, vec3 wp) {
	vec3 d = lp.xyz - wp;
	float d2 = max(dot(d, d), 0.05);
	return d * (lp.w / (d2 * sqrt(d2)));
}

void fragment() {
	vec2 wuv = (wpos.xz - room_min) / room_size;
	float m = texture(sawdust_mask, wuv).r;
	vec4 sd = texture(sawdust_tex, UV * 5.0);
	float k = m * sd.a * 0.85;
	vec3 alb = mix(texture(albedo_tex, UV).rgb, sd.rgb, k);
	float rgh = clamp(mix(texture(rough_tex, UV).r, 0.96, k), 0.05, 1.0);
	vec3 lt = texture(lightmap, UV2).rgb;
	vec3 lm = lm_k * (exp(lt * lm_log) - 1.0);
	float ft = texture(firemap, UV2).r;
	float f = fire_k * (exp(ft * fire_log) - 1.0) * fire_flicker;
	vec3 irr = lm + fire_color * f;

	vec3 nraw = texture(normal_tex, UV).rgb;
	vec3 nts = nraw * 2.0 - 1.0;
	vec3 np = normalize(TANGENT * nts.x + BINORMAL * nts.y + NORMAL * nts.z);
	if (detail > 0.0) {
		vec3 acc = lcontrib(lp0, wpos) + lcontrib(lp1, wpos) + lcontrib(lp2, wpos)
				+ lcontrib(lp3, wpos) + lcontrib(lp4, wpos) + lcontrib(lp5, wpos);
		float ldl = length(acc);
		if (ldl > 1e-5) {
			vec3 ld = normalize((VIEW_MATRIX * vec4(acc, 0.0)).xyz);
			float g = dot(NORMAL, ld);
			float facing = smoothstep(-0.15, 0.35, g);
			float p = clamp(dot(np, ld), 0.0, 1.0);
			float ratio = clamp(p / max(g, 0.25), 0.35, 1.8);
			irr *= mix(1.0, ratio, detail * facing * (1.0 - 0.6 * k));
		}
	}

	float lum = dot(irr, vec3(0.3, 0.5, 0.2));
	ALBEDO = vec3(0.0);
	EMISSION = alb * irr;
	ROUGHNESS = rgh;
	METALLIC = 0.0;
	SPECULAR = 0.5 * clamp(lum * spec_occ, 0.03, 1.0);
	NORMAL_MAP = nraw;
	NORMAL_MAP_DEPTH = 1.0 * (1.0 - 0.7 * k);
}
