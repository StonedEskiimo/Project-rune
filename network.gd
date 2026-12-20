extends Node
## All networking lives here. This script is an autoload, so it exists at
## /root/Network on every machine (server and clients). RPCs need the same
## node path everywhere, which is why they all live in this one place.
##
## The golden rule: THE SERVER DECIDES. Clients only send requests
## ("I'm pressing right", "I cast fire bolt this way", "I pressed E").
## The server checks them, updates the real game state, and tells the
## players who need to know.
##
## Each player is on one map at a time (the overworld, the tavern, their
## house...). Players only hear about what happens on their own map.

const Runes := preload("res://runes.gd")
const Items := preload("res://items.gd")
const Maps := preload("res://maps.gd")
const Monsters := preload("res://monsters.gd")
const Shops := preload("res://shops.gd")
const Skins := preload("res://skins.gd")

signal map_entered(map_id: String, pos: Vector2)
signal player_spawned(id: int, player_name: String, pos: Vector2, level: int, skin: int, name_color: int)
signal look_changed(id: int, skin: int, name_color: int)
signal profile_received(profile: Dictionary)
signal player_despawned(id: int)
signal monster_spawned(mid: int, type: String, pos: Vector2)
signal states_updated(players: Dictionary, monsters: Dictionary)
signal chat_received(id: int, text: String)
signal projectile_spawned(pid: int, pos: Vector2, vel: Vector2, element: String)
signal projectile_removed(pid: int)
signal burst_shown(pos: Vector2, radius: float, element: String)
signal hit_shown(target: int, amount: int, element: String)
signal death_announced(victim: int, killer_name: String)
signal level_up_announced(id: int, level: int)
signal pickup_spawned(kid: int, pos: Vector2, items: Dictionary)
signal pickup_removed(kid: int)
signal inventory_updated(inventory: Dictionary)
signal stats_updated(level: int, xp: int, xp_next: int)
signal job_updated(text: String, target: Vector2)
signal notice_received(text: String)
signal shop_opened(shop_id: String)
signal dig_shown(pos: Vector2, found: bool)
signal connection_succeeded
signal login_succeeded
signal login_failed(reason: String)
signal connection_failed(reason: String)
signal disconnected

const PORT := 7777
const MAX_PLAYERS := 32
const SPEED := 115.0                 # pixels per second (a bit above a wolf, so you can still get away)
const SLOW_FACTOR := 0.5             # frost slows you to half speed
const SYNC_RATE := 20.0              # state updates sent per second
const VIEW_RANGE := 900.0            # only nearby players and monsters are sent to each player
const PLAYER_RADIUS := 12.0
const MAX_MANA := 100.0
const MANA_REGEN := 14.0             # per second
const RESPAWN_MS := 3000
const MAX_LEVEL := 30
const COMBAT_TAG_MS := 8000          # after PvP damage, fleeing to safety doesn't protect you
const INTERACT_RANGE := 56.0         # how close you must be to press E on something
const PICKUP_RADIUS := 20.0
const MAX_PICKUPS_PER_ZONE := 40
const PICKUP_SPAWN_SEC := 1.0
const JOB_PAY := 6                   # silver per courier job
const JOB_XP := 8
const MAX_NAME := 16
const MAX_CHAT := 120
const CHAT_COOLDOWN_MS := 500
const NOTICE_COOLDOWN_MS := 1500
## Characters are listed in skins.gd.

# ---- Accounts ----
## PUT YOUR ACCOUNT NAME IN THESE TWO LISTS.
## Admins can use test commands in chat, like "/xp 500".
const ADMINS := ["Koletti"]
## Characters only certain accounts may use: skin number -> account names.
## Anyone else who picks it gets the Wanderer instead.
const SKIN_OWNERS := {
	8: ["Koletti"],             # Plague Doctor
	20: ["HerAccountName"],     # Scarlet: put your wife's account name here
}
## Test commands only work when this is true (and only for admins).
const DEV_COMMANDS := true
## Where the server keeps every account. On Windows this is in
## %APPDATA%/Godot/app_userdata/Project Rune (working title)/
const SAVE_PATH := "user://accounts.json"
const BACKUP_PATH := "user://accounts.backup.json"
const AUTOSAVE_SEC := 30.0
const HASH_ROUNDS := 5000            # password hashing work (higher = slower to crack)
const MAX_LOGIN_FAILS := 5           # wrong passwords before the server kicks you
const MIN_PASSWORD := 6
const MAX_PASSWORD := 64

var local_name := ""
var _pending_login := {}             # what this client will send once connected

# ---- Server-only state ----
var _server_running := false
var _players := {}                   # peer id -> player data
var _monsters := {}                  # monster id (negative numbers) -> data
var _projectiles := {}
var _pickups := {}
var _next_pid := 1
var _next_mid := -1
var _next_pickup_id := 1
var _pickup_timer := 0.0
var _sync_timer := 0.0
var _autosave_timer := 0.0
var _accounts := {}                  # account key (lowercase name) -> account
var _sessions := {}                  # account key -> peer id currently logged in
var _login_fails := {}               # peer id -> failed attempts
var _rng := RandomNumberGenerator.new()
var _depleted := {}                  # "map|x,y" of a gathered tree/rock/flower -> msec it regrows


static func max_hp_for(level: int) -> float:
	return 100.0 + 10.0 * (level - 1)


static func xp_to_next(level: int) -> int:
	return 40 + 30 * level


func _ready() -> void:
	multiplayer.peer_disconnected.connect(_on_peer_disconnected)
	multiplayer.connected_to_server.connect(_on_connected_to_server)
	multiplayer.connection_failed.connect(_on_connection_failed)
	multiplayer.server_disconnected.connect(_on_server_disconnected)


# =====================================================================
# Starting / stopping
# =====================================================================

## Server with no local player (what you'd run on a rented server).
func start_dedicated_server() -> Error:
	return _create_server()


## Server + you play on it too. Handy for testing on one PC.
## The host logs in like everyone else (the host is always peer id 1).
## Pass solo = true to play alone with no network at all. That's what the
## web/iPhone version uses, since a browser can't open a game server.
func host_and_play(username: String, password: String, create: bool, skin: int, solo := false) -> Error:
	var err := _create_server(solo or OS.has_feature("web"))
	if err != OK:
		return err
	local_name = username
	_handle_login(1, username, password, create, skin)
	return OK


func join(address: String, username: String, password: String, create: bool, skin: int) -> Error:
	local_name = username
	_pending_login = {"username": username, "password": password, "create": create, "skin": skin}
	var peer := ENetMultiplayerPeer.new()
	var err := peer.create_client(address, PORT)
	if err != OK:
		return err
	multiplayer.multiplayer_peer = peer
	return OK


func leave() -> void:
	if _server_running:
		_save_all()
	if multiplayer.multiplayer_peer:
		multiplayer.multiplayer_peer.close()
	multiplayer.multiplayer_peer = OfflineMultiplayerPeer.new()
	_server_running = false
	_players.clear()
	_monsters.clear()
	_projectiles.clear()
	_pickups.clear()
	_sessions.clear()
	_login_fails.clear()
	_pending_login = {}


