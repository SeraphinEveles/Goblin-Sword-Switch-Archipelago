import asyncio
import hashlib
import json
import os
import shutil
import sys
import time
from pathlib import Path

import Utils
from CommonClient import ClientCommandProcessor, CommonContext, get_base_parser, gui_enabled, handle_url_arg, logger, \
    server_loop

from NetUtils import ClientStatus

from .data import (ARMOR, BOSSES, COINS, ITEM_IDS, LOCATION_IDS, POTION, PROGRESSIVE_WORLD, RELICS, SAVE_KINDS,
                   SOUVENIRS, WEAPONS, bonus_item, save_keys, shop_goods)
from .game.gmdata import PatchError
from .game.mod import PORT, PROTOCOL, patch_file

TITLE_ID = "010067c010f88000"
MOD_NAME = "Goblin Sword Archipelago"
TITLE_ROOM = 2
ALL_WORLDS = 7
SAVE_KEYS = save_keys()
ITEM_NAMES = {number: name for name, number in ITEM_IDS.items()}


def plain(text: str, length: int) -> str:
    """Text that the game can show and that does not break up a message: "|" and "~" have a meaning there."""
    text = "".join(c if " " <= c < "|" else "-" for c in text.upper())
    return text[:length].rstrip() or "-"


INTERNET_HELP = ("Ryujinx's guest internet access is off, and the game cannot talk to this client without it. "
                 "Turn it on in Ryujinx: Options > Settings > Network > Enable Guest Internet Access.")


def ryujinx_folder() -> Path:
    from . import GoblinSwordWorld
    base = str(GoblinSwordWorld.settings.ryujinx_folder)
    if not base:
        if sys.platform == "win32":
            base = os.path.join(os.environ["APPDATA"], "Ryujinx")
        else:
            base = os.path.expanduser("~/.config/Ryujinx")
    if not os.path.isdir(base):
        raise PatchError(f"No Ryujinx data folder at {base}. Set ryujinx_folder in host.yaml.")
    return Path(base)


def mod_folder() -> Path:
    return ryujinx_folder() / "mods" / "contents" / TITLE_ID / MOD_NAME


def guest_internet_off() -> bool:
    """Whether Ryujinx's own settings say so. The settings are only read."""
    try:
        config = json.loads((ryujinx_folder() / "Config.json").read_text("utf-8-sig"))
        return config.get("enable_internet_access") is False
    except (OSError, ValueError, PatchError):
        return False


def install() -> Path:
    from . import GoblinSwordWorld
    source = str(GoblinSwordWorld.settings.game_file)
    folder = mod_folder() / "romfs"
    folder.mkdir(parents=True, exist_ok=True)
    part = folder / "game.part"
    try:
        patch_file(source, part)
        os.replace(part, folder / "game.win")
    finally:
        part.unlink(missing_ok=True)
    return folder


class GoblinSwordCommands(ClientCommandProcessor):
    ctx: "GoblinSwordContext"

    def _cmd_install(self) -> None:
        """Install the mod into Ryujinx, from your extracted game.win. Close the game first."""
        try:
            self.output(f"Installed to {install()}. Start the game from Ryujinx.")
            if guest_internet_off():
                self.output(INTERNET_HELP)
        except (PatchError, OSError) as e:
            self.output(f"Could not install: {e}")

    def _cmd_uninstall(self) -> None:
        """Remove the mod from Ryujinx."""
        try:
            folder = mod_folder()
            if folder.is_dir():
                shutil.rmtree(folder)
                self.output("The mod is removed.")
            else:
                self.output("The mod is not installed.")
        except (PatchError, OSError) as e:
            self.output(f"Could not remove it: {e}")

    def _cmd_note(self, *words: str) -> None:
        """Show a message in the game."""
        self.ctx.note("ARCHIPELAGO", " ".join(words) or "HELLO FROM THE CLIENT")

    def _cmd_coins(self, times: str = "") -> None:
        """Set how many times its value a coin is worth, 1 to 20. Your yaml's value comes back with the next start."""
        if times.isdecimal() and 1 <= int(times) <= 20:
            self.ctx.to_game(f"M|{int(times)}")
        else:
            self.output("Give a number from 1 to 20.")

    def _cmd_game(self) -> None:
        """Show which stage the game is in and how many coins it has."""
        if self.ctx.game_connected:
            self.output("World {}, stage {}, {} coins.".format(*self.ctx.game_state))
        else:
            self.output("The game is not connected.")


