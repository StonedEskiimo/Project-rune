extends Node2D
## One player on screen. Placeholder art (a robe and a hood) until you
## have real sprites. This node never decides where it is or how much
## health it has; it just shows what the server last reported.

var peer_id := 0
var player_name := ""
var target_position := Vector2.ZERO
var hp := 100
var mana := 100
var dead := false

var _color := Color.WHITE
var _bubble: Label
var _bubble_timer: Timer


func setup(id: int, p_name: String, pos: Vector2) -> void:
	peer_id = id
	player_name = p_name
	position = pos
	target_position = pos
	# Same name -> same robe color, on every screen.
	var rng := RandomNumberGenerator.new()
	rng.seed = hash(p_name)
	_color = Color.from_hsv(rng.randf(), 0.5, 0.75)


func _ready() -> void:
	var name_label := Label.new()
	name_label.text = player_name
	name_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	name_label.position = Vector2(-60, 12)
	name_label.size = Vector2(120, 20)
	name_label.add_theme_font_size_override("font_size", 12)
	name_label.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.85))
	name_label.add_theme_constant_override("shadow_offset_x", 1)
	name_label.add_theme_constant_override("shadow_offset_y", 1)
	add_child(name_label)

	var style := StyleBoxFlat.new()
	style.bg_color = Color(1, 0.98, 0.92, 0.95)
	style.set_corner_radius_all(6)
	style.set_content_margin_all(6)

	_bubble = Label.new()
	_bubble.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_bubble.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_bubble.custom_minimum_size = Vector2(170, 0)
	_bubble.add_theme_stylebox_override("normal", style)
	_bubble.add_theme_color_override("font_color", Color("1d1d1d"))
	_bubble.add_theme_font_size_override("font_size", 13)
	_bubble.hide()
	add_child(_bubble)

	_bubble_timer = Timer.new()
	_bubble_timer.one_shot = true
	_bubble_timer.wait_time = 4.0
	_bubble_timer.timeout.connect(_bubble.hide)
	add_child(_bubble_timer)


func apply_state(pos: Vector2, new_hp: int, new_mana: int, is_dead: bool) -> void:
	target_position = pos
	if position.distance_to(pos) > 160.0:
		position = pos                   # respawned: jump, don't glide across the map
	if new_hp != hp or is_dead != dead:
		hp = new_hp
		dead = is_dead
		modulate.a = 0.25 if dead else 1.0
		queue_redraw()
	mana = new_mana


func _process(delta: float) -> void:
	position = position.lerp(target_position, clampf(delta * 12.0, 0.0, 1.0))


func _draw() -> void:
	# Robe
	draw_colored_polygon(PackedVector2Array([
		Vector2(-9, 10), Vector2(9, 10), Vector2(6, -10), Vector2(-6, -10)]), _color)
	# Face
	draw_circle(Vector2(0, -15), 6, Color("e9bf8f"))
	# Hood
	draw_colored_polygon(PackedVector2Array([
		Vector2(-9, -11), Vector2(0, -28), Vector2(9, -11),
		Vector2(6, -15), Vector2(0, -22), Vector2(-6, -15)]), _color.darkened(0.35))
	# Health bar
	if not dead:
		draw_rect(Rect2(-14, -36, 28, 4), Color(0, 0, 0, 0.6))
		draw_rect(Rect2(-14, -36, 28.0 * hp / 100.0, 4), Color("e0433a"))


func say(text: String) -> void:
	_bubble.text = text
	_bubble.reset_size()
	_bubble.position = Vector2(-_bubble.size.x / 2.0, -42 - _bubble.size.y)
	_bubble.show()
	_bubble_timer.start()
