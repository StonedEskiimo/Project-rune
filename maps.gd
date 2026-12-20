extends RefCounted
## Every map in the game.
##
##   "overworld" is the island. It's loaded from res://maps/island.json, which
##   was traced from your island picture: one cell = 16x16 world units, and each
##   cell knows its ground (grass, forest, sand, water...) and its zone.
##   The interiors (tavern, house) are small maps defined right here.
##
## A map id can be "template:instance". For example "house:1234" is player
## 1234's own private copy of the "house" map.

const OVERWORLD := "overworld"
const PVP_MIN_LEVEL := 5      # below this you can't attack or be attacked by players
const TILE := 16              # world units per ground cell (tiles are 32px images shown at half size)
const CHUNK := 32             # cells per side of a chunk (the island loads in chunks as you walk)
const ISLAND_PATH := "res://maps/island.json"

## Ground types in the island file (must match the order the tracer used).
enum Ground { DEEP, SHALLOW, YARD, SAND, GRASS, FOREST, DIRT, COBBLE, PLAZA, WHEAT, TILLED, VEG, ROCK, MOUNTAIN, FLAGSTONE, PLANKS }

## World objects. "solid" is the part you bump into, relative to the object's
## foot point (null = walk through it). "flat" objects lie on the ground and
## are always drawn under players.
const OBJECTS := {
	"tree":       {"solid": Rect2(-14, -12, 28, 14)},
	"tree_dark":  {"solid": Rect2(-14, -12, 28, 14)},
	"tree_2":     {"solid": Rect2(-14, -12, 28, 14)},
	"tree_3":     {"solid": Rect2(-14, -12, 28, 14)},
	"tree_dark_2": {"solid": Rect2(-14, -12, 28, 14)},
	"tree_dark_3": {"solid": Rect2(-14, -12, 28, 14)},
	"tree_dead":  {"solid": Rect2(-12, -12, 24, 14)},
	"bush":       {"solid": Rect2(-20, -16, 40, 18)},
	"rock":       {"solid": Rect2(-16, -14, 32, 16)},
	"boulder":    {"solid": null},      # sits on cliffs, which are already solid
	"peak":       {"solid": null},      # sits on mountains, which are already solid
	"pillar":     {"solid": Rect2(-16, -16, 32, 18)},
	"ruin_wall":  {"solid": Rect2(-64, -20, 128, 24)},
	"ruin_tower": {"solid": Rect2(-44, -32, 88, 36)},
	"barrel":     {"solid": Rect2(-12, -12, 24, 14)},
	"crate":      {"solid": Rect2(-14, -14, 28, 16)},
	"lamp":       {"solid": Rect2(-6, -6, 12, 8)},
	"jobboard":   {"solid": Rect2(-30, -8, 60, 10)},
	"well":       {"solid": Rect2(-36, -72, 72, 72)},
	"fountain":   {"solid": Rect2(-88, -80, 176, 88)},
	"scarecrow":  {"solid": Rect2(-10, -10, 20, 12)},
	"ship":       {"solid": null},      # moored in the water, which is already solid
	"sign":       {"solid": null},
	"stake":      {"solid": null},
	"flowers":    {"solid": null, "flat": true},
	"fern":       {"solid": null, "flat": true},
	"rubble":     {"solid": null, "flat": true},
	# Around buildings
	"hedge":      {"solid": Rect2(-28, -12, 56, 14)},
	"flowerpot":  {"solid": Rect2(-8, -6, 16, 8)},
	"woodpile":   {"solid": Rect2(-24, -12, 48, 14)},
	"haybale":    {"solid": Rect2(-20, -12, 40, 14)},
	"fence_h":    {"solid": Rect2(-32, -6, 64, 8)},
	"fence_v":    {"solid": Rect2(-6, -72, 12, 72)},
	"fence_picket":   {"solid": Rect2(-32, -6, 64, 8)},     # picket fence round house yards
	"fence_v_picket": {"solid": Rect2(-6, -72, 12, 72)},
	"bench":      {"solid": Rect2(-24, -6, 48, 8)},
	"table":      {"solid": Rect2(-26, -16, 52, 18)},
	"cart":       {"solid": Rect2(-36, -16, 72, 18)},
	"flowerbed":  {"solid": null, "flat": true},
	# Farm, forest, harbor and ruins scenery
	"crop_cabbage": {"solid": null, "flat": true},
	"crop_carrot":  {"solid": null, "flat": true},
	"mushrooms":    {"solid": null, "flat": true},
	"pumpkin":      {"solid": null},
	"wheat_sheaf":  {"solid": Rect2(-8, -4, 16, 5)},
	"log":          {"solid": Rect2(-30, -12, 60, 12)},
	"stump":        {"solid": Rect2(-10, -8, 20, 8)},
	"rowboat":      {"solid": Rect2(-42, -18, 84, 18)},
	"net_rack":     {"solid": Rect2(-30, -4, 60, 5)},
	"crate_stack":  {"solid": Rect2(-20, -10, 40, 12)},
	"statue":       {"solid": Rect2(-16, -12, 32, 14)},
	"keep":         {"solid": Rect2(-248, -140, 496, 140)},
	"gate_arch":    {"solid": null},
	"tomb_1":       {"solid": Rect2(-10, -6, 20, 7)},
	"tomb_2":       {"solid": Rect2(-10, -6, 20, 7)},
	"tomb_3":       {"solid": Rect2(-10, -6, 20, 7)},
	"barn":         {"solid": Rect2(-128, -80, 256, 80)},
	"windmill":     {"solid": Rect2(-32, -24, 64, 26)},
	"row_cabbage":  {"solid": null, "flat": true},
	"row_carrot":   {"solid": null, "flat": true},
	"row_pumpkin":  {"solid": null, "flat": true},
	"corn":         {"solid": null},
	"sunflower":    {"solid": null},
	"driftwood":    {"solid": Rect2(-30, -8, 60, 8)},
	"beach_grass":  {"solid": null, "flat": true},
	"starfish":     {"solid": null, "flat": true},
	"seaweed":      {"solid": null, "flat": true},
	"tide_pool":    {"solid": null, "flat": true},
	# Soft shadows under buildings (drawn flat, under everything)
	"shadow_tavern":     {"solid": null, "flat": true},
	"shadow_homestead":  {"solid": null, "flat": true},
	"shadow_blacksmith": {"solid": null, "flat": true},
	"shadow_market":     {"solid": null, "flat": true},
	"shadow_house_a":    {"solid": null, "flat": true},
	"shadow_house_b":    {"solid": null, "flat": true},
	"shadow_house_c":    {"solid": null, "flat": true},
}

