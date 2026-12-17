extends RefCounted
## Every item in the game. "kind" decides how an item behaves:
##   rune     -> you need it to cast spells. You keep runes when you die.
##   resource -> materials for crafting later. You DROP HALF when you die,
##               so carrying a big haul around is a risk.
##   currency -> money. Kept when you die.
##   tool     -> shovel, axe, pickaxe: let you dig and gather. Kept when you die.
##   potion   -> drink it (4 / 5 keys, or the Heal button on touch). Kept when you die.
## "value" is roughly what a shop pays you for one (see shops.gd for real prices).
## Add a new item here and it can show up in loot and inventories.

const ITEMS := {
	# Runes: an element rune + a shape rune = a spell (see runes.gd)
	"rune_fire":  {"name": "Fire Rune",  "kind": "rune", "color": Color(1.0, 0.48, 0.18)},
	"rune_frost": {"name": "Frost Rune", "kind": "rune", "color": Color(0.5, 0.84, 1.0)},
	"rune_storm": {"name": "Storm Rune", "kind": "rune", "color": Color(0.85, 0.65, 1.0)},
	"rune_bolt":  {"name": "Bolt Rune",  "kind": "rune", "color": Color(1.0, 0.92, 0.55)},
	"rune_burst": {"name": "Burst Rune", "kind": "rune", "color": Color(0.4, 0.95, 0.75)},
	# Resources
	"wood":      {"name": "Wood",      "kind": "resource", "color": Color(0.55, 0.36, 0.2)},
	"stone":     {"name": "Stone",     "kind": "resource", "color": Color(0.62, 0.62, 0.6)},
	"iron_ore":  {"name": "Iron Ore",  "kind": "resource", "color": Color(0.72, 0.45, 0.35)},
	"moonpetal": {"name": "Moonpetal", "kind": "resource", "color": Color(0.95, 0.7, 0.9)},
	# Shells, dug out of the sand with a shovel. Sell them at the harbor shell stall.
	"shell_cockle": {"name": "Cockle Shell", "kind": "resource", "color": Color(0.95, 0.86, 0.74)},
	"shell_spiral": {"name": "Spiral Shell", "kind": "resource", "color": Color(0.94, 0.66, 0.52)},
	"shell_conch":  {"name": "Conch",        "kind": "resource", "color": Color(1.0, 0.62, 0.66)},
	"pearl":        {"name": "Pearl",        "kind": "resource", "color": Color(0.96, 0.96, 1.0)},
	# Tools
	"shovel":   {"name": "Shovel",  "kind": "tool", "color": Color(0.78, 0.7, 0.58)},
	"axe":      {"name": "Axe",     "kind": "tool", "color": Color(0.8, 0.55, 0.38)},
	"pickaxe":  {"name": "Pickaxe", "kind": "tool", "color": Color(0.66, 0.7, 0.78)},
	# Potions
	"potion_health": {"name": "Healing Draught", "kind": "potion", "color": Color(0.95, 0.3, 0.32)},
	"potion_mana":   {"name": "Mana Tonic",      "kind": "potion", "color": Color(0.35, 0.55, 1.0)},
	# Money
	"silver":    {"name": "Silver",    "kind": "currency", "color": Color(0.85, 0.87, 0.92)},
}

## What every new player starts with: enough to throw fire bolts.
const STARTING_ITEMS := {"rune_fire": 1, "rune_bolt": 1}

## What spawns in each zone (and what its monsters drop). Higher weight = more common.
## The further out (and more dangerous) the zone, the better the runes.
const LOOT_TABLES := {
	"meadow": [
		{"item": "wood",       "weight": 35, "min": 1, "max": 3},
		{"item": "stone",      "weight": 35, "min": 1, "max": 3},
		{"item": "moonpetal",  "weight": 20, "min": 1, "max": 2},
		{"item": "iron_ore",   "weight": 8,  "min": 1, "max": 1},
		{"item": "rune_frost", "weight": 1,  "min": 1, "max": 1},
		{"item": "rune_burst", "weight": 1,  "min": 1, "max": 1},
	],
	"wilds": [
		{"item": "wood",       "weight": 20, "min": 2, "max": 4},
		{"item": "stone",      "weight": 20, "min": 2, "max": 4},
		{"item": "iron_ore",   "weight": 25, "min": 1, "max": 3},
		{"item": "moonpetal",  "weight": 15, "min": 1, "max": 3},
		{"item": "rune_frost", "weight": 4,  "min": 1, "max": 1},
		{"item": "rune_storm", "weight": 4,  "min": 1, "max": 1},
		{"item": "rune_burst", "weight": 4,  "min": 1, "max": 1},
		{"item": "rune_fire",  "weight": 2,  "min": 1, "max": 1},
		{"item": "rune_bolt",  "weight": 2,  "min": 1, "max": 1},
	],
	"ruins": [
		{"item": "iron_ore",   "weight": 30, "min": 2, "max": 4},
		{"item": "moonpetal",  "weight": 20, "min": 2, "max": 4},
		{"item": "stone",      "weight": 10, "min": 3, "max": 5},
		{"item": "rune_frost", "weight": 8,  "min": 1, "max": 1},
		{"item": "rune_storm", "weight": 8,  "min": 1, "max": 1},
		{"item": "rune_burst", "weight": 8,  "min": 1, "max": 1},
		{"item": "rune_fire",  "weight": 5,  "min": 1, "max": 1},
		{"item": "rune_bolt",  "weight": 5,  "min": 1, "max": 1},
	],
}


