extends Node2D
## One player on screen.
##
## SPRITE SHEETS: each row is a direction, each column a walk frame.
##   4 rows = down, left, right, up            (diagonals use the side rows)
##   8 rows = down, down-left, left, up-left, up, up-right, right, down-right
## The number of rows and walk frames is read from the image size, so a new
## sheet with 8 directions or 6-8 walk frames just works when you drop it in.
##
## SMOOTHNESS:
##   - Turning rotates through the in-between directions instead of snapping.
##   - Walk frames advance by distance walked, so feet match the walking speed.
##   - Your own character is moved instantly on your screen (see world.gd) and
##     only nudged if the server disagrees, so there's no input delay.

const STEP_BOB := 3.0            # how far (world units) the body rises on the feet-together frames
const STEP_SWAY := 0.0           # body tilt toward the stepping foot (off: the art already shows the steps)
const STEP_SHIFT := 0.0          # side-to-side weight shift (off)
const ANIM_STRIDE := 17.0        # world units walked per animation frame (matched to the step length in the art)
const TURN_STEP := 0.04          # seconds per 45 degree step when turning
const MOVE_THRESHOLD := 15.0     # speed (units/sec) that counts as walking

## The characters themselves are listed in skins.gd.
const Skins := preload("res://skins.gd")
const DOCTOR_SKIN := 8
const MAGE_BASE_TEX := preload("res://art/player_base.png")
const MAGE_ROBE_TEX := preload("res://art/player_robe.png")

## How each kind of sheet is cut up and placed.
##   frame: size of one frame in pixels.  scale: drawn size.  lift: how far
##   the sprite's center sits above the feet.  top: where the head ends.
const MAGE := {"frame": Vector2i(16, 24), "scale": 1.25, "lift": 3.0, "top": -18.0}
const SHEET := {"frame": Vector2i(34, 48), "scale": 1.0, "lift": 12.0, "top": -36.0}
const SHEET_HD := {"frame": Vector2i(68, 96), "scale": 0.5, "lift": 12.0, "top": -36.0}   # double-size sheets, drawn smooth at half size   # plague doctor and the new characters (pre-shrunk by tools/shrink_sheets.py)

# The 8 directions, in the order used everywhere: 0 down, 1 down-left, 2 left,
# 3 up-left, 4 up, 5 up-right, 6 right, 7 down-right.
const ROWS_FOR_4 := [0, 1, 1, 1, 3, 2, 2, 2]     # 4-row sheet: which row each direction uses

var peer_id := 0
var player_name := ""
var level := 1
var skin := 0
var name_color := 0
var target_position := Vector2.ZERO
var server_position := Vector2.ZERO
var predicted := false            # true for your own character
var hp_pct := 100
var dead := false

var _layers: Array[Sprite2D] = []
var _def: Dictionary
var _rows := 4
var _cols := 4
var _idle_cols := []              # per direction: the walk frame that looks most like standing
var _facing := 0
var _wanted := 0
var _turn_time := 0.0
var _walked := 0.0
var _last_pos := Vector2.ZERO
var _speed := 0.0
var _bob := 0.0
var _name_label: Label
var _bubble: Label
var _bubble_timer: Timer


func setup(id: int, p_name: String, pos: Vector2, p_level: int, p_skin: int, p_name_color := 0) -> void:
	peer_id = id
	player_name = p_name
	level = p_level
	skin = p_skin
	name_color = p_name_color
	position = pos
	target_position = pos
	server_position = pos
	_last_pos = pos


