# Goblin-Sword-Switch-Archipelago

An AP implementation for Goblin Sword on the Switch, made utilizing Claude AI

An [Archipelago](https://archipelago.gg) world for the Switch version of Goblin Sword, played in Ryujinx, with a client, a
game mod and a PopTracker pack.

**Version 1.0.0.** A seed has been played from start to finish. Please report any problems as issues.

## Downloads

Get these from the [Releases page](https://github.com/SeraphinEveles/Goblin-Sword-Switch-Archipelago/releases):

| File | What it is |
|---|---|
| `goblin_sword.apworld` | The Archipelago world, the client and the mod installer |
| `Goblin.Sword.yaml` | Options template |
| `goblin-sword-poptracker.zip` | PopTracker pack with a map of every stage and auto-tracking |

The [documentation](DOCUMENTATION.md) has the full details. This page is the short version.

## What gets shuffled

- **Up to 495 checks:** 2 chests and 3 crystals in each of the 89 stages, all 13 bosses, a check per world for its crystals,
  and the 31 things the shop sells.
- **Items:** the worlds themselves, each world's bonus stage, weapons, armor, relics, souvenirs, life potions and coins.

## Options

| Option | Default | What it does |
|---|---|---|
| `goal` | `all_worlds` | Beat the last boss of World 3, 4, 5 or 6, or beat all 13 bosses. Worlds after your goal's world are left out |
| `crystal_checks` | `each` | Every crystal is a check, or one check for all 3 crystals of a stage (`per_stage`) |
| `shop_checks` | `true` | Shop purchases are checks, and the shop's goods go into the item pool |
| `coin_multiplier` | `5` | How many times its value each coin is worth, 1 to 20 |

## Setup

You need your own copy of Goblin Sword for Switch, updated to 1.2.0, running in Ryujinx on Windows, and Archipelago. The
template asks for 0.6.8.

1. Double-click `goblin_sword.apworld`, or put it in Archipelago's `custom_worlds` folder, then restart the Launcher.
2. In Ryujinx, right-click the game and use **Extract Data > RomFS**.
3. In Ryujinx, turn on **Options > Settings > Network > Enable Guest Internet Access**.
4. Open **Goblin Sword Client** from the Launcher and type `/install`. Pick the `game.win` you extracted.
5. Edit the yaml, set your name, and generate a seed as usual.
6. Connect the client to your room, then start the game. The title screen says READY with your slot name.

Your extracted file is never changed, and each seed has its own save. `/uninstall` brings the normal game and save back.

## PopTracker

1. Put `goblin-sword-poptracker.zip` in PopTracker's `packs` folder. Do not unzip it.
2. Load **Goblin Sword Archipelago**, click **AP**, and enter your room address and slot name.

The map follows you from stage to stage. The maps show hidden passages, which is a spoiler if you want to find them yourself.
It needs PopTracker 0.26.2 or newer.

## Building

`python tools/build.py` packs everything into `dist/`. The world's source is in `worlds/goblin_sword` and the tracker's is in
`poptracker`. The stage maps are drawn by the scripts in `tools/maps`, which need Pillow and the `GAME_WIN` environment variable
set to your extracted `game.win`: run `draw_stages.py`, then `make_pack.py`.

PopTracker reads `tracker/versions.json` to offer updates. When you release a new tracker, add its version, download link and
SHA-256 there.

## Credits

Goblin Sword is by Gelato Games. The map and icon art in the PopTracker pack comes from the game and belongs to its owners. This
is an unofficial fan project, and you need your own copy of the game to play. The apworld contains no game files.

## License

The code is under the [MIT License](LICENSE). The game art in the PopTracker pack is not covered by it.
