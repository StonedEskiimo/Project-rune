extends Node2D
## One monster on screen. Types with a "sheet" in monsters.gd use it
## (rows: down, left, up, attack, and optionally a 5th row: attack facing left
## and a 6th: attack facing away;
## 6 frames each; right = left flipped);
## the rest still use simple placeholder shapes.
## Like players, it only shows what the server reports.

const Monsters := preload("res://monsters.gd")

var monster_id := 0
var type := ""
var display_name := ""
var target_position := Vector2.ZERO
var hp_pct := 100
var dead := false

var _def: Dictionary
var _sprite: Sprite2D = null
var _anim_t := 0.0
var _row := 0                 # 0 down, 1 left/right, 2 up
var _face_right := false      # the left-facing row is mirrored when this is on
var _attack_t := 0.0          # counts down while the attack animation plays
var _last_pos := Vector2.ZERO
var _base_y := 0.0            # the sprite's resting height
var _bar_y := -29.0           # where the health bar sits (above the head)

const ANIM_FPS := 7.0
const ATTACK_TIME := 0.6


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
	if _def.has("sheet"):
		_sprite = Sprite2D.new()
		_sprite.texture = load(_def.sheet)
		_sprite.hframes = 6
		_sprite.vframes = int(_def.get("rows", 4))
		_sprite.scale = Vector2(1.0, 1.0) / scale      # the art is already drawn at world size
		_sprite.position = Vector2(0, -5)
		if _def.get("feet", false):
			# drawn standing on the ground: the bottom of the frame sits on the shadow
			var fh := float(_sprite.texture.get_height()) / float(_sprite.vframes)
			_sprite.position = Vector2(0, 11.0 - fh / 2.0 / scale.y)
			_bar_y = minf(-29.0, 11.0 - fh / scale.y - 2.0)
		_base_y = _sprite.position.y
		_sprite.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		if _def.get("floats", false):
			_sprite.modulate = Color(1, 1, 1, 0.93)     # a little see-through, like a ghost
		add_child(_sprite)
		move_child(_sprite, 0)                          # under the name label
	_last_pos = position


## The monster just hit someone: play its attack once.
func play_attack() -> void:
	if _sprite:
		_attack_t = ATTACK_TIME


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
	if _sprite == null:
		return
	_anim_t += delta
	var move := position - _last_pos
	_last_pos = position
	if move.length() > 0.3 * delta * 60.0:
		if absf(move.x) > absf(move.y):
			_row = 1
			_face_right = move.x > 0.0                 # the left-facing row, mirrored for right
		else:
			_row = 0 if move.y > 0.0 else 2
			_face_right = false
	if _attack_t > 0.0:
		_attack_t -= delta
		var f := clampi(int((ATTACK_TIME - _attack_t) / ATTACK_TIME * 6.0), 0, 5)
		if _attack_t <= 0.0:
			_anim_t = 0.0                              # pick the float loop up from its first frame
		if _row == 1 and _sprite.vframes > 4:      # a sideways attack, when there's art for one
			_sprite.flip_h = _face_right
			_sprite.frame = 4 * 6 + f
		elif _row == 2 and _sprite.vframes > 5:    # biting while facing away
			_sprite.flip_h = false
			_sprite.frame = 5 * 6 + f
		else:
			_sprite.flip_h = false                 # the attack row faces the viewer
			_sprite.frame = 3 * 6 + f
	else:
		_sprite.flip_h = _face_right and _row == 1  # back to the way it was facing
		_sprite.frame = _row * 6 + int(_anim_t * ANIM_FPS) % 6
	if _def.get("floats", false):
		_sprite.position.y = _base_y + sin(_anim_t * 2.6) * 1.4   # gentle hover
	queue_redraw()


func _draw() -> void:
	if _sprite:
		# soft shadow on the ground; it shrinks a little as a floating monster rises
		var lift := (_sprite.position.y - _base_y) if _def.get("floats", false) else 0.0
		var w := 9.0 + lift * 0.6
		var pts := PackedVector2Array()
		for i in 16:
			var a := TAU * i / 16.0
			pts.append(Vector2(cos(a) * w, sin(a) * w * 0.32 + 11.0))
		draw_colored_polygon(pts, Color(0, 0, 0, 0.28))
		if hp_pct < 100:
			draw_rect(Rect2(-14, _bar_y, 28, 4), Color(0, 0, 0, 0.6))
			draw_rect(Rect2(-14, _bar_y, 28.0 * hp_pct / 100.0, 4), Color("e0433a"))
		return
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