## Rooms you can walk into (tavern, shops, houses...) are in maps/interiors.json:
## a background picture, furniture, lights and how dim the room is. Each room's
## door leads back out to the island door it came from.
const INTERIORS_PATH := "res://maps/interiors.json"
static var _interiors := {}


static var _island := {}
static var _layouts := {}


# =====================================================================
# Loading the island
# =====================================================================

static func island() -> Dictionary:
	if not _island.is_empty():
		return _island
	var file := FileAccess.open(ISLAND_PATH, FileAccess.READ)
	if file == null:
		push_error("Couldn't open %s" % ISLAND_PATH)
		return {}
	var raw: Dictionary = JSON.parse_string(file.get_as_text())
	var cols := int(raw.width)
	var rows := int(raw.height)
	var map := {
		"cols": cols, "rows": rows,
		"cells": Marshalls.base64_to_raw(raw.cells),       # low 4 bits: ground, high 4 bits: zone
		"size": Vector2(cols * TILE, rows * TILE),
		"spawn": Vector2(raw.spawn[0], raw.spawn[1]),
		"solid_ground": {},
		"zones": raw.zones,
		"zone_spots": {},
		"walls": [], "buildings": [], "decor": [], "doors": [], "exits": {}, "job_stops": {},
		"npcs": {},
	}
	for g in raw.solid_terrain:
		map.solid_ground[int(g)] = true
	for zi in raw.zone_spots:
		map.zone_spots[int(zi)] = PackedInt32Array(raw.zone_spots[zi])
	for b in raw.buildings:            # [image, foot x, foot y, width, height]
		var rect := Rect2(b[1] - b[3] / 2.0, b[2] - b[4], b[3], b[4])
		map.buildings.append({"image": b[0], "rect": rect})
		map.walls.append(rect)
	for d in raw.decor:                # [type, x, y]
		map.decor.append({"type": d[0], "pos": Vector2(d[1], d[2])})
	for d in raw.doors:
		map.doors.append({"pos": Vector2(d.pos[0], d.pos[1]), "to": d.to,
			"to_pos": Vector2(d.to_pos[0], d.to_pos[1]), "label": d.label})
	for k in raw.exits:
		map.exits[k] = Vector2(raw.exits[k][0], raw.exits[k][1])
	for k in raw.job_stops:
		map.job_stops[k] = Vector2(raw.job_stops[k][0], raw.job_stops[k][1])
	for k in raw.get("npcs", {}):     # where outdoor shopkeepers stand
		map.npcs[k] = Vector2(raw.npcs[k][0], raw.npcs[k][1])
	_island = map
	return _island


