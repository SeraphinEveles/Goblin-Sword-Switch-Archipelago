# Goblin Sword Setup Guide

## What you need

- Your own copy of Goblin Sword for Switch, updated to 1.2.0, running in Ryujinx.
- Archipelago 0.6.7 or newer.

## Installing

1. In Ryujinx, right-click the game and use Extract Data > RomFS.
2. In Ryujinx, turn on Options > Settings > Network > Enable Guest Internet Access. The game and the client talk over a local connection, which Ryujinx only allows with this on.
3. Open the Goblin Sword Client from the Archipelago Launcher and type `/install`. The first time, it asks for the `game.win` you extracted. That file is never changed.

Use `/install` again after every update of the apworld. `/uninstall` removes the mod.

## Playing

1. Open the client and connect to your room.
2. Start the game. On the title screen it says READY with your slot name, and Start works from then on.

Each seed has its own save. Your normal save is left alone, and is back when you use `/uninstall`.

Commands: `/note text` shows a message in the game, `/coins number` changes the coin multiplier until the next start, `/game` shows where the game is.

## Tracker

`goblin-sword-poptracker.zip` from the project's releases page goes into PopTracker's `packs` folder. It has a map of every stage and follows you from stage to stage.
