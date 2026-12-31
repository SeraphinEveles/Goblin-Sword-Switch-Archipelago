from test.bases import WorldTestBase


class Base(WorldTestBase):
    game = "Goblin Sword"


class TestDefault(Base):
    def test_counts(self):
        self.assertEqual(445 + 13 + 6 + 31, len([l for l in self.multiworld.get_locations(1) if l.address]))

    def test_bonus_is_its_own_item(self):
        self.assertFalse(self.can_reach_location("1-16 Chest 1"))
        self.collect_by_name("World 1 Bonus Stage")
        self.assertTrue(self.can_reach_location("1-16 Chest 1"))


class TestWorld3(Base):
    options = {"goal": "world_3", "crystal_checks": "per_stage", "shop_checks": False}

    def test_left_out(self):
        self.assertFalse([l for l in self.multiworld.get_locations(1) if l.name.startswith("4-")])


class TestWorld6(Base):
    options = {"goal": "world_6", "crystal_checks": "per_stage"}
