# Project Rune (working title)

A top-down online fantasy game. Join a server, take town jobs, fight monsters and other players with rune spells, level up, and push further out into more dangerous zones.

Built for **Godot 4.3 or newer** (the free, standard version, not .NET).

## Controls

| Key | Does |
|---|---|
| WASD / arrows | Move |
| E | Use / enter (doors, Job Board, job crates) |
| 1 / 2 / 3 | Pick your element rune: Fire, Frost, Storm |
| Left click | Cast a **Bolt** toward the mouse |
| Right click | Cast a **Burst** around you |
| I or Tab | Open/close your inventory |
| F2 | Brightness: Dim / Normal / Bright |
| M | Map of the island |
| Enter | Chat (Enter again to send) |

## Accounts and saving

Players log in with an account name and password. Tick **Create a new account** the first time. The server saves each account's level, XP, items, silver, character choice and where you logged out (if you were outside), every 30 seconds and whenever someone leaves. Log back in and you pick up where you left off.

**Set up your own account:**
1. Open `network.gd` and find `ADMINS` and `SKIN_OWNERS` near the top.
2. They're set to `Koletti` (names aren't case-sensitive). Add more names in the brackets to share. Save.
3. Run the game, tick **Create a new account**, and sign up with that name.

Admins can use `/xp 500` in chat. Only the accounts in `SKIN_OWNERS` can play as the plague doctor; anyone else who picks it plays as the mage.

