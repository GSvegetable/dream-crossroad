shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_back, diffuse_lambert, specular_schlick_ggx;
// 烘焙光照材质。
// 漫反射全部来自 Cycles 路径追踪烘焙的光照贴图（对数编码：L = K * (exp(t * LOGR) - 1)），
// 实时灯只贡献高光（ALBEDO 在非金属时置 0），并用光照贴图亮度压低暗部的高光。
// 法线贴图的漫反射细节：按 1/d² 估一个「主导光方向」，把扰动法线与几何法线的受光比乘回光照贴图。

uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D rough_tex : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D lightmap : filter_linear, repeat_disable;
uniform sampler2D firemap : filter_linear, repeat_disable;
uniform vec3 tint : source_color = vec3(1.0);
uniform float rough_mul = 1.0;
uniform float rough_add = 0.0;
uniform float metallic = 0.0;
uniform float specular = 0.5;
uniform float normal_scale = 1.0;
uniform float lm_k = 0.01;
uniform float lm_log = 6.686;
uniform float fire_k = 0.01;
uniform float fire_log = 6.686;
uniform float emit_mul = 1.0;
uniform float spec_occ = 1.6;
uniform float rim = 0.0;
uniform float detail = 0.6;
uniform vec4 lp0 = vec4(0.0);
uniform vec4 lp1 = vec4(0.0);
uniform vec4 lp2 = vec4(0.0);
uniform vec4 lp3 = vec4(0.0);
uniform vec4 lp4 = vec4(0.0);
uniform vec4 lp5 = vec4(0.0);
uniform vec3 fire_color : source_color = vec3(1.917, 0.805, 0.230);
global uniform float fire_flicker;

varying vec3 v_wpos;

void vertex() {
	v_wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

vec3 lcontrib(vec4 lp, vec3 wp) {
	vec3 d = lp.xyz - wp;
	float d2 = max(dot(d, d), 0.05);
	return d * (lp.w / (d2 * sqrt(d2)));
}

void fragment() {
	vec3 alb = texture(albedo_tex, UV).rgb * tint;
	float rgh = clamp(texture(rough_tex, UV).r * rough_mul + rough_add, 0.03, 1.0);
	vec3 lt = texture(lightmap, UV2).rgb;
	vec3 lm = lm_k * (exp(lt * lm_log) - 1.0);
	float ft = texture(firemap, UV2).r;
	float f = fire_k * (exp(ft * fire_log) - 1.0) * fire_flicker;
	vec3 irr = lm + fire_color * f;

	vec3 nraw = texture(normal_tex, UV).rgb;
	vec3 nts = nraw * 2.0 - 1.0;
	nts.xy *= normal_scale;
	vec3 np = normalize(TANGENT * nts.x + BINORMAL * nts.y + NORMAL * nts.z);
	if (detail > 0.0) {
		vec3 acc = lcontrib(lp0, v_wpos) + lcontrib(lp1, v_wpos) + lcontrib(lp2, v_wpos)
				+ lcontrib(lp3, v_wpos) + lcontrib(lp4, v_wpos) + lcontrib(lp5, v_wpos);
		float ldl = length(acc);
		if (ldl > 1e-5) {
			vec3 ld = normalize((VIEW_MATRIX * vec4(acc, 0.0)).xyz);
			float g = dot(NORMAL, ld);
			// 背光面只有间接光，别拿主导方向去调制它
			float facing = smoothstep(-0.15, 0.35, g);
			float p = clamp(dot(np, ld), 0.0, 1.0);
			float ratio = clamp(p / max(g, 0.25), 0.35, 1.8);
			irr *= mix(1.0, ratio, detail * facing);
		}
	}

	float lum = dot(irr, vec3(0.3, 0.5, 0.2));
	ALBEDO = alb * metallic;
	vec3 em = alb * irr * emit_mul;
	if (rim > 0.0) {
		float fr = pow(1.0 - clamp(dot(np, VIEW), 0.0, 1.0), 3.0);
		em *= 1.0 + rim * fr;
	}
	EMISSION = em;
	ROUGHNESS = rgh;
	METALLIC = metallic;
	SPECULAR = specular * clamp(lum * spec_occ, 0.03, 1.0);
	NORMAL_MAP = nraw;
	NORMAL_MAP_DEPTH = normal_scale;
}