func _create_server(solo := false) -> Error:
	if solo:
		# No network: you are the server (peer 1) and the only player.
		multiplayer.multiplayer_peer = OfflineMultiplayerPeer.new()
	else:
		var peer := ENetMultiplayerPeer.new()
		var err := peer.create_server(PORT, MAX_PLAYERS)
		if err != OK:
			return err
		multiplayer.multiplayer_peer = peer
	_server_running = true
	_rng.randomize()
	_load_accounts()
	_spawn_initial_monsters()
	print("Playing solo (no network)" if solo else "Server listening on UDP port %d" % PORT)
	return OK


func _on_connected_to_server() -> void:
	connection_succeeded.emit()
	submit_login.rpc_id(1, _pending_login.username, _pending_login.password,
		_pending_login.create, _pending_login.skin)
	_pending_login = {}              # don't keep the password around


func _on_connection_failed() -> void:
	leave()
	connection_failed.emit("Couldn't reach the server.")


func _on_server_disconnected() -> void:
	leave()
	disconnected.emit()


func _on_peer_disconnected(id: int) -> void:
	_login_fails.erase(id)
	if not _server_running or not _players.has(id):
		return
	_save_player(id)
	_write_accounts()
	var map_id: String = _players[id].map
	_sessions.erase(_players[id].account)
	_players.erase(id)
	print("Player %d left" % id)
	_send_map(map_id, "despawn_player", [id])


# =====================================================================
# Sending helpers (server)
# =====================================================================

## Runs an RPC on one player's machine. If that player is the host, it just
## calls the function directly.
func _send_to(peer_id: int, method: String, args: Array) -> void:
	if peer_id == multiplayer.get_unique_id():
		callv(method, args)
	else:
		callv("rpc_id", [peer_id, method] + args)


## Runs an RPC for everyone on one map.
func _send_map(map_id: String, method: String, args: Array) -> void:
	for id in _players_on(map_id):
		_send_to(id, method, args)


func _players_on(map_id: String) -> Array:
	var ids := []
	for id in _players:
		if _players[id].map == map_id:
			ids.append(id)
	return ids


## Small message on one player's screen. Throttled unless forced.
func _notify(id: int, text: String, force := false) -> void:
	if not _players.has(id):
		return
	var p: Dictionary = _players[id]
	var now := Time.get_ticks_msec()
	if not force and now - int(p.last_notice) < NOTICE_COOLDOWN_MS:
		return
	p.last_notice = now
	_send_to(id, "notify_client", [text])


# =====================================================================
# Joining and changing maps
# =====================================================================

# =====================================================================
# Accounts: logging in, creating, saving
# =====================================================================

@rpc("any_peer", "call_remote", "reliable")
func submit_login(username: String, password: String, create: bool, skin: int) -> void:
	if _server_running:
		_handle_login(multiplayer.get_remote_sender_id(), username, password, create, skin)


func _handle_login(id: int, username: String, password: String, create: bool, skin: int) -> void:
	if _players.has(id):
		return
	var uname := username.strip_edges()
	var key := uname.to_lower()
	if password.length() > MAX_PASSWORD:
		_reject_login(id, "That password is too long.")
		return

	if create:
		var rule := RegEx.create_from_string("^[A-Za-z0-9_]{3,16}$")
		if rule.search(uname) == null:
			_reject_login(id, "Names must be 3-16 letters, numbers or _ (no spaces).")
			return
		if _accounts.has(key):
			_reject_login(id, "That name is already taken.")
			return
		if password.length() < MIN_PASSWORD:
			_reject_login(id, "Passwords need at least %d characters." % MIN_PASSWORD)
			return
		var salt := Crypto.new().generate_random_bytes(16).hex_encode()
		_accounts[key] = {
			"username": uname, "salt": salt, "hash": _hash_password(password, salt),
			"created": Time.get_datetime_string_from_system(),
			"data": {"level": 1, "xp": 0, "inventory": Items.STARTING_ITEMS.duplicate(),
				"skin": skin if Skins.valid(skin) and _may_use_skin(key, skin) else Skins.DEFAULT,
				"name_color": 0, "stats": {}, "pos": []},
		}
		_write_accounts()
		print("New account: %s" % uname)
	else:
		if not _accounts.has(key) or _hash_password(password, _accounts[key].salt) != _accounts[key].hash:
			_reject_login(id, "Wrong name or password.")
			return

	if _sessions.has(key):
		_reject_login(id, "That account is already logged in.")
		return
	_login_fails.erase(id)
	_sessions[key] = id
	_send_to(id, "login_ok", [])     # the client builds its world...
	_spawn_account(id, key)          # ...then we put the player in it


func _reject_login(id: int, reason: String) -> void:
	_send_to(id, "login_rejected", [reason])
	if id == multiplayer.get_unique_id():
		return
	_login_fails[id] = int(_login_fails.get(id, 0)) + 1
	if _login_fails[id] >= MAX_LOGIN_FAILS:
		multiplayer.multiplayer_peer.disconnect_peer(id)


## Salted and hashed many times, so the save file never contains real passwords.
func _hash_password(password: String, salt: String) -> String:
	var h := (salt + password).sha256_text()
	for i in HASH_ROUNDS:
		h = (salt + h).sha256_text()
	return h


@rpc("authority", "call_remote", "reliable")
func login_ok() -> void:
	login_succeeded.emit()


@rpc("authority", "call_remote", "reliable")
func login_rejected(reason: String) -> void:
	leave()
	login_failed.emit(reason)


func _spawn_account(id: int, key: String) -> void:
	var account: Dictionary = _accounts[key]
	var data: Dictionary = account.data
	# Your look is saved on your account (change it in game from your stats page).
	var skin := int(data.get("skin", Skins.DEFAULT))
	if not Skins.valid(skin) or not _may_use_skin(key, skin):
		skin = Skins.DEFAULT
	var inventory := {}
	for item in data.get("inventory", {}):
		if Items.ITEMS.has(item):                    # skip items that no longer exist
			inventory[item] = int(data.inventory[item])
	var level := clampi(int(data.get("level", 1)), 1, MAX_LEVEL)
	_players[id] = {
		"account": key, "name": account.username, "skin": skin,
		"name_color": clampi(int(data.get("name_color", 0)), 0, Skins.NAME_COLORS.size() - 1),
		"stats": (data.get("stats", {}) as Dictionary).duplicate(), "play_mark": Time.get_ticks_msec(),
		"created": str(account.get("created", "")),
		"map": "", "pos": Vector2.ZERO, "dir": Vector2.ZERO,
		"level": level, "xp": int(data.get("xp", 0)), "hp": max_hp_for(level), "mana": MAX_MANA,
		"cooldowns": {}, "slow_until": 0, "dead_until": 0, "combat_until": 0,
		"last_chat": 0, "last_notice": 0, "inventory": inventory, "job": {},
		"next_dig": 0, "next_gather": 0, "next_potion": 0,
	}
	# Back where you logged out, if that spot is still valid. Otherwise town.
	var pos: Vector2 = Maps.get_map(Maps.OVERWORLD).spawn
	var saved: Array = data.get("pos", [])
	if saved.size() == 2:
		var spot := Vector2(float(saved[0]), float(saved[1]))
		if Maps.bounds(Maps.OVERWORLD).has_point(spot) and not _hits_wall(Maps.OVERWORLD, spot, PLAYER_RADIUS) \
				and Maps.min_level_at(Maps.OVERWORLD, spot) <= level:
			pos = spot
	print("Player %d logged in as '%s'" % [id, account.username])
	_move_to_map(id, Maps.OVERWORLD, pos)
	_send_inventory(id)
	_send_stats(id)
	if int(data.get("level", 1)) == 1 and int(data.get("xp", 0)) == 0:
		_notify(id, "Welcome! Press E at the Job Board by the fountain to earn silver. Press M for the map.", true)
	else:
		_notify(id, "Welcome back, %s." % account.username, true)


