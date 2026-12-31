"""What the game holds, read from its own data (version 1.2.0). Names are the game's English ones."""

STAGES = {1: 16, 2: 16, 3: 16, 4: 16, 5: 16, 6: 9}
BONUS_STAGE = 16

# (world, room number): boss. Room 92 is the last boss of its world.
BOSSES = {
    (1, 91): "Minotaur", (1, 92): "Werewolf",
    (2, 91): "Mummy", (2, 92): "Skeleton King",
    (3, 91): "Warg", (3, 92): "Dark Wizard",
    (4, 91): "Cursed Warrior", (4, 92): "Behemoth",
    (5, 91): "Barbarian", (5, 92): "High Priest",
    (6, 90): "Crocodactyl", (6, 91): "Flame Demon", (6, 92): "Giant Snake",
}

# name: (game id, price in the shop or 0 when it is in a chest, attack)
WEAPONS = {
    "Dagger": (2, 100, 1), "Katana": (6, 200, 1), "Gladius": (16, 300, 1), "Ice Sword": (10, 500, 1),
    "Fire Sword": (7, 700, 2), "Shadow Blade": (17, 800, 1), "Rune Blade": (14, 1200, 2),
    "Wave Sword": (19, 1300, 2), "Cutlass": (18, 1800, 2), "Excalibur": (15, 2600, 3),
    "Dragonslayer": (25, 3000, 3), "Soul Eater": (27, 2800, 2), "Midas Sword": (29, 3000, 3),
    "Broadsword": (24, 0, 1), "Iron Claws": (23, 0, 1), "Holy Sword": (12, 0, 1), "Masamune": (11, 0, 1),
    "Flamberge": (20, 0, 2), "Thunder Spear": (13, 0, 3), "Morning Star": (21, 0, 3), "Demon Blade": (22, 0, 3),
    "Chain Whip": (28, 0, 3), "Great Axe": (26, 0, 3), "Flame Wand": (30, 0, 2), "Stardust Blade": (31, 0, 3),
    "Trident": (35, 0, 3), "Rusty Sword": (34, 0, 1), "Venom Blade": (33, 0, 3), "Katar": (36, 0, 3),
}
ARMOR = {
    "Viking Armor": (2, 200), "Ninja Suit": (3, 200), "Lion Skin": (4, 200), "Dark Armor": (5, 200),
    "Titan Mail": (6, 200), "Royal Mail": (7, 0), "Noble Armor": (8, 0), "Dragon Mail": (9, 0),
    "Paladin Armor": (10, 0), "Mage Robe": (11, 0), "Veteran's Armor": (12, 0), "Guardian's Robes": (13, 0),
    "Thief's Cloak": (14, 0),
}
RELICS = {
    "Red Ring": (1, 200), "Heart Ring": (3, 200), "Blue Ring": (2, 200), "Enchanted Mirror": (4, 200),
    "Shadow Cloak": (5, 400), "Cursed Ring": (16, 800), "Mythril Helmet": (6, 600), "Ghost Pendant": (20, 1000),
    "Dragon Pendant": (18, 1300), "Skull Pendant": (22, 1600), "Steel Gauntlet": (25, 600),
    "Strength Ring": (28, 800), "Divine Bracelet": (30, 1400),
    "Wizard's Staff": (17, 0), "Magic Shuriken": (14, 0), "Gem Idol": (10, 0), "Red Feather": (11, 0),
    "Pyro Vest": (13, 0), "Winged Boots": (15, 0), "Fairy Pendant": (21, 0), "Phoenix Pendant": (19, 0),
    "Basilisk Badge": (23, 0), "Lightning Boots": (24, 0), "Book of the Dead": (26, 0), "Spirit Bangle": (27, 0),
    "Platinum Shield": (29, 0), "Demon's Wallet": (31, 0), "Power Bracer": (32, 0), "Morph Talisman": (33, 0),
}
# The ten souvenirs that come from chests, by the name in the save. Bosses give the other ten themselves.
SOUVENIRS = {
    "Oil Lamp": "lamp", "Wooden Clock": "clock", "Dinner Plates": "goldplates", "Chandelier": "chandelier",
    "Vase": "vase", "Jewelry Box": "fakegem", "Old Map": "map", "Armchair": "armchair",
    "Gramophone": "gramophone", "Gilded Mirror": "mirror",
}
POTIONS = 12
COINS = {"25 Coins": 25, "50 Coins": 50, "100 Coins": 100}
PROGRESSIVE_WORLD = "Progressive World"
POTION = "Life Potion"


def bonus_item(world: int) -> str:
    return f"World {world} Bonus Stage"


