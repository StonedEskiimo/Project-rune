extends Node2D
## Draws whichever map you're on, plus your controls, effects, HUD and chat.
## Maps are drawn with simple shapes for now. Later you'll swap these for
## TileMapLayers with real pixel-art tiles.

const PlayerScript := preload("res://player.gd")
const MonsterScript := preload("res://monster.gd")
const Runes := preload("res://runes.gd")
const Items := preload("res://items.gd")
const Maps := preload("res://maps.gd")
const TouchControlsScript := preload("res://touch_controls.gd")
const Shops := preload("res://shops.gd")
const Skins := preload("res://skins.gd")
const WebInput := preload("res://web_input.gd")
const PREVIEW_FPS := 7.0          # walk-in-place speed on the stats page
const PREVIEW_TURN := 2.6         # seconds before the preview turns to a new direction
const DIG_TIME := 0.6
const MAX_LOG_LINES := 6
const BURST_TIME := 0.35
const HIT_TEXT_TIME := 0.9
const NOTICE_TIME := 3.0
const CAMERA_ZOOM := 2.0       # bigger = closer to your character
const CAMERA_ZOOM_PHONE := 2.8 # phones: a bit closer, so characters are big enough to see them walk
const TILES_TEX := preload("res://art/tiles.png")
## art/tiles.png holds one seamless 256px texture per ground type (8x8 tiles of 32px).
## Each cell uses the piece matching its position, so the texture flows across
## cells. This is where each Maps.Ground texture starts in the atlas (in tiles).
const GROUND_ORIGIN := [
	Vector2i(0, 0), Vector2i(8, 0), Vector2i(16, 32), Vector2i(16, 0),   # deep, shallow, yard, sand
	Vector2i(24, 0), Vector2i(0, 8), Vector2i(8, 8), Vector2i(16, 8),    # grass, forest, dirt, cobble
	Vector2i(24, 8), Vector2i(0, 16), Vector2i(8, 16), Vector2i(16, 16), # plaza, wheat, tilled, veg
	Vector2i(24, 16), Vector2i(0, 24), Vector2i(8, 24), Vector2i(16, 24),# rock, mountain, flagstone, planks
]
const FLOOR_ORIGIN := Vector2i(24, 24)
const BLOCK_TILES := 8
## Soft edges sit below the textures: ground -> its row of 16 edge tiles.
const EDGE_ROWS := {4: 32, 5: 33, 3: 34, 1: 35}
## Higher ground draws its edge over lower ground.
const GROUND_PRIORITY := [0, 1, 3, 4, 5, 6, 3, 3, 3, 3, 3, 3, 2, 2, 3, 3]
const INTERIOR_WALL := Vector2i(0, 36)
const INTERIOR_WALL_DARK := Vector2i(1, 36)
const MINIMAP_TEX := preload("res://art/minimap.png")

var _map_id := ""
var _template := ""
var _players := {}            # peer id -> player node
var _monsters := {}           # monster id -> monster node
var _touch: TouchControlsScript = null    # on-screen controls (phones, or "Touch controls" ticked at login)
var _last_dir := Vector2.ZERO
var _last_aim := Vector2.ZERO   # last way you walked, for touch aiming
var _element_index := 0
var _static_camera: Camera2D
var _map_nodes: Array[Node] = []   # tiles, scenery and buildings of the current map
var _ground_layer: TileMapLayer
var _edge_layers: Array[TileMapLayer] = []
var _chunks := {}                   # loaded island chunks: Vector2i -> [nodes]
var _chunk_queue: Array[Vector2i] = []
var _minimap: Control
var _flicker: Array = []            # [light, base energy, phase] for fires and candles
var _light_tex: Texture2D
var _dim: CanvasModulate             # the room's base light level
var _room_ambient := Color.WHITE
const BRIGHTNESS := [["Dim", 0.85], ["Normal", 1.0], ["Bright", 1.22]]
const SETTINGS_PATH := "user://client_settings.cfg"
var _brightness := 1
var _minimap_dot: ColorRect
var _my_slowed := false

# Visual-only effects. The server already decided what happened.
var _fx: Node2D
var _projectiles := {}
var _bursts := []
var _digs := []               # little puffs of sand / leaves when you dig or gather
var _npcs := []               # [sprite, phase] for shopkeepers on this map (they breathe)
var _shop_panel: PanelContainer
var _shop_body: VBoxContainer
var _shop_id := ""
# Stats page and wardrobe
var _profile_panel: PanelContainer
var _profile_body: VBoxContainer
var _profile := {}
var _wardrobe_panel: PanelContainer
var _wardrobe_body: VBoxContainer
var _ward_skin := 0
var _ward_color := 0
var _previews := []           # {"rects": [TextureRect], "skin": int, "dir": int, "t": float}
var _hit_texts := []

# Loot, inventory, stats, job (copies; the server holds the real ones)
var _pickup_layer: Node2D
var _pickups := {}
var _inventory := {}
var _level := 1
var _job_text := ""
var _job_target := Vector2.INF
var _my_combat := false
var _last_zone := ""

# UI
var _chat_input: LineEdit
var _chat_log: Label
var _log_lines := PackedStringArray()
var _zone_label: Label
var _level_label: Label
var _xp_bar: ProgressBar
var _hp_bar: ProgressBar
var _mana_bar: ProgressBar
var _rune_label: Label
var _owned_label: Label
var _silver_label: Label
var _job_label: Label
var _notice: Label
var _notice_time := 0.0
var _prompt: Label
var _respawn_label: Label
var _inventory_panel: PanelContainer
var _inventory_text: RichTextLabel


func _ready() -> void:
	y_sort_enabled = true     # players lower on screen draw in front
	RenderingServer.set_default_clear_color(Color("120e0b"))   # darkness around small rooms

	_pickup_layer = Node2D.new()   # at y=0, so it sorts behind every player
	_pickup_layer.draw.connect(_draw_pickups)
	add_child(_pickup_layer)

	_fx = Node2D.new()
	_fx.z_index = 10          # spell effects draw on top of everything
	_fx.draw.connect(_draw_fx)
	add_child(_fx)

	Network.map_entered.connect(_on_map_entered)
	Network.player_spawned.connect(_on_player_spawned)
	Network.player_despawned.connect(_on_player_despawned)
	Network.monster_spawned.connect(_on_monster_spawned)
	Network.states_updated.connect(_on_states_updated)
	Network.chat_received.connect(_on_chat_received)
	Network.projectile_spawned.connect(_on_projectile_spawned)
	Network.projectile_removed.connect(_on_projectile_removed)
	Network.burst_shown.connect(_on_burst_shown)
	Network.hit_shown.connect(_on_hit_shown)
	Network.death_announced.connect(_on_death_announced)
	Network.level_up_announced.connect(_on_level_up_announced)
	Network.pickup_spawned.connect(_on_pickup_spawned)
	Network.pickup_removed.connect(_on_pickup_removed)
	Network.inventory_updated.connect(_on_inventory_updated)
	Network.stats_updated.connect(_on_stats_updated)
	Network.job_updated.connect(_on_job_updated)
	Network.notice_received.connect(_show_notice)
	Network.shop_opened.connect(_on_shop_opened)
	Network.look_changed.connect(_on_look_changed)
	Network.profile_received.connect(_on_profile_received)
	Network.dig_shown.connect(_on_dig_shown)

	_build_ui()
	_update_rune_label()
	var cfg := ConfigFile.new()
	if cfg.load(SETTINGS_PATH) == OK:
		_brightness = clampi(int(cfg.get_value("video", "brightness", 1)), 0, BRIGHTNESS.size() - 1)


# =====================================================================
# Changing maps
# =====================================================================

func _on_map_entered(map_id: String, _pos: Vector2) -> void:
	# Clear everything from the old map.
	for node in _players.values():
		node.queue_free()
	for node in _monsters.values():
		node.queue_free()
	_players.clear()
	_monsters.clear()
	_pickups.clear()
	_projectiles.clear()
	_bursts.clear()
	_hit_texts.clear()
	if _static_camera:
		_static_camera.queue_free()
		_static_camera = null
	_map_id = map_id
	_template = Maps.template_of(map_id)
	_minimap.hide()
	_last_dir = Vector2(9, 9)   # forces your held keys to be re-sent on the new map
	_last_zone = ""
	_build_map()
	queue_redraw()


func _map_size() -> Vector2:
	return Maps.get_map(_map_id).size


# =====================================================================
# Drawing the maps
# =====================================================================

func _text(pos: Vector2, text: String, size: int, color: Color) -> void:
	# World text is drawn smaller because the camera zooms in.
	draw_string(ThemeDB.fallback_font, pos, text, HORIZONTAL_ALIGNMENT_LEFT, -1, int(round(size * 0.6)), color)


# =====================================================================
# Building a map: small rooms all at once, the island in chunks
# =====================================================================

func _build_map() -> void:
	for n in _map_nodes:
		n.queue_free()
	for nodes in _chunks.values():
		for n in nodes:
			n.queue_free()
	_map_nodes.clear()
	_edge_layers.clear()
	_chunks.clear()
	_chunk_queue.clear()
	var tile_set := _make_tile_set()
	_ground_layer = _make_tile_layer(tile_set, -10)
	for z in 2:
		_edge_layers.append(_make_tile_layer(tile_set, -9 + z))
	_flicker.clear()
	_spawn_npcs()
	_close_shop()
	if _template == Maps.OVERWORLD:
		return                               # chunks load around you in _update_chunks()
	_build_room(Maps.get_map(_map_id))