## Copies a player's progress into their account (in memory).
func _save_player(id: int) -> void:
	var p: Dictionary = _players[id]
	if not _accounts.has(p.account):
		return
	var pos := []
	if p.map == Maps.OVERWORLD and p.dead_until == 0:
		pos = [p.pos.x, p.pos.y]
	var now := Time.get_ticks_msec()                 # add up time played
	p.stats["playtime"] = int(p.stats.get("playtime", 0)) + int((now - int(p.play_mark)) / 1000)
	p.play_mark = now
	_accounts[p.account].data = {
		"level": int(p.level), "xp": int(p.xp), "inventory": p.inventory.duplicate(),
		"skin": int(p.skin), "name_color": int(p.name_color), "stats": p.stats.duplicate(), "pos": pos,
	}


func _save_all() -> void:
	for id in _players:
		_save_player(id)
	_write_accounts()


## Writes every account to disk, keeping the previous file as a backup.
func _write_accounts() -> void:
	if FileAccess.file_exists(SAVE_PATH):
		DirAccess.copy_absolute(ProjectSettings.globalize_path(SAVE_PATH),
			ProjectSettings.globalize_path(BACKUP_PATH))
	var file := FileAccess.open(SAVE_PATH, FileAccess.WRITE)
	if file == null:
		push_error("Couldn't save accounts (error %d)" % FileAccess.get_open_error())
		return
	file.store_string(JSON.stringify(_accounts, "\t"))
	file.close()


func _load_accounts() -> void:
	_accounts = {}
	for path in [SAVE_PATH, BACKUP_PATH]:
		if not FileAccess.file_exists(path):
			continue
		var parsed = JSON.parse_string(FileAccess.get_file_as_string(path))
		if parsed is Dictionary:
			_accounts = parsed
			print("Loaded %d accounts from %s" % [_accounts.size(), path])
			return
		push_warning("Account file %s is damaged, trying the backup." % path)


func _is_admin(id: int) -> bool:
	return _players.has(id) and _list_has(ADMINS, _players[id].account)


func _list_has(names: Array, key: String) -> bool:
	for n in names:
		if str(n).to_lower() == key:
			return true
	return false


func _notification(what: int) -> void:
	# Save when the server window is closed normally.
	if what == NOTIFICATION_WM_CLOSE_REQUEST and _server_running:
		_save_all()


func _move_to_map(id: int, map_id: String, pos: Vector2) -> void:
	var p: Dictionary = _players[id]
	var old_map: String = p.map
	if old_map != "":
		for other in _players_on(old_map):
			if other != id:
				_send_to(other, "despawn_player", [id])
	p.map = map_id
	p.pos = pos
	p.dir = Vector2.ZERO

	_send_to(id, "enter_map", [map_id, pos])
	for other in _players_on(map_id):
		var o: Dictionary = _players[other]
		_send_to(id, "spawn_player", [other, o.name, o.pos, o.level, o.skin, o.name_color])   # includes yourself
		if other != id:
			_send_to(other, "spawn_player", [id, p.name, p.pos, p.level, p.skin, p.name_color])
	for mid in _monsters:
		var m: Dictionary = _monsters[mid]
		if m.map == map_id:
			_send_to(id, "spawn_monster", [mid, m.type, m.pos])
	for kid in _pickups:
		var pk: Dictionary = _pickups[kid]
		if pk.map == map_id:
			_send_to(id, "spawn_pickup", [kid, pk.pos, pk.items])
	_send_job(id)


@rpc("authority", "call_remote", "reliable")
func enter_map(map_id: String, pos: Vector2) -> void:
	map_entered.emit(map_id, pos)


@rpc("authority", "call_remote", "reliable")
func spawn_player(id: int, player_name: String, pos: Vector2, level: int, skin: int, name_color: int) -> void:
	player_spawned.emit(id, player_name, pos, level, skin, name_color)


# ---------------------------------------------------------------------
# Your look (wardrobe) and your stats page
# ---------------------------------------------------------------------

func request_look(skin: int, name_color: int) -> void:
	if _server_running:
		_handle_look(multiplayer.get_unique_id(), skin, name_color)
	else:
		submit_look.rpc_id(1, skin, name_color)


@rpc("any_peer", "call_remote", "reliable")
func submit_look(skin: int, name_color: int) -> void:
	if _server_running:
		_handle_look(multiplayer.get_remote_sender_id(), skin, name_color)


func _handle_look(id: int, skin: int, name_color: int) -> void:
	if not _players.has(id):
		return
	var p: Dictionary = _players[id]
	if not Skins.valid(skin) or Skins.LIST[skin].get("hidden", false) and skin != int(p.skin):
		return
	if not _may_use_skin(p.account, skin):
		_notify(id, "That character is exclusive.", true)
		return
	if Time.get_ticks_msec() < int(p.combat_until):
		_notify(id, "You can't change while in combat.", true)
		return
	p.skin = skin
	p.name_color = clampi(name_color, 0, Skins.NAME_COLORS.size() - 1)
	_save_player(id)
	_send_map(p.map, "player_look", [id, p.skin, p.name_color])
	_send_profile(id)


@rpc("authority", "call_remote", "reliable")
func player_look(id: int, skin: int, name_color: int) -> void:
	look_changed.emit(id, skin, name_color)


func request_profile() -> void:
	if _server_running:
		_send_profile(multiplayer.get_unique_id())
	else:
		submit_profile_request.rpc_id(1)


@rpc("any_peer", "call_remote", "reliable")
func submit_profile_request() -> void:
	if _server_running and _players.has(multiplayer.get_remote_sender_id()):
		_send_profile(multiplayer.get_remote_sender_id())


## Everything the stats page shows.
func _send_profile(id: int) -> void:
	var p: Dictionary = _players[id]
	var now := Time.get_ticks_msec()
	var stats: Dictionary = p.stats.duplicate()
	stats["playtime"] = int(stats.get("playtime", 0)) + int((now - int(p.play_mark)) / 1000)
	var zi := Maps.zone_index_at(p.map, p.pos)
	var zone_name := "Indoors"
	if zi >= 0:
		zone_name = str(Maps.get_map(p.map).zones[zi].name)
	var owned := []
	for s in Skins.offered():
		if _may_use_skin(p.account, s):
			owned.append(s)
	_send_to(id, "show_profile", [{
		"name": p.name, "level": int(p.level), "xp": int(p.xp), "xp_next": xp_to_next(int(p.level)),
		"hp": roundi(p.hp), "max_hp": roundi(max_hp_for(int(p.level))), "mana": roundi(p.mana), "max_mana": roundi(MAX_MANA),
		"silver": int(p.inventory.get("silver", 0)), "zone": zone_name,
		"shielded": int(p.level) < Maps.PVP_MIN_LEVEL, "skin": int(p.skin), "name_color": int(p.name_color),
		"owned_skins": owned, "stats": stats, "created": p.created,
	}])