def _items():
    names = {PROGRESSIVE_WORLD: 1, POTION: 2}
    names.update({bonus_item(w): 10 + w for w in range(1, 6)})
    names.update({n: 100 + v[0] for n, v in WEAPONS.items()})
    names.update({n: 200 + v[0] for n, v in ARMOR.items()})
    names.update({n: 300 + v[0] for n, v in RELICS.items()})
    names.update({n: 401 + k for k, n in enumerate(SOUVENIRS)})
    names.update({n: 500 + v for n, v in COINS.items()})
    return names


def shop_goods():
    for kind, table in ((1, WEAPONS), (2, ARMOR), (3, RELICS)):
        for name, entry in table.items():
            if entry[1]:
                yield kind, name, entry[0], entry[1]


def _locations():
    out = {}
    for w, count in STAGES.items():
        for s in range(1, count + 1):
            base = w * 1000 + s * 10
            for c in (1, 2):
                out[f"{w}-{s} Chest {c}"] = base + c
            for c in (1, 2, 3):
                out[f"{w}-{s} Crystal {c}"] = base + 2 + c
            out[f"{w}-{s} All Crystals"] = base + 6
        out[all_crystals(w)] = w * 1000 + 999
    for (w, room), name in BOSSES.items():
        out[f"World {w} Boss: {name}"] = w * 1000 + room * 10
    for kind, name, number, _ in shop_goods():
        out[f"Shop: {name}"] = 10000 + kind * 100 + number
    return out


def all_crystals(world: int) -> str:
    """The point where the game would open the bonus stage. World 6 has none, so there it is every crystal."""
    return f"World {world} Crystals Complete"


def save_keys():
    """What the game writes to its save when a check is made: key -> (least value, location name)."""
    out = {}
    for w, count in STAGES.items():
        for s in range(1, count + 1):
            for c in (1, 2):
                out[f"treasure{c}_{w}_{s}"] = (1, f"{w}-{s} Chest {c}")
            for c, (x, y) in enumerate(CRYSTALS[w, s], 1):
                out[f"c_{w}_{s}_{x}_{y}"] = (1, f"{w}-{s} Crystal {c}")
            out[f"crystals_{w}_{s}"] = (1, f"{w}-{s} All Crystals")
    for w in range(1, 6):
        out[f"levels_unlocked_chap{w}"] = (18, all_crystals(w))
    out["crowns_chap6_quest"] = (1, all_crystals(6))
    for (w, room), name in BOSSES.items():
        out[f"boss{w}_{room}_quest"] = (1, f"World {w} Boss: {name}")
    for kind, name, number, _ in shop_goods():
        out[f"{SAVE_KINDS[kind - 1]}{number}_unlock"] = (1, f"Shop: {name}")
    return out