**Where the accounts live:** on the machine running the server, in `accounts.json` (plus `accounts.backup.json`). On Windows: `%APPDATA%\Godot\app_userdata\Project Rune (working title)\`. Passwords are stored salted and hashed, never as plain text. To wipe all accounts while testing, delete those two files.

**Before a public launch:** connections aren't encrypted yet, so passwords travel over the network as plain text. That's fine for testing with friends (don't reuse a real password), but encryption has to be added before strangers play.

## Your character

Pick your character on the join screen: the mage in one of 8 robe colors, or the plague doctor (locked to the accounts in `SKIN_OWNERS`).

Characters walk in **8 directions**. Turning rotates smoothly through the in-between directions, and walk frames follow the distance walked, so steps match your speed. Your own character moves instantly on your screen: the server still decides, and the game quietly corrects you if it disagrees.

**Character sheets** (`art/plague_doctor.png`, `art/player_base.png` + `art/player_robe.png`): each row is a direction, each column a walk frame.
- 8 rows: down, down-left, left, up-left, up, up-right, right, down-right
- 4 rows: down, left, right, up (diagonals use the side rows)
- Any number of walk frames per row. The game reads the rows and frames from the image size.
- Plague doctor frames are 56x80, drawn at half size so they stay sharp. Mage frames are 16x24.

The camera is zoomed in 2x (`CAMERA_ZOOM` in `world.gd`).

## Map art

Everything is drawn at 2 pixels per world unit.

| File | What it is |
|---|---|
| `maps/island.json` | The island: every 16x16 cell's ground and zone, plus where every building, tree and object stands, the doors, job stops and spawn point. Zone names, levels, PvP and monster counts are in here too. |
| `art/tiles.png` | Ground textures. The top 1024x1024 is a 4x4 grid of seamless 256px textures (deep water, shallow water, sand, grass / forest floor, dirt, cobble, plaza / wheat, tilled soil, vegetables, cliff rock / mountain, castle flagstone, bridge planks, interior floor). Each 16-unit cell shows the matching 32px piece, so textures flow across the ground. Below that: the soft edges of grass, forest, sand and shallow water, the interior walls, and (to the right) the worn yard ground around buildings. |
| `art/objects/*.png` | Trees, bushes, rocks, boulders, mountain peaks, ruins, the fountain, well, job board, lamps, barrels, crates, scarecrows, the ship, plus the things around houses: hedges, flower beds and pots, picket fences, woodpiles, hay bales, benches, tables, a cart, and each building's soft shadow (`shadow_*.png`). The bottom of each image is where it stands. |
| `art/buildings/*.png` | Tavern, Homestead, Blacksmith, Market and three house styles (the stone one doubles as the Guildhall), each exactly twice its footprint. |
| `art/minimap.png` | The map you see when you press M. |

Redraw any image at the same size and the game uses your version. The `tools/` folder has the Python scripts that traced the picture and generated the starter art: `trace_island.py` and `trace_island2.py` turn the picture into ground and zones, and `build_island.py` designs the city, roads, harbor, village and ruins and writes `island.json`. `make_ground.py` and `make_buildings2.py` draw the current ground and buildings. Rerun them to change the layout.


### World scale
Outdoors, every building, tree and prop is drawn at **2x** (`OUTDOOR_SCALE` in `world.gd`) so the world is in proportion with the characters. Furniture inside buildings stays at 1x. Collision sizes in `maps.gd` (`OBJECTS`) are already doubled to match. If you change the scale, change both.




## Your character: stats page and wardrobe

- **Stats page**: tap your own character (touch), click on yourself, press **C**, or tap **Me** on touch. It shows your character walking in place (use the < > arrows to turn them), your level and XP, health, mana, silver, where you are, your PvP status, and lifetime stats: monsters and players defeated, deaths, jobs, shells dug up, things gathered, items crafted, time played.
- **Wardrobe**: press **Change Look** on the stats page. Pick any character and a name colour, then **Save Look**. Everyone nearby sees the change straight away, and it's saved on your account. You can't change mid-fight.
- **Characters** live in `skins.gd`. Only add new ones to the end of the list, because the number is what accounts save. The Plague Doctor is exclusive (see `SKIN_OWNERS` in `network.gd`).
- **Adding a character**: get an 8-row x 4-column sheet with a see-through background (rows 1-4 facing you, row 5 walking left, row 6 walking up-left, rows 7-8 facing away). Run `python3 tools/cut_sheets.py sheet.png art/characters/name.png`, then add a line to `skins.gd`.
- New accounts pick a starting character when they tick "Create a new account"; after that, the wardrobe is where you change it.

## Town buildings (your art)
`art/buildings/tailor.png`, `bakery.png`, `town_gable.png`, `town_tall.png`, `town_narrow.png`. They are scaled up 1.6x and given the same camera tilt as the other buildings. The Tailor and the Bakery face the plaza; the three town houses are mixed into Lanternhold's streets.

## Shops, gathering, digging and crafting

**Shopkeepers** (walk up and press **E**, or tap **E**):

| Who | Where | Sells | Buys | Crafts |
|---|---|---|---|---|
| Mara | General Store | Shovel, Axe, Pickaxe, potions | Wood, Stone, Iron Ore, Moonpetal | — |
| Bram | The Forge | Tools (a bit cheaper) | Iron Ore, Stone | Shovel, Axe, Pickaxe |
| Hazel | Apothecary | Healing Draught, Mana Tonic | Moonpetal | Both potions |
| Orrin | Guildhall | — | Pearls | Frost, Storm and Burst runes |
| Marina | Shell stall at the harbor beach | Shovel | All shells and pearls | — |

Prices and recipes live in `shops.gd`; items live in `items.gd`. Change a number there and the shop screen and the server both follow.

**Gathering**: stand next to something and press E.
- Trees → Wood (needs an **Axe**)
- Rocks and old ruin pillars → Stone, sometimes Iron Ore (needs a **Pickaxe**)
- Wildflowers → Moonpetal (bare hands)

A spot rests for a while after you take from it.

**Digging**: with a **Shovel**, press E anywhere on beach sand. You'll find Cockle Shells (common), Spiral Shells, Conches, and the odd Pearl, or just sand. The harbor now has a beach right by Marina's stall.

**Potions**: **4** drinks a Healing Draught, **5** a Mana Tonic (or the **Heal** button on touch). Four-second cooldown.

**Dying**: you keep runes, tools, potions and silver. You drop half your resources (including shells) in a sack where you fell.

**Art**: shopkeepers are in `art/npcs/` (two frames each, for a slow idle breath), made by `tools/make_npcs.py`. The stall is made by `tools/make_shell_stall.py`.

## Playing on your phone (iPhone)

The game builds itself into a web version that runs in Safari, so you can play on an iPhone with nothing installed.

**One-time setup**
1. Push the project to GitHub (the `.github/workflows/web.yml` file does the building).
2. On github.com open your repo → **Settings → Pages** → under *Source* pick **GitHub Actions**. (Free GitHub accounts can only use Pages on a **public** repo.)
3. Open the **Actions** tab and wait for "Web build" to go green (a few minutes).
4. On your iPhone open `https://<your-github-name>.github.io/<repo-name>/` in Safari → Share → **Add to Home Screen**. It now opens full-screen like an app.

Every push after that rebuilds the web version automatically.

**In the web version**
- Tap **Play solo**. It's the full game with no server needed; your account and progress save in Safari on that phone.
- Joining an online server isn't in the web version yet. That needs the server switched to a connection browsers can use (WebSockets) and set up for HTTPS.
- Touch controls turn on by themselves. Drag on the left half to walk. **Bolt**/**Burst** cast and aim at the nearest enemy, or the way you're walking. **E** uses doors and the job board, the rune button switches element, and **Bag / Map / Chat / Light** sit along the top. On a PC, F3 toggles them, or tick *Touch controls* at login.

