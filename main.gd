extends Node

## Entry point. Shows the login screen, or starts a dedicated server
## when the game is launched headless (no window).

const WorldScript := preload("res://world.gd")
const PlayerScript := preload("res://player.gd")
const TouchControlsScript := preload("res://touch_controls.gd")
const CLIENT_SETTINGS := "user://client_settings.cfg"   # remembers your name and server (never your password)

var _menu: Control
var _world: Node2D
var _name_edit: LineEdit
var _password_edit: LineEdit
var _new_account: CheckBox
var _touch_box: CheckBox
var _ip_edit: LineEdit
var _status: Label
const Skins := preload("res://skins.gd")
const WebInput := preload("res://web_input.gd")
var _skin := Skins.DEFAULT
var _skin_buttons := {}          # skin id -> its button
var _skin_box: Control


func _ready() -> void:
	Network.connection_succeeded.connect(_on_connected)
	Network.login_succeeded.connect(_on_logged_in)
	Network.login_failed.connect(_on_failed)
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

	# Phone browser test build: one big button, no typing needed.
	if OS.has_feature("web"):
		var quick := Button.new()
		quick.text = "Quick Play as %s" % QUICK_NAME
		quick.custom_minimum_size = Vector2(0, 64)
		quick.add_theme_font_size_override("font_size", 24)
		quick.pressed.connect(_on_quick_play)
		box.add_child(quick)
		var or_label := Label.new()
		or_label.text = "or log in below"
		or_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		box.add_child(or_label)

	_name_edit = LineEdit.new()
	_name_edit.placeholder_text = "Account name"
	_name_edit.max_length = Network.MAX_NAME
	box.add_child(_name_edit)

	_password_edit = LineEdit.new()
	_password_edit.placeholder_text = "Password"
	_password_edit.secret = true
	_password_edit.max_length = Network.MAX_PASSWORD
	_password_edit.text_submitted.connect(func(_t): _on_join_pressed())
	box.add_child(_password_edit)
	# On iPhone/Android browsers, tapping these opens the phone's own input box.
	WebInput.hook(_name_edit, "Account name")
	WebInput.hook(_password_edit, "Password")

	_new_account = CheckBox.new()
	_new_account.text = "Create a new account"
	box.add_child(_new_account)

	_touch_box = CheckBox.new()
	_touch_box.text = "Touch controls (phone or streaming)"
	_touch_box.button_pressed = TouchControlsScript.wanted()
	box.add_child(_touch_box)

	# Starting character (only when making a new account; change it any time
	# in game from your stats page)
	var skin_col := VBoxContainer.new()
	_skin_box = skin_col
	box.add_child(skin_col)
	var skin_title := Label.new()
	skin_title.text = "Starting character (you can change it in game)"
	skin_col.add_child(skin_title)
	var grid := GridContainer.new()
	grid.columns = 6
	grid.add_theme_constant_override("h_separation", 6)
	grid.add_theme_constant_override("v_separation", 6)
	skin_col.add_child(grid)
	for i in Skins.offered():
		var b := Button.new()
		b.custom_minimum_size = Vector2(44, 56)
		b.icon = Skins.icon(i)
		b.expand_icon = true
		b.icon_alignment = HORIZONTAL_ALIGNMENT_CENTER
		b.tooltip_text = Skins.LIST[i].name + ("  (exclusive)" if Network.SKIN_OWNERS.has(i) else "")
		b.pressed.connect(_pick_skin.bind(i))
		grid.add_child(b)
		_skin_buttons[i] = b
	_pick_skin(Skins.DEFAULT)
	skin_col.visible = false
	_new_account.toggled.connect(func(on): _skin_box.visible = on)

	_ip_edit = LineEdit.new()
	_ip_edit.text = "127.0.0.1"
	_ip_edit.placeholder_text = "Server address"
	box.add_child(_ip_edit)

	var join_btn := Button.new()
	join_btn.text = "Join server"
	if OS.has_feature("web"):
		# Browsers can't use this kind of connection yet; the web version plays solo.
		join_btn.disabled = true
		join_btn.text = "Join server (not in the web version yet)"
	join_btn.pressed.connect(_on_join_pressed)
	box.add_child(join_btn)

	var host_btn := Button.new()
	host_btn.text = "Play solo" if OS.has_feature("web") else "Host & play (for testing)"
	host_btn.pressed.connect(_on_host_pressed)
	box.add_child(host_btn)

	_status = Label.new()
	_status.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_status.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	box.add_child(_status)

	_load_settings()

	# Which version is this? (the web build writes build_info.txt when it's built)
	if FileAccess.file_exists("res://build_info.txt"):
		var stamp := Label.new()
		stamp.text = FileAccess.get_file_as_string("res://build_info.txt").strip_edges()
		stamp.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		stamp.add_theme_font_size_override("font_size", 12)
		stamp.modulate = Color(1, 1, 1, 0.55)
		box.add_child(stamp)


