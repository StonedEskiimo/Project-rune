# Project Rune (working title)

A top-down online fantasy game. Right now: join a server, walk around a village street, chat, and fight with rune spells.

Built for **Godot 4.3 or newer** (the free, standard version, not .NET).

## Controls

| Key | Does |
|---|---|
| WASD / arrows | Move |
| 1 / 2 / 3 | Pick your element rune: Fire, Frost, Storm |
| Left click | Cast a **Bolt** toward the mouse |
| Right click | Cast a **Burst** around you |
| Enter | Chat (Enter again to send) |

**The runes:** Fire hits hardest. Frost slows whoever it hits. Storm bolts fly fastest. Any element works with either shape, so there are 6 spells from 5 runes. Bolts cost less mana; Bursts cost more and have a longer cooldown. Die and you respawn in 3 seconds.

## Files

| File | What it does |
|---|---|
| `runes.gd` | All the rune numbers. Tweak damage, mana, cooldowns here, or add a new rune. |
| `network.gd` | Networking and the server's game rules (movement, walls, spells, damage, respawn). |
| `main.gd` | The join menu. Starts a dedicated server when launched headless. |
| `world.gd` | The map, your controls, spell effects, health/mana bars and chat. |
| `player.gd` | One player on screen: robe, hood, health bar, name and chat bubble. |

## Test it on one computer

1. Open Godot, click **Import**, and pick this folder's `project.godot`.
2. In the top menu: **Debug → Customize Run Instances…** Tick **Enable Multiple Instances** and set the count to **2**.
3. Press **F5**. Two game windows open.
4. Window 1: type a name, click **Host & play**.
5. Window 2: a different name, leave the address as `127.0.0.1`, click **Join server**.
6. Throw fireballs at yourself.

## Run a dedicated server (no window)

```
godot --headless --path /path/to/this/folder
```

It listens on **UDP port 7777**.

## How it works

The server is in charge of everything. Your client only asks: "I'm holding right", "I cast a fire bolt this way". The server checks that you're alive, off cooldown and have the mana, then moves the bolt itself and decides who it hits. Your screen only shows what the server reports, so nobody can hack their own damage.

## Next steps

1. Real art: a tileset and a player sprite sheet with walk animations
2. Inventory, with runes as items you own (not unlocked for free)
3. Resources and crafting materials for the wider economy
4. Accounts and saving
5. Touch controls for mobile
