shader_type spatial;
render_mode blend_add, unshaded, cull_disabled, depth_draw_never, shadows_disabled;

uniform vec3 tint : source_color = vec3(1.0, 0.64, 0.30);
uniform float strength = 0.12;

void fragment() {
	float facing = clamp(dot(normalize(VIEW), NORMAL), 0.0, 1.0);
	float body = pow(facing, 1.6);
	float fade = pow(clamp(UV.y, 0.0, 1.0), 0.8);
	ALBEDO = tint * strength * body * fade;
	ALPHA = 1.0;
}