func _ready() -> void:
	_build_layers()

	_name_label = Label.new()
	_name_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_name_label.position = Vector2(-50, 10)
	_name_label.size = Vector2(100, 12)
	_name_label.add_theme_font_size_override("font_size", 7)
	_name_label.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.85))
	_name_label.add_theme_constant_override("shadow_offset_x", 1)
	_name_label.add_theme_constant_override("shadow_offset_y", 1)
	add_child(_name_label)
	_update_name()

	var style := StyleBoxFlat.new()
	style.bg_color = Color(1, 0.98, 0.92, 0.95)
	style.set_corner_radius_all(3)
	style.set_content_margin_all(3)
	_bubble = Label.new()
	_bubble.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_bubble.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_bubble.custom_minimum_size = Vector2(100, 0)
	_bubble.add_theme_stylebox_override("normal", style)
	_bubble.add_theme_color_override("font_color", Color("1d1d1d"))
	_bubble.add_theme_font_size_override("font_size", 8)
	_bubble.hide()
	add_child(_bubble)

	_bubble_timer = Timer.new()
	_bubble_timer.one_shot = true
	_bubble_timer.wait_time = 4.0
	_bubble_timer.timeout.connect(_bubble.hide)
	add_child(_bubble_timer)


## Draw the character for the current skin (also used when you change look).
func _build_layers() -> void:
	for s in _layers:
		s.queue_free()
	_layers.clear()
	var entry: Dictionary = Skins.LIST[skin] if Skins.valid(skin) else Skins.LIST[Skins.DEFAULT]
	if entry.has("sheet"):
		_def = SHEET_HD if entry.get("hd", false) else SHEET
		_add_layer(load(entry.sheet), Color.WHITE)
	else:
		_def = MAGE
		_add_layer(MAGE_ROBE_TEX, entry.mage)
		_add_layer(MAGE_BASE_TEX, Color.WHITE)
	var tex: Texture2D = _layers[0].texture
	_cols = maxi(1, tex.get_width() / _def.frame.x)
	_rows = maxi(1, tex.get_height() / _def.frame.y)
	for s in _layers:
		s.hframes = _cols
		s.vframes = _rows
		move_child(s, 0)                 # keep the name label and bubble on top
	_idle_cols = _find_idle_frames(tex)


## For each direction, pick the frame with the narrowest legs (feet together),
## so a character who stops stands still instead of freezing mid-stride.
func _find_idle_frames(tex: Texture2D) -> Array:
	var result := []
	var img := tex.get_image()
	if img == null:
		return result
	if img.is_compressed():
		img.decompress()
	var fw: int = _def.frame.x
	var fh: int = _def.frame.y
	for r in _rows:
		var best := 0
		var best_w := 1 << 30
		for c in _cols:
			# width of the bottom third of the frame (where the legs are)
			var x0 := fw
			var x1 := -1
			for y in range(r * fh + fh * 2 / 3, (r + 1) * fh, 2):
				for x in range(c * fw, (c + 1) * fw):
					if img.get_pixel(x, y).a > 0.5:
						x0 = mini(x0, x - c * fw)
						x1 = maxi(x1, x - c * fw)
			var w := x1 - x0
			if x1 >= 0 and w < best_w:
				best_w = w
				best = c
		result.append(best)
	return result


## Change character and name colour on the spot.
func set_look(new_skin: int, new_name_color: int) -> void:
	skin = new_skin
	name_color = new_name_color
	_build_layers()
	_update_name()


## Where the character is drawn, in world space (for tapping on yourself).
func body_rect() -> Rect2:
	var top: float = float(_def.get("top", -36.0))
	return Rect2(position + Vector2(-16, top - 4), Vector2(32, -top + 18))


func _add_layer(tex: Texture2D, tint: Color) -> void:
	var s := Sprite2D.new()
	s.texture = tex
	s.modulate = tint
	s.scale = Vector2(_def.scale, _def.scale)
	s.position = Vector2(0, -float(_def.lift))
	s.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR if _def.scale < 1.0 else CanvasItem.TEXTURE_FILTER_NEAREST
	# (normal sheets are drawn pixel for pixel and kept crisp; double-size ones are smoothed down)
	add_child(s)
	_layers.append(s)