@rpc("authority", "call_remote", "reliable")
func show_profile(profile: Dictionary) -> void:
	profile_received.emit(profile)


## Add to one of your lifetime counters (shown on the stats page).
func _bump(id: int, key: String, amount := 1) -> void:
	if _players.has(id):
		var st: Dictionary = _players[id].stats
		st[key] = int(st.get(key, 0)) + amount


@rpc("authority", "call_remote", "reliable")
func despawn_player(id: int) -> void:
	player_despawned.emit(id)


@rpc("authority", "call_remote", "reliable")
func spawn_monster(mid: int, type: String, pos: Vector2) -> void:
	monster_spawned.emit(mid, type, pos)


# =====================================================================
# Requests from clients
# =====================================================================

func send_input(dir: Vector2) -> void:
	if _server_running:
		_apply_input(multiplayer.get_unique_id(), dir)
	else:
		submit_input.rpc_id(1, dir)


@rpc("any_peer", "call_remote", "reliable")
func submit_input(dir: Vector2) -> void:
	if _server_running:
		_apply_input(multiplayer.get_remote_sender_id(), dir)


func _apply_input(id: int, dir: Vector2) -> void:
	if _players.has(id):
		_players[id].dir = dir.limit_length(1.0)   # never trust the client


func request_interact() -> void:
	if _server_running:
		_handle_interact(multiplayer.get_unique_id())
	else:
		submit_interact.rpc_id(1)


@rpc("any_peer", "call_remote", "reliable")
func submit_interact() -> void:
	if _server_running:
		_handle_interact(multiplayer.get_remote_sender_id())


func _handle_interact(id: int) -> void:
	if not _players.has(id):
		return
	var p: Dictionary = _players[id]
	if p.dead_until > 0:
		return
	if _try_job(id):
		return
	for door in Maps.get_map(p.map).doors:
		if p.pos.distance_to(door.pos) <= INTERACT_RANGE:
			var target: String = door.to
			if target == "house":
				target = "house:%d" % id          # everyone gets their own house
			_move_to_map(id, target, Maps.exit_pos(door) if door.to == Maps.OVERWORLD else door.to_pos)
			return
	var shop_id := _shop_near(p)
	if shop_id != "":
		_send_to(id, "open_shop", [shop_id])
		return
	if _try_gather(id):
		return
	_try_dig(id)


# ---------------------------------------------------------------------
# Shops, crafting and potions
# ---------------------------------------------------------------------

func _shop_near(p: Dictionary) -> String:
	for shop_id in Shops.on_map(Maps.template_of(p.map)):
		if p.pos.distance_to(Shops.position(shop_id)) <= Shops.SHOP_RANGE:
			return shop_id
	return ""


## The server double-checks you're actually standing at that shop.
func _at_shop(id: int, shop_id: String) -> bool:
	if not _players.has(id) or not Shops.SHOPS.has(shop_id):
		return false
	var p: Dictionary = _players[id]
	return p.dead_until == 0 and Maps.template_of(p.map) == Shops.SHOPS[shop_id].map \
		and p.pos.distance_to(Shops.position(shop_id)) <= Shops.SHOP_RANGE + 40.0


@rpc("authority", "call_remote", "reliable")
func open_shop(shop_id: String) -> void:
	shop_opened.emit(shop_id)


func request_buy(shop_id: String, item: String, count: int) -> void:
	if _server_running:
		_handle_buy(multiplayer.get_unique_id(), shop_id, item, count)
	else:
		submit_buy.rpc_id(1, shop_id, item, count)


@rpc("any_peer", "call_remote", "reliable")
func submit_buy(shop_id: String, item: String, count: int) -> void:
	if _server_running:
		_handle_buy(multiplayer.get_remote_sender_id(), shop_id, item, count)


func _handle_buy(id: int, shop_id: String, item: String, count: int) -> void:
	if not _at_shop(id, shop_id) or not Shops.SHOPS[shop_id].sells.has(item):
		return
	count = clampi(count, 1, 20)
	var inv: Dictionary = _players[id].inventory
	if Items.ITEMS[item].kind == "tool" and inv.has(item):
		_notify(id, "You already have a %s." % Items.ITEMS[item].name, true)
		return
	var cost: int = int(Shops.SHOPS[shop_id].sells[item]) * count
	if int(inv.get("silver", 0)) < cost:
		_notify(id, "You need %d silver for that." % cost, true)
		return
	_take_item(id, "silver", cost)
	_add_item(id, item, count)


func request_sell(shop_id: String, item: String, count: int) -> void:
	if _server_running:
		_handle_sell(multiplayer.get_unique_id(), shop_id, item, count)
	else:
		submit_sell.rpc_id(1, shop_id, item, count)


@rpc("any_peer", "call_remote", "reliable")
func submit_sell(shop_id: String, item: String, count: int) -> void:
	if _server_running:
		_handle_sell(multiplayer.get_remote_sender_id(), shop_id, item, count)


func _handle_sell(id: int, shop_id: String, item: String, count: int) -> void:
	if not _at_shop(id, shop_id) or not Shops.SHOPS[shop_id].buys.has(item):
		return
	var have := int(_players[id].inventory.get(item, 0))
	if have <= 0:
		return
	count = clampi(count, 1, have)
	_take_item(id, item, count, false)
	_add_item(id, "silver", int(Shops.SHOPS[shop_id].buys[item]) * count)


func request_craft(shop_id: String, recipe_id: String) -> void:
	if _server_running:
		_handle_craft(multiplayer.get_unique_id(), shop_id, recipe_id)
	else:
		submit_craft.rpc_id(1, shop_id, recipe_id)


@rpc("any_peer", "call_remote", "reliable")
func submit_craft(shop_id: String, recipe_id: String) -> void:
	if _server_running:
		_handle_craft(multiplayer.get_remote_sender_id(), shop_id, recipe_id)


func _handle_craft(id: int, shop_id: String, recipe_id: String) -> void:
	if not _at_shop(id, shop_id) or not Shops.SHOPS[shop_id].crafts.has(recipe_id):
		return
	var recipe: Dictionary = Shops.RECIPES[recipe_id]
	var inv: Dictionary = _players[id].inventory
	var kind: String = Items.ITEMS[recipe.item].kind
	if (kind == "tool" or kind == "rune") and inv.has(recipe.item):
		_notify(id, "You already have a %s." % Items.ITEMS[recipe.item].name, true)
		return
	if int(inv.get("silver", 0)) < int(recipe.silver):
		_notify(id, "The fee is %d silver." % int(recipe.silver), true)
		return
	for need in recipe.needs:
		if int(inv.get(need, 0)) < int(recipe.needs[need]):
			_notify(id, "You need %d %s." % [int(recipe.needs[need]), Items.ITEMS[need].name], true)
			return
	for need in recipe.needs:
		_take_item(id, need, int(recipe.needs[need]), false)
	_take_item(id, "silver", int(recipe.silver), false)
	_add_item(id, recipe.item, int(recipe.count))
	_bump(id, "crafted")
	_give_xp(id, 6 if kind == "rune" else 3)


func request_use(item: String) -> void:
	if _server_running:
		_handle_use(multiplayer.get_unique_id(), item)
	else:
		submit_use.rpc_id(1, item)


