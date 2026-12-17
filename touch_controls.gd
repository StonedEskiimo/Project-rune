extends Control
## On-screen controls for phones and tablets.
##
## Left half of the screen: touch anywhere and drag to walk (the stick appears
## under your thumb). Right side: buttons for spells, using things, switching
## runes, the bag, the map, chat and brightness.
##
## Every finger is tracked on its own, so you can walk and cast at the same time.
## world.gd reads `move_dir` each frame and listens to the `pressed` signal.

signal pressed(action: String)

const STICK_RADIUS := 80.0
const KNOB_RADIUS := 34.0
const DEAD_ZONE := 0.18

## [action, label, centre (from the bottom-right corner), radius]
const BUTTONS := [
	["bolt", "Bolt", Vector2(-120, -130), 70.0],
	["burst", "Burst", Vector2(-265, -85), 52.0],
	["interact", "E", Vector2(-110, -290), 48.0],
	["rune", "Rune", Vector2(-245, -230), 44.0],
	["potion", "Heal", Vector2(-395, -72), 38.0],
]
## Small buttons along the top right: [action, label]
const TOP_BUTTONS := [["me", "Me"], ["bag", "Bag"], ["map", "Map"], ["chat", "Chat"], ["light", "Light"]]
const TOP_SIZE := Vector2(92, 52)

var move_dir := Vector2.ZERO
var rune_label := "Fire"          # shown on the Rune button; world.gd keeps it up to date
var self_rect := Rect2()          # where your character is on screen: tap it for your stats page
var blocked := false              # a window (shop, stats) is open: leave taps to its buttons

var _stick_finger := -1
var _stick_origin := Vector2.ZERO
var _stick_pos := Vector2.ZERO
var _held := {}                   # finger -> action, so a held button lights up
var _font: Font


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_font = ThemeDB.fallback_font


## True on phones/tablets, or on a PC with a touch screen.
static func wanted() -> bool:
	return OS.has_feature("mobile") or OS.has_feature("web_android") or OS.has_feature("web_ios") \
		or DisplayServer.is_touchscreen_available()


func _input(event: InputEvent) -> void:
	if not visible:
		return
	if blocked:
		_stick_finger = -1
		move_dir = Vector2.ZERO
		_held.clear()
		return
	if event is InputEventScreenTouch:
		var t := event as InputEventScreenTouch
		var pos := _local(t.position)
		if t.pressed:
			if _on_touch_down(t.index, pos):
				get_viewport().set_input_as_handled()
		else:
			if t.index == _stick_finger:
				_stick_finger = -1
				move_dir = Vector2.ZERO
			_held.erase(t.index)
			queue_redraw()
	elif event is InputEventScreenDrag:
		var d := event as InputEventScreenDrag
		if d.index == _stick_finger:
			_stick_pos = _local(d.position)
			_update_stick()
			get_viewport().set_input_as_handled()


func _local(screen_pos: Vector2) -> Vector2:
	return get_global_transform_with_canvas().affine_inverse() * screen_pos


func _on_touch_down(finger: int, pos: Vector2) -> bool:
	if self_rect.has_point(pos):          # tapped your own character
		_held[finger] = "me"
		pressed.emit("me")
		return true
	for b in BUTTONS:
		if pos.distance_to(_button_centre(b)) <= b[3] + 10.0:
			_held[finger] = b[0]
			pressed.emit(b[0])
			queue_redraw()
			return true
	for i in TOP_BUTTONS.size():
		if _top_rect(i).grow(6).has_point(pos):
			_held[finger] = TOP_BUTTONS[i][0]
			pressed.emit(TOP_BUTTONS[i][0])
			queue_redraw()
			return true
	if pos.x < size.x * 0.5 and pos.y > size.y * 0.25 and _stick_finger == -1:
		_stick_finger = finger
		_stick_origin = pos
		_stick_pos = pos
		_update_stick()
		return true
	return false


func _update_stick() -> void:
	var offset := _stick_pos - _stick_origin
	if offset.length() > STICK_RADIUS:
		# Let the stick follow your thumb if you drag past the edge.
		_stick_origin = _stick_pos - offset.normalized() * STICK_RADIUS
		offset = _stick_pos - _stick_origin
	var amount := offset / STICK_RADIUS
	move_dir = amount if amount.length() > DEAD_ZONE else Vector2.ZERO
	queue_redraw()


func _button_centre(b: Array) -> Vector2:
	return size + b[2]


func _top_rect(i: int) -> Rect2:
	var x := size.x - 12.0 - (TOP_BUTTONS.size() - i) * (TOP_SIZE.x + 8.0)
	return Rect2(Vector2(x, 12), TOP_SIZE)


func _draw() -> void:
	# Stick
	if _stick_finger != -1:
		draw_circle(_stick_origin, STICK_RADIUS, Color(0, 0, 0, 0.28))
		draw_arc(_stick_origin, STICK_RADIUS, 0, TAU, 48, Color(1, 1, 1, 0.45), 3.0, true)
		var knob := _stick_origin + (_stick_pos - _stick_origin).limit_length(STICK_RADIUS)
		draw_circle(knob, KNOB_RADIUS, Color(1, 1, 1, 0.55))
	else:
		var hint := Vector2(170, size.y - 150)
		draw_arc(hint, STICK_RADIUS, 0, TAU, 48, Color(1, 1, 1, 0.18), 3.0, true)
		draw_circle(hint, KNOB_RADIUS, Color(1, 1, 1, 0.14))
	# Round buttons
	var held_actions := _held.values()
	for b in BUTTONS:
		var c := _button_centre(b)
		var down: bool = held_actions.has(b[0])
		draw_circle(c, b[3], Color(0.12, 0.09, 0.07, 0.72 if down else 0.5))
		draw_arc(c, b[3], 0, TAU, 48, Color(1, 0.85, 0.55, 0.9 if down else 0.55), 3.0, true)
		var text: String = rune_label if b[0] == "rune" else b[1]
		_draw_centered(text, c, 22 if b[3] > 50 else 18)
	# Top buttons
	for i in TOP_BUTTONS.size():
		var r := _top_rect(i)
		var down2: bool = held_actions.has(TOP_BUTTONS[i][0])
		draw_rect(r, Color(0.12, 0.09, 0.07, 0.72 if down2 else 0.5))
		draw_rect(r, Color(1, 0.85, 0.55, 0.55), false, 2.0)
		_draw_centered(TOP_BUTTONS[i][1], r.get_center(), 18)


func _draw_centered(text: String, centre: Vector2, font_size: int) -> void:
	var w := _font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size).x
	var pos := centre + Vector2(-w / 2.0, font_size * 0.35)
	draw_string_outline(_font, pos, text, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size, 4, Color(0, 0, 0, 0.8))
	draw_string(_font, pos, text, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size, Color(1, 0.95, 0.85))