static func template_of(map_id: String) -> String:
	return map_id.get_slice(":", 0)


static func get_map(map_id: String) -> Dictionary:
	var t := template_of(map_id)
	return island() if t == OVERWORLD else interiors()[t]


static func interiors() -> Dictionary:
	if not _interiors.is_empty():
		return _interiors
	var file := FileAccess.open(INTERIORS_PATH, FileAccess.READ)
	if file == null:
		push_error("Couldn't open %s" % INTERIORS_PATH)
		return {}
	var raw: Dictionary = JSON.parse_string(file.get_as_text())
	for id in raw.rooms:
		var r: Dictionary = raw.rooms[id]
		var size := Vector2(r.size[0], r.size[1])
		var room := {
			"name": r.name, "size": size, "spawn": Vector2(r.spawn[0], r.spawn[1]),
			"background": r.background, "ambient": Color(r.ambient[0], r.ambient[1], r.ambient[2]),
			"walls": [Rect2(0, 0, size.x, float(r.wall_h))],          # the back wall
			"doors": [{"pos": Vector2(r.door[0], r.door[1]), "to": OVERWORLD, "exit": id, "label": "Leave"}],
			"zones": [{"name": r.name, "rect": Rect2(Vector2.ZERO, size), "safe": true, "pvp": false,
				"min_level": 1, "monster": "", "monster_count": 0, "loot": ""}],
			"job_stops": {}, "decor": [], "lights": [],
		}
		for f in r.furniture:                         # [type, x, y]
			var sr: Array = raw.solids.get(f[0], [])
			var solid = Rect2(sr[0], sr[1], sr[2], sr[3]) if sr.size() == 4 else null
			var flat: bool = f.size() > 3 and bool(f[3])         # flat things (mugs, scraps) lie under everyone
			room.decor.append({"type": f[0], "pos": Vector2(f[1], f[2]), "solid": solid, "art": "furniture", "flat": flat})
		for l in r.lights:                            # [x, y, radius, [r,g,b], energy, flicker]
			room.lights.append({"pos": Vector2(l[0], l[1]), "radius": float(l[2]),
				"color": Color(l[3][0], l[3][1], l[3][2]), "energy": float(l[4]), "flicker": bool(l[5])})
		_interiors[id] = room
	return _interiors


## Where an interior door leads back to on the island.
static func exit_pos(door: Dictionary) -> Vector2:
	if door.has("exit"):
		return island().exits[door.exit]
	return door.to_pos


# =====================================================================
# Ground and zones
# =====================================================================

## The ground type of an island cell (Ground enum), or -1 outside the island.
static func ground_at_cell(cx: int, cy: int) -> int:
	var m := island()
	if cx < 0 or cy < 0 or cx >= m.cols or cy >= m.rows:
		return -1
	return m.cells[cy * m.cols + cx] & 0x0F


static func zone_index_at(map_id: String, pos: Vector2) -> int:
	var map := get_map(map_id)
	if map.has("cells"):
		var cx := floori(pos.x / TILE)
		var cy := floori(pos.y / TILE)
		if cx < 0 or cy < 0 or cx >= map.cols or cy >= map.rows:
			return 0
		return map.cells[cy * map.cols + cx] >> 4
	for i in map.zones.size():
		if map.zones[i].rect.has_point(pos):
			return i
	return -1


static func zone_at(map_id: String, pos: Vector2) -> Dictionary:
	var zones: Array = get_map(map_id).zones
	var i := zone_index_at(map_id, pos)
	return zones[i] if i >= 0 and i < zones.size() else {}


static func is_safe(map_id: String, pos: Vector2) -> bool:
	var zone := zone_at(map_id, pos)
	return zone.is_empty() or zone.safe


static func is_pvp(map_id: String, pos: Vector2) -> bool:
	var zone := zone_at(map_id, pos)
	return not zone.is_empty() and zone.pvp


static func min_level_at(map_id: String, pos: Vector2) -> int:
	var zone := zone_at(map_id, pos)
	return 1 if zone.is_empty() else int(zone.min_level)


## The walkable area (the map minus a small border).
static func bounds(map_id: String) -> Rect2:
	var size: Vector2 = get_map(map_id).size
	return Rect2(Vector2(16, 16), size - Vector2(32, 32))


