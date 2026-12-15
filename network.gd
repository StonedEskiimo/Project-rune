extends Node
## All networking lives here. This script is an autoload, so it exists at
## /root/Network on every machine (server and clients). RPCs need the same
## node path everywhere, which is why they all live in this one place.
##
## The golden rule: THE SERVER DECIDES. Clients only send requests
## ("I'm pressing right", "I cast fire bolt this way"). The server checks
## them, updates the real game state, and tells everyone what happened.

const Runes := preload("res://runes.gd")

signal player_spawned(id: int, player_name: String, pos: Vector2)
signal player_despawned(id: int)
signal states_updated(states: Dictionary)
signal chat_received(id: int, text: String)
signal projectile_spawned(pid: int, pos: Vector2, vel: Vector2, element: String)
signal projectile_removed(pid: int)
signal burst_shown(pos: Vector2, radius: float, element: String)
signal hit_shown(target: int, amount: int, element: String)
signal death_announced(victim: int, killer: int)
signal connection_succeeded
signal connection_failed(reason: String)
signal disconnected

const PORT := 7777
const MAX_PLAYERS := 32
const SPEED := 140.0                 # pixels per second
const SLOW_FACTOR := 0.5             # frost slows you to half speed
const SYNC_RATE := 20.0              # state updates sent per second
const WORLD_SIZE := Vector2(1600, 900)
const WORLD_BOUNDS := Rect2(16, 16, 1568, 868)
const SPAWN_POINT := Vector2(680, 700)
const WALLS := [Rect2(500, 360, 380, 240)]   # the tavern (solid for now)
const PLAYER_RADIUS := 12.0
const MAX_HP := 100.0
const MAX_MANA := 100.0
const MANA_REGEN := 14.0             # per second
const RESPAWN_MS := 3000
const MAX_NAME := 16
const MAX_CHAT := 120
const CHAT_COOLDOWN_MS := 500

var local_name := ""

# ---- Server-only state ----
var _server_running := false
var _players := {}                   # peer id -> player data dictionary
var _projectiles := {}               # projectile id -> data
var _next_pid := 1
var _sync_timer := 0.0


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
func host_and_play(player_name: String) -> Error:
	var err := _create_server()
	if err != OK:
		return err
	local_name = player_name
	connection_succeeded.emit()      # build the world first...
	_register_player(1, player_name) # ...then spawn ourselves (host is always id 1)
	return OK


func join(address: String, player_name: String) -> Error:
	local_name = player_name
	var peer := ENetMultiplayerPeer.new()
	var err := peer.create_client(address, PORT)
	if err != OK:
		return err
	multiplayer.multiplayer_peer = peer
	return OK


func leave() -> void:
	if multiplayer.multiplayer_peer:
		multiplayer.multiplayer_peer.close()
	multiplayer.multiplayer_peer = OfflineMultiplayerPeer.new()
	_server_running = false
	_players.clear()
	_projectiles.clear()


func _create_server() -> Error:
	var peer := ENetMultiplayerPeer.new()
	var err := peer.create_server(PORT, MAX_PLAYERS)
	if err != OK:
		return err
	multiplayer.multiplayer_peer = peer
	_server_running = true
	print("Server listening on UDP port %d" % PORT)
	return OK


# =====================================================================
# Connection events
# =====================================================================

func _on_connected_to_server() -> void:
	connection_succeeded.emit()
	register.rpc_id(1, local_name)


func _on_connection_failed() -> void:
	leave()
	connection_failed.emit("Couldn't reach the server.")


func _on_server_disconnected() -> void:
	leave()
	disconnected.emit()


func _on_peer_disconnected(id: int) -> void:
	if not _server_running:
		return
	if _players.erase(id):
		print("Player %d left" % id)
		despawn_player.rpc(id)


# =====================================================================
# Joining the world
# =====================================================================

@rpc("any_peer", "call_remote", "reliable")
func register(player_name: String) -> void:
	if not _server_running:
		return
	_register_player(multiplayer.get_remote_sender_id(), player_name)


