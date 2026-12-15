extends Node2D
## The playable map, your controls, spell effects, the HUD and chat.
## Everything is drawn with simple shapes for now. Later you'll swap the
## map for a TileMapLayer with real pixel-art tiles.

const PlayerScript := preload("res://player.gd")
const Runes := preload("res://runes.gd")
const MAX_LOG_LINES := 6
const BURST_TIME := 0.35
const HIT_TEXT_TIME := 0.8

var _players := {}            # peer id -> player node
var _last_dir := Vector2.ZERO
var _element_index := 0       # which element rune is selected (1/2/3)

# Visual-only effects. The server already decided what happened.
var _fx: Node2D
var _projectiles := {}        # pid -> {pos, vel, color}
var _bursts := []             # [{pos, radius, color, t}]
var _hit_texts := []          # [{pos, text, color, t}]

# UI
var _chat_input: LineEdit
var _chat_log: Label
var _log_lines := PackedStringArray()
var _hp_bar: ProgressBar
var _mana_bar: ProgressBar
var _rune_label: Label
var _respawn_label: Label


func _ready() -> void:
	y_sort_enabled = true     # players lower on screen draw in front

	_fx = Node2D.new()
	_fx.z_index = 10          # spell effects draw on top of players
	_fx.draw.connect(_draw_fx)
	add_child(_fx)

	Network.player_spawned.connect(_on_player_spawned)
	Network.player_despawned.connect(_on_player_despawned)
	Network.states_updated.connect(_on_states_updated)
	Network.chat_received.connect(_on_chat_received)
	Network.projectile_spawned.connect(_on_projectile_spawned)
	Network.projectile_removed.connect(_on_projectile_removed)
	Network.burst_shown.connect(_on_burst_shown)
	Network.hit_shown.connect(_on_hit_shown)
	Network.death_announced.connect(_on_death_announced)

	_build_ui()
	_update_rune_label()


# ---------------------------------------------------------------------
# Placeholder map: a village street with The Rusty Tankard tavern
# ---------------------------------------------------------------------
func _draw() -> void:
	var w := Network.WORLD_SIZE.x
	draw_rect(Rect2(Vector2.ZERO, Network.WORLD_SIZE), Color("4d6b3a"))      # grass
	draw_rect(Rect2(0, 600, w, 40), Color("8a7356"))                          # dirt edge
	draw_rect(Rect2(0, 640, w, 140), Color("6e6a62"))                         # cobblestone road
	var rng := RandomNumberGenerator.new()
	rng.seed = 7
	for i in 260:                                                             # cobbles
		var c := Vector2(rng.randf_range(0, w), rng.randf_range(646, 774))
		draw_rect(Rect2(c, Vector2(10, 6)), Color("7d786e"))
	draw_rect(Rect2(0, 780, w, 40), Color("8a7356"))                          # dirt edge

	# The Rusty Tankard (matches Network.WALLS[0], which makes it solid)
	var t: Rect2 = Network.WALLS[0]
	draw_rect(t, Color("e4d6b4"))                                             # plaster walls
	for x in [0.0, 0.33, 0.66, 1.0]:                                          # timber beams
		draw_rect(Rect2(t.position.x + t.size.x * x - 5, t.position.y, 10, t.size.y), Color("5a3d26"))
	draw_rect(Rect2(t.position.x - 14, t.position.y - 10, t.size.x + 28, 56), Color("6b2f24"))  # roof
	for i in 4:
		draw_rect(Rect2(t.position.x + 40 + i * 85, 450, 44, 44), Color("f3c86b"))  # warm windows
	draw_rect(Rect2(t.get_center().x - 24, t.end.y - 80, 48, 80), Color("4a2f1c"))  # door
	draw_string(ThemeDB.fallback_font, Vector2(t.position.x + 70, t.position.y + 28),
		"THE RUSTY TANKARD", HORIZONTAL_ALIGNMENT_LEFT, -1, 24, Color("f6e6bd"))


func _draw_fx() -> void:
	for pr in _projectiles.values():
		_fx.draw_circle(pr.pos, 10.0, Color(pr.color, 0.3))
		_fx.draw_circle(pr.pos, 5.0, pr.color)
	for b in _bursts:
		var k: float = b.t / BURST_TIME
		_fx.draw_circle(b.pos, b.radius, Color(b.color, 0.15 * (1.0 - k)))
		_fx.draw_arc(b.pos, b.radius * (0.4 + 0.6 * k), 0.0, TAU, 48, Color(b.color, 1.0 - k), 4.0)
	for h in _hit_texts:
		var k: float = h.t / HIT_TEXT_TIME
		_fx.draw_string(ThemeDB.fallback_font, h.pos + Vector2(-8, -48 - 30 * k), h.text,
			HORIZONTAL_ALIGNMENT_LEFT, -1, 16, Color(h.color, 1.0 - k))


