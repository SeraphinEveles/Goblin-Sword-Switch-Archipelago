from dataclasses import dataclass

from Options import Choice, PerGameCommonOptions, Range, Toggle, DefaultOnToggle


class Goal(Choice):
    """What finishes your game. A world's goal is its last boss, and the worlds after it are left out of the seed.

    World 3: defeat the Dark Wizard (the game's first ending).
    World 4: defeat Behemoth (its second ending).
    World 5: defeat the High Priest.
    World 6: defeat the Giant Snake.
    All Worlds: defeat all 13 bosses."""
    display_name = "Goal"
    option_world_3 = 3
    option_world_4 = 4
    option_world_5 = 5
    option_world_6 = 6
    option_all_worlds = 7
    default = 7


class CrystalChecks(Choice):
    """Each: every crystal is a check (3 per stage).
    Per Stage: finding all 3 crystals of a stage is one check."""
    display_name = "Crystal Checks"
    option_per_stage = 0
    option_each = 1
    default = 1


class ShopChecks(DefaultOnToggle):
    """Buying from the shop is a check (31 of them), and what the shop sold goes into the item pool.
    When off, the shop sells its own goods as usual."""
    display_name = "Shop Checks"


class CoinMultiplier(Range):
    """How many times its normal value each coin is worth. The whole shop costs 28,600 coins, and the stages hold
    about 6,000 on the ground."""
    display_name = "Coin Multiplier"
    range_start = 1
    range_end = 20
    default = 5


@dataclass
class GoblinSwordOptions(PerGameCommonOptions):
    goal: Goal
    crystal_checks: CrystalChecks
    shop_checks: ShopChecks
    coin_multiplier: CoinMultiplier