## A room: its background picture, furniture, then dim warm light with glowing
## fires, candles and windows.
func _build_room(room: Dictionary) -> void:
	var bg := Sprite2D.new()
	bg.texture = load(room.background)
	bg.centered = false
	bg.scale = Vector2(0.5, 0.5)
	bg.z_index = -10
	bg.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	add_child(bg)
	_map_nodes.append(bg)
	for d in room.decor:
		_map_nodes.append(_add_sprite("res://art/furniture/%s.png" % d.type, d.pos, d.get("flat", false), 1.0))
	_dim = CanvasModulate.new()
	_room_ambient = room.ambient
	_apply_brightness()
	add_child(_dim)
	_map_nodes.append(_dim)
	for l in room.lights:
		var light := PointLight2D.new()
		light.texture = _light_texture()
		light.texture_scale = l.radius * 2.0 / 256.0
		light.color = l.color
		light.energy = l.energy
		light.position = l.pos
		light.blend_mode = Light2D.BLEND_MODE_ADD
		add_child(light)
		_map_nodes.append(light)
		if l.flicker:
			_flicker.append([light, l.energy, randf() * TAU])


## Your own lantern glow, which follows you around indoors.
func _add_lantern(me: Node2D) -> void:
	var light := PointLight2D.new()
	light.texture = _light_texture()
	light.texture_scale = 300.0 / 256.0
	light.color = Color(1.0, 0.82, 0.58)
	light.energy = 0.4
	light.position = Vector2(0, -16)
	me.add_child(light)
	_flicker.append([light, 0.4, randf() * TAU])


## The room's base light, adjusted by the brightness setting (F2).
func _apply_brightness() -> void:
	if _dim == null or not is_instance_valid(_dim):
		return
	var m: float = BRIGHTNESS[_brightness][1]
	_dim.color = Color(minf(1.0, _room_ambient.r * m), minf(1.0, _room_ambient.g * m), minf(1.0, _room_ambient.b * m))


func _cycle_brightness() -> void:
	_brightness = (_brightness + 1) % BRIGHTNESS.size()
	_apply_brightness()
	_show_notice("Brightness: %s" % BRIGHTNESS[_brightness][0])
	var cfg := ConfigFile.new()
	cfg.load(SETTINGS_PATH)                     # keep the login settings in the same file
	cfg.set_value("video", "brightness", _brightness)
	cfg.save(SETTINGS_PATH)


## A soft round glow that fades gradually, made once.
func _light_texture() -> Texture2D:
	if _light_tex == null:
		var g := Gradient.new()
		g.set_color(0, Color(1, 1, 1, 1))
		g.set_color(1, Color(1, 1, 1, 0))
		g.add_point(0.35, Color(1, 1, 1, 0.6))
		g.add_point(0.7, Color(1, 1, 1, 0.2))
		var tex := GradientTexture2D.new()
		tex.gradient = g
		tex.fill = GradientTexture2D.FILL_RADIAL
		tex.fill_from = Vector2(0.5, 0.5)
		tex.fill_to = Vector2(1.0, 0.5)
		tex.width = 256
		tex.height = 256
		_light_tex = tex
	return _light_tex


## Loads island chunks near you (one per frame, so walking stays smooth) and
## unloads far ones.
func _update_chunks(center: Vector2) -> void:
	if _template != Maps.OVERWORLD:
		return
	var size := float(Maps.CHUNK * Maps.TILE)
	var here := Vector2i(floori(center.x / size), floori(center.y / size))
	for dy in range(-2, 3):
		for dx in range(-2, 3):
			var c := here + Vector2i(dx, dy)
			if not _chunks.has(c) and not _chunk_queue.has(c):
				_chunk_queue.append(c)
	_chunk_queue.sort_custom(func(a, b): return a.distance_squared_to(here) < b.distance_squared_to(here))
	if not _chunk_queue.is_empty():
		var c: Vector2i = _chunk_queue.pop_front()
		if (c - here).length_squared() <= 8:
			_load_chunk(c)
	for c in _chunks.keys():
		if absi(c.x - here.x) > 3 or absi(c.y - here.y) > 3:
			_unload_chunk(c)


func _load_chunk(c: Vector2i) -> void:
	var nodes: Array = []
	_chunks[c] = nodes
	var x0: int = c.x * Maps.CHUNK
	var y0: int = c.y * Maps.CHUNK
	if BLEND_GROUND:
		nodes.append(_ground_chunk_sprite(x0, y0))
	else:
		for cy in range(y0, y0 + Maps.CHUNK):
			for cx in range(x0, x0 + Maps.CHUNK):
				var g := _drawn_ground(cx, cy)
				if g < 0:
					continue
				var cell := Vector2i(cx, cy)
				_ground_layer.set_cell(cell, 0, _texture_tile(GROUND_ORIGIN[g], cx, cy))
				_paint_edges(cell, g)
	var chunk: Dictionary = Maps.layout(Maps.OVERWORLD).chunks.get(c, {})
	for b in chunk.get("buildings", []):
		nodes.append(_add_sprite("res://art/buildings/%s.png" % b.image,
			Vector2(b.rect.get_center().x, b.rect.end.y), false))
	for d in chunk.get("decor", []):
		nodes.append(_add_sprite("res://art/objects/%s.png" % _decor_picture(d.type, d.pos), d.pos,
			Maps.OBJECTS.get(d.type, {}).get("flat", false)))


## Ground is drawn one chunk at a time by ground_blend.gdshader, which blends
## the borders between grounds into soft, slightly wavy pixel-art edges instead
## of square cell steps. (Set BLEND_GROUND to false for the old tile edges.)
const BLEND_GROUND := true
const GROUND_SHADER := preload("res://ground_blend.gdshader")

func _ground_chunk_sprite(x0: int, y0: int) -> Sprite2D:
	var n := Maps.CHUNK + 2                    # one cell of border from the neighbours
	# ground of every cell, plus one more ring so the border cells know their neighbours
	var m := n + 2
	var kinds := PackedInt32Array()
	kinds.resize(m * m)
	for y in m:
		for x in m:
			var g := _drawn_ground(x0 - 2 + x, y0 - 2 + y)
			kinds[y * m + x] = g if g >= 0 else 0   # off the map: deep water
	# red = which ground; green = 1 when all 8 neighbours are the same ground
	# (the shader then skips the blending, which keeps phones fast)
	var img := Image.create(n, n, false, Image.FORMAT_RG8)
	for y in n:
		for x in n:
			var g := kinds[(y + 1) * m + (x + 1)]
			var same := true
			for dy in range(-1, 2):
				for dx in range(-1, 2):
					if kinds[(y + 1 + dy) * m + (x + 1 + dx)] != g:
						same = false
			img.set_pixel(x, y, Color(g / 15.0, 1.0 if same else 0.0, 0))
	var mat := ShaderMaterial.new()
	mat.shader = GROUND_SHADER
	mat.set_shader_parameter("atlas", TILES_TEX)
	mat.set_shader_parameter("chunk_cell", Vector2(x0 - 1, y0 - 1))
	var origins := PackedVector2Array()
	var prio := PackedFloat32Array()
	for i in 16:
		origins.append(Vector2(GROUND_ORIGIN[i] * 32))
		prio.append(float(GROUND_PRIORITY[i]))
	mat.set_shader_parameter("origins", origins)
	mat.set_shader_parameter("priority", prio)
	var tex := ImageTexture.create_from_image(img)
	mat.set_shader_parameter("typemap", tex)
	var spr := Sprite2D.new()
	spr.texture = tex
	spr.centered = false
	spr.region_enabled = true
	spr.region_rect = Rect2(1, 1, Maps.CHUNK, Maps.CHUNK)    # draw only this chunk's cells
	spr.scale = Vector2(Maps.TILE, Maps.TILE)
	spr.position = Vector2(x0, y0) * Maps.TILE
	spr.z_index = -10
	spr.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	spr.material = mat
	add_child(spr)
	return spr


## Some decor has a few pictures; each spot always picks the same one.
const DECOR_VARIANTS := {
	"flowers": ["flowers", "flowers_2", "flowers_3"],
	"rubble": ["rubble", "rubble_2"],
	"ruin_wall": ["ruin_wall", "ruin_wall_2", "ruin_wall_3"],
}

func _decor_picture(type: String, pos: Vector2) -> String:
	var options: Array = DECOR_VARIANTS.get(type, [])
	if options.is_empty():
		return type
	var h := absi(int(pos.x) * 73856093 ^ int(pos.y) * 19349663)
	return options[h % options.size()]


## The tile of a block's texture for this cell, so the texture flows across cells.
func _texture_tile(origin: Vector2i, cx: int, cy: int) -> Vector2i:
	return origin + Vector2i(posmod(cx, BLOCK_TILES), posmod(cy, BLOCK_TILES))


## Soft edges: grass, forest, sand and shallow water spill over lower ground.
## Up to two different edges per cell (e.g. grass on one side, forest on another).
## The worn yard around buildings is drawn as plain grass, so it blends into the
## grass around it with no outline (paths to the doors stay dirt).
const YARD_GROUND := 2
const GRASS_GROUND := 4

func _drawn_ground(cx: int, cy: int) -> int:
	var g := Maps.ground_at_cell(cx, cy)
	return GRASS_GROUND if g == YARD_GROUND else g