func _process(delta: float) -> void:
	for pr in _projectiles.values():
		pr.pos = pr.pos + pr.vel * delta
	for b in _bursts:
		b.t = b.t + delta
	for h in _hit_texts:
		h.t = h.t + delta
	_bursts = _bursts.filter(func(b): return b.t < BURST_TIME)
	_hit_texts = _hit_texts.filter(func(h): return h.t < HIT_TEXT_TIME)
	_fx.queue_redraw()


# ---------------------------------------------------------------------
# Controls
# ---------------------------------------------------------------------
func _physics_process(_delta: float) -> void:
	var dir := Vector2.ZERO
	if not _chat_input.has_focus():
		dir.x = _key_axis(KEY_A, KEY_LEFT, KEY_D, KEY_RIGHT)
		dir.y = _key_axis(KEY_W, KEY_UP, KEY_S, KEY_DOWN)
	dir = dir.normalized()
	if dir != _last_dir:      # only send when it changes
		_last_dir = dir
		Network.send_input(dir)


func _key_axis(neg_a: Key, neg_b: Key, pos_a: Key, pos_b: Key) -> float:
	var neg := Input.is_physical_key_pressed(neg_a) or Input.is_physical_key_pressed(neg_b)
	var pos := Input.is_physical_key_pressed(pos_a) or Input.is_physical_key_pressed(pos_b)
	return float(pos) - float(neg)


func _unhandled_input(event: InputEvent) -> void:
	var mouse := event as InputEventMouseButton
	var key := event as InputEventKey
	if mouse and mouse.pressed:
		if mouse.button_index == MOUSE_BUTTON_LEFT:
			_cast("bolt")
		elif mouse.button_index == MOUSE_BUTTON_RIGHT:
			_cast("burst")
	elif key and key.pressed and not key.echo:
		match key.keycode:
			KEY_ENTER, KEY_KP_ENTER:
				_chat_input.grab_focus()
				get_viewport().set_input_as_handled()
			KEY_1:
				_select_element(0)
			KEY_2:
				_select_element(1)
			KEY_3:
				_select_element(2)


func _select_element(index: int) -> void:
	_element_index = index
	_update_rune_label()


func _cast(shape: String) -> void:
	_chat_input.release_focus()
	var me = _players.get(multiplayer.get_unique_id())
	if me == null:
		return
	var aim: Vector2 = get_global_mouse_position() - me.position
	Network.request_cast(Runes.ELEMENT_ORDER[_element_index], shape, aim)


# ---------------------------------------------------------------------
# Network events
# ---------------------------------------------------------------------
func _on_player_spawned(id: int, player_name: String, pos: Vector2) -> void:
	if _players.has(id):
		return
	var p = PlayerScript.new()
	p.setup(id, player_name, pos)
	add_child(p)
	_players[id] = p

	if id == multiplayer.get_unique_id():
		var cam := Camera2D.new()
		cam.position_smoothing_enabled = true
		cam.limit_left = 0
		cam.limit_top = 0
		cam.limit_right = int(Network.WORLD_SIZE.x)
		cam.limit_bottom = int(Network.WORLD_SIZE.y)
		p.add_child(cam)
		cam.make_current()


func _on_player_despawned(id: int) -> void:
	if _players.has(id):
		_add_log("%s left." % _players[id].player_name)
		_players[id].queue_free()
		_players.erase(id)


func _on_states_updated(states: Dictionary) -> void:
	var my_id := multiplayer.get_unique_id()
	for id in states:
		if not _players.has(id):
			continue
		var s: Array = states[id]
		_players[id].apply_state(s[0], s[1], s[2], s[3])
		if id == my_id:
			_hp_bar.value = s[1]
			_mana_bar.value = s[2]
			_respawn_label.visible = s[3]


func _on_projectile_spawned(pid: int, pos: Vector2, vel: Vector2, element: String) -> void:
	_projectiles[pid] = {"pos": pos, "vel": vel, "color": Runes.ELEMENTS[element].color}


func _on_projectile_removed(pid: int) -> void:
	_projectiles.erase(pid)


func _on_burst_shown(pos: Vector2, radius: float, element: String) -> void:
	_bursts.append({"pos": pos, "radius": radius, "color": Runes.ELEMENTS[element].color, "t": 0.0})