@rpc("any_peer", "call_remote", "reliable")
func submit_use(item: String) -> void:
	if _server_running:
		_handle_use(multiplayer.get_remote_sender_id(), item)


func _handle_use(id: int, item: String) -> void:
	if not _players.has(id) or not Items.POTIONS.has(item):
		return
	var p: Dictionary = _players[id]
	var now := Time.get_ticks_msec()
	if p.dead_until > 0 or now < int(p.next_potion):
		return
	if int(p.inventory.get(item, 0)) <= 0:
		_notify(id, "You have no %s." % Items.ITEMS[item].name, true)
		return
	var effect: Dictionary = Items.POTIONS[item]
	p.next_potion = now + Items.POTION_COOLDOWN_MS
	p.hp = minf(max_hp_for(int(p.level)), p.hp + float(effect.get("hp", 0.0)))
	p.mana = minf(MAX_MANA, p.mana + float(effect.get("mana", 0.0)))
	_take_item(id, item, 1)


# ---------------------------------------------------------------------
# Gathering (trees, rocks, flowers) and digging for shells
# ---------------------------------------------------------------------

func _try_gather(id: int) -> bool:
	var p: Dictionary = _players[id]
	for d in Maps.nearby_decor(p.map, p.pos, Items.GATHER_RANGE):
		var kind := Items.gather_kind(d.type)
		if kind == "":
			continue
		var g: Dictionary = Items.GATHER[kind]
		var now := Time.get_ticks_msec()
		if now < int(p.next_gather):
			return true
		if g.tool != "" and not p.inventory.has(g.tool):
			_notify(id, "You need a %s for that. The General Store and the Forge sell them." % Items.ITEMS[g.tool].name, true)
			return true
		var key := "%s|%d,%d" % [Maps.template_of(p.map), int(d.pos.x), int(d.pos.y)]
		if now < int(_depleted.get(key, 0)):
			_notify(id, "Nothing left here for now. Try another.", true)
			return true
		p.next_gather = now + Items.GATHER_COOLDOWN_MS
		_depleted[key] = now + int(g.regrow) * 1000
		var got := false
		for drop in g.drops:
			var n := _rng.randi_range(int(drop[1]), int(drop[2]))
			if n > 0:
				_add_item(id, drop[0], n, false)
				got = true
		_send_inventory(id)
		_send_map(p.map, "show_dig", [d.pos, got])
		_bump(id, "gathered")
		_give_xp(id, 1)
		return true
	return false


func _try_dig(id: int) -> void:
	var p: Dictionary = _players[id]
	if not Maps.is_sand(p.map, p.pos):
		return
	if not p.inventory.has("shovel"):
		_notify(id, "You could dig here with a shovel. Marina at the harbor sells them.", true)
		return
	var now := Time.get_ticks_msec()
	if now < int(p.next_dig):
		return
	p.next_dig = now + Items.DIG_COOLDOWN_MS
	var found := Items.roll_table(Items.DIG_TABLE, _rng)
	for item in found:
		_add_item(id, item, int(found[item]))
		_bump(id, "shells", int(found[item]))
	if found.is_empty():
		_notify(id, "Just sand.", true)
	else:
		_give_xp(id, 2 if found.has("pearl") or found.has("shell_conch") else 1)
	_send_map(p.map, "show_dig", [p.pos + Vector2(0, 4), not found.is_empty()])


@rpc("authority", "call_remote", "reliable")
func show_dig(pos: Vector2, found: bool) -> void:
	dig_shown.emit(pos, found)


func request_cast(element: String, shape: String, aim: Vector2) -> void:
	if _server_running:
		_handle_cast(multiplayer.get_unique_id(), element, shape, aim)
	else:
		submit_cast.rpc_id(1, element, shape, aim)


@rpc("any_peer", "call_remote", "reliable")
func submit_cast(element: String, shape: String, aim: Vector2) -> void:
	if _server_running:
		_handle_cast(multiplayer.get_remote_sender_id(), element, shape, aim)


func send_chat(text: String) -> void:
	if _server_running:
		_handle_chat(multiplayer.get_unique_id(), text)
	else:
		submit_chat.rpc_id(1, text)


@rpc("any_peer", "call_remote", "reliable")
func submit_chat(text: String) -> void:
	if _server_running:
		_handle_chat(multiplayer.get_remote_sender_id(), text)


# =====================================================================
# Spells and combat
# =====================================================================

func _handle_cast(id: int, element: String, shape: String, aim: Vector2) -> void:
	if not _players.has(id) or not Runes.ELEMENTS.has(element) or not Runes.SHAPES.has(shape):
		return
	var p: Dictionary = _players[id]
	var now := Time.get_ticks_msec()
	var ready_at: int = p.cooldowns.get(shape, 0)
	if p.dead_until > 0 or now < ready_at:
		return
	var inv: Dictionary = p.inventory
	if not inv.has(Items.rune_for(element)) or not inv.has(Items.rune_for(shape)):
		return
	if Maps.is_safe(p.map, p.pos):
		return                           # spells are sealed in safe zones
	var el: Dictionary = Runes.ELEMENTS[element]
	var sh: Dictionary = Runes.SHAPES[shape]
	var cost: float = sh.mana
	if p.mana < cost:
		return
	var damage: float = float(sh.damage) * float(el.damage)

	if shape == "bolt":
		if aim.length() < 1.0:
			return
		var dir: Vector2 = aim.normalized()
		var vel: Vector2 = dir * float(sh.speed) * float(el.speed)
		var start: Vector2 = p.pos + dir * (PLAYER_RADIUS + 6.0)
		var pid := _next_pid
		_next_pid += 1
		_projectiles[pid] = {
			"owner": id, "map": p.map, "element": element, "pos": start, "vel": vel,
			"left": float(sh.range), "damage": damage,
		}
		_send_map(p.map, "spawn_projectile", [pid, start, vel, element])
	elif shape == "burst":
		var radius: float = sh.radius
		for other in _players_on(p.map):
			var o: Dictionary = _players[other]
			if _can_hurt_player(id, other, now) and o.pos.distance_to(p.pos) <= radius + PLAYER_RADIUS:
				_damage_player(other, damage, element, id, now)
		for mid in _monsters:
			var m: Dictionary = _monsters[mid]
			if m.map == p.map and m.dead_until == 0 \
					and m.pos.distance_to(p.pos) <= radius + float(Monsters.TYPES[m.type].size):
				_damage_monster(mid, damage, element, id, now)
		_send_map(p.map, "show_burst", [p.pos, radius, element])

	p.mana = p.mana - cost
	p.cooldowns[shape] = now + int(float(sh.cooldown) * 1000.0)


## The PvP rules, all in one place.
func _can_hurt_player(attacker: int, target: int, now: int) -> bool:
	if attacker == target or not _players.has(attacker) or not _players.has(target):
		return false
	var a: Dictionary = _players[attacker]
	var t: Dictionary = _players[target]
	if t.dead_until > 0 or a.map != t.map:
		return false
	# Newbie shield: both players must be high enough level.
	if int(a.level) < Maps.PVP_MIN_LEVEL or int(t.level) < Maps.PVP_MIN_LEVEL:
		return false
	# Both must be in a PvP zone, unless combat-tagged (no running from a fight).
	var a_ok := Maps.is_pvp(a.map, a.pos) or now < int(a.combat_until)
	var t_ok := Maps.is_pvp(t.map, t.pos) or now < int(t.combat_until)
	return a_ok and t_ok