func _paint_edges(cell: Vector2i, g: int) -> void:
	var masks := {}
	for nb in [[Vector2i(0, -1), 1], [Vector2i(1, 0), 2], [Vector2i(0, 1), 4], [Vector2i(-1, 0), 8]]:
		var n := _drawn_ground(cell.x + nb[0].x, cell.y + nb[0].y)
		if n >= 0 and EDGE_ROWS.has(n) and GROUND_PRIORITY[n] > GROUND_PRIORITY[g]:
			masks[n] = int(masks.get(n, 0)) | int(nb[1])
	var kinds := masks.keys()
	kinds.sort_custom(func(a, b): return GROUND_PRIORITY[a] < GROUND_PRIORITY[b])
	for i in _edge_layers.size():
		if i < kinds.size():
			_edge_layers[i].set_cell(cell, 0, Vector2i(masks[kinds[i]], EDGE_ROWS[kinds[i]]))
		else:
			_edge_layers[i].erase_cell(cell)


func _unload_chunk(c: Vector2i) -> void:
	for n in _chunks[c]:
		n.queue_free()
	_chunks.erase(c)
	for cy in range(c.y * Maps.CHUNK, (c.y + 1) * Maps.CHUNK):
		for cx in range(c.x * Maps.CHUNK, (c.x + 1) * Maps.CHUNK):
			var cell := Vector2i(cx, cy)
			_ground_layer.erase_cell(cell)
			for layer in _edge_layers:
				layer.erase_cell(cell)


func _make_tile_set() -> TileSet:
	var ts := TileSet.new()
	ts.tile_size = Vector2i(32, 32)
	var src := TileSetAtlasSource.new()
	src.texture = TILES_TEX
	src.texture_region_size = Vector2i(32, 32)
	for x in TILES_TEX.get_width() / 32:
		for y in TILES_TEX.get_height() / 32:
			src.create_tile(Vector2i(x, y))
	ts.add_source(src, 0)
	return ts


func _make_tile_layer(tile_set: TileSet, z: int) -> TileMapLayer:
	var layer := TileMapLayer.new()
	layer.tile_set = tile_set
	layer.scale = Vector2(0.5, 0.5)          # 32px tiles cover 16 world units
	layer.z_index = z
	layer.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	add_child(layer)
	_map_nodes.append(layer)
	return layer


## Art is drawn at 2 pixels per world unit, with the object's feet at the bottom.
## Outdoors everything is shown at 2x (OUTDOOR_SCALE) so the world is in
## proportion with the characters; furniture indoors is shown at 1x.
const OUTDOOR_SCALE := 2.0

func _add_sprite(path: String, foot: Vector2, flat: bool, scale_factor := OUTDOOR_SCALE) -> Node:
	var tex: Texture2D = load(path)
	var s := Sprite2D.new()
	if tex == null:
		return s
	s.texture = tex
	s.centered = false
	s.offset = Vector2(-tex.get_width() / 2.0, -tex.get_height())
	s.scale = Vector2(0.5, 0.5) * scale_factor
	s.position = foot
	s.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	if flat:
		s.z_index = -5                       # flowers and ferns lie under everyone
	add_child(s)
	return s


func _draw_pickups() -> void:
	var t := Time.get_ticks_msec() / 1000.0
	for pk in _pickups.values():
		var pos: Vector2 = pk.pos + Vector2(0, sin(t * 3.0 + pk.pos.x) * 2.0)
		if pk.items.size() > 1:
			_pickup_layer.draw_circle(pos, 8.0, Color("8a6a3d"))           # loot sack
			_pickup_layer.draw_rect(Rect2(pos + Vector2(-3, -11), Vector2(6, 4)), Color("5e4524"))
			continue
		var def: Dictionary = Items.ITEMS[pk.items.keys()[0]]
		if def.kind == "rune":
			_pickup_layer.draw_circle(pos, 11.0, Color(def.color, 0.25))
			_pickup_layer.draw_colored_polygon(PackedVector2Array([
				pos + Vector2(0, -8), pos + Vector2(6, 0),
				pos + Vector2(0, 8), pos + Vector2(-6, 0)]), def.color)
		else:
			_pickup_layer.draw_rect(Rect2(pos - Vector2(5, 5), Vector2(10, 10)), def.color)


func _draw_fx() -> void:
	# Job marker: a pulsing ring where you need to go
	if _job_target != Vector2.INF and _template == "overworld":
		var pulse := 0.5 + 0.5 * sin(Time.get_ticks_msec() / 200.0)
		_fx.draw_arc(_job_target, 22.0 + 6.0 * pulse, 0.0, TAU, 40, Color(1.0, 0.85, 0.3, 0.9), 3.0)
		_fx.draw_string(ThemeDB.fallback_font, _job_target + Vector2(-3, -28), "!",
			HORIZONTAL_ALIGNMENT_LEFT, -1, 14, Color("ffd34d"))
	for pr in _projectiles.values():
		_fx.draw_circle(pr.pos, 10.0, Color(pr.color, 0.3))
		_fx.draw_circle(pr.pos, 5.0, pr.color)
	for b in _bursts:
		var k: float = b.t / BURST_TIME
		_fx.draw_circle(b.pos, b.radius, Color(b.color, 0.15 * (1.0 - k)))
		_fx.draw_arc(b.pos, b.radius * (0.4 + 0.6 * k), 0.0, TAU, 48, Color(b.color, 1.0 - k), 4.0)
	for dg in _digs:
		var k2: float = dg.t / DIG_TIME
		for i in 7:
			var ang := float(i) / 7.0 * TAU + float(dg.seed)
			var off := Vector2(cos(ang), sin(ang) * 0.5) * (6.0 + 16.0 * k2) + Vector2(0, -10.0 * sin(k2 * PI))
			_fx.draw_circle(dg.pos + off, 2.6 * (1.0 - k2) + 0.6, Color(dg.color, 1.0 - k2))
		if dg.found:
			var sp := 1.0 - k2
			_fx.draw_line(dg.pos + Vector2(-6 * sp, -14), dg.pos + Vector2(6 * sp, -14), Color(1, 1, 0.8, sp), 1.5)
			_fx.draw_line(dg.pos + Vector2(0, -14 - 6 * sp), dg.pos + Vector2(0, -14 + 6 * sp), Color(1, 1, 0.8, sp), 1.5)
	for h in _hit_texts:
		var k: float = h.t / HIT_TEXT_TIME
		_fx.draw_string(ThemeDB.fallback_font, h.pos + Vector2(-6, -26 - 18 * k), h.text,
			HORIZONTAL_ALIGNMENT_LEFT, -1, 9, Color(h.color, 1.0 - k))


# =====================================================================
# Every frame
# =====================================================================

func _process(delta: float) -> void:
	if _notice_time > 0.0:
		_notice_time -= delta
		if _notice_time <= 0.0:
			_notice.hide()
	for pr in _projectiles.values():
		pr.pos = pr.pos + pr.vel * delta
	for b in _bursts:
		b.t = b.t + delta
	for h in _hit_texts:
		h.t = h.t + delta
	for dg in _digs:
		dg.t = dg.t + delta
	_digs = _digs.filter(func(dg): return dg.t < DIG_TIME)
	_bursts = _bursts.filter(func(b): return b.t < BURST_TIME)
	_hit_texts = _hit_texts.filter(func(h): return h.t < HIT_TEXT_TIME)
	_pickup_layer.queue_redraw()
	var t := Time.get_ticks_msec() / 1000.0
	for f in _flicker:                       # fires and candles flicker gently
		f[0].energy = f[1] * (0.9 + 0.08 * sin(t * 7.0 + f[2]) + 0.05 * sin(t * 13.0 + f[2] * 2.0))
	for n in _npcs:                          # shopkeepers breathe slowly
		n[0].frame = int(t * 0.9 + n[1]) % 2
	_animate_previews(delta)
	if _touch != null:
		_touch.blocked = _shop_panel.visible or _profile_panel.visible or _wardrobe_panel.visible
		var me_n = _me()
		if me_n != null:
			var r: Rect2 = me_n.body_rect()
			var xf := get_viewport().get_canvas_transform()
			_touch.self_rect = Rect2(xf * r.position, (xf * r.end) - (xf * r.position)).grow(10)
	var me = _me()
	if me != null:
		_update_chunks(me.target_position)
		if _shop_panel.visible and (me.target_position.distance_to(Shops.position(_shop_id)) > Shops.SHOP_RANGE + 60.0 \
				or Shops.SHOPS[_shop_id].map != _template):
			_close_shop()
		if _minimap.visible and _template == Maps.OVERWORLD:
			var size: Vector2 = Maps.get_map(_map_id).size
			_minimap_dot.position = me.target_position / size * _minimap.size - Vector2(3, 3)
	_fx.queue_redraw()
	_update_zone_and_prompt()


func _me():
	return _players.get(multiplayer.get_unique_id())


func _update_zone_and_prompt() -> void:
	var me = _me()
	if me == null or _map_id == "":
		return
	var pos: Vector2 = me.target_position

	# Zone indicator
	var zone := Maps.zone_at(_map_id, pos)
	var zone_name: String = zone.name if not zone.is_empty() else ""
	if zone.is_empty() or zone.safe:
		if _my_combat:
			_set_zone_label("%s  ·  In combat! Not protected yet" % zone_name, Color("ffb347"))
		else:
			_set_zone_label("%s  ·  Safe zone" % zone_name, Color("9fe08a"))
	elif zone.pvp:
		var shield := "  (you're shielded until Lv %d)" % Maps.PVP_MIN_LEVEL if _level < Maps.PVP_MIN_LEVEL else ""
		_set_zone_label("%s  ·  PvP zone%s" % [zone_name, shield], Color("ff7a6b"))
	else:
		_set_zone_label("%s  ·  Monsters, no PvP" % zone_name, Color("ffd36b"))
	if zone_name != _last_zone:
		if _last_zone != "" and _template == "overworld":
			_show_notice("Entered %s." % zone_name)
		_last_zone = zone_name

	# "Press E" prompt
	var prompt := ""
	var stops: Dictionary = Maps.get_map(_map_id).job_stops
	if _template == "overworld":
		if _job_target != Vector2.INF and pos.distance_to(_job_target) <= Network.INTERACT_RANGE:
			prompt = "[E]  " + ("Pick up the crate" if _job_text.contains("pick up") else "Deliver the crate")
		elif _job_text == "" and pos.distance_to(stops["Job Board"]) <= Network.INTERACT_RANGE:
			prompt = "[E]  Take a job"
	if prompt == "":
		for door in Maps.get_map(_map_id).doors:
			if pos.distance_to(door.pos) <= Network.INTERACT_RANGE:
				prompt = "[E]  " + str(door.label)
				break
	if prompt == "":
		prompt = _world_prompt(pos)
	if _touch_on():
		prompt = prompt.replace("[E]", "Tap E:")
	_prompt.text = prompt
	_prompt.visible = prompt != ""