func _register_player(id: int, player_name: String) -> void:
	if _players.has(id):
		return
	var clean := _clean_name(player_name, id)

	# Tell the newcomer about everyone who's already here.
	for other_id in _players:
		var p: Dictionary = _players[other_id]
		if id == multiplayer.get_unique_id():
			spawn_player(other_id, p.name, p.pos)
		else:
			spawn_player.rpc_id(id, other_id, p.name, p.pos)

	_players[id] = {
		"name": clean, "pos": SPAWN_POINT, "dir": Vector2.ZERO,
		"hp": MAX_HP, "mana": MAX_MANA,
		"cooldowns": {}, "slow_until": 0, "dead_until": 0, "last_chat": 0,
	}
	print("Player %d joined as '%s'" % [id, clean])
	spawn_player.rpc(id, clean, SPAWN_POINT)


@rpc("authority", "call_local", "reliable")
func spawn_player(id: int, player_name: String, pos: Vector2) -> void:
	player_spawned.emit(id, player_name, pos)


@rpc("authority", "call_local", "reliable")
func despawn_player(id: int) -> void:
	player_despawned.emit(id)


# =====================================================================
# Movement input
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


# =====================================================================
# Casting spells
# =====================================================================

## Called by the local client. aim = direction from you toward the mouse.
func request_cast(element: String, shape: String, aim: Vector2) -> void:
	if _server_running:
		_handle_cast(multiplayer.get_unique_id(), element, shape, aim)
	else:
		submit_cast.rpc_id(1, element, shape, aim)


@rpc("any_peer", "call_remote", "reliable")
func submit_cast(element: String, shape: String, aim: Vector2) -> void:
	if _server_running:
		_handle_cast(multiplayer.get_remote_sender_id(), element, shape, aim)


func _handle_cast(id: int, element: String, shape: String, aim: Vector2) -> void:
	# The server checks everything: real rune? alive? off cooldown? enough mana?
	if not _players.has(id) or not Runes.ELEMENTS.has(element) or not Runes.SHAPES.has(shape):
		return
	var p: Dictionary = _players[id]
	var now := Time.get_ticks_msec()
	var ready_at: int = p.cooldowns.get(shape, 0)
	if p.dead_until > 0 or now < ready_at:
		return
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
			"owner": id, "element": element, "pos": start, "vel": vel,
			"left": float(sh.range), "damage": damage,
		}
		spawn_projectile.rpc(pid, start, vel, element)
	elif shape == "burst":
		var radius: float = sh.radius
		for other in _players:
			var o: Dictionary = _players[other]
			if other != id and o.dead_until == 0 and o.pos.distance_to(p.pos) <= radius + PLAYER_RADIUS:
				_damage(other, damage, element, id, now)
		show_burst.rpc(p.pos, radius, element)

	p.mana = p.mana - cost
	p.cooldowns[shape] = now + int(float(sh.cooldown) * 1000.0)


func _damage(target: int, amount: float, element: String, attacker: int, now: int) -> void:
	var p: Dictionary = _players[target]
	p.hp = maxf(0.0, p.hp - amount)
	var slow: float = Runes.ELEMENTS[element].slow
	if slow > 0.0:
		p.slow_until = now + int(slow * 1000.0)
	show_hit.rpc(target, roundi(amount), element)
	if p.hp <= 0.0:
		p.dead_until = now + RESPAWN_MS
		announce_death.rpc(target, attacker)


@rpc("authority", "call_local", "reliable")
func spawn_projectile(pid: int, pos: Vector2, vel: Vector2, element: String) -> void:
	projectile_spawned.emit(pid, pos, vel, element)


@rpc("authority", "call_local", "reliable")
func remove_projectile(pid: int) -> void:
	projectile_removed.emit(pid)


@rpc("authority", "call_local", "reliable")
func show_burst(pos: Vector2, radius: float, element: String) -> void:
	burst_shown.emit(pos, radius, element)


@rpc("authority", "call_local", "reliable")
func show_hit(target: int, amount: int, element: String) -> void:
	hit_shown.emit(target, amount, element)


@rpc("authority", "call_local", "reliable")
func announce_death(victim: int, killer: int) -> void:
	death_announced.emit(victim, killer)


# =====================================================================
# The server's game loop
# =====================================================================