class GoblinSwordContext(CommonContext):
    game = "Goblin Sword"
    items_handling = 0b111
    command_processor = GoblinSwordCommands

    def __init__(self, server_address: str | None = None, password: str | None = None) -> None:
        super().__init__(server_address, password)
        self.game_connected = False
        self.game_state: tuple[str, ...] = ("?", "?", "?")
        self.game_room = -1
        self.told_room = -1  # the room that trackers were told about
        self.last_seen = 0.0
        self.outbox: list[str] = []
        self.batch: tuple[int, list[str]] | None = None
        self.batch_number = int(time.time()) % 1_000_000
        self.slot_data: dict = {}
        self.session = ""  # the seed and slot that the game should be playing
        self.told: dict[str, str] = {}  # the save overrides the game has
        self.in_session = False
        self.asked_for_title = False
        self.found: set[int] = set()  # checks made in this session

    async def server_auth(self, password_requested: bool = False) -> None:
        if password_requested and not self.password:
            await super().server_auth(password_requested)
        await self.get_username()
        await self.send_connect()

    def on_package(self, cmd: str, args: dict) -> None:
        if cmd == "Connected":
            self.slot_data = args.get("slot_data") or {}
            self.found.clear()
            self.session = hashlib.sha1(f"{self.seed_name}/{self.slot}/{self.team}".encode()).hexdigest()[:12]
            self.asked_for_title = False
            self.told_room = -1
            shop = [LOCATION_IDS[f"Shop: {name}"] for _, name, _, _ in shop_goods()]
            if self.slot_data.get("shop_checks"):
                Utils.async_start(self.send_msgs([{"cmd": "LocationScouts", "locations": shop}]))
        elif cmd == "PrintJSON" and args.get("type") == "ItemSend" and self.in_session:
            self.show_item(args["item"], args["receiving"])

    def show_item(self, item, receiving: int) -> None:
        mine, sent = self.slot_concerns_self(receiving), self.slot_concerns_self(item.player)
        if not (mine or sent) or sum(m.startswith("N|") for m in self.outbox) >= 6:
            return
        name = self.item_names.lookup_in_slot(item.item, receiving)
        if mine and sent:
            self.note("FOUND", name)
        elif mine:
            self.note("FROM " + self.player_names[item.player], name)
        else:
            self.note("SENT TO " + self.player_names[receiving], name)

    # what the game should know -------------------------------------------
    def wanted(self) -> dict[str, str]:
        """Everything the player owns, as overrides of the game's save."""
        have: dict[str, int] = {}
        for item in self.items_received:
            name = ITEM_NAMES.get(item.item)
            if name:
                have[name] = have.get(name, 0) + 1
        worlds, potions = have.get(PROGRESSIVE_WORLD, 0), have.get(POTION, 0)
        shop = bool(self.slot_data.get("shop_checks"))
        out = {"K|showed_intro": "1", "K|energy_bars": str(potions // 4), "K|potions_drunk": str(potions % 4)}
        for w in range(2, 7):
            out[f"K|chapter{w}_unlocked"] = str(int(worlds >= w - 1))
        for w in range(1, 6):
            out[f"K|ap_bonus{w}"] = str(int(bonus_item(w) in have))
        for kind, table in zip(SAVE_KINDS, (WEAPONS, ARMOR, RELICS)):
            for name, entry in table.items():
                if shop or not entry[1]:
                    out[f"K|{kind}{entry[0]}_unlock"] = str(int(name in have))
        for name, key in SOUVENIRS.items():
            out[f"K|{key}_unlock"] = str(int(name in have))
        if shop:
            for kind, name, number, _ in shop_goods():
                info = self.locations_info.get(LOCATION_IDS[f"Shop: {name}"])
                what, who = "ITEM", "ARCHIPELAGO"
                if info:
                    what = self.item_names.lookup_in_slot(info.item, info.player)
                    who = "YOU" if self.slot_concerns_self(info.player) else self.player_names[info.player]
                out[f"L|shop_{kind - 1}_{number}"] = plain(what, 18)
                out[f"L|for_shop_{kind - 1}_{number}"] = plain(who, 16)
        coins = sum(COINS[name] * count for name, count in have.items() if name in COINS)
        out["B"] = str(coins)
        out["M"] = str(self.slot_data.get("coin_multiplier", 1))
        return out

    def tell_changes(self) -> None:
        for key, value in self.wanted().items():
            if self.told.get(key) != value:
                self.told[key] = value
                self.outbox.append(f"{key}|{value}")

    def start_session(self) -> None:
        self.told.clear()
        self.batch = None
        self.outbox = [f"C|{self.session}"]
        self.tell_changes()
        # The save may hold checks that were made while this client was closed.
        self.outbox += ["O|"] + [f"Q|{key}" for key, (_, name) in SAVE_KEYS.items()
                                 if LOCATION_IDS[name] in self.missing_locations] + ["E|"]
        logger.info("The game is ready. Press Start.")
        self.note("ARCHIPELAGO", "READY: " + (self.auth or ""))

    # messages --------------------------------------------------------------
    def to_game(self, text: str) -> None:
        if not self.game_connected:
            logger.info("The game is not connected.")
            return
        self.outbox.append(text)

    def note(self, title: str, text: str) -> None:
        self.to_game(f"N|{plain(title, 40)}|{plain(text, 40)}")

    def on_game_request(self, body: str) -> str:
        """The game's side of the conversation: its state, then its messages. Returns what to tell it."""
        first, *messages = body.split("~")
        name, *state = first.split("|")
        if name != "GOBLINSWORD" or not state:
            return ""
        self.last_seen = time.monotonic()
        if state[0] != str(PROTOCOL) or len(state) != 7:
            if not self.game_connected:
                logger.warning("The installed mod is from another version. Close the game and use /install.")
            self.game_connected = True
            return ""
        self.game_state = tuple(state[1:4])
        room, ack, playing = int(float(state[4])), int(float(state[5])), state[6]
        if not self.game_connected:
            self.game_connected = True
            logger.info("Connected to the game.")
            if not self.session:
                logger.info("Now connect to your Archipelago room.")

        if self.batch and self.batch[0] == ack:
            self.batch = None
        starting = self.batch is not None and self.batch[1][0] == f"C|{self.session}"
        self.in_session = bool(self.session) and playing == self.session
        if self.in_session:
            self.game_room = room
            self.asked_for_title = False
            for text in messages:
                self.on_game_message(text)
            if not self.batch:
                self.tell_changes()
        elif self.session and not starting:
            if room == TITLE_ROOM:
                self.start_session()
            elif playing and not self.asked_for_title:
                self.asked_for_title = True
                logger.info("The game is in another seed's session. Go back to the title screen to switch.")
        if self.batch is None and self.outbox:
            self.batch_number += 1
            self.batch = self.batch_number, self.outbox
            self.outbox = []
        reply = "GS~"
        if self.batch:
            reply += "".join(m + "~" for m in self.batch[1]) + f"A|{self.batch[0]}~"
        return reply

    def on_game_message(self, text: str) -> None:
        kind, _, rest = text.partition("|")
        if kind == "W":
            key, _, value = rest.partition("|")
            least, name = SAVE_KEYS.get(key, (0, ""))
            if name and float(value) >= least:
                self.found.add(LOCATION_IDS[name])
        elif kind == "OK" and rest == "M":
            logger.info("The coin multiplier is set.")

    async def report(self) -> None:
        """Tell the server about new checks and about reaching the goal."""
        new = self.found & self.missing_locations
        if new and self.server and self.slot is not None:
            await self.check_locations(new)
        if self.in_session and self.game_room != self.told_room and self.server and self.slot is not None:
            self.told_room = self.game_room
            await self.send_msgs([{"cmd": "Set", "key": f"goblin_sword_room_{self.team}_{self.slot}", "default": -1,
                                   "want_reply": False, "operations": [{"operation": "replace",
                                                                        "value": self.game_room}]}])
        if not self.finished_game and self.slot is not None and self.slot_data:
            goal = self.slot_data["goal"]
            bosses = {LOCATION_IDS[f"World {w} Boss: {n}"] for (w, room), n in BOSSES.items()
                      if goal == ALL_WORLDS or w == goal and room == 92}
            if bosses <= self.found | self.checked_locations:
                await self.send_msgs([{"cmd": "StatusUpdate", "status": ClientStatus.CLIENT_GOAL}])
                self.finished_game = True

    async def serve_game(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        """Answers one web request from the game."""
        try:
            async with asyncio.timeout(10):
                head = (await reader.readuntil(b"\r\n\r\n")).decode("latin1").lower()
                length = 0
                for line in head.split("\r\n"):
                    if line.startswith("content-length:"):
                        length = min(int(line.partition(":")[2]), 1 << 20)
                if "expect: 100-continue" in head:
                    writer.write(b"HTTP/1.1 100 Continue\r\n\r\n")
                body = (await reader.readexactly(length)).decode("utf8", "replace").rstrip("\0")
                reply = self.on_game_request(body).encode("ascii", "replace")
                writer.write(b"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\nConnection: close\r\n"
                             b"Content-Length: %d\r\n\r\n" % len(reply) + reply)
                await writer.drain()
        except (asyncio.IncompleteReadError, asyncio.LimitOverrunError, TimeoutError, OSError):
            pass
        except Exception:
            logger.exception("Could not answer the game")
        finally:
            writer.close()

    async def game_loop(self) -> None:
        try:
            server = await asyncio.start_server(self.serve_game, "127.0.0.1", PORT)
        except OSError as e:
            logger.error("Cannot wait for the game on port %d, is another Goblin Sword Client open? (%s)", PORT, e)
            return
        async with server:
            while not self.exit_event.is_set():
                await asyncio.sleep(0.5)
                try:
                    await self.report()
                except Exception:
                    logger.exception("Could not report to the server")
                if self.game_connected and time.monotonic() - self.last_seen > 12:
                    self.game_connected = self.in_session = False
                    self.outbox.clear()
                    self.batch = None
                    logger.info("Lost the game. Waiting for it to come back.")

    def make_gui(self):
        ui = super().make_gui()
        ui.base_title = "Goblin Sword Client"
        return ui


def launch(*launch_args: str) -> None:
    async def main(args) -> None:
        ctx = GoblinSwordContext(args.connect, args.password)
        ctx.auth = args.name
        ctx.server_task = asyncio.create_task(server_loop(ctx), name="server loop")
        game = asyncio.create_task(ctx.game_loop(), name="game loop")
        if gui_enabled:
            ctx.run_gui()
        ctx.run_cli()
        logger.info("Waiting for the game. Use /install first if the mod is not installed.")
        await ctx.exit_event.wait()
        game.cancel()
        await ctx.shutdown()

    Utils.init_logging("GoblinSwordClient", exception_logger="Client")
    parser = get_base_parser(description="Goblin Sword Client")
    parser.add_argument("--name", default=None, help="Slot name to connect as.")
    parser.add_argument("url", nargs="?", help="Archipelago connection url")
    args = handle_url_arg(parser.parse_args(launch_args), parser=parser)
    import colorama
    colorama.just_fix_windows_console()
    asyncio.run(main(args))
    colorama.deinit()