func _set_zone_label(text: String, color: Color) -> void:
	_zone_label.text = text
	_zone_label.add_theme_color_override("font_color", color)


# =====================================================================
# Controls
# =====================================================================

func _physics_process(delta: float) -> void:
	var dir := Vector2.ZERO
	if not _chat_input.has_focus():
		dir.x = _key_axis(KEY_A, KEY_LEFT, KEY_D, KEY_RIGHT)
		dir.y = _key_axis(KEY_W, KEY_UP, KEY_S, KEY_DOWN)
		if dir == Vector2.ZERO and _touch_on():
			dir = _touch.move_dir
	dir = dir.normalized()
	if dir != Vector2.ZERO:
		_last_aim = dir
	if dir != _last_dir:      # only send when it changes
		_last_dir = dir
		Network.send_input(dir)

	# Move your own character right away (the server still decides; if it
	# disagrees, we ease back to where it says you are).
	var me = _me()
	if me == null or _map_id == "":
		return
	me.predicted = true
	if me.dead:
		me.target_position = me.server_position
		return
	if dir != Vector2.ZERO:
		var speed: float = Network.SPEED * (Network.SLOW_FACTOR if _my_slowed else 1.0)
		me.target_position = _predict_move(me.target_position, dir * speed * delta)
	var err: float = me.target_position.distance_to(me.server_position)
	if err > 64.0:
		me.teleport(me.server_position)
	elif dir == Vector2.ZERO and err > 0.5:
		me.target_position = me.target_position.lerp(me.server_position, 0.15)
	elif err > 20.0:
		me.target_position = me.target_position.lerp(me.server_position, 0.06)


## The same movement rules the server uses (walls, map edges, level gates).
func _predict_move(from: Vector2, step: Vector2) -> Vector2:
	var pos := from
	var try_x := Vector2(pos.x + step.x, pos.y)
	if _can_stand(try_x):
		pos = try_x
	var try_y := Vector2(pos.x, pos.y + step.y)
	if _can_stand(try_y):
		pos = try_y
	return pos


func _can_stand(pos: Vector2) -> bool:
	return Maps.bounds(_map_id).has_point(pos) \
		and not Maps.blocked(_map_id, pos, Network.PLAYER_RADIUS) \
		and Maps.min_level_at(_map_id, pos) <= _level


func _key_axis(neg_a: Key, neg_b: Key, pos_a: Key, pos_b: Key) -> float:
	var neg := Input.is_physical_key_pressed(neg_a) or Input.is_physical_key_pressed(neg_b)
	var pos := Input.is_physical_key_pressed(pos_a) or Input.is_physical_key_pressed(pos_b)
	return float(pos) - float(neg)


func _unhandled_input(event: InputEvent) -> void:
	var mouse := event as InputEventMouseButton
	var key := event as InputEventKey
	if mouse and mouse.pressed and not _touch_on():
		var me_node = _me()
		if mouse.button_index == MOUSE_BUTTON_LEFT and me_node != null and me_node.body_rect().has_point(get_global_mouse_position()):
			_toggle_profile()                      # clicked on yourself
		elif mouse.button_index == MOUSE_BUTTON_LEFT:
			_cast("bolt")
		elif mouse.button_index == MOUSE_BUTTON_RIGHT:
			_cast("burst")
	elif key and key.pressed and not key.echo:
		match key.keycode:
			KEY_ENTER, KEY_KP_ENTER:
				_chat_input.grab_focus()
				get_viewport().set_input_as_handled()
			KEY_E:
				Network.request_interact()
			KEY_1:
				_select_element(0)
			KEY_2:
				_select_element(1)
			KEY_3:
				_select_element(2)
			KEY_4:
				Network.request_use("potion_health")
			KEY_5:
				Network.request_use("potion_mana")
			KEY_C:
				_toggle_profile()
			KEY_ESCAPE:
				if _profile_panel.visible or _wardrobe_panel.visible:
					_close_profile()
					get_viewport().set_input_as_handled()
				elif _shop_panel.visible:
					_close_shop()
					get_viewport().set_input_as_handled()
			KEY_F2:
				_cycle_brightness()
			KEY_F3:
				_set_touch(not _touch_on())
			KEY_M:
				_minimap.visible = not _minimap.visible and _template == Maps.OVERWORLD
			KEY_I, KEY_TAB:
				_inventory_panel.visible = not _inventory_panel.visible
				get_viewport().set_input_as_handled()


# ---------------------------------------------------------------------
# Touch controls
# ---------------------------------------------------------------------

func _on_chat_focus_lost() -> void:
	if _touch_on():
		_chat_input.visible = false
		DisplayServer.virtual_keyboard_hide()


func _touch_on() -> bool:
	return _touch != null and _touch.visible


func _set_touch(on: bool) -> void:
	_touch.visible = on
	_chat_input.visible = not on          # on touch, chat opens from the Chat button
	var cfg := ConfigFile.new()
	cfg.load(SETTINGS_PATH)
	cfg.set_value("controls", "touch", on)
	cfg.save(SETTINGS_PATH)
	_show_notice("Touch controls " + ("on" if on else "off") + "  (F3)")


func _on_touch_button(action: String) -> void:
	match action:
		"bolt", "burst":
			_cast(action)
		"interact":
			Network.request_interact()
		"rune":
			# Step to the next element you own.
			for step in range(1, Runes.ELEMENT_ORDER.size() + 1):
				var i := (_element_index + step) % Runes.ELEMENT_ORDER.size()
				if _owns(Runes.ELEMENT_ORDER[i]):
					_select_element(i)
					break
		"bag":
			_inventory_panel.visible = not _inventory_panel.visible
		"map":
			_minimap.visible = not _minimap.visible and _template == Maps.OVERWORLD
		"light":
			_cycle_brightness()
		"me":
			_toggle_profile()
		"potion":
			Network.request_use("potion_health" if _inventory.has("potion_health") or not _inventory.has("potion_mana") else "potion_mana")
		"chat":
			if WebInput.needed():            # phone browser: use the phone's own input box
				var said = WebInput.ask("Say something")
				if said != null and str(said).strip_edges() != "":
					_on_chat_submitted(str(said))
				return
			_chat_input.visible = true
			_chat_input.grab_focus()
			DisplayServer.virtual_keyboard_show(_chat_input.text)


## On touch there's no mouse to aim with: aim at the closest enemy in reach,
## or else the way you're walking / facing.
func _touch_aim(me: Node2D) -> Vector2:
	var best: Node2D = null
	var best_d := 320.0
	for m in _monsters.values():
		if not m.dead and m.position.distance_to(me.position) < best_d:
			best = m
			best_d = m.position.distance_to(me.position)
	for id in _players:
		var p = _players[id]
		if p != me and not p.dead and p.position.distance_to(me.position) < best_d:
			best = p
			best_d = p.position.distance_to(me.position)
	if best != null:
		return best.position - me.position
	if _touch.move_dir != Vector2.ZERO:
		return _touch.move_dir
	if _last_aim != Vector2.ZERO:
		return _last_aim
	return Vector2.DOWN



# ---------------------------------------------------------------------
# Stats page (tap / click your character, or C) and the wardrobe
# ---------------------------------------------------------------------

func _panel_style() -> StyleBoxFlat:
	var st := StyleBoxFlat.new()
	st.bg_color = Color(0.1, 0.08, 0.065, 0.96)
	st.border_color = Color(0.85, 0.68, 0.4)
	st.set_border_width_all(2)
	st.set_corner_radius_all(10)
	st.set_content_margin_all(16)
	return st


## Buttons and bars for the windows (shop, stats, wardrobe): warm wood and brass.
var _theme: Theme = null

