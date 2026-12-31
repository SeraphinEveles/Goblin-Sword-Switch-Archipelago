import settings
from BaseClasses import Item, ItemClassification, Location, Region, Tutorial
from worlds.AutoWorld import WebWorld, World
from worlds.LauncherComponents import Component, Type, components, launch as launch_component

from .data import (ARMOR, BONUS_STAGE, BOSSES, COINS, ITEM_IDS, LOCATION_IDS, POTION, POTIONS, PROGRESSIVE_WORLD,
                   RELICS, SOUVENIRS, STAGES, WEAPONS, all_crystals, bonus_item, shop_goods)
from .options import CrystalChecks, Goal, GoblinSwordOptions


def launch_client(*args):
    from .client import launch
    launch_component(launch, name="Goblin Sword Client", args=args)


components.append(Component("Goblin Sword Client", func=launch_client, component_type=Type.CLIENT,
                            game_name="Goblin Sword", supports_uri=True))


class GoblinSwordSettings(settings.Group):
    class GameFile(settings.UserFilePath):
        """game.win from the RomFS of your own copy of Goblin Sword 1.2.0"""
        description = "Goblin Sword game.win"

    class RyujinxFolder(str):
        """Ryujinx data folder. Leave empty for the usual one in AppData."""

    game_file: GameFile = GameFile("game.win")
    ryujinx_folder: RyujinxFolder = RyujinxFolder("")


class GoblinSwordItem(Item):
    game = "Goblin Sword"


class GoblinSwordLocation(Location):
    game = "Goblin Sword"


class GoblinSwordWeb(WebWorld):
    theme = "stone"
    tutorials = [Tutorial("Setup Guide", "How to set up Goblin Sword for Archipelago.", "English", "setup_en.md",
                          "setup/en", ["Goblin Sword AP"])]


# Potions wanted by logic before a world. They only ever make the game easier.
POTIONS_FOR = {4: 2, 5: 4, 6: 6}
# World 6 has passages only the talisman fits through, and switches that take one heavy blow.
WORLD_6_RELICS = ("Morph Talisman", "Power Bracer")


class GoblinSwordWorld(World):
    """Goblin Sword is a retro action platformer. Fight through six worlds of short stages, looking for hidden
    crystals and chests full of weapons, armor and relics."""
    game = "Goblin Sword"
    web = GoblinSwordWeb()
    options_dataclass = GoblinSwordOptions
    options: GoblinSwordOptions
    settings_key = "goblin_sword_options"
    settings: GoblinSwordSettings
    item_name_to_id = ITEM_IDS
    location_name_to_id = LOCATION_IDS
    item_name_groups = {"Weapons": set(WEAPONS), "Armor": set(ARMOR), "Relics": set(RELICS),
                        "Souvenirs": set(SOUVENIRS), "Bonus Stages": {bonus_item(w) for w in range(1, 6)}}
    location_name_groups = {"Shop": {n for n in LOCATION_IDS if n.startswith("Shop: ")},
                            "Bosses": {n for n in LOCATION_IDS if " Boss: " in n}}

    @property
    def last_world(self) -> int:
        return min(self.options.goal.value, 6)

    def create_item(self, name: str) -> GoblinSwordItem:
        if name == PROGRESSIVE_WORLD or name in self.item_name_groups["Bonus Stages"] or name in WORLD_6_RELICS \
                or name == POTION or name in WEAPONS and WEAPONS[name][2] > 1:
            kind = ItemClassification.progression
        elif name in WEAPONS or name in RELICS:
            kind = ItemClassification.useful
        else:  # armor too, it only changes how the hero looks
            kind = ItemClassification.filler
        return GoblinSwordItem(name, kind, ITEM_IDS[name], self.player)

    def get_filler_item_name(self) -> str:
        return self.random.choice(list(COINS))

    def create_regions(self) -> None:
        menu = Region("Menu", self.player, self.multiworld)
        self.multiworld.regions.append(menu)
        shop = Region("Shop", self.player, self.multiworld)
        self.multiworld.regions.append(shop)
        menu.connect(shop)
        if self.options.shop_checks:
            self.add(shop, [f"Shop: {name}" for _, name, _, _ in shop_goods()])
        for w in range(1, self.last_world + 1):
            region = Region(f"World {w}", self.player, self.multiworld)
            self.multiworld.regions.append(region)
            menu.connect(region, rule=lambda state, w=w: self.can_enter(state, w))
            for s in range(1, STAGES[w] + 1):
                target = region
                if s == BONUS_STAGE:
                    target = Region(f"World {w} Bonus Stage", self.player, self.multiworld)
                    self.multiworld.regions.append(target)
                    region.connect(target, rule=lambda state, w=w: state.has(bonus_item(w), self.player))
                names = [f"{w}-{s} Chest {c}" for c in (1, 2)]
                if self.options.crystal_checks == CrystalChecks.option_each:
                    names += [f"{w}-{s} Crystal {c}" for c in (1, 2, 3)]
                else:
                    names.append(f"{w}-{s} All Crystals")
                self.add(target, names)
            self.add(region, [all_crystals(w)] + [f"World {w} Boss: {n}" for (bw, _), n in BOSSES.items() if bw == w])
            for (bw, room), name in BOSSES.items():
                if bw == w and (self.options.goal == Goal.option_all_worlds or room == 92 and w == self.last_world):
                    event = GoblinSwordLocation(self.player, f"{name} Defeated", None, region)
                    event.place_locked_item(GoblinSwordItem("Goal Boss", ItemClassification.progression, None,
                                                            self.player))
                    region.locations.append(event)
        count = 13 if self.options.goal == Goal.option_all_worlds else 1
        self.multiworld.completion_condition[self.player] = lambda state: state.has("Goal Boss", self.player, count)

    def add(self, region: Region, names: list[str]) -> None:
        region.add_locations({n: LOCATION_IDS[n] for n in names}, GoblinSwordLocation)

    def can_enter(self, state, world: int) -> bool:
        if not state.has(PROGRESSIVE_WORLD, self.player, world - 1):
            return False
        if not state.has(POTION, self.player, POTIONS_FOR.get(world, 0)):
            return False
        # Without shop checks a strong weapon can always be bought.
        attack = 3 if world >= 5 else 2 if world >= 3 else 1
        if attack > 1 and self.options.shop_checks \
                and not state.has_any([n for n, v in WEAPONS.items() if v[2] >= attack], self.player):
            return False
        return world < 6 or state.has_all(WORLD_6_RELICS, self.player)

    def create_items(self) -> None:
        shop = bool(self.options.shop_checks)
        names = [PROGRESSIVE_WORLD] * (self.last_world - 1)
        names += [bonus_item(w) for w in range(1, min(self.last_world, 5) + 1)]
        names += [POTION] * POTIONS + list(SOUVENIRS)
        for table in (WEAPONS, ARMOR, RELICS):
            names += [n for n, v in table.items() if shop or not v[1]]
        free = len(self.multiworld.get_unfilled_locations(self.player)) - len(names)
        names += [self.get_filler_item_name() for _ in range(free)]
        self.multiworld.itempool += [self.create_item(n) for n in names]

    def fill_slot_data(self) -> dict:
        return {**self.options.as_dict("goal", "crystal_checks", "shop_checks", "coin_multiplier"), "world_version": 2}