## attacker > 0 is a player, attacker < 0 is a monster.
func _damage_player(target: int, amount: float, element: String, attacker: int, now: int) -> void:
	var p: Dictionary = _players[target]
	p.hp = maxf(0.0, p.hp - amount)
	if Runes.ELEMENTS.has(element) and float(Runes.ELEMENTS[element].slow) > 0.0:
		p.slow_until = now + int(float(Runes.ELEMENTS[element].slow) * 1000.0)
	if attacker > 0 and _players.has(attacker):
		p.combat_until = now + COMBAT_TAG_MS
		_players[attacker].combat_until = now + COMBAT_TAG_MS
	_send_map(p.map, "show_hit", [target, roundi(amount), element])
	if p.hp <= 0.0:
		p.dead_until = now + RESPAWN_MS
		_bump(target, "deaths")
		if attacker > 0 and _players.has(attacker):
			_bump(attacker, "players")
		_drop_resources(target)
		_send_map(p.map, "announce_death", [target, _name_of(attacker)])
		if attacker > 0 and _players.has(attacker):
			_give_xp(attacker, 30 + 5 * int(p.level))


func _damage_monster(mid: int, amount: float, element: String, attacker: int, now: int) -> void:
	var m: Dictionary = _monsters[mid]
	if m.dead_until > 0:
		return
	m.hp = maxf(0.0, m.hp - amount)
	if Runes.ELEMENTS.has(element) and float(Runes.ELEMENTS[element].slow) > 0.0:
		m.slow_until = now + int(float(Runes.ELEMENTS[element].slow) * 1000.0)
	if attacker > 0:
		m.target = attacker              # it fights back
	_send_map(m.map, "show_hit", [mid, roundi(amount), element])
	if m.hp <= 0.0:
		var def: Dictionary = Monsters.TYPES[m.type]
		m.dead_until = now + Monsters.RESPAWN_MS
		m.target = 0
		if attacker > 0 and _players.has(attacker):
			_give_xp(attacker, int(def.xp))
			_bump(attacker, "monsters")
		if _rng.randf() < float(def.loot_chance):
			var zone: Dictionary = Maps.get_map(m.map).zones[m.zone]
			_spawn_pickup(m.map, m.pos, Items.roll_loot(zone.loot, _rng), -1)


func _name_of(id: int) -> String:
	if id > 0 and _players.has(id):
		return _players[id].name
	if id < 0 and _monsters.has(id):
		return "a " + str(Monsters.TYPES[_monsters[id].type].name)
	return "someone"


@rpc("authority", "call_remote", "reliable")
func spawn_projectile(pid: int, pos: Vector2, vel: Vector2, element: String) -> void:
	projectile_spawned.emit(pid, pos, vel, element)


@rpc("authority", "call_remote", "reliable")
func remove_projectile(pid: int) -> void:
	projectile_removed.emit(pid)


@rpc("authority", "call_remote", "reliable")
func show_burst(pos: Vector2, radius: float, element: String) -> void:
	burst_shown.emit(pos, radius, element)


@rpc("authority", "call_remote", "reliable")
func show_hit(target: int, amount: int, element: String) -> void:
	hit_shown.emit(target, amount, element)


@rpc("authority", "call_remote", "reliable")
func announce_death(victim: int, killer_name: String) -> void:
	death_announced.emit(victim, killer_name)


# =====================================================================
# XP and levels
# =====================================================================

func _give_xp(id: int, amount: int) -> void:
	if amount <= 0 or not _players.has(id):
		return
	var p: Dictionary = _players[id]
	p.xp = int(p.xp) + amount
	var leveled := false
	while int(p.level) < MAX_LEVEL and int(p.xp) >= xp_to_next(int(p.level)):
		p.xp = int(p.xp) - xp_to_next(int(p.level))
		p.level = int(p.level) + 1
		leveled = true
	if leveled:
		p.hp = max_hp_for(int(p.level))           # full heal on level up
		_send_map(p.map, "announce_level_up", [id, int(p.level)])
		for zone in Maps.get_map(Maps.OVERWORLD).zones:
			if int(zone.min_level) == int(p.level):
				_notify(id, "Level %d! %s is now open to you." % [p.level, zone.name], true)
		if int(p.level) == Maps.PVP_MIN_LEVEL:
			_send_to(id, "notify_client", ["PvP unlocked. Other players can now fight you in PvP zones."])
	_send_stats(id)


func _send_stats(id: int) -> void:
	var p: Dictionary = _players[id]
	_send_to(id, "set_stats", [int(p.level), int(p.xp), xp_to_next(int(p.level))])


@rpc("authority", "call_remote", "reliable")
func set_stats(level: int, xp: int, xp_next: int) -> void:
	stats_updated.emit(level, xp, xp_next)


@rpc("authority", "call_remote", "reliable")
func announce_level_up(id: int, level: int) -> void:
	level_up_announced.emit(id, level)


@rpc("authority", "call_remote", "reliable")
func notify_client(text: String) -> void:
	notice_received.emit(text)


# =====================================================================
# Town jobs (courier: pick up a crate, deliver it, get paid)
# =====================================================================

func _try_job(id: int) -> bool:
	var p: Dictionary = _players[id]
	if p.map != Maps.OVERWORLD:
		return false
	var stops: Dictionary = Maps.get_map(Maps.OVERWORLD).job_stops
	var job: Dictionary = p.job
	if job.is_empty():
		if p.pos.distance_to(stops["Job Board"]) > INTERACT_RANGE:
			return false
		var names: Array = stops.keys().filter(func(n): return n != "Job Board")
		var from: String = names[_rng.randi() % names.size()]
		names.erase(from)
		var to: String = names[_rng.randi() % names.size()]
		p.job = {"from": from, "to": to, "stage": "pickup"}
		_send_job(id)
		return true
	var stop_name: String = job.from if job.stage == "pickup" else job.to
	if p.pos.distance_to(stops[stop_name]) > INTERACT_RANGE:
		return false
	if job.stage == "pickup":
		job.stage = "deliver"
	else:
		p.job = {}
		_add_item(id, "silver", JOB_PAY)
		_bump(id, "jobs")
		_give_xp(id, JOB_XP)
		_notify(id, "Job done! +%d Silver. Visit the Job Board for another." % JOB_PAY, true)
	_send_job(id)
	return true


func _send_job(id: int) -> void:
	var p: Dictionary = _players[id]
	var job: Dictionary = p.job
	if job.is_empty():
		_send_to(id, "set_job", ["", Vector2.INF])
		return
	var stops: Dictionary = Maps.get_map(Maps.OVERWORLD).job_stops
	var text: String
	var target: Vector2
	if job.stage == "pickup":
		text = "Job: pick up a crate at the %s" % job.from
		target = stops[job.from]
	else:
		text = "Job: deliver the crate to the %s" % job.to
		target = stops[job.to]
	if p.map != Maps.OVERWORLD:
		target = Vector2.INF
	_send_to(id, "set_job", [text, target])


@rpc("authority", "call_remote", "reliable")
func set_job(text: String, target: Vector2) -> void:
	job_updated.emit(text, target)


# =====================================================================
# The server's game loop
# =====================================================================