SAVE_KINDS = ("weapon", "armor", "item")
# Where each stage's three crystals are, from left to right.
CRYSTALS = {
    (1, 1): ((1232, 1072), (3440, 816), (3728, 304)),
    (1, 2): ((880, 384), (2000, 912), (3376, 336)),
    (1, 3): ((1232, 560), (1936, 112), (3392, 552)),
    (1, 4): ((1904, 176), (2384, 496), (2992, 1040)),
    (1, 5): ((592, 1232), (1872, 688), (3152, 80)),
    (1, 6): ((1200, 944), (2288, 912), (3024, 848)),
    (1, 7): ((944, 1008), (1616, 400), (3344, 1200)),
    (1, 8): ((720, 1296), (2256, 936), (2512, 432)),
    (1, 9): ((80, 1040), (2544, 48), (3888, 976)),
    (1, 10): ((48, 496), (2128, 880), (2320, 400)),
    (1, 11): ((112, 336), (400, 1136), (1328, 496)),
    (1, 12): ((144, 432), (688, 592), (2928, 496)),
    (1, 13): ((1680, 624), (2352, 144), (3344, 144)),
    (1, 14): ((144, 688), (816, 112), (3440, 496)),
    (1, 15): ((464, 240), (1456, 1712), (1776, 464)),
    (1, 16): ((448, 880), (5552, 496), (5744, 400)),
    (2, 1): ((1104, 880), (1488, 80), (1968, 144)),
    (2, 2): ((368, 304), (1168, 560), (2448, 208)),
    (2, 3): ((1152, 656), (1680, 336), (3056, 240)),
    (2, 4): ((1328, 528), (2320, 400), (3168, 1232)),
    (2, 5): ((848, 976), (1744, 80), (2320, 592)),
    (2, 6): ((832, 272), (3184, 144), (3696, 816)),
    (2, 7): ((544, 1136), (1168, 976), (3392, 144)),
    (2, 8): ((400, 688), (944, 336), (976, 1520)),
    (2, 9): ((1712, 1264), (1968, 392), (2512, 1392)),
    (2, 10): ((208, 112), (2256, 232), (2448, 848)),
    (2, 11): ((1744, 144), (2640, 848), (3504, 1136)),
    (2, 12): ((848, 352), (2560, 176), (3168, 800)),
    (2, 13): ((112, 432), (752, 848), (4176, 592)),
    (2, 14): ((560, 112), (1600, 416), (3056, 176)),
    (2, 15): ((1072, 1072), (2320, 592), (3312, 1200)),
    (2, 16): ((464, 112), (4208, 752), (5040, 144)),
    (3, 1): ((1136, 752), (2224, 56), (2960, 528)),
    (3, 2): ((1616, 688), (3440, 80), (4464, 432)),
    (3, 3): ((208, 784), (2032, 112), (2608, 560)),
    (3, 4): ((80, 1136), (1552, 528), (3264, 624)),
    (3, 5): ((1712, 208), (1808, 1008), (4368, 304)),
    (3, 6): ((752, 1168), (1104, 720), (3664, 400)),
    (3, 7): ((1840, 592), (3120, 144), (3376, 272)),
    (3, 8): ((1872, 560), (2320, 688), (4304, 1264)),
    (3, 9): ((176, 336), (560, 592), (2992, 784)),
    (3, 10): ((2080, 976), (3600, 80), (4016, 848)),
    (3, 11): ((960, 464), (3040, 400), (3664, 864)),
    (3, 12): ((976, 1168), (2480, 1040), (4112, 1072)),
    (3, 13): ((2240, 880), (4144, 80), (4160, 736)),
    (3, 14): ((48, 1192), (1520, 272), (3312, 48)),
    (3, 15): ((1456, 1072), (3280, 496), (4240, 656)),
    (3, 16): ((432, 528), (3280, 784), (4176, 464)),
    (4, 1): ((1552, 1232), (2224, 240), (3888, 368)),
    (4, 2): ((1008, 1232), (2608, 1136), (3120, 656)),
    (4, 3): ((848, 992), (2160, 400), (2896, 1072)),
    (4, 4): ((912, 1200), (1232, 464), (1616, 1360)),
    (4, 5): ((496, 104), (3760, 48), (3920, 400)),
    (4, 6): ((432, 1232), (2000, 1008), (3088, 272)),
    (4, 7): ((784, 304), (2640, 688), (3472, 1232)),
    (4, 8): ((112, 1232), (3856, 392), (4592, 400)),
    (4, 9): ((784, 688), (1936, 912), (2256, 624)),
    (4, 10): ((2608, 1072), (3408, 432), (3984, 48)),
    (4, 11): ((1936, 144), (3280, 1136), (4432, 1136)),
    (4, 12): ((1968, 528), (2160, 1136), (3536, 1360)),
    (4, 13): ((1616, 1008), (2000, 944), (5104, 848)),
    (4, 14): ((1456, 944), (2960, 496), (4816, 1232)),
    (4, 15): ((1904, 1072), (3408, 688), (6704, 1104)),
    (4, 16): ((1424, 1392), (2224, 1520), (2672, 400)),
    (5, 1): ((2352, 560), (2704, 1136), (3824, 368)),
    (5, 2): ((3056, 1392), (3728, 368), (4496, 592)),
    (5, 3): ((2288, 560), (2960, 272), (4560, 80)),
    (5, 4): ((1200, 368), (2096, 880), (3216, 912)),
    (5, 5): ((2384, 720), (3088, 560), (3408, 592)),
    (5, 6): ((1648, 848), (2736, 368), (3184, 1040)),
    (5, 7): ((2096, 272), (3696, 784), (4208, 1232)),
    (5, 8): ((1872, 528), (2208, 936), (4272, 688)),
    (5, 9): ((1744, 1200), (3952, 624), (4944, 400)),
    (5, 10): ((976, 496), (1232, 912), (2480, 368)),
    (5, 11): ((2544, 656), (3792, 528), (5040, 240)),
    (5, 12): ((432, 1168), (1200, 176), (2320, 592)),
    (5, 13): ((1312, 880), (2480, 1072), (4176, 240)),
    (5, 14): ((80, 912), (976, 1232), (1584, 368)),
    (5, 15): ((432, 1360), (1648, 368), (2448, 752)),
    (5, 16): ((3920, 848), (5152, 1488), (6416, 112)),
    (6, 1): ((3696, 240), (4016, 752), (5360, 1040)),
    (6, 2): ((1760, 272), (2032, 176), (2704, 1328)),
    (6, 3): ((2224, 112), (3360, 400), (4144, 1616)),
    (6, 4): ((1072, 720), (4336, 176), (6832, 1488)),
    (6, 5): ((688, 432), (6992, 848), (7824, 1904)),
    (6, 6): ((2160, 144), (3808, 432), (7280, 528)),
    (6, 7): ((80, 432), (3632, 720), (4368, 688)),
    (6, 8): ((2320, 784), (3312, 720), (3856, 368)),
    (6, 9): ((1072, 272), (2960, 752), (5744, 464)),
}
ITEM_IDS = _items()
LOCATION_IDS = _locations()
