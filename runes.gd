extends RefCounted
## Rune data. A spell = one ELEMENT rune + one SHAPE rune.
##   Element decides WHAT it does (damage, slow, speed).
##   Shape decides HOW it's delivered (a flying bolt, a burst around you).
## Add a new element or shape here and every combination works automatically.
## Later these become items players find, trade and sell.

const ELEMENTS := {
	"fire":  {"name": "Fire",  "color": Color(1.0, 0.48, 0.18), "damage": 1.3, "speed": 1.0, "slow": 0.0},
	"frost": {"name": "Frost", "color": Color(0.5, 0.84, 1.0),  "damage": 0.8, "speed": 0.9, "slow": 2.0},
	"storm": {"name": "Storm", "color": Color(0.85, 0.65, 1.0), "damage": 1.0, "speed": 1.6, "slow": 0.0},
}

const SHAPES := {
	"bolt":  {"name": "Bolt",  "damage": 18.0, "mana": 15.0, "cooldown": 0.45, "speed": 360.0, "range": 440.0},
	"burst": {"name": "Burst", "damage": 14.0, "mana": 30.0, "cooldown": 1.5,  "radius": 80.0},
}

const ELEMENT_ORDER := ["fire", "frost", "storm"]