## The world

The world is a big island, traced from the island picture: about 2-3 minutes to walk across. Press **M** for the map.

| Zone | Where | Level | PvP | What's there |
|---|---|---|---|---|
| Lanternhold | The city in the middle, inside the river ring | 1 | No (safe, spells sealed) | Fountain plaza, Tavern, Homestead, Blacksmith, Guildhall, Market, Job Board, hundreds of houses |
| The Harbor | South-east coast | 1 | No (safe) | Piers, a ship, houses |
| Westvale | The west, around the village | 1 | No | Slimes, common resources |
| The Farmlands | South of the city | 1 | No | Slimes, crop fields |
| Northwood | The northern forests and rivers, and the east fields | 5 | Yes | Wolves, better loot, some runes |
| The Ruins | The walled castle in the north-east | 10 | Yes | Wraiths, the best rune drops |
| The Highlands | The mountains along the north edge | 10 | Yes | Wraiths |

Water, cliffs and mountains are solid; roads cross the rivers on wooden bridges. **Buildings are their own maps** (see Buildings you can enter). Everyone shares the same room, except your house, which is private to you.

The island loads in pieces around you as you walk, and the server only sends each player what's near them, so the size doesn't slow anything down.


### Location art at a glance
- **Lanternhold**: plaza with fountain, flowerbeds, benches, shade trees; tavern, homestead, forge, markets. The **Guildhall** (blue slate roof, banners), **Apothecary** (green roof, bottles in the windows) and **General Store** (striped awnings, sacks) each have their own front.
- **Beaches**: sand along the whole sea coast with driftwood, seaweed, beach grass, starfish and tide pools.
- **The Harbor**: a big sandy beach either side of the docks, Marina's shell stall, rowboats pulled up on the sand, nets drying, stacked cargo. The **Salt & Lantern** inn has a teal roof and lanterns.
- **Westvale**: village lanes, well, picket fences; the **Westvale Farmhouse** is a red barn-front.
- **The Farmlands**: every field is planted (cabbage, carrot and pumpkin rows, corn, sunflowers, or wheat with stooks) and fenced with a gap for a gate. Two red barns and a windmill stand by the fields.
- **Northwood**: thick dark forest with fallen logs, stumps and mushrooms.
- **The Ruins**: a walled castle. Stone paths run from each gate to the ruined keep in its paved court. There are four fallen halls with colonnades, an old graveyard, broken gate arches and overgrown patches.
- **The Highlands**: snowy peaks, a river, pine forest.

Scenery is placed by `tools/build_island.py`; new pieces are drawn by `tools/make_props2.py` and `tools/make_special_buildings.py`.

## Buildings you can enter