func _ui_theme() -> Theme:
	if _theme != null:
		return _theme
	_theme = Theme.new()
	var looks := {
		"normal": [Color(0.36, 0.25, 0.16), Color(0.85, 0.66, 0.38)],
		"hover": [Color(0.46, 0.33, 0.2), Color(1.0, 0.82, 0.5)],
		"pressed": [Color(0.27, 0.19, 0.12), Color(1.0, 0.82, 0.5)],
		"disabled": [Color(0.2, 0.17, 0.14), Color(0.35, 0.3, 0.25)],
		"focus": [Color(0, 0, 0, 0), Color(0, 0, 0, 0)],
	}
	for state in looks:
		var st := StyleBoxFlat.new()
		st.bg_color = looks[state][0]
		st.border_color = looks[state][1]
		st.set_border_width_all(2)
		st.set_corner_radius_all(6)
		st.content_margin_left = 12
		st.content_margin_right = 12
		st.content_margin_top = 6
		st.content_margin_bottom = 6
		_theme.set_stylebox(state, "Button", st)
	_theme.set_color("font_color", "Button", Color(1.0, 0.95, 0.85))
	_theme.set_color("font_hover_color", "Button", Color(1, 1, 1))
	_theme.set_color("font_pressed_color", "Button", Color(1.0, 0.9, 0.7))
	_theme.set_color("font_disabled_color", "Button", Color(0.55, 0.5, 0.45))
	_theme.set_font_size("font_size", "Button", 15)
	var bg := StyleBoxFlat.new()
	bg.bg_color = Color(0.18, 0.14, 0.11)
	bg.set_corner_radius_all(5)
	bg.border_color = Color(0.45, 0.36, 0.22)
	bg.set_border_width_all(1)
	_theme.set_stylebox("background", "ProgressBar", bg)
	var fill := StyleBoxFlat.new()
	fill.bg_color = Color(0.95, 0.75, 0.3)
	fill.set_corner_radius_all(5)
	_theme.set_stylebox("fill", "ProgressBar", fill)
	return _theme


func _build_profile_ui(layer: CanvasLayer) -> void:
	_shop_panel.theme = _ui_theme()
	for which in ["profile", "wardrobe"]:
		var panel := PanelContainer.new()
		panel.set_anchors_preset(Control.PRESET_CENTER)
		panel.custom_minimum_size = Vector2(860, 500) if which == "wardrobe" else Vector2(780, 470)
		panel.offset_left = -panel.custom_minimum_size.x / 2
		panel.offset_top = -panel.custom_minimum_size.y / 2 - 10
		panel.add_theme_stylebox_override("panel", _panel_style())
		panel.theme = _ui_theme()
		panel.hide()
		layer.add_child(panel)
		var body := VBoxContainer.new()
		body.add_theme_constant_override("separation", 10)
		panel.add_child(body)
		if which == "profile":
			_profile_panel = panel
			_profile_body = body
		else:
			_wardrobe_panel = panel
			_wardrobe_body = body


func _toggle_profile() -> void:
	if _profile_panel.visible or _wardrobe_panel.visible:
		_close_profile()
		return
	_shop_panel.hide()
	_inventory_panel.hide()
	_profile_panel.show()
	if _profile.is_empty():
		_clear(_profile_body)
		_profile_body.add_child(_shop_label("Loading...", 16, Color(0.9, 0.85, 0.75)))
	else:
		_fill_profile()
	Network.request_profile()


func _close_profile() -> void:
	_profile_panel.hide()
	_wardrobe_panel.hide()
	_previews.clear()


func _on_profile_received(profile: Dictionary) -> void:
	_profile = profile
	if _profile_panel.visible:
		_fill_profile()


func _on_look_changed(id: int, skin: int, name_color: int) -> void:
	if _players.has(id):
		_players[id].set_look(skin, name_color)
	if id == multiplayer.get_unique_id() and _wardrobe_panel.visible:
		_wardrobe_panel.hide()
		_profile.skin = skin
		_profile.name_color = name_color
		_profile_panel.show()
		_fill_profile()
		_show_notice("Looking good!")


func _clear(box: Control) -> void:
	for c in box.get_children():
		c.queue_free()
	_previews = _previews.filter(func(pv): return is_instance_valid(pv.rects[0]) and not box.is_ancestor_of(pv.rects[0]))


func _fill_profile() -> void:
	_clear(_profile_body)
	var pr := _profile
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 22)
	row.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_profile_body.add_child(row)

	# Left: your character walking in place
	var left := VBoxContainer.new()
	left.add_theme_constant_override("separation", 6)
	row.add_child(left)
	left.add_child(_make_preview(int(pr.skin), Vector2(196, 280)))
	var skin_name := _shop_label(Skins.LIST[int(pr.skin)].name, 15, Color(0.9, 0.85, 0.75))
	skin_name.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	left.add_child(skin_name)
	var look := _shop_button("Change Look", true)
	look.custom_minimum_size = Vector2(196, 44)
	look.pressed.connect(_open_wardrobe)
	left.add_child(look)

	# Right: who you are and what you've done
	var right := VBoxContainer.new()
	right.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	right.add_theme_constant_override("separation", 6)
	row.add_child(right)
	var top := HBoxContainer.new()
	right.add_child(top)
	var nm := _shop_label(str(pr.name), 28, Skins.name_color(int(pr.name_color)))
	nm.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	top.add_child(nm)
	var close := _shop_button("Close", true)
	close.pressed.connect(_close_profile)
	top.add_child(close)

	right.add_child(_shop_label("Level %d" % int(pr.level), 18, Color(1.0, 0.85, 0.5)))
	var xp := ProgressBar.new()
	xp.custom_minimum_size = Vector2(0, 16)
	xp.max_value = maxi(1, int(pr.xp_next))
	xp.value = int(pr.xp)
	xp.show_percentage = false
	right.add_child(xp)
	right.add_child(_shop_label("%d / %d XP to level %d" % [int(pr.xp), int(pr.xp_next), int(pr.level) + 1], 13, Color(0.8, 0.78, 0.72)))

	var grid := GridContainer.new()
	grid.columns = 4
	grid.add_theme_constant_override("h_separation", 18)
	grid.add_theme_constant_override("v_separation", 5)
	right.add_child(grid)
	var st: Dictionary = pr.stats
	var mins := int(st.get("playtime", 0)) / 60
	var rows := [
		["Health", "%d / %d" % [int(pr.hp), int(pr.max_hp)]], ["Mana", "%d / %d" % [int(pr.mana), int(pr.max_mana)]],
		["Silver", str(int(pr.silver))], ["Location", str(pr.zone)],
		["PvP", "Protected (under Lv %d)" % Maps.PVP_MIN_LEVEL if pr.shielded else "Open in PvP zones"], ["Time played", "%dh %02dm" % [mins / 60, mins % 60]],
		["Monsters defeated", str(int(st.get("monsters", 0)))], ["Players defeated", str(int(st.get("players", 0)))],
		["Deaths", str(int(st.get("deaths", 0)))], ["Jobs done", str(int(st.get("jobs", 0)))],
		["Shells dug up", str(int(st.get("shells", 0)))], ["Things gathered", str(int(st.get("gathered", 0)))],
		["Items crafted", str(int(st.get("crafted", 0)))], ["Adventurer since", str(pr.created).substr(0, 10)],
	]
	for r in rows:
		grid.add_child(_shop_label(r[0], 13, Color(0.95, 0.75, 0.45)))
		grid.add_child(_shop_label(r[1], 14, Color(0.95, 0.92, 0.86)))


func _open_wardrobe() -> void:
	_profile_panel.hide()
	_wardrobe_panel.show()
	_ward_skin = int(_profile.get("skin", Skins.DEFAULT))
	_ward_color = int(_profile.get("name_color", 0))
	_fill_wardrobe()


func _fill_wardrobe() -> void:
	_clear(_wardrobe_body)
	var head := HBoxContainer.new()
	_wardrobe_body.add_child(head)
	var title := _shop_label("Wardrobe", 24, Color(1.0, 0.85, 0.5))
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	head.add_child(title)
	var back := _shop_button("Back", true)
	back.pressed.connect(_on_wardrobe_back)
	head.add_child(back)

	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 22)
	_wardrobe_body.add_child(row)
	var left := VBoxContainer.new()
	left.add_theme_constant_override("separation", 6)
	row.add_child(left)
	left.add_child(_make_preview(_ward_skin, Vector2(196, 280)))
	var nm := _shop_label(str(_profile.get("name", "")), 20, Skins.name_color(_ward_color))
	nm.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	left.add_child(nm)
	var cname := _shop_label(Skins.LIST[_ward_skin].name, 14, Color(0.85, 0.8, 0.72))
	cname.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	left.add_child(cname)

	var right := VBoxContainer.new()
	right.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	right.add_theme_constant_override("separation", 8)
	row.add_child(right)
	right.add_child(_shop_label("CHARACTER", 14, Color(0.95, 0.75, 0.45)))
	var grid := GridContainer.new()
	grid.columns = 6
	grid.add_theme_constant_override("h_separation", 8)
	grid.add_theme_constant_override("v_separation", 8)
	right.add_child(grid)
	var owned: Array = _profile.get("owned_skins", [])
	for id in Skins.offered():
		var b := Button.new()
		b.custom_minimum_size = Vector2(70, 92)
		b.icon = Skins.icon(id)
		b.expand_icon = true
		b.icon_alignment = HORIZONTAL_ALIGNMENT_CENTER
		b.focus_mode = Control.FOCUS_NONE
		b.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR if Skins.is_hd(id) else CanvasItem.TEXTURE_FILTER_NEAREST
		var locked := not owned.has(id)
		b.disabled = locked
		b.tooltip_text = Skins.LIST[id].name + ("  (exclusive)" if locked else "")
		var st := StyleBoxFlat.new()
		st.bg_color = Color(0.2, 0.16, 0.12) if not locked else Color(0.12, 0.1, 0.09)
		st.set_corner_radius_all(6)
		if id == _ward_skin:
			st.set_border_width_all(3)
			st.border_color = Color(1.0, 0.85, 0.5)
		for state in ["normal", "hover", "pressed", "focus", "disabled"]:
			b.add_theme_stylebox_override(state, st)
		if locked:
			b.modulate = Color(0.45, 0.45, 0.45)
		b.pressed.connect(_pick_ward_skin.bind(id))
		grid.add_child(b)

	right.add_child(_shop_label("NAME COLOUR", 14, Color(0.95, 0.75, 0.45)))
	var colors := HBoxContainer.new()
	colors.add_theme_constant_override("separation", 8)
	right.add_child(colors)
	for i in Skins.NAME_COLORS.size():
		var c := Button.new()
		c.custom_minimum_size = Vector2(40, 40)
		c.focus_mode = Control.FOCUS_NONE
		c.tooltip_text = Skins.NAME_COLOR_NAMES[i]
		var st := StyleBoxFlat.new()
		st.bg_color = Skins.NAME_COLORS[i]
		st.set_corner_radius_all(20)
		if i == _ward_color:
			st.set_border_width_all(4)
			st.border_color = Color(0.15, 0.1, 0.05)
		for state in ["normal", "hover", "pressed", "focus"]:
			c.add_theme_stylebox_override(state, st)
		c.pressed.connect(_pick_ward_color.bind(i))
		colors.add_child(c)

	var save := _shop_button("Save Look", _ward_skin != int(_profile.get("skin", -1)) or _ward_color != int(_profile.get("name_color", -1)))
	save.custom_minimum_size = Vector2(200, 46)
	save.pressed.connect(func(): Network.request_look(_ward_skin, _ward_color))
	right.add_child(save)