## A random open spot in one zone of the island (for monsters and loot).
static func random_spot(zone_index: int, rng: RandomNumberGenerator) -> Vector2:
	var m := island()
	var spots: PackedInt32Array = m.zone_spots.get(zone_index, PackedInt32Array())
	if spots.is_empty():
		return Vector2.INF
	var cell := spots[rng.randi() % spots.size()]
	return Vector2((cell % m.cols + rng.randf()) * TILE, (cell / m.cols + rng.randf()) * TILE)


# =====================================================================
# Collision
# =====================================================================

## Everything placed on a map (objects, plus where you can't walk), worked out
## once and cached. The server and every player get exactly the same layout.
static func layout(map_id: String) -> Dictionary:
	var template := template_of(map_id)
	if _layouts.has(template):
		return _layouts[template]
	var map := get_map(map_id)
	var decor: Array = map.get("decor", [])
	var solids: Array = map.walls.duplicate()
	for d in decor:
		var solid = d.solid if d.has("solid") else OBJECTS.get(d.type, {"solid": null}).solid
		if solid != null:
			solids.append(Rect2(d.pos + solid.position, solid.size))
	# Bucket solids into a grid so collision checks stay fast.
	var grid := {}
	for r in solids:
		var g: Rect2 = r.grow(32.0)
		for gx in range(floori(g.position.x / 128.0), floori(g.end.x / 128.0) + 1):
			for gy in range(floori(g.position.y / 128.0), floori(g.end.y / 128.0) + 1):
				var key := Vector2i(gx, gy)
				if not grid.has(key):
					grid[key] = []
				grid[key].append(r)
	# Group objects and buildings by chunk, so the island can be drawn in pieces.
	var chunks := {}
	for d in decor:
		var key := Vector2i(floori(d.pos.x / (CHUNK * TILE)), floori(d.pos.y / (CHUNK * TILE)))
		if not chunks.has(key):
			chunks[key] = {"decor": [], "buildings": []}
		chunks[key].decor.append(d)
	for b in map.get("buildings", []):
		var foot := Vector2(b.rect.get_center().x, b.rect.end.y)
		var key := Vector2i(floori(foot.x / (CHUNK * TILE)), floori(foot.y / (CHUNK * TILE)))
		if not chunks.has(key):
			chunks[key] = {"decor": [], "buildings": []}
		chunks[key].buildings.append(b)
	var result := {"decor": decor, "solids": solids, "grid": grid, "chunks": chunks}
	_layouts[template] = result
	return result


## True if a circle of radius `margin` at `pos` would overlap something solid:
## water, cliffs, mountains, buildings, trees, rocks...
static func blocked(map_id: String, pos: Vector2, margin: float) -> bool:
	var map := get_map(map_id)
	if map.has("cells"):
		# Ground only checks around the feet, so you can walk right up to the
		# water's edge and across narrow bridges.
		var solid: Dictionary = map.solid_ground
		var m := minf(margin, 6.0)
		for cy in range(floori((pos.y - m) / TILE), floori((pos.y + m) / TILE) + 1):
			for cx in range(floori((pos.x - m) / TILE), floori((pos.x + m) / TILE) + 1):
				var g := ground_at_cell(cx, cy)
				if g < 0 or solid.has(g):
					return true
	var cell: Array = layout(map_id).grid.get(Vector2i(floori(pos.x / 128.0), floori(pos.y / 128.0)), [])
	for r in cell:
		if r.grow(margin).has_point(pos):
			return true
	return false


## Objects (trees, rocks, flowers...) within `radius` of `pos`, nearest first.
static func nearby_decor(map_id: String, pos: Vector2, radius: float) -> Array:
	var found := []
	var chunks: Dictionary = layout(map_id).chunks
	var size := float(CHUNK * TILE)
	var c0 := Vector2i(floori((pos.x - radius) / size), floori((pos.y - radius) / size))
	var c1 := Vector2i(floori((pos.x + radius) / size), floori((pos.y + radius) / size))
	for cx in range(c0.x, c1.x + 1):
		for cy in range(c0.y, c1.y + 1):
			var chunk = chunks.get(Vector2i(cx, cy))
			if chunk == null:
				continue
			for d in chunk.decor:
				if d.pos.distance_to(pos) <= radius:
					found.append(d)
	found.sort_custom(func(a, b): return a.pos.distance_squared_to(pos) < b.pos.distance_squared_to(pos))
	return found


## True on beach sand on the island (where a shovel finds shells).
static func is_sand(map_id: String, pos: Vector2) -> bool:
	if template_of(map_id) != OVERWORLD:
		return false
	return ground_at_cell(floori(pos.x / TILE), floori(pos.y / TILE)) == Ground.SAND
