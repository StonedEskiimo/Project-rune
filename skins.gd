extends RefCounted
## Every character you can play as, and the colours your name can be.
##
## The position in LIST is what's saved on your account, so only ever ADD new
## characters to the END of the list (never reorder or remove), or old accounts
## will change character.
##
## A character is a sheet of 4 walk frames x 8 directions, 56x80 per frame
## (down, down-left, left, up-left, up, up-right, right, down-right). To add one,
## drop the sheet in art/characters/ and add a line at the bottom.
## (tools/cut_sheets.py turns an 8-row AI sheet into this format.)
##
## "hidden" characters still work for accounts that have them but aren't offered.
## Exclusive characters are set in network.gd (SKIN_OWNERS).

const SHEET_FRAME := Vector2i(34, 48)
const HD_FRAME := Vector2i(68, 96)     # double-size sheets ("hd": true), drawn at half size

const LIST := [
	# 0-7: the original little mages (kept so old accounts still load)
	{"name": "Blue Mage", "mage": Color("3f6fd1"), "hidden": true},
	{"name": "Red Mage", "mage": Color("c0392b"), "hidden": true},
	{"name": "Green Mage", "mage": Color("2e8b57"), "hidden": true},
	{"name": "Violet Mage", "mage": Color("8e44ad"), "hidden": true},
	{"name": "Gold Mage", "mage": Color("d4a017"), "hidden": true},
	{"name": "Grey Mage", "mage": Color("444444"), "hidden": true},
	{"name": "White Mage", "mage": Color("eeeeee"), "hidden": true},
	{"name": "Ember Mage", "mage": Color("d2702b"), "hidden": true},
	# 8: exclusive
	{"name": "Plague Doctor", "sheet": "res://art/plague_doctor_hd.png", "hd": true},
	# 9+: everyone
	{"name": "Mystic", "sheet": "res://art/characters/mystic.png"},
	{"name": "Ranger", "sheet": "res://art/characters/ranger.png"},
	{"name": "Man-at-Arms", "sheet": "res://art/characters/man_at_arms.png"},
	{"name": "Deckhand", "sheet": "res://art/characters/deckhand.png"},
	{"name": "Silver Sage", "sheet": "res://art/characters/silver_sage.png"},
	{"name": "Wanderer", "sheet": "res://art/characters/wanderer.png"},
	{"name": "Pilgrim", "sheet": "res://art/characters/pilgrim.png"},
	{"name": "Smith", "sheet": "res://art/characters/smith.png"},
	{"name": "Farmhand", "sheet": "res://art/characters/farmhand.png"},
	{"name": "Traveller", "sheet": "res://art/characters/traveller.png"},
	{"name": "Squire", "sheet": "res://art/characters/squire.png"},
	# 20: exclusive (see SKIN_OWNERS in network.gd)
	{"name": "Scarlet", "sheet": "res://art/characters/scarlet.png"},
]

const DEFAULT := 14        # Wanderer: what new accounts start as
const DOCTOR := 8

## Colours your name can be shown in (index saved on your account).
const NAME_COLORS := [
	Color(1, 1, 1), Color("ffd36b"), Color("8fd3ff"), Color("9cf09a"),
	Color("ff9aa8"), Color("c9a2ff"), Color("ffad66"), Color("c8ccd4"),
]
const NAME_COLOR_NAMES := ["White", "Gold", "Sky", "Mint", "Rose", "Violet", "Ember", "Silver"]

const MAGE_BASE := "res://art/player_base.png"
const MAGE_ROBE := "res://art/player_robe.png"


static func count() -> int:
	return LIST.size()


static func valid(id: int) -> bool:
	return id >= 0 and id < LIST.size()


static func is_sheet(id: int) -> bool:
	return valid(id) and LIST[id].has("sheet")


## Ids offered in the character pickers, in list order.
static func offered() -> Array:
	var ids := []
	for i in LIST.size():
		if not LIST[i].get("hidden", false):
			ids.append(i)
	return ids


## One still frame (facing the camera) for buttons and icons.
static func icon(id: int) -> Texture2D:
	if not is_sheet(id):
		return load(MAGE_ROBE)
	var t := AtlasTexture.new()
	t.atlas = load(LIST[id].sheet)
	t.region = Rect2(Vector2.ZERO, frame_size(id))
	return t


## Frame size of a skin's sheet (double for "hd" sheets).
static func frame_size(id: int) -> Vector2i:
	if valid(id) and LIST[id].get("hd", false):
		return HD_FRAME
	return SHEET_FRAME


static func is_hd(id: int) -> bool:
	return valid(id) and LIST[id].get("hd", false)


static func name_color(i: int) -> Color:
	return NAME_COLORS[clampi(i, 0, NAME_COLORS.size() - 1)]
