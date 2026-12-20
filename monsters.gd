extends RefCounted
## Monster types. Which zone each lives in is set in maps.gd.
##   aggro      = how close you get before it notices you
##   loot_chance = chance it drops loot from its zone's loot table

const TYPES := {
	"slime":  {"name": "Slime",       "hp": 30,  "damage": 6,  "speed": 55,  "aggro": 140,
		"xp": 12, "size": 10, "loot_chance": 0.5, "color": Color(0.45, 0.85, 0.4),
		"sheet": "res://art/monsters/slime.png", "feet": true, "rows": 5},
	"wolf":   {"name": "Gray Wolf",   "hp": 70,  "damage": 11, "speed": 105, "aggro": 200,
		"xp": 35, "size": 12, "loot_chance": 0.6, "color": Color(0.58, 0.58, 0.62),
		"sheet": "res://art/monsters/wolf.png", "feet": true, "rows": 6, "reach": 48.0},
	"wraith": {"name": "Ruin Wraith", "hp": 130, "damage": 18, "speed": 80,  "aggro": 220,
		"xp": 80, "size": 14, "loot_chance": 0.8, "color": Color(0.62, 0.52, 0.92),
		"sheet": "res://art/monsters/wraith.png", "floats": true},
}

const ATTACK_COOLDOWN_MS := 1200
const LEASH := 450.0          # how far from home a monster will chase you
const RESPAWN_MS := 12000