func _pick_skin(index: int) -> void:
	if not _skin_buttons.has(index):
		index = Skins.DEFAULT
	_skin = index
	for i in _skin_buttons:
		var style := StyleBoxFlat.new()
		style.bg_color = Color("2a2a2a")
		style.set_corner_radius_all(4)
		if i == index:
			style.set_border_width_all(3)
			style.border_color = Color.WHITE
		for state in ["normal", "hover", "pressed", "focus"]:
			_skin_buttons[i].add_theme_stylebox_override(state, style)


## Basic checks before bothering the server. The server checks again anyway.
func _form_ok() -> bool:
	if _name_edit.text.strip_edges().is_empty() or _password_edit.text.is_empty():
		_status.text = "Enter your account name and password."
		return false
	return true


func _on_join_pressed() -> void:
	if not _form_ok():
		return
	_save_settings()
	var err := Network.join(_ip_edit.text.strip_edges(), _name_edit.text.strip_edges(),
		_password_edit.text, _new_account.button_pressed, _skin)
	_status.text = "Connecting..." if err == OK else "Couldn't start connecting (error %d)." % err


func _on_host_pressed() -> void:
	if not _form_ok():
		return
	_save_settings()
	_status.text = ""
	var err := Network.host_and_play(_name_edit.text.strip_edges(), _password_edit.text,
		_new_account.button_pressed, _skin)
	if err != OK:
		_status.text = "Couldn't host. Is port %d already in use?" % Network.PORT


func _on_connected() -> void:
	_status.text = "Logging in..."


## Quick Play (web test build): logs in as QUICK_NAME with a password this
## browser makes up and remembers, so there's nothing to type on a phone.
## Accounts in the web version live only in this browser, so this is safe.
const QUICK_NAME := "Koletti"
var _quick_try := 0

func _on_quick_play() -> void:
	var cfg := ConfigFile.new()
	cfg.load(CLIENT_SETTINGS)
	var pw: String = cfg.get_value("quick", "password", "")
	var made: bool = cfg.get_value("quick", "made", false)
	if pw == "":
		pw = Crypto.new().generate_random_bytes(12).hex_encode()
		cfg.set_value("quick", "password", pw)
		cfg.save(CLIENT_SETTINGS)
	_quick_try = 1
	_status.text = "Starting..."
	Network.host_and_play(QUICK_NAME, pw, not made, Skins.DOCTOR, true)


func _on_logged_in() -> void:
	if _quick_try > 0:
		var cfg := ConfigFile.new()
		cfg.load(CLIENT_SETTINGS)
		cfg.set_value("quick", "made", true)
		cfg.save(CLIENT_SETTINGS)
		_quick_try = 0
	_status.text = ""
	_password_edit.clear()
	_new_account.button_pressed = false
	_menu.hide()
	_world = WorldScript.new()
	add_child(_world)


func _on_failed(reason: String) -> void:
	# Quick Play: the account may already exist (or not) - try the other way once.
	if _quick_try == 1:
		_quick_try = 2
		var cfg := ConfigFile.new()
		cfg.load(CLIENT_SETTINGS)
		var made: bool = cfg.get_value("quick", "made", false)
		cfg.set_value("quick", "made", not made)
		cfg.save(CLIENT_SETTINGS)
		call_deferred("_on_quick_play_retry")
		return
	_quick_try = 0
	_status.text = reason


func _on_quick_play_retry() -> void:
	var cfg := ConfigFile.new()
	cfg.load(CLIENT_SETTINGS)
	_quick_try = 2
	Network.host_and_play(QUICK_NAME, cfg.get_value("quick", "password", ""), not cfg.get_value("quick", "made", false), Skins.DOCTOR, true)


func _load_settings() -> void:
	var cfg := ConfigFile.new()
	if cfg.load(CLIENT_SETTINGS) == OK:
		_name_edit.text = cfg.get_value("login", "name", "")
		_ip_edit.text = cfg.get_value("login", "server", "127.0.0.1")
		_pick_skin(int(cfg.get_value("login", "skin", _skin)))
		_touch_box.button_pressed = bool(cfg.get_value("controls", "touch", _touch_box.button_pressed))


func _save_settings() -> void:
	var cfg := ConfigFile.new()
	cfg.load(CLIENT_SETTINGS)                   # keep other settings (like brightness)
	cfg.set_value("login", "name", _name_edit.text.strip_edges())
	cfg.set_value("login", "server", _ip_edit.text.strip_edges())
	cfg.set_value("login", "skin", _skin)
	cfg.set_value("controls", "touch", _touch_box.button_pressed)
	cfg.save(CLIENT_SETTINGS)


func _on_disconnected() -> void:
	if _world:
		_world.queue_free()
		_world = null
		_status.text = "Disconnected from server."
	_menu.show()