## A character walking in place, big, for the stats page and wardrobe.
func _make_preview(skin: int, box_size: Vector2) -> Control:
	var frame := Panel.new()
	frame.custom_minimum_size = box_size
	var st := StyleBoxFlat.new()
	st.bg_color = Color(0.2, 0.3, 0.17)
	st.set_corner_radius_all(8)
	st.border_color = Color(0.45, 0.36, 0.22)
	st.set_border_width_all(2)
	frame.add_theme_stylebox_override("panel", st)
	var shadow := TextureRect.new()                     # soft shadow under the feet
	shadow.texture = _shadow_texture()
	shadow.modulate = Color(0, 0, 0, 0.35)
	shadow.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	shadow.size = Vector2(box_size.x * 0.5, 26)
	shadow.position = Vector2(box_size.x * 0.25, box_size.y - 36)
	frame.add_child(shadow)
	var entry: Dictionary = Skins.LIST[skin] if Skins.valid(skin) else Skins.LIST[Skins.DEFAULT]
	var layers: Array = []
	if entry.has("sheet"):
		layers.append([load(entry.sheet), Color.WHITE, Skins.frame_size(skin)])
	else:
		layers.append([PlayerScript.MAGE_ROBE_TEX, entry.mage, Vector2i(16, 24)])
		layers.append([PlayerScript.MAGE_BASE_TEX, Color.WHITE, Vector2i(16, 24)])
	var rects := []
	for l in layers:
		var tr := TextureRect.new()
		var at := AtlasTexture.new()
		at.atlas = l[0]
		at.region = Rect2(Vector2.ZERO, Vector2(l[2]))
		tr.texture = at
		tr.modulate = l[1]
		tr.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		tr.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		tr.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR if Skins.is_hd(skin) else CanvasItem.TEXTURE_FILTER_NEAREST
		tr.position = Vector2(8, 4)
		tr.size = box_size - Vector2(16, 22)
		frame.add_child(tr)
		rects.append(tr)
	# arrows to turn the character round
	var pv := {"rects": rects, "skin": skin, "dir": 0, "t": 0.0, "turn": 0.0, "frame_size": layers[0][2]}
	_previews.append(pv)
	for side in [-1, 1]:
		var arrow := _shop_button("<" if side < 0 else ">", true)
		arrow.custom_minimum_size = Vector2(34, 34)
		arrow.position = Vector2(4 if side < 0 else box_size.x - 38, box_size.y / 2 - 17)
		arrow.pressed.connect(_turn_preview.bind(pv, side))
		frame.add_child(arrow)
	return frame


func _turn_preview(pv: Dictionary, side: int) -> void:
	pv.dir = posmod(int(pv.dir) + side, 8)
	pv.turn = 0.0


func _on_wardrobe_back() -> void:
	_wardrobe_panel.hide()
	_profile_panel.show()
	_fill_profile()


func _pick_ward_skin(id: int) -> void:
	_ward_skin = id
	_fill_wardrobe()


func _pick_ward_color(i: int) -> void:
	_ward_color = i
	_fill_wardrobe()


func _animate_previews(delta: float) -> void:
	for pv in _previews:
		if not is_instance_valid(pv.rects[0]):
			continue
		pv.t = float(pv.t) + delta
		pv.turn = float(pv.turn) + delta
		if pv.turn > PREVIEW_TURN:              # slowly look around
			pv.turn = 0.0
			pv.dir = posmod(int(pv.dir) - 1, 8)
		for tr in pv.rects:
			var at: AtlasTexture = tr.texture
			var fs: Vector2i = pv.frame_size
			var cols := maxi(1, at.atlas.get_width() / fs.x)
			var rows := maxi(1, at.atlas.get_height() / fs.y)
			var row: int = int(pv.dir) if rows >= 8 else PlayerScript.ROWS_FOR_4[int(pv.dir)]
			var col := int(float(pv.t) * PREVIEW_FPS) % cols
			at.region = Rect2(Vector2(col * fs.x, mini(row, rows - 1) * fs.y), Vector2(fs))

# ---------------------------------------------------------------------
# Shopkeepers, shops, gathering and digging
# ---------------------------------------------------------------------

func _spawn_npcs() -> void:
	_npcs.clear()
	for shop_id in Shops.on_map(_template):
		var shop: Dictionary = Shops.SHOPS[shop_id]
		var holder := Node2D.new()
		holder.position = Shops.position(shop_id)
		var shadow := Sprite2D.new()                       # soft shadow under their feet
		shadow.texture = _shadow_texture()
		shadow.scale = Vector2(0.5, 0.22)
		shadow.modulate = Color(0, 0, 0, 0.35)
		holder.add_child(shadow)
		var sprite := Sprite2D.new()
		sprite.texture = load("res://art/npcs/%s.png" % shop.look)
		sprite.hframes = 2
		sprite.centered = false
		sprite.offset = Vector2(-28, -79)
		sprite.scale = Vector2(0.6, 0.6)
		sprite.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		holder.add_child(sprite)
		var label := Label.new()
		label.text = "%s\n%s" % [shop.keeper, shop.title]
		label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		label.add_theme_font_size_override("font_size", 7)
		label.add_theme_color_override("font_color", Color(1.0, 0.86, 0.5))
		label.add_theme_color_override("font_outline_color", Color(0, 0, 0))
		label.add_theme_constant_override("outline_size", 3)
		label.size = Vector2(120, 20)
		label.position = Vector2(-60, -72)
		holder.add_child(label)
		add_child(holder)
		_map_nodes.append(holder)
		_npcs.append([sprite, randf() * 2.0])


var _shadow_tex: Texture2D = null

func _shadow_texture() -> Texture2D:
	if _shadow_tex == null:
		var g := Gradient.new()
		g.set_color(0, Color(1, 1, 1, 1))
		g.set_color(1, Color(1, 1, 1, 0))
		var tex := GradientTexture2D.new()
		tex.gradient = g
		tex.fill = GradientTexture2D.FILL_RADIAL
		tex.fill_from = Vector2(0.5, 0.5)
		tex.fill_to = Vector2(1.0, 0.5)
		tex.width = 64
		tex.height = 64
		_shadow_tex = tex
	return _shadow_tex


## What E would do here, if it isn't a job or a door.
func _world_prompt(pos: Vector2) -> String:
	for shop_id in Shops.on_map(_template):
		if pos.distance_to(Shops.position(shop_id)) <= Shops.SHOP_RANGE:
			return "[E]  Talk to %s" % Shops.SHOPS[shop_id].keeper
	for d in Maps.nearby_decor(_map_id, pos, Items.GATHER_RANGE):
		var kind := Items.gather_kind(d.type)
		if kind == "":
			continue
		var g: Dictionary = Items.GATHER[kind]
		var text: String = "[E]  " + g.verb
		if g.tool != "" and not _inventory.has(g.tool):
			text += "  (needs a %s)" % Items.ITEMS[g.tool].name
		return text
	if Maps.is_sand(_map_id, pos):
		return "[E]  Dig for shells" if _inventory.has("shovel") else "Shells hide in the sand. A shovel would find them."
	return ""


func _on_dig_shown(pos: Vector2, found: bool) -> void:
	var color := Color(0.86, 0.76, 0.52) if Maps.is_sand(_map_id, pos) else Color(0.5, 0.62, 0.32)
	_digs.append({"pos": pos, "t": 0.0, "found": found, "color": color, "seed": randf() * TAU})


func _on_shop_opened(shop_id: String) -> void:
	_shop_id = shop_id
	_inventory_panel.hide()
	_minimap.hide()
	_shop_panel.show()
	_refresh_shop()


func _close_shop() -> void:
	if _shop_panel:
		_shop_panel.hide()