func _physics_process(delta: float) -> void:
	if not _server_running:
		return
	var now := Time.get_ticks_msec()

	for id in _players:
		var p: Dictionary = _players[id]
		if p.map == "":
			continue
		if p.dead_until > 0:
			if now >= p.dead_until:          # respawn in town
				p.dead_until = 0
				p.hp = max_hp_for(int(p.level))
				p.mana = MAX_MANA
				p.slow_until = 0
				p.combat_until = 0
				p.pos = Maps.get_map(Maps.OVERWORLD).spawn
			continue
		p.mana = minf(MAX_MANA, p.mana + MANA_REGEN * delta)
		if p.dir != Vector2.ZERO:
			var speed: float = SPEED * (SLOW_FACTOR if now < p.slow_until else 1.0)
			p.pos = _move_player(id, p, p.dir * speed * delta)

	_update_monsters(delta, now)
	_update_projectiles(delta, now)
	_update_pickups(delta)

	_autosave_timer += delta
	if _autosave_timer >= AUTOSAVE_SEC:
		_autosave_timer = 0.0
		_save_all()

	_sync_timer += delta
	if _sync_timer >= 1.0 / SYNC_RATE:
		_sync_timer = 0.0
		_sync(now)


func _sync(now: int) -> void:
	# Each player only hears about players and monsters near them, which keeps
	# traffic small on a big map.
	var player_states := {}
	for id in _players:
		var p: Dictionary = _players[id]
		if p.map == "":
			continue
		var hp_pct := roundi(100.0 * p.hp / max_hp_for(int(p.level)))
		player_states[id] = [p.pos, hp_pct, roundi(p.mana), p.dead_until > 0,
			now < int(p.combat_until), int(p.level), now < int(p.slow_until)]
	for id in _players:
		var me: Dictionary = _players[id]
		if me.map == "":
			continue
		var ps := {}
		for other in _players:
			var o: Dictionary = _players[other]
			if o.map == me.map and (other == id or o.pos.distance_to(me.pos) <= VIEW_RANGE):
				ps[other] = player_states[other]
		var ms := {}
		for mid in _monsters:
			var m: Dictionary = _monsters[mid]
			if m.map == me.map and m.pos.distance_to(me.pos) <= VIEW_RANGE:
				ms[mid] = [m.pos, roundi(100.0 * m.hp / float(Monsters.TYPES[m.type].hp)), m.dead_until > 0]
		_send_to(id, "sync_states", [ps, ms])


## 20 times a second. "Unreliable" is fine here: if one update gets lost,
## the next one arrives 50 ms later anyway.
@rpc("authority", "call_remote", "unreliable_ordered")
func sync_states(players: Dictionary, monsters: Dictionary) -> void:
	states_updated.emit(players, monsters)


# =====================================================================
# Movement and walls
# =====================================================================

## Moves one axis at a time so you slide along walls instead of sticking.
func _move_player(id: int, p: Dictionary, step: Vector2) -> Vector2:
	var pos: Vector2 = p.pos
	var try_x := Vector2(pos.x + step.x, pos.y)
	if _can_stand(id, p, try_x):
		pos = try_x
	var try_y := Vector2(pos.x, pos.y + step.y)
	if _can_stand(id, p, try_y):
		pos = try_y
	return pos


func _can_stand(id: int, p: Dictionary, pos: Vector2) -> bool:
	if not Maps.bounds(p.map).has_point(pos):
		return false
	if _hits_wall(p.map, pos, PLAYER_RADIUS):
		return false
	var need := Maps.min_level_at(p.map, pos)
	if need > int(p.level):
		_notify(id, "%s requires level %d." % [Maps.zone_at(p.map, pos).name, need])
		return false
	return true


## Walls, buildings, trees, rocks, water: anything solid (see Maps.layout).
func _hits_wall(map_id: String, pos: Vector2, margin: float) -> bool:
	return Maps.blocked(map_id, pos, margin)


## A random open spot in one zone of the island.
func _random_spot_in_zone(zone_index: int) -> Vector2:
	for attempt in 10:
		var spot := Maps.random_spot(zone_index, _rng)
		if spot == Vector2.INF or not _hits_wall(Maps.OVERWORLD, spot, 16.0):
			return spot
	return Vector2.INF


# =====================================================================
# Monsters
# =====================================================================

func _spawn_initial_monsters() -> void:
	var zones: Array = Maps.get_map(Maps.OVERWORLD).zones
	for zi in zones.size():
		var zone: Dictionary = zones[zi]
		if zone.monster == "":
			continue
		var def: Dictionary = Monsters.TYPES[zone.monster]
		for n in int(zone.monster_count):
			var spot := _random_spot_in_zone(zi)
			if spot == Vector2.INF:
				continue
			_monsters[_next_mid] = {
				"type": zone.monster, "map": Maps.OVERWORLD, "zone": zi,
				"pos": spot, "home": spot, "hp": float(def.hp),
				"target": 0, "attack_ready": 0, "slow_until": 0, "dead_until": 0,
				"wander": spot, "wander_until": 0,
			}
			_next_mid -= 1


func _update_monsters(delta: float, now: int) -> void:
	for mid in _monsters:
		var m: Dictionary = _monsters[mid]
		var def: Dictionary = Monsters.TYPES[m.type]
		if m.dead_until > 0:
			if now >= m.dead_until:          # respawn somewhere in its zone
				var spot := _random_spot_in_zone(m.zone)
				if spot != Vector2.INF:
					m.pos = spot
					m.home = spot
					m.wander = spot
				m.hp = float(def.hp)
				m.dead_until = 0
			continue

		var target: int = m.target
		if target != 0 and not _valid_monster_target(m, target, def, false):
			target = 0
		if target == 0:
			target = _find_monster_target(m, def)
		m.target = target

		var speed: float = float(def.speed) * (SLOW_FACTOR if now < m.slow_until else 1.0)
		var goal: Vector2 = m.pos
		if target != 0:
			var tp: Vector2 = _players[target].pos
			# big sprites (like the wolf) stop further away so they don't stand on you
			var reach: float = float(def.get("reach", float(def.size) + PLAYER_RADIUS + 4.0))
			if m.pos.distance_to(tp) <= reach:
				if now >= m.attack_ready:
					m.attack_ready = now + Monsters.ATTACK_COOLDOWN_MS
					_damage_player(target, float(def.damage), "", mid, now)
			else:
				goal = tp
		else:
			if m.pos.distance_to(m.wander) < 6.0 or now >= m.wander_until:
				var home: Vector2 = m.home
				var offset := Vector2(_rng.randf_range(-120, 120), _rng.randf_range(-120, 120))
				m.wander = home + offset
				m.wander_until = now + _rng.randi_range(2000, 5000)
			goal = m.wander
			speed *= 0.4

		var to_goal: Vector2 = goal - m.pos
		if to_goal.length() > 1.0:
			var step := to_goal.normalized() * minf(speed * delta, to_goal.length())
			var next: Vector2 = m.pos + step
			# Monsters stay in their own zone (and never walk into town).
			if Maps.zone_index_at(m.map, next) == m.zone and not _hits_wall(m.map, next, float(def.size)):
				m.pos = next
			elif target == 0:
				m.wander_until = 0               # blocked: pick somewhere else to wander


