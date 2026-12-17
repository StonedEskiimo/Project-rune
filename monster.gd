extends Node2D
## One monster on screen. Placeholder art per type until you have sprites.
## Like players, it only shows what the server reports.

const Monsters := preload("res://monsters.gd")

var monster_id := 0
var type := ""
var display_name := ""
var target_position := Vector2.ZERO
var hp_pct := 100
var dead := false

var _def: Dictionary


func setup(mid: int, p_type: String, pos: Vector2) -> void:
	monster_id = mid
	type = p_type
	_def = Monsters.TYPES[type]
	display_name = _def.name
	position = pos
	target_position = pos


func _ready() -> void:
	scale = Vector2(1.6, 1.6)            # monsters in proportion with the bigger world
	var label := Label.new()
	label.text = display_name
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.position = Vector2(-50, 12)
	label.size = Vector2(100, 12)
	label.add_theme_font_size_override("font_size", 7)
	label.add_theme_color_override("font_color", Color("ffd6c2"))
	label.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.85))
	label.add_theme_constant_override("shadow_offset_x", 1)
	label.add_theme_constant_override("shadow_offset_y", 1)
	add_child(label)


func apply_state(pos: Vector2, new_hp_pct: int, is_dead: bool) -> void:
	target_position = pos
	if position.distance_to(pos) > 160.0:
		position = pos
	if new_hp_pct != hp_pct or is_dead != dead:
		hp_pct = new_hp_pct
		dead = is_dead
		visible = not dead
		queue_redraw()


func _process(delta: float) -> void:
	position = position.lerp(target_position, clampf(delta * 12.0, 0.0, 1.0))


func _draw() -> void:
	var c: Color = _def.color
	match type:
		"slime":
			var pts := PackedVector2Array()
			for i in 20:
				var a := TAU * i / 20.0
				pts.append(Vector2(cos(a) * 12.0, sin(a) * 8.0 + 2.0))
			draw_colored_polygon(pts, c)
			draw_circle(Vector2(-4, 0), 2, Color.BLACK)
			draw_circle(Vector2(4, 0), 2, Color.BLACK)
		"wolf":
			draw_rect(Rect2(-14, -6, 24, 12), c)                      # body
			draw_rect(Rect2(8, -12, 10, 10), c.darkened(0.15))         # head
			draw_colored_polygon(PackedVector2Array([
				Vector2(10, -12), Vector2(12, -17), Vector2(14, -12)]), c.darkened(0.3))  # ear
			draw_rect(Rect2(-12, 6, 4, 6), c.darkened(0.3))            # legs
			draw_rect(Rect2(4, 6, 4, 6), c.darkened(0.3))
			draw_circle(Vector2(15, -8), 1.5, Color("ffdd55"))         # eye
		_:
			draw_colored_polygon(PackedVector2Array([
				Vector2(0, -26), Vector2(12, -6), Vector2(14, 12),
				Vector2(6, 6), Vector2(0, 12), Vector2(-6, 6), Vector2(-14, 12), Vector2(-12, -6)]),
				Color(c, 0.85))
			draw_circle(Vector2(-4, -12), 2.5, Color("e8fbff"))
			draw_circle(Vector2(4, -12), 2.5, Color("e8fbff"))
	# Health bar (only once hurt)
	if hp_pct < 100:
		draw_rect(Rect2(-14, -32, 28, 4), Color(0, 0, 0, 0.6))
		draw_rect(Rect2(-14, -32, 28.0 * hp_pct / 100.0, 4), Color("e0433a"))
