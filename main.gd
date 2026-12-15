extends Node
## Entry point. Shows the join menu, or starts a dedicated server
## when the game is launched headless (no window).

const WorldScript := preload("res://world.gd")

var _menu: Control
var _world: Node2D
var _name_edit: LineEdit
var _ip_edit: LineEdit
var _status: Label


func _ready() -> void:
	Network.connection_succeeded.connect(_on_connected)
	Network.connection_failed.connect(_on_failed)
	Network.disconnected.connect(_on_disconnected)

	# Launched with --headless (or with "-- --server")? Run as a dedicated server.
	if DisplayServer.get_name() == "headless" or "--server" in OS.get_cmdline_user_args():
		var err := Network.start_dedicated_server()
		if err != OK:
			push_error("Could not start server (error %d). Is port %d already in use?" % [err, Network.PORT])
			get_tree().quit(1)
		return

	_build_menu()


func _build_menu() -> void:
	_menu = CenterContainer.new()
	_menu.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(_menu)

	var box := VBoxContainer.new()
	box.custom_minimum_size = Vector2(340, 0)
	box.add_theme_constant_override("separation", 10)
	_menu.add_child(box)

	var title := Label.new()
	title.text = "PROJECT RUNE"
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title.add_theme_font_size_override("font_size", 44)
	box.add_child(title)

	_name_edit = LineEdit.new()
	_name_edit.placeholder_text = "Your name"
	_name_edit.max_length = Network.MAX_NAME
	box.add_child(_name_edit)

	_ip_edit = LineEdit.new()
	_ip_edit.text = "127.0.0.1"
	_ip_edit.placeholder_text = "Server address"
	box.add_child(_ip_edit)

	var join_btn := Button.new()
	join_btn.text = "Join server"
	join_btn.pressed.connect(_on_join_pressed)
	box.add_child(join_btn)

	var host_btn := Button.new()
	host_btn.text = "Host & play (for testing)"
	host_btn.pressed.connect(_on_host_pressed)
	box.add_child(host_btn)

	_status = Label.new()
	_status.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_status.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	box.add_child(_status)


func _player_name() -> String:
	var n := _name_edit.text.strip_edges()
	return n if not n.is_empty() else "Player"


func _on_join_pressed() -> void:
	var err := Network.join(_ip_edit.text.strip_edges(), _player_name())
	_status.text = "Connecting..." if err == OK else "Couldn't start connecting (error %d)." % err


func _on_host_pressed() -> void:
	var err := Network.host_and_play(_player_name())
	if err != OK:
		_status.text = "Couldn't host. Is port %d already in use?" % Network.PORT


func _on_connected() -> void:
	_status.text = ""
	_menu.hide()
	_world = WorldScript.new()
	add_child(_world)


func _on_failed(reason: String) -> void:
	_status.text = reason


func _on_disconnected() -> void:
	if _world:
		_world.queue_free()
		_world = null
	_menu.show()
	_status.text = "Disconnected from server."