func _valid_monster_target(m: Dictionary, id: int, def: Dictionary, check_aggro: bool) -> bool:
	if not _players.has(id):
		return false
	var p: Dictionary = _players[id]
	if p.map != m.map or p.dead_until > 0 or Maps.is_safe(p.map, p.pos):
		return false
	if p.pos.distance_to(m.home) > Monsters.LEASH:
		return false
	if check_aggro and p.pos.distance_to(m.pos) > float(def.aggro):
		return false
	return true


func _find_monster_target(m: Dictionary, def: Dictionary) -> int:
	var best := 0
	var best_dist := INF
	for id in _players:
		if _valid_monster_target(m, id, def, true):
			var d: float = _players[id].pos.distance_to(m.pos)
			if d < best_dist:
				best_dist = d
				best = id
	return best


# =====================================================================
# Projectiles
# =====================================================================

func _update_projectiles(delta: float, now: int) -> void:
	var done := []
	for pid in _projectiles:
		var pr: Dictionary = _projectiles[pid]
		var step: Vector2 = pr.vel * delta
		pr.pos = pr.pos + step
		pr.left = pr.left - step.length()
		if pr.left <= 0.0 or _hits_wall(pr.map, pr.pos, 0.0) \
				or not Maps.bounds(pr.map).has_point(pr.pos):
			done.append(pid)
			continue
		var hit := false
		for id in _players_on(pr.map):
			if _can_hurt_player(pr.owner, id, now) and _players[id].pos.distance_to(pr.pos) <= PLAYER_RADIUS + 4.0:
				_damage_player(id, pr.damage, pr.element, pr.owner, now)
				hit = true
				break
		if not hit:
			for mid in _monsters:
				var m: Dictionary = _monsters[mid]
				if m.map == pr.map and m.dead_until == 0 \
						and m.pos.distance_to(pr.pos) <= float(Monsters.TYPES[m.type].size) + 4.0:
					_damage_monster(mid, pr.damage, pr.element, pr.owner, now)
					hit = true
					break
		if hit:
			done.append(pid)
	for pid in done:
		var map_id: String = _projectiles[pid].map
		_projectiles.erase(pid)
		_send_map(map_id, "remove_projectile", [pid])


# =====================================================================
# Loot and inventory
# =====================================================================

func _update_pickups(delta: float) -> void:
	_pickup_timer += delta
	if _pickup_timer >= PICKUP_SPAWN_SEC:
		_pickup_timer = 0.0
		var zones: Array = Maps.get_map(Maps.OVERWORLD).zones
		for zi in zones.size():
			var zone: Dictionary = zones[zi]
			if zone.loot == "" or _count_pickups(zi) >= MAX_PICKUPS_PER_ZONE:
				continue
			var spot := _random_spot_in_zone(zi)
			if spot != Vector2.INF:
				_spawn_pickup(Maps.OVERWORLD, spot, Items.roll_loot(zone.loot, _rng), zi)

	var taken := []
	for kid in _pickups:
		var pk: Dictionary = _pickups[kid]
		for id in _players:
			var p: Dictionary = _players[id]
			if p.map == pk.map and p.dead_until == 0 and p.pos.distance_to(pk.pos) <= PICKUP_RADIUS:
				var xp := 0
				for item in pk.items:
					var count := int(pk.items[item])
					_add_item(id, item, count, false)
					var kind: String = Items.ITEMS[item].kind
					xp += 10 * count if kind == "rune" else (2 * count if kind == "resource" else 0)
				_send_inventory(id)
				_give_xp(id, xp)
				taken.append(kid)
				break
	for kid in taken:
		var map_id: String = _pickups[kid].map
		_pickups.erase(kid)
		_send_map(map_id, "remove_pickup", [kid])


func _count_pickups(zone_index: int) -> int:
	var n := 0
	for kid in _pickups:
		if _pickups[kid].zone == zone_index:
			n += 1
	return n


## zone_index is -1 for drops (from monsters or players) so they don't count
## toward a zone's natural loot limit.
func _spawn_pickup(map_id: String, pos: Vector2, items: Dictionary, zone_index: int) -> void:
	if items.is_empty():
		return
	var kid := _next_pickup_id
	_next_pickup_id += 1
	_pickups[kid] = {"map": map_id, "pos": pos, "items": items, "zone": zone_index}
	_send_map(map_id, "spawn_pickup", [kid, pos, items])


func _take_item(id: int, item: String, count: int, send := true) -> void:
	var inv: Dictionary = _players[id].inventory
	inv[item] = int(inv.get(item, 0)) - count
	if inv[item] <= 0:
		inv.erase(item)
	if send:
		_send_inventory(id)


func _add_item(id: int, item: String, count: int, send := true) -> void:
	var inv: Dictionary = _players[id].inventory
	inv[item] = int(inv.get(item, 0)) + count
	if send:
		_send_inventory(id)


## On death you drop half of each resource (rounded up) in a loot sack.
## Runes and silver are kept.
func _drop_resources(id: int) -> void:
	var p: Dictionary = _players[id]
	var inv: Dictionary = p.inventory
	var dropped := {}
	for item in inv.keys():
		if Items.ITEMS[item].kind != "resource":
			continue
		var lose := int(ceil(int(inv[item]) / 2.0))
		if lose > 0:
			dropped[item] = lose
			inv[item] = int(inv[item]) - lose
			if inv[item] <= 0:
				inv.erase(item)
	if not dropped.is_empty():
		_spawn_pickup(p.map, p.pos, dropped, -1)
		_send_inventory(id)


func _send_inventory(id: int) -> void:
	_send_to(id, "set_inventory", [_players[id].inventory.duplicate()])


@rpc("authority", "call_remote", "reliable")
func set_inventory(inv: Dictionary) -> void:
	inventory_updated.emit(inv)


@rpc("authority", "call_remote", "reliable")
func spawn_pickup(kid: int, pos: Vector2, items: Dictionary) -> void:
	pickup_spawned.emit(kid, pos, items)


@rpc("authority", "call_remote", "reliable")
func remove_pickup(kid: int) -> void:
	pickup_removed.emit(kid)


# =====================================================================
# Chat (heard only by players on the same map)
# =====================================================================

func _handle_chat(id: int, text: String) -> void:
	if not _players.has(id):
		return
	var p: Dictionary = _players[id]
	var now := Time.get_ticks_msec()
	if now - int(p.last_chat) < CHAT_COOLDOWN_MS:
		return
	var clean := text.replace("\n", " ").strip_edges().left(MAX_CHAT)
	if clean.is_empty():
		return
	p.last_chat = now
	if DEV_COMMANDS and clean.begins_with("/xp ") and _is_admin(id):
		_give_xp(id, clampi(clean.substr(4).to_int(), 0, 100000))
		return
	_send_map(p.map, "show_chat", [id, clean])


@rpc("authority", "call_remote", "reliable")
func show_chat(id: int, text: String) -> void:
	chat_received.emit(id, text)


func _may_use_skin(account_key: String, skin: int) -> bool:
	return not SKIN_OWNERS.has(skin) or _list_has(SKIN_OWNERS[skin], account_key)


func _clean_name(raw: String, id: int) -> String:
	var clean := raw.replace("\n", " ").strip_edges().left(MAX_NAME)
	return clean if not clean.is_empty() else "Player%d" % (id % 10000)