func _physics_process(delta: float) -> void:
	if not _server_running:
		return
	var now := Time.get_ticks_msec()

	for id in _players:
		var p: Dictionary = _players[id]
		if p.dead_until > 0:
			if now >= p.dead_until:          # respawn
				p.dead_until = 0
				p.hp = MAX_HP
				p.mana = MAX_MANA
				p.slow_until = 0
				p.pos = SPAWN_POINT
			continue
		p.mana = minf(MAX_MANA, p.mana + MANA_REGEN * delta)
		if p.dir != Vector2.ZERO:
			var speed: float = SPEED * (SLOW_FACTOR if now < p.slow_until else 1.0)
			p.pos = _move(p.pos, p.dir * speed * delta)

	_update_projectiles(delta, now)

	_sync_timer += delta
	if _sync_timer >= 1.0 / SYNC_RATE:
		_sync_timer = 0.0
		if not _players.is_empty():
			var states := {}
			for id in _players:
				var p: Dictionary = _players[id]
				states[id] = [p.pos, roundi(p.hp), roundi(p.mana), p.dead_until > 0]
			sync_states.rpc(states)


func _update_projectiles(delta: float, now: int) -> void:
	var done := []
	for pid in _projectiles:
		var pr: Dictionary = _projectiles[pid]
		var step: Vector2 = pr.vel * delta
		pr.pos = pr.pos + step
		pr.left = pr.left - step.length()
		if pr.left <= 0.0 or _blocked(pr.pos, 0.0) or not WORLD_BOUNDS.has_point(pr.pos):
			done.append(pid)
			continue
		for id in _players:
			var p: Dictionary = _players[id]
			if id == pr.owner or p.dead_until > 0:
				continue
			if p.pos.distance_to(pr.pos) <= PLAYER_RADIUS + 4.0:
				_damage(id, pr.damage, pr.element, pr.owner, now)
				done.append(pid)
				break
	for pid in done:
		_projectiles.erase(pid)
		remove_projectile.rpc(pid)


## Moves one axis at a time so you slide along walls instead of sticking.
func _move(from: Vector2, step: Vector2) -> Vector2:
	var pos := from
	var try_x := Vector2(pos.x + step.x, pos.y)
	if not _blocked(try_x, PLAYER_RADIUS):
		pos = try_x
	var try_y := Vector2(pos.x, pos.y + step.y)
	if not _blocked(try_y, PLAYER_RADIUS):
		pos = try_y
	return pos.clamp(WORLD_BOUNDS.position, WORLD_BOUNDS.end)


func _blocked(pos: Vector2, margin: float) -> bool:
	for wall in WALLS:
		if wall.grow(margin).has_point(pos):
			return true
	return false


## Server -> everyone, 20 times a second. "Unreliable" is fine here:
## if one update gets lost, the next one arrives 50 ms later anyway.
@rpc("authority", "call_local", "unreliable_ordered")
func sync_states(states: Dictionary) -> void:
	states_updated.emit(states)


# =====================================================================
# Chat
# =====================================================================

func send_chat(text: String) -> void:
	if _server_running:
		_handle_chat(multiplayer.get_unique_id(), text)
	else:
		submit_chat.rpc_id(1, text)


@rpc("any_peer", "call_remote", "reliable")
func submit_chat(text: String) -> void:
	if _server_running:
		_handle_chat(multiplayer.get_remote_sender_id(), text)


func _handle_chat(id: int, text: String) -> void:
	if not _players.has(id):
		return
	var p: Dictionary = _players[id]
	var now := Time.get_ticks_msec()
	if now - p.last_chat < CHAT_COOLDOWN_MS:
		return
	var clean := text.replace("\n", " ").strip_edges().left(MAX_CHAT)
	if clean.is_empty():
		return
	p.last_chat = now
	show_chat.rpc(id, clean)


@rpc("authority", "call_local", "reliable")
func show_chat(id: int, text: String) -> void:
	chat_received.emit(id, text)


func _clean_name(raw: String, id: int) -> String:
	var clean := raw.replace("\n", " ").strip_edges().left(MAX_NAME)
	return clean if not clean.is_empty() else "Player%d" % (id % 10000)
