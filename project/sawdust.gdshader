shader_type spatial;
render_mode cull_disabled, diffuse_burley;

uniform sampler2D grain : source_color, filter_linear_mipmap;
uniform vec3 tint : source_color = vec3(0.42, 0.33, 0.20);
uniform vec2 tiling = vec2(9.0, 6.0);
uniform float edge0 = 0.50;
uniform float edge1 = 0.98;

varying vec2 v_local;

void vertex() {
	v_local = UV;
}

void fragment() {
	vec3 c = texture(grain, UV * tiling).rgb * tint * 2.3;
	float d = length(v_local - vec2(0.5)) * 2.0;
	float a = 1.0 - smoothstep(edge0, edge1, d);
	ALBEDO = c;
	ALPHA = a * 0.95;
	ROUGHNESS = 1.0;
	SPECULAR = 0.1;
}