Walk up to the door and press E. Rooms are lit by fires, candles, wall sconces and daylight from the windows, and you carry a soft lantern glow that moves with you. Press **F2** to switch the brightness between Dim, Normal and Bright (saved on your computer).

| Building | Where | Room |
|---|---|---|
| The Rusty Tankard | North of the fountain | Big tavern: bar with stools and bottle shelves, fireplace, candle-lit tables |
| Your house (Homestead) | North-east of the fountain | Your own private room: bed, fireplace, bookshelf, dining table |
| The Forge | West of the fountain (anvil sign) | Blacksmith: roaring forge, anvil, weapon rack, workbench |
| The Guildhall | East of the fountain (banner sign) | Long meeting table, banners, bookshelves, fireplace |
| The Apothecary | Near the plaza (potion sign) | Potion shelves, hanging herbs, a bubbling green cauldron |
| General Store | Near the plaza (sack sign) | Goods shelves, counter, sacks and barrels |
| The Salt & Lantern | The harbor (mug sign) | Harbor inn: nets and a ship's wheel on the wall, bar, fireplace |
| Westvale Farmhouse | Westvale village (wheat sign) | Stove, dining table, bed, sacks of grain |

Rooms live in `maps/interiors.json` (furniture positions, lights, how dim it is) with art in `art/interiors/` (each room's floor and walls) and `art/furniture/`. `tools/make_interiors.py` builds them; change the furniture list or lights there and rerun it.

## Levels and PvP

You earn XP from killing monsters, picking up loot, finishing town jobs, and PvP kills. Each level gives +10 max health and a full heal.

- **Newbie shield:** under level 5 you can't attack players or be attacked by them, anywhere.
- **Zone locks:** you can't walk into a zone until you reach its level.
- **Combat tag:** after PvP damage you're tagged for 8 seconds. Running out of a PvP zone won't protect you until it wears off.

## Jobs and money

Press E at the **Job Board** (by the fountain in Lanternhold) to take a courier job: pick up a crate at one place in town and deliver it to another. A pulsing ring shows where to go. Each job pays 6 Silver and a little XP.

## Items

You start with a Fire Rune and a Bolt Rune. Other runes have to be found as loot or dropped by monsters. When you die you keep your runes and silver, but drop half your resources in a sack anyone can grab.

## Testing shortcut

Admins (see `ADMINS` in `network.gd`) can type `/xp 500` in chat to give themselves XP, so you can test the Wilds and the Ruins without grinding. **Before you release the game**, set `DEV_COMMANDS := false` in `network.gd`.

## Files

| File | What it does |
|---|---|
| `maps.gd` | Loads the island, defines the interiors, and works out zones, ground and where you can walk. |
| `monsters.gd` | Monster types: health, damage, speed, XP, drop chance. |
| `items.gd` | Every item, starting items, and each zone's loot table. |
| `runes.gd` | Spell numbers: damage, mana, cooldowns. |
| `network.gd` | Networking and all the server's game rules. |
| `world.gd` | Draws the maps, effects and HUD, and handles your controls. |
| `player.gd` / `monster.gd` | How a player or monster looks on screen. |
| `art/` | Character sheets, ground tiles, objects and buildings (see Map art). |
| `main.gd` | The join menu. Starts a dedicated server when launched headless. |

Most balancing is done by changing numbers in `maps/island.json` (zones), `monsters.gd`, `items.gd` and `runes.gd`. You shouldn't need to touch `network.gd` for that.

## Test it on one computer

1. Open the project in Godot.
2. **Debug → Customize Run Instances…**: enable multiple instances, set the count to **2**.
3. Click ▶ (top right). One window: **Host & play**. The other: **Join server** (address `127.0.0.1`).

## Run a dedicated server (no window)

```
godot --headless --path /path/to/this/folder
```

It listens on **UDP port 7777**.

## Next steps

1. Trading between players, and shops at the Market and Blacksmith
2. Crafting with resources
3. Monster sprites and furniture art for the interiors
4. Touch controls for mobile