static func roll_loot(table_name: String, rng: RandomNumberGenerator) -> Dictionary:
	if not LOOT_TABLES.has(table_name):
		return {}
	var table: Array = LOOT_TABLES[table_name]
	var total := 0
	for entry in table:
		total += int(entry.weight)
	var roll := rng.randi_range(1, total)
	for entry in table:
		roll -= int(entry.weight)
		if roll <= 0:
			return {entry.item: rng.randi_range(int(entry.min), int(entry.max))}
	return {}


## "fire" -> "rune_fire", "bolt" -> "rune_bolt"
static func rune_for(rune_name: String) -> String:
	return "rune_" + rune_name


# ---------------------------------------------------------------------
# Potions
# ---------------------------------------------------------------------
const POTIONS := {
	"potion_health": {"hp": 60.0},
	"potion_mana": {"mana": 70.0},
}
const POTION_COOLDOWN_MS := 4000

# ---------------------------------------------------------------------
# Digging and gathering
# ---------------------------------------------------------------------

## What a shovel turns up on the beach. "" means just sand.
const DIG_TABLE := [
	{"item": "",             "weight": 40, "min": 0, "max": 0},
	{"item": "shell_cockle", "weight": 34, "min": 1, "max": 2},
	{"item": "shell_spiral", "weight": 16, "min": 1, "max": 1},
	{"item": "shell_conch",  "weight": 7,  "min": 1, "max": 1},
	{"item": "pearl",        "weight": 3,  "min": 1, "max": 1},
]
const DIG_COOLDOWN_MS := 1400

## Things in the world you can gather from with E. "tool" is what you need
## ("" = bare hands). A spot rests for "regrow" seconds before it gives again.
const GATHER := {
	"tree":      {"verb": "Chop tree",       "tool": "axe",     "regrow": 45, "drops": [["wood", 1, 3]]},
	"tree_dark": {"verb": "Chop tree",       "tool": "axe",     "regrow": 45, "drops": [["wood", 1, 3]]},
	"tree_dead": {"verb": "Chop dead tree",  "tool": "axe",     "regrow": 60, "drops": [["wood", 1, 2]]},
	"rock":      {"verb": "Mine rock",       "tool": "pickaxe", "regrow": 60, "drops": [["stone", 1, 3], ["iron_ore", 0, 1]]},
	"pillar":    {"verb": "Mine old pillar", "tool": "pickaxe", "regrow": 90, "drops": [["stone", 2, 3], ["iron_ore", 1, 2]]},
	"flowers":   {"verb": "Pick moonpetals", "tool": "",        "regrow": 40, "drops": [["moonpetal", 1, 2]]},
}
const GATHER_COOLDOWN_MS := 900
const GATHER_RANGE := 34.0


## "tree_dark_2" -> "tree_dark", "tree_3" -> "tree" (the GATHER entry for a decor type)
static func gather_kind(decor_type: String) -> String:
	if GATHER.has(decor_type):
		return decor_type
	var base := decor_type.rstrip("0123456789").trim_suffix("_")
	return base if GATHER.has(base) else ""


static func roll_table(table: Array, rng: RandomNumberGenerator) -> Dictionary:
	var total := 0
	for entry in table:
		total += int(entry.weight)
	var roll := rng.randi_range(1, total)
	for entry in table:
		roll -= int(entry.weight)
		if roll <= 0:
			if entry.item == "":
				return {}
			return {entry.item: rng.randi_range(int(entry.min), int(entry.max))}
	return {}