func _refresh_shop() -> void:
	for c in _shop_body.get_children():
		c.queue_free()
	var shop: Dictionary = Shops.SHOPS[_shop_id]
	var silver := int(_inventory.get("silver", 0))

	var top := HBoxContainer.new()
	_shop_body.add_child(top)
	var title := _shop_label("%s  ·  %s" % [shop.title, shop.keeper], 20, Color(1.0, 0.85, 0.5))
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	top.add_child(title)
	top.add_child(_shop_label("Silver: %d   " % silver, 16, Color(0.86, 0.88, 0.94)))
	var close := _shop_button("Close", true)
	close.pressed.connect(_close_shop)
	top.add_child(close)
	var greet := _shop_label("\"%s\"" % shop.greeting, 14, Color(0.85, 0.8, 0.72))
	greet.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_shop_body.add_child(greet)

	var cols := HBoxContainer.new()
	cols.add_theme_constant_override("separation", 18)
	cols.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_shop_body.add_child(cols)

	var buy := _shop_column(cols, "Buy")
	for item in shop.sells:
		var price: int = shop.sells[item]
		var owned_tool: bool = Items.ITEMS[item].kind == "tool" and _inventory.has(item)
		var row := _shop_row(buy, item, "%d silver" % price + ("  (you have one)" if owned_tool else ""))
		var b := _shop_button("Buy", price <= silver and not owned_tool)
		b.pressed.connect(func(): Network.request_buy(_shop_id, item, 1))
		row.add_child(b)
	if shop.sells.is_empty():
		buy.add_child(_shop_label("Nothing for sale.", 13, Color(0.7, 0.66, 0.6)))

	var sell := _shop_column(cols, "Sell")
	for item in shop.buys:
		var have := int(_inventory.get(item, 0))
		var row := _shop_row(sell, item, "%d each   (you have %d)" % [int(shop.buys[item]), have])
		var one := _shop_button("Sell 1", have > 0)
		one.pressed.connect(func(): Network.request_sell(_shop_id, item, 1))
		row.add_child(one)
		var all := _shop_button("All", have > 1)
		all.pressed.connect(func(): Network.request_sell(_shop_id, item, have))
		row.add_child(all)
	if shop.buys.is_empty():
		sell.add_child(_shop_label("Not buying anything.", 13, Color(0.7, 0.66, 0.6)))

	if not shop.crafts.is_empty():
		var craft := _shop_column(cols, "Craft")
		for recipe_id in shop.crafts:
			var recipe: Dictionary = Shops.RECIPES[recipe_id]
			var parts := PackedStringArray()
			var ok := silver >= int(recipe.silver)
			for need in recipe.needs:
				var n := int(recipe.needs[need])
				parts.append("%d %s" % [n, Items.ITEMS[need].name])
				ok = ok and int(_inventory.get(need, 0)) >= n
			parts.append("%d silver" % int(recipe.silver))
			var kind: String = Items.ITEMS[recipe.item].kind
			var already: bool = (kind == "tool" or kind == "rune") and _inventory.has(recipe.item)
			var note := ", ".join(parts) + ("  (you have one)" if already else "")
			var row := _shop_row(craft, recipe.item, note, int(recipe.count))
			var b := _shop_button("Craft", ok and not already)
			b.pressed.connect(func(): Network.request_craft(_shop_id, recipe_id))
			row.add_child(b)


func _shop_column(parent: Control, heading: String) -> VBoxContainer:
	var col := VBoxContainer.new()
	col.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	col.add_theme_constant_override("separation", 6)
	parent.add_child(col)
	col.add_child(_shop_label(heading.to_upper(), 15, Color(0.95, 0.75, 0.45)))
	return col


func _shop_row(col: VBoxContainer, item: String, note: String, count := 1) -> HBoxContainer:
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 6)
	col.add_child(row)
	var swatch := ColorRect.new()
	swatch.color = Items.ITEMS[item].color
	swatch.custom_minimum_size = Vector2(10, 10)
	swatch.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	row.add_child(swatch)
	var name_text: String = Items.ITEMS[item].name + (" x%d" % count if count > 1 else "")
	var text := _shop_label("%s\n%s" % [name_text, note], 13, Color(0.95, 0.92, 0.86))
	text.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	row.add_child(text)
	return row


func _shop_label(text: String, size: int, color: Color) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", color)
	return l


func _shop_button(text: String, enabled: bool) -> Button:
	var b := Button.new()
	b.text = text
	b.disabled = not enabled
	b.custom_minimum_size = Vector2(64, 34)
	b.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	b.focus_mode = Control.FOCUS_NONE
	return b


func _owns(rune_name: String) -> bool:
	return _inventory.has(Items.rune_for(rune_name))


func _select_element(index: int) -> void:
	var element: String = Runes.ELEMENT_ORDER[index]
	if not _owns(element):
		_show_notice("You don't have a %s yet." % Items.ITEMS[Items.rune_for(element)].name)
		return
	_element_index = index
	_update_rune_label()


func _cast(shape: String) -> void:
	_chat_input.release_focus()
	var me = _me()
	if me == null:
		return
	if not _owns(shape):
		_show_notice("You need a %s to cast that." % Items.ITEMS[Items.rune_for(shape)].name)
		return
	if Maps.is_safe(_map_id, me.target_position):
		_show_notice("Spells are sealed in safe zones.")
		return
	var aim: Vector2 = _touch_aim(me) if _touch_on() else get_global_mouse_position() - me.position
	Network.request_cast(Runes.ELEMENT_ORDER[_element_index], shape, aim)


# =====================================================================
# Network events
# =====================================================================

func _on_player_spawned(id: int, player_name: String, pos: Vector2, level: int, skin: int, name_color: int) -> void:
	if _players.has(id):
		return
	var p = PlayerScript.new()
	p.setup(id, player_name, pos, level, skin, name_color)
	add_child(p)
	_players[id] = p
	if id == multiplayer.get_unique_id():
		_setup_camera(p)
		if _template != Maps.OVERWORLD:
			_add_lantern(p)


func _setup_camera(me: Node2D) -> void:
	var size := _map_size()
	var z := CAMERA_ZOOM_PHONE if TouchControlsScript.wanted() else CAMERA_ZOOM
	var view := get_viewport_rect().size / z   # how much of the world fits on screen
	var cam := Camera2D.new()
	cam.zoom = Vector2(z, z)
	if size.x <= view.x and size.y <= view.y:
		# Small room: hold the camera still, centered on the room.
		cam.position = size / 2.0
		add_child(cam)
		_static_camera = cam
	else:
		cam.position_smoothing_enabled = true
		cam.limit_left = 0
		cam.limit_top = 0
		cam.limit_right = int(size.x)
		cam.limit_bottom = int(size.y)
		me.add_child(cam)
	cam.make_current()


func _on_player_despawned(id: int) -> void:
	if _players.has(id):
		_players[id].queue_free()
		_players.erase(id)


func _on_monster_spawned(mid: int, type: String, pos: Vector2) -> void:
	if _monsters.has(mid):
		return
	var m = MonsterScript.new()
	m.setup(mid, type, pos)
	add_child(m)
	_monsters[mid] = m


func _on_states_updated(players: Dictionary, monsters: Dictionary) -> void:
	var my_id := multiplayer.get_unique_id()
	for id in players:
		if not _players.has(id):
			continue
		var s: Array = players[id]
		_players[id].apply_state(s[0], s[1], s[3], s[5])
		if id == my_id:
			_hp_bar.value = s[1]
			_mana_bar.value = s[2]
			_respawn_label.visible = s[3]
			_my_combat = s[4]
			_my_slowed = s[6]
	for mid in monsters:
		if _monsters.has(mid):
			var s: Array = monsters[mid]
			_monsters[mid].apply_state(s[0], s[1], s[2])


func _on_projectile_spawned(pid: int, pos: Vector2, vel: Vector2, element: String) -> void:
	_projectiles[pid] = {"pos": pos, "vel": vel, "color": Runes.ELEMENTS[element].color}


func _on_projectile_removed(pid: int) -> void:
	_projectiles.erase(pid)


func _on_burst_shown(pos: Vector2, radius: float, element: String) -> void:
	_bursts.append({"pos": pos, "radius": radius, "color": Runes.ELEMENTS[element].color, "t": 0.0})


func _on_hit_shown(target: int, amount: int, element: String) -> void:
	var node = _players.get(target) if target > 0 else _monsters.get(target)
	if node == null:
		return
	if target > 0 and element == "":
		# a monster's claw: the nearest monster plays its attack
		var best = null
		var best_d := 110.0
		for m in _monsters.values():
			var d: float = m.position.distance_to(node.position)
			if d < best_d and not m.dead:
				best_d = d
				best = m
		if best:
			best.play_attack()
	var color: Color = Runes.ELEMENTS[element].color if Runes.ELEMENTS.has(element) else Color("ff5a4a")
	_hit_texts.append({"pos": node.position, "text": str(amount), "color": color, "t": 0.0})


func _on_death_announced(victim: int, killer_name: String) -> void:
	var v: String = _players[victim].player_name if _players.has(victim) else "Someone"
	_add_log("%s was slain by %s." % [v, killer_name])


func _on_level_up_announced(id: int, level: int) -> void:
	if _players.has(id):
		_add_log("%s reached level %d!" % [_players[id].player_name, level])
		if id == multiplayer.get_unique_id():
			_hit_texts.append({"pos": _players[id].position + Vector2(-16, -6),
				"text": "LEVEL UP!", "color": Color("ffd34d"), "t": 0.0})


func _on_pickup_spawned(kid: int, pos: Vector2, items: Dictionary) -> void:
	_pickups[kid] = {"pos": pos, "items": items}


func _on_pickup_removed(kid: int) -> void:
	_pickups.erase(kid)


func _on_inventory_updated(inv: Dictionary) -> void:
	var me = _me()
	var offset := 0.0
	for item in inv:
		var gained: int = int(inv[item]) - int(_inventory.get(item, 0))
		if gained > 0 and me != null:
			_hit_texts.append({"pos": me.position + Vector2(-14, offset),
				"text": "+%d %s" % [gained, Items.ITEMS[item].name],
				"color": Items.ITEMS[item].color, "t": 0.0})
			offset -= 10.0
	_inventory = inv
	_silver_label.text = "Silver: %d" % int(_inventory.get("silver", 0))
	_refresh_inventory()
	_update_rune_label()
	if _shop_panel.visible:
		_refresh_shop()


