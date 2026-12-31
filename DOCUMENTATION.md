# Goblin Sword for Archipelago: Documentation

Version 1.0.0

## Contents

- [Installing](#installing)
- [Playing](#playing)
- [Options](#options)
- [Checks](#checks)
- [Items](#items)
- [Logic](#logic)
- [The shop](#the-shop)
- [PopTracker](#poptracker)
- [Troubleshooting](#troubleshooting)

## Installing

You need your own copy of Goblin Sword for Switch, updated to 1.2.0, running in Ryujinx on Windows. The options template asks for
Archipelago 0.6.8.

1. Double-click `goblin_sword.apworld`, or put it in Archipelago's `custom_worlds` folder. Restart the Launcher.
2. In Ryujinx, right-click the game and use **Extract Data > RomFS**.
3. In Ryujinx, turn on **Options > Settings > Network > Enable Guest Internet Access**. The game and the client talk over a local
   connection, which Ryujinx only allows with this on.
4. Close the game. Open **Goblin Sword Client** from the Launcher and type `/install`. The first time, it asks for the `game.win`
   you extracted. That file is only read. The changed copy goes into Ryujinx's mods folder.

Finish any seed you are playing before you update the apworld. Use `/install` again after an update.

## Playing

1. Open the client and connect to your room.
2. Start the game. The title screen says READY with your slot name, and Start works from then on.

Each seed has its own save. Your normal save is left alone, and is back after `/uninstall`.

| Command | What it does |
|---|---|
| `/install` | Installs the mod |
| `/uninstall` | Removes it |
| `/game` | Shows where the game is and how many coins you have |
| `/coins number` | Changes the coin multiplier, 1 to 20, until the next start |
| `/note text` | Shows a message in the game |

## Options

| Option | Default | Choices |
|---|---|---|
| `goal` | `all_worlds` | `world_3`: the Dark Wizard. `world_4`: Behemoth. `world_5`: the High Priest. `world_6`: the Giant Snake. `all_worlds`: all 13 bosses |
| `crystal_checks` | `each` | `each`: 3 checks per stage. `per_stage`: one check for all 3 |
| `shop_checks` | `true` | Shop purchases are checks |
| `coin_multiplier` | `5` | 1 to 20. The whole shop costs 28,600 coins, and the stages hold about 6,000 at their normal value |

Worlds after your goal's world are left out of the seed.

## Checks

| Kind | How many | Notes |
|---|---|---|
| Chests | 2 per stage | Chest 1 is the one nearest the top left of the stage |
| Crystals | 3 per stage, or 1 | Numbered from left to right |
| Bosses | 13 | 2 per world, 3 in World 6 |
| Crystals Complete | 1 per world | Counts where the game would open the bonus stage. In World 6 it takes all 9 stages |
| Shop | 31 | Optional |

Chests and crystals count as soon as you take them, and stay taken when you die or leave.

With all worlds in the seed there are 495 checks by default, and 286 at the fewest. The `world_3` goal has between 153 and 280.

## Items

- **Progressive World:** opens the next world. You start with World 1.
- **World N Bonus Stage:** opens stage 16 of that world. Collecting its crystals does not.
- **Life Potion:** every 4 add one to your health.
- **Weapons and relics:** they work as in the game.
- **Armor:** only changes how you look, so it counts as filler.
- **Souvenirs:** for your home, filler.
- **Coins:** 25, 50 or 100, filler.

## Logic

| World | Needs |
|---|---|
| 1 | Nothing |
| 2 | 1 Progressive World |
| 3 | 2 Progressive World, and a weapon with 2 or more attack |
| 4 | 3 Progressive World, 2 Life Potions, and a weapon with 2 or more attack |
| 5 | 4 Progressive World, 4 Life Potions, and a weapon with 3 attack |
| 6 | 5 Progressive World, 6 Life Potions, a weapon with 3 attack, the Morph Talisman and the Power Bracer |

- With `shop_checks` off, weapons are never expected, because the shop always sells one that is strong enough.
- Bonus stages also need their own item.
- The shop is always in logic, whatever the price.
- You can enter a world as soon as it is open. The rest only decides when logic expects you there.

Weapons with 3 attack: Excalibur, Dragonslayer, Midas Sword, Thunder Spear, Morning Star, Demon Blade, Chain Whip, Great Axe,
Stardust Blade, Trident, Venom Blade and Katar.

Weapons with 2 attack: Fire Sword, Rune Blade, Wave Sword, Cutlass, Soul Eater, Flamberge and Flame Wand.

## The shop

With shop checks on, each check shows what it holds and for whom. Buying it sends the check, not the usual goods.

- **A** equips gear you own, and buys a check whose usual goods you don't own.
- **Minus** buys the check, whether or not you own the usual goods.

## PopTracker

Put `goblin-sword-poptracker.zip` in PopTracker's `packs` folder without unzipping it. Load **Goblin Sword Archipelago**, click
**AP** and connect with your slot name. It needs PopTracker 0.26.2 or newer.

- **Colors:** green is in logic, yellow is open but tougher than logic expects, red is locked, gray is done.
- **Stage maps:** squares are chests, diamonds are crystals. Walls you can walk through are see-through, which is a spoiler.
- **Yellow outlines:** platforms that move, and their paths. One arrow is a one-way trip, two arrows go back and forth.
- **Red outlines:** moving hazards.
- **AUTO:** the map follows you from stage to stage. Click the icon to turn that off.

## Troubleshooting

- **The game says TURN ON GUEST INTERNET ACCESS:** turn it on under Options > Settings > Network in Ryujinx, then restart the game.
- **The game says CONNECT THE CLIENT TO A ROOM FIRST:** connect Goblin Sword Client to your room. The title screen then says READY.
- **You missed a moving platform:** some make a single trip and don't come back. Leave the stage and enter it again.
- **Something else:** open an issue with what the client window says, and the client's log from Archipelago's `logs` folder.