func _update_name() -> void:
	if _name_label == null:
		return
	_name_label.text = "%s  Lv %d" % [player_name, level]
	_name_label.add_theme_color_override("font_color", Skins.name_color(name_color))


func apply_state(pos: Vector2, new_hp_pct: int, is_dead: bool, new_level: int) -> void:
	server_position = pos
	if not predicted:
		target_position = pos
		if position.distance_to(pos) > 160.0:
			position = pos               # respawned or teleported: jump, don't glide
			_last_pos = pos
	if new_hp_pct != hp_pct or is_dead != dead:
		hp_pct = new_hp_pct
		dead = is_dead
		modulate.a = 0.25 if dead else 1.0
		queue_redraw()
	if new_level != level:
		level = new_level
		_update_name()


## Snap straight to a spot (used when your own prediction is far off).
func teleport(pos: Vector2) -> void:
	position = pos
	target_position = pos
	_last_pos = pos


func _process(delta: float) -> void:
	if predicted:
		position = target_position
	else:
		position = position.lerp(target_position, clampf(delta * 12.0, 0.0, 1.0))

	# How fast and which way are we actually moving on screen?
	var moved := position - _last_pos
	_last_pos = position
	if delta > 0.0:
		_speed = lerpf(_speed, moved.length() / delta, clampf(delta * 20.0, 0.0, 1.0))
	var walking := _speed > MOVE_THRESHOLD
	if walking and moved.length() > 0.01:
		_wanted = posmod(roundi((moved.angle() - PI / 2.0) / (PI / 4.0)), 8)

	# Turn one 45 degree step at a time, the short way round.
	if _facing != _wanted:
		_turn_time += delta
		if _turn_time >= TURN_STEP:
			_turn_time = 0.0
			var diff := posmod(_wanted - _facing, 8)
			_facing = posmod(_facing + (1 if diff <= 4 else -1), 8)
	else:
		_turn_time = 0.0

	# Walk frames follow distance walked, so steps match the speed.
	if walking:
		_walked += moved.length()
	else:
		_walked = 0.0
	var row_now: int = mini(_facing if _rows >= 8 else ROWS_FOR_4[_facing], _rows - 1)
	var idle_col: int = _idle_cols[row_now] if row_now < _idle_cols.size() else 0
	var col := (idle_col + 1 + int(_walked / ANIM_STRIDE)) % _cols if walking else idle_col
	var row: int = _facing if _rows >= 8 else ROWS_FOR_4[_facing]
	row = mini(row, _rows - 1)
	# A small bounce on every footfall makes the steps read clearly, even
	# when the legs only move a little in the art (walking toward/away from you).
	# and the body rocks gently from foot to foot (one rock per two steps).
	# The body is up on the feet-together frames and down when a foot lands,
	# so the rise and fall lines up with the steps in the art.
	var sway := 0.0
	var bob_target := 0.0
	if walking:
		if posmod(col - idle_col, 2) == 0:
			bob_target = -STEP_BOB
		sway = sin(_walked / (ANIM_STRIDE * 2.0) * PI)
	_bob = lerpf(_bob, bob_target, clampf(delta * 28.0, 0.0, 1.0))
	var bob := _bob
	for s in _layers:
		s.frame = row * _cols + col
		s.position.y = -float(_def.lift) + bob
		s.position.x = sway * STEP_SHIFT
		s.rotation = sway * STEP_SWAY


func _draw() -> void:
	if not dead:
		var top: float = _def.top
		draw_rect(Rect2(-9, top - 6, 18, 2.5), Color(0, 0, 0, 0.6))
		draw_rect(Rect2(-9, top - 6, 18.0 * hp_pct / 100.0, 2.5), Color("e0433a"))


func say(text: String) -> void:
	_bubble.text = text
	_bubble.reset_size()
	_bubble.position = Vector2(-_bubble.size.x / 2.0, float(_def.top) - 10 - _bubble.size.y)
	_bubble.show()
	_bubble_timer.start()