func _on_stats_updated(level: int, xp: int, xp_next: int) -> void:
	_level = level
	_level_label.text = "Level %d    %d / %d XP" % [level, xp, xp_next]
	_xp_bar.max_value = xp_next
	_xp_bar.value = xp


func _on_job_updated(text: String, target: Vector2) -> void:
	_job_text = text
	_job_target = target
	_job_label.text = text if text != "" else "No job. Visit the Job Board in town to earn silver."


func _on_chat_received(id: int, text: String) -> void:
	if _players.has(id):
		_players[id].say(text)
		_add_log("%s: %s" % [_players[id].player_name, text])


# =====================================================================
# UI
# =====================================================================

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

	_zone_label = _make_label(16)
	hud.add_child(_zone_label)
	_level_label = _make_label(14)
	_level_label.text = "Level 1"
	hud.add_child(_level_label)
	_xp_bar = _make_bar(Color("e8c14a"), 100.0, 6)
	_xp_bar.value = 0
	hud.add_child(_xp_bar)
	_hp_bar = _make_bar(Color("e0433a"), 100.0, 14)
	hud.add_child(_hp_bar)
	_mana_bar = _make_bar(Color("4a7fe0"), Network.MAX_MANA, 14)
	hud.add_child(_mana_bar)
	_rune_label = _make_label(18)
	hud.add_child(_rune_label)
	_owned_label = _make_label(13)
	hud.add_child(_owned_label)
	_silver_label = _make_label(14)
	_silver_label.text = "Silver: 0"
	_silver_label.add_theme_color_override("font_color", Color("dfe3ea"))
	hud.add_child(_silver_label)
	_job_label = _make_label(13)
	_job_label.add_theme_color_override("font_color", Color("ffd34d"))
	hud.add_child(_job_label)
	var hint := _make_label(12)
	hint.text = "WASD move   E use/enter   1/2/3 rune   Left click Bolt   Right click Burst   I inventory   M map   F2 brightness   F3 touch controls   4/5 potions   C (or click yourself) stats   Enter chat"
	hud.add_child(hint)
	_notice = _make_label(15)
	_notice.add_theme_color_override("font_color", Color("ffd36b"))
	_notice.hide()
	hud.add_child(_notice)

	# "Press E" prompt, bottom-middle
	_prompt = _make_label(20)
	_prompt.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_prompt.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM)
	_prompt.position.y -= 120
	_prompt.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_prompt.hide()
	layer.add_child(_prompt)

	# Respawn notice
	_respawn_label = _make_label(28)
	_respawn_label.text = "You were slain. Respawning in town..."
	_respawn_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_respawn_label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_respawn_label.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_respawn_label.hide()
	layer.add_child(_respawn_label)

	# Inventory panel, top-right (I or Tab)
	var inv_margin := _full_rect_margin()
	layer.add_child(inv_margin)
	_inventory_panel = PanelContainer.new()
	_inventory_panel.size_flags_horizontal = Control.SIZE_SHRINK_END
	_inventory_panel.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
	var panel_style := StyleBoxFlat.new()
	panel_style.bg_color = Color(0.1, 0.08, 0.06, 0.85)
	panel_style.set_corner_radius_all(6)
	panel_style.set_content_margin_all(10)
	_inventory_panel.add_theme_stylebox_override("panel", panel_style)
	_inventory_panel.hide()
	inv_margin.add_child(_inventory_panel)
	_inventory_text = RichTextLabel.new()
	_inventory_text.bbcode_enabled = true
	_inventory_text.fit_content = true
	_inventory_text.scroll_active = false
	_inventory_text.custom_minimum_size = Vector2(230, 0)
	_inventory_panel.add_child(_inventory_text)

	# Shop window (opens when you press E at a shopkeeper)
	_shop_panel = PanelContainer.new()
	_shop_panel.set_anchors_preset(Control.PRESET_CENTER)
	_shop_panel.custom_minimum_size = Vector2(820, 440)
	_shop_panel.offset_left = -410
	_shop_panel.offset_top = -250
	var shop_style := StyleBoxFlat.new()
	shop_style.bg_color = Color(0.11, 0.085, 0.065, 0.95)
	shop_style.border_color = Color(0.85, 0.68, 0.4)
	shop_style.set_border_width_all(2)
	shop_style.set_corner_radius_all(8)
	shop_style.set_content_margin_all(14)
	_shop_panel.add_theme_stylebox_override("panel", shop_style)
	_shop_panel.hide()
	layer.add_child(_shop_panel)
	_shop_body = VBoxContainer.new()
	_shop_body.add_theme_constant_override("separation", 8)
	_shop_panel.add_child(_shop_body)

	_build_profile_ui(layer)

	# Map of the island (M)
	_minimap = TextureRect.new()
	_minimap.texture = MINIMAP_TEX
	_minimap.set_anchors_preset(Control.PRESET_CENTER)
	_minimap.offset_left = -320
	_minimap.offset_top = -180
	_minimap.offset_right = 320
	_minimap.offset_bottom = 180
	_minimap.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_minimap.hide()
	layer.add_child(_minimap)
	_minimap_dot = ColorRect.new()
	_minimap_dot.color = Color("ff3b3b")
	_minimap_dot.size = Vector2(7, 7)
	_minimap.add_child(_minimap_dot)

	# Chat, bottom-left
	var chat_margin := _full_rect_margin()
	layer.add_child(chat_margin)
	var col := VBoxContainer.new()
	col.alignment = BoxContainer.ALIGNMENT_END
	col.mouse_filter = Control.MOUSE_FILTER_IGNORE
	chat_margin.add_child(col)
	_chat_log = _make_label(14)
	col.add_child(_chat_log)
	_chat_input = LineEdit.new()
	_chat_input.placeholder_text = "Press Enter to chat"
	_chat_input.max_length = Network.MAX_CHAT
	_chat_input.custom_minimum_size = Vector2(420, 0)
	_chat_input.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	_chat_input.text_submitted.connect(_on_chat_submitted)
	col.add_child(_chat_input)
	_chat_input.focus_exited.connect(_on_chat_focus_lost)

	_on_job_updated("", Vector2.INF)

	# On-screen controls: on for phones, or when "Touch controls" was ticked at login.
	_touch = TouchControlsScript.new()
	_touch.pressed.connect(_on_touch_button)
	layer.add_child(_touch)
	var cfg := ConfigFile.new()
	var want: bool = TouchControlsScript.wanted()
	if cfg.load(SETTINGS_PATH) == OK:
		want = bool(cfg.get_value("controls", "touch", want))
	_touch.visible = want
	if want:
		_chat_input.visible = false
		# The phone keyboard covers the bottom of the screen, so chat types at the top.
		col.remove_child(_chat_input)
		_chat_input.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP)
		_chat_input.position = Vector2(get_viewport_rect().size.x / 2 - 260, 70)
		_chat_input.custom_minimum_size = Vector2(520, 44)
		_chat_input.placeholder_text = "Type a message, then Enter"
		layer.add_child(_chat_input)


func _full_rect_margin() -> MarginContainer:
	var m := MarginContainer.new()
	m.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	m.mouse_filter = Control.MOUSE_FILTER_IGNORE
	for side in ["left", "right", "top", "bottom"]:
		m.add_theme_constant_override("margin_" + side, 12)
	return m


func _make_label(font_size: int) -> Label:
	var label := Label.new()
	label.add_theme_font_size_override("font_size", font_size)
	label.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.85))
	label.add_theme_constant_override("shadow_offset_x", 1)
	label.add_theme_constant_override("shadow_offset_y", 1)
	return label


func _make_bar(color: Color, max_value: float, height: int) -> ProgressBar:
	var bar := ProgressBar.new()
	bar.custom_minimum_size = Vector2(220, height)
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


func _update_rune_label() -> void:
	var el: Dictionary = Runes.ELEMENTS[Runes.ELEMENT_ORDER[_element_index]]
	_rune_label.text = "Rune: %s" % el.name
	if _touch != null:
		_touch.rune_label = el.name
		_touch.queue_redraw()
	_rune_label.add_theme_color_override("font_color", el.color)
	var parts := PackedStringArray()
	for i in Runes.ELEMENT_ORDER.size():
		var element: String = Runes.ELEMENT_ORDER[i]
		parts.append("[%d] %s" % [i + 1, Runes.ELEMENTS[element].name if _owns(element) else "locked"])
	_owned_label.text = "   ".join(parts) + "      Burst: " + ("yes" if _owns("burst") else "locked")


func _refresh_inventory() -> void:
	var sections := {"rune": [], "tool": [], "potion": [], "resource": [], "currency": []}
	for item in _inventory:
		var def: Dictionary = Items.ITEMS[item]
		var line := "[color=#%s]■[/color] %s  x%d" % [def.color.to_html(false), def.name, int(_inventory[item])]
		sections[def.kind].append(line)
	var text := "[b]INVENTORY[/b]\n"
	for pair in [["Runes", "rune"], ["Tools", "tool"], ["Potions", "potion"], ["Resources", "resource"], ["Money", "currency"]]:
		var lines: Array = sections[pair[1]]
		text += "\n[b]%s[/b]\n" % pair[0]
		text += "\n".join(PackedStringArray(lines)) + "\n" if not lines.is_empty() else "none yet\n"
	_inventory_text.text = text


func _show_notice(text: String) -> void:
	_notice.text = text
	_notice.show()
	_notice_time = NOTICE_TIME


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
