extends RefCounted
## Shopkeepers, what they sell, what they buy, and what they can craft for you.
## Both the server (to check every trade) and the client (to draw the shop
## screen) read this file, so a change here changes both.
##
## "map" is the room id (see maps/interiors.json) or "overworld".
## "pos" is where the shopkeeper stands; overworld positions come from
## maps/island.json ("npcs"), since the island layout is generated.
## "sells": item -> price you pay.   "buys": item -> silver you get for one.

const SHOP_RANGE := 90.0          # how close you must be to talk to a shopkeeper

const SHOPS := {
	"store": {
		"title": "General Store", "keeper": "Mara", "look": "mara",
		"map": "store", "pos": Vector2(280, 176),
		"greeting": "Tools, potions, a bit of everything. And I'll buy what you gather.",
		"sells": {"shovel": 25, "axe": 30, "pickaxe": 35, "potion_health": 18, "potion_mana": 18},
		"buys": {"wood": 2, "stone": 2, "iron_ore": 6, "moonpetal": 4},
		"crafts": [],
	},
	"forge": {
		"title": "The Forge", "keeper": "Bram", "look": "bram",
		"map": "blacksmith", "pos": Vector2(392, 236),
		"greeting": "Bring me ore and wood and I'll make you a proper tool.",
		"sells": {"pickaxe": 32, "axe": 28, "shovel": 22},
		"buys": {"iron_ore": 7, "stone": 2},
		"crafts": ["shovel", "axe", "pickaxe"],
	},
	"apothecary": {
		"title": "Apothecary", "keeper": "Hazel", "look": "hazel",
		"map": "apothecary", "pos": Vector2(260, 164),
		"greeting": "Moonpetals and a little ground shell make the best draughts.",
		"sells": {"potion_health": 16, "potion_mana": 16},
		"buys": {"moonpetal": 5},
		"crafts": ["potion_health", "potion_mana"],
	},
	"runes": {
		"title": "Guild Rune Scribe", "keeper": "Orrin", "look": "orrin",
		"map": "guildhall", "pos": Vector2(350, 276),
		"greeting": "Runes are not sold, traveller. They are earned... or scribed.",
		"sells": {},
		"buys": {"pearl": 45},
		"crafts": ["rune_frost", "rune_storm", "rune_burst"],
	},
	"shells": {
		"title": "Marina's Shells", "keeper": "Marina", "look": "marina",
		"map": "overworld", "pos": Vector2.ZERO,
		"greeting": "Dig along the beaches! I pay well for shells, and better for pearls.",
		"sells": {"shovel": 25},
		"buys": {"shell_cockle": 3, "shell_spiral": 7, "shell_conch": 14, "pearl": 40},
		"crafts": [],
	},
}

## Recipes: what you get, what it costs. "silver" is the shopkeeper's fee.
const RECIPES := {
	"shovel":        {"item": "shovel",        "count": 1, "needs": {"iron_ore": 2, "wood": 2}, "silver": 4},
	"axe":           {"item": "axe",           "count": 1, "needs": {"iron_ore": 2, "wood": 3}, "silver": 5},
	"pickaxe":       {"item": "pickaxe",       "count": 1, "needs": {"iron_ore": 3, "wood": 2}, "silver": 6},
	"potion_health": {"item": "potion_health", "count": 2, "needs": {"moonpetal": 2, "shell_cockle": 1}, "silver": 2},
	"potion_mana":   {"item": "potion_mana",   "count": 2, "needs": {"moonpetal": 3}, "silver": 2},
	"rune_frost":    {"item": "rune_frost",    "count": 1, "needs": {"moonpetal": 6, "iron_ore": 4, "shell_spiral": 2}, "silver": 30},
	"rune_storm":    {"item": "rune_storm",    "count": 1, "needs": {"moonpetal": 6, "iron_ore": 6, "pearl": 1}, "silver": 40},
	"rune_burst":    {"item": "rune_burst",    "count": 1, "needs": {"stone": 10, "moonpetal": 5, "shell_conch": 1}, "silver": 30},
}

const Maps := preload("res://maps.gd")


## Where a shopkeeper stands.
static func position(shop_id: String) -> Vector2:
	var shop: Dictionary = SHOPS[shop_id]
	if shop.map == "overworld":
		var npcs: Dictionary = Maps.island().get("npcs", {})
		return npcs.get(shop_id, Vector2(-99999, -99999))
	return shop.pos


## Shop ids on a map (by its template, e.g. "store").
static func on_map(template: String) -> Array:
	var ids := []
	for id in SHOPS:
		if SHOPS[id].map == template:
			ids.append(id)
	return ids