func _on_hit_shown(target: int, amount: int, element: String) -> void:
	if _players.has(target):
		_hit_texts.append({"pos": _players[target].position, "text": str(amount),
			"color": Runes.ELEMENTS[element].color, "t": 0.0})


func _on_death_announced(victim: int, killer: int) -> void:
	var v: String = _players[victim].player_name if _players.has(victim) else "Someone"
	var k: String = _players[killer].player_name if _players.has(killer) else "someone"
	_add_log("%s was slain by %s." % [v, k])


func _on_chat_received(id: int, text: String) -> void:
	if _players.has(id):
		_players[id].say(text)
		_add_log("%s: %s" % [_players[id].player_name, text])


# ---------------------------------------------------------------------
# UI: health, mana, selected rune, chat
# ---------------------------------------------------------------------
func _build_ui() -> void:
	var layer := CanvasLayer.new()
	add_child(layer)

	# Top-left HUD
	var hud_margin := _full_rect_margin()
	layer.add_child(hud_margin)
	var hud := VBoxContainer.new()
	hud.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hud.add_theme_constant_override("separation", 4)
	hud_margin.add_child(hud)

	_rune_label = Label.new()
	_rune_label.add_theme_font_size_override("font_size", 20)
	_add_shadow(_rune_label)
	hud.add_child(_rune_label)
	_hp_bar = _make_bar(Color("e0433a"), Network.MAX_HP)
	hud.add_child(_hp_bar)
	_mana_bar = _make_bar(Color("4a7fe0"), Network.MAX_MANA)
	hud.add_child(_mana_bar)
	var hint := Label.new()
	hint.text = "1/2/3: pick rune   Left click: Bolt   Right click: Burst   Enter: chat"
	hint.add_theme_font_size_override("font_size", 12)
	_add_shadow(hint)
	hud.add_child(hint)

	# Respawn notice
	_respawn_label = Label.new()
	_respawn_label.text = "You were slain. Respawning..."
	_respawn_label.add_theme_font_size_override("font_size", 28)
	_add_shadow(_respawn_label)
	_respawn_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_respawn_label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_respawn_label.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_respawn_label.hide()
	layer.add_child(_respawn_label)

	# Bottom-left chat
	var chat_margin := _full_rect_margin()
	layer.add_child(chat_margin)
	var col := VBoxContainer.new()
	col.alignment = BoxContainer.ALIGNMENT_END
	col.mouse_filter = Control.MOUSE_FILTER_IGNORE
	chat_margin.add_child(col)

	_chat_log = Label.new()
	_add_shadow(_chat_log)
	col.add_child(_chat_log)

	_chat_input = LineEdit.new()
	_chat_input.placeholder_text = "Press Enter to chat"
	_chat_input.max_length = Network.MAX_CHAT
	_chat_input.custom_minimum_size = Vector2(420, 0)
	_chat_input.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	_chat_input.text_submitted.connect(_on_chat_submitted)
	col.add_child(_chat_input)


func _full_rect_margin() -> MarginContainer:
	var m := MarginContainer.new()
	m.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	m.mouse_filter = Control.MOUSE_FILTER_IGNORE
	for side in ["left", "right", "top", "bottom"]:
		m.add_theme_constant_override("margin_" + side, 12)
	return m


func _make_bar(color: Color, max_value: float) -> ProgressBar:
	var bar := ProgressBar.new()
	bar.custom_minimum_size = Vector2(220, 14)
	bar.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	bar.max_value = max_value
	bar.value = max_value
	bar.show_percentage = false
	bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var fill := StyleBoxFlat.new()
	fill.bg_color = color
	bar.add_theme_stylebox_override("fill", fill)
	var bg := StyleBoxFlat.new()
	bg.bg_color = Color(0, 0, 0, 0.55)
	bar.add_theme_stylebox_override("background", bg)
	return bar


func _add_shadow(label: Label) -> void:
	label.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.85))
	label.add_theme_constant_override("shadow_offset_x", 1)
	label.add_theme_constant_override("shadow_offset_y", 1)


func _update_rune_label() -> void:
	var el: Dictionary = Runes.ELEMENTS[Runes.ELEMENT_ORDER[_element_index]]
	_rune_label.text = "Rune: %s" % el.name
	_rune_label.add_theme_color_override("font_color", el.color)


func _on_chat_submitted(text: String) -> void:
	if not text.strip_edges().is_empty():
		Network.send_chat(text)
	_chat_input.clear()
	_chat_input.release_focus()


func _add_log(line: String) -> void:
	_log_lines.append(line)
	if _log_lines.size() > MAX_LOG_LINES:
		_log_lines.remove_at(0)
	_chat_log.text = "\n".join(_log_lines)
