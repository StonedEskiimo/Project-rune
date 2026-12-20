shader_type canvas_item;
render_mode unshaded;

// Draws one chunk of island ground. typemap is a small map of which ground
// each cell is (red channel = ground index / 15), one texel per cell, with a
// one-cell border taken from the neighbouring chunks.
// Instead of hard square cell edges, each pixel picks the ground that "owns"
// most of the area around it (a smooth blend of the 4 nearest cells), nudged
// by a little noise, so borders become soft, slightly wavy pixel-art lines.

uniform sampler2D atlas : filter_nearest;     // art/tiles.png
uniform sampler2D typemap : filter_nearest;   // which ground each cell is (same picture as the sprite's)
uniform vec2 chunk_cell = vec2(0.0);          // the typemap's (0,0) texel, in island cells
uniform vec2 origins[16];                     // each ground's 256x256 block in the atlas (pixels)
uniform float priority[16];                   // which ground wins ties and casts the edge shadow
uniform float wobble = 0.28;                  // how wavy borders are, in cells
uniform float art_px = 16.0;                  // art pixels per cell (edges snap to these)
uniform float edge_shade = 0.78;              // darkening just outside a higher ground's border

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float vnoise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	float a = hash(i);
	float b = hash(i + vec2(1.0, 0.0));
	float c = hash(i + vec2(0.0, 1.0));
	float d = hash(i + vec2(1.0, 1.0));
	return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

int cell_type(ivec2 t) {
	ivec2 sz = textureSize(typemap, 0);
	t = clamp(t, ivec2(0), sz - ivec2(1));
	return int(round(texelFetch(typemap, t, 0).r * 15.0));
}

// Which ground owns this point (q is in typemap cells, cell centres at +0.5).
int ground_at(vec2 q) {
	vec2 g = q - 0.5;
	ivec2 base = ivec2(floor(g));
	vec2 f = fract(g);
	int t[4];
	t[0] = cell_type(base);
	t[1] = cell_type(base + ivec2(1, 0));
	t[2] = cell_type(base + ivec2(0, 1));
	t[3] = cell_type(base + ivec2(1, 1));
	float w[4];
	w[0] = (1.0 - f.x) * (1.0 - f.y);
	w[1] = f.x * (1.0 - f.y);
	w[2] = (1.0 - f.x) * f.y;
	w[3] = f.x * f.y;
	int best = t[0];
	float best_score = -1.0;
	for (int i = 0; i < 4; i++) {
		float s = 0.0;
		for (int j = 0; j < 4; j++) {
			if (t[j] == t[i]) { s += w[j]; }
		}
		s += priority[t[i]] * 0.001;          // ties go to the higher ground
		if (s > best_score) { best_score = s; best = t[i]; }
	}
	return best;
}

vec2 nudge(vec2 world_cell) {
	vec2 n = vec2(vnoise(world_cell * 0.45), vnoise(world_cell * 0.45 + vec2(17.3, 5.1))) - 0.5;
	n += (vec2(vnoise(world_cell * 1.7 + 3.0), vnoise(world_cell * 1.7 + 9.0)) - 0.5) * 0.4;
	return n * 2.0 * wobble;
}

void fragment() {
	vec2 tex_size = vec2(textureSize(typemap, 0));
	vec2 q = UV * tex_size;                               // position in typemap cells
	q = (floor(q * art_px) + 0.5) / art_px;               // snap to the art's pixel grid
	vec2 world_cell = chunk_cell + q;
	vec2 px = mod(floor(world_cell * 32.0), 256.0);      // 32 atlas pixels per cell, 256 per block
	vec4 here = texelFetch(typemap, ivec2(floor(q)), 0);
	if (here.g > 0.5) {                                   // deep inside one ground: no edges nearby
		int t0 = int(round(here.r * 15.0));
		COLOR = vec4(texelFetch(atlas, ivec2(origins[t0] + px), 0).rgb, 1.0);
	} else {
	vec2 qn = q + nudge(world_cell);
	int t = ground_at(qn);

	// a thin shadow line on the lower ground where a higher ground begins
	float d = 1.0 / art_px;
	float shade = 1.0;
	int up = ground_at(qn + vec2(0.0, -d));
	int lf = ground_at(qn + vec2(-d, 0.0));
	int rt = ground_at(qn + vec2(d, 0.0));
	int dn = ground_at(qn + vec2(0.0, d));
	float p = priority[t];
	if (priority[up] > p || priority[lf] > p || priority[rt] > p || priority[dn] > p) {
		shade = edge_shade;
	}

	vec4 col = texelFetch(atlas, ivec2(origins[t] + px), 0);
	COLOR = vec4(col.rgb * shade, 1.0);
	}
}
