import unittest

from pydantic import ValidationError

from DTOs.GameDTOs.GameLevelDTO import GameLevelCreateDTO, GameLevelUpdateDTO


class GameLevelValidationTests(unittest.TestCase):
    def setUp(self):
        self.entities = [
            {"Id": 1, "Type": "Player", "X": 0, "Y": 0},
            {"Id": 2, "Type": "Exit", "X": 3, "Y": 3},
            {"Id": 3, "Type": "Item", "X": 1, "Y": 1},
            {"Id": 4, "Type": "Wall", "X": 2, "Y": 2},
        ]
        self.mechanics = {
            "CollectItems": True,
            "ExitRequiresAllItems": True,
            "WallCollision": True,
            "RequireCompletion": True,
        }

    def create(self, entities=None, mechanics=None, width=4, height=4):
        return GameLevelCreateDTO(
            task_id=10,
            width=width,
            height=height,
            entities=self.entities if entities is None else entities,
            mechanics=self.mechanics if mechanics is None else mechanics,
        )

    def test_accepts_valid_level_and_optional_mechanics(self):
        self.assertEqual(self.create().width, 4)
        no_items = [self.entities[0], self.entities[1]]
        mechanics = {**self.mechanics, "ExitRequiresAllItems": True}
        self.assertEqual(self.create(no_items, mechanics).entities, no_items)

    def test_requires_exactly_one_player(self):
        with self.assertRaisesRegex(ValidationError, "ровно один Player"):
            self.create(self.entities[1:])
        with self.assertRaisesRegex(ValidationError, "ровно один Player"):
            self.create(self.entities + [{"Id": 5, "Type": "Player", "X": 3, "Y": 0}])

    def test_requires_exactly_one_exit(self):
        without_exit = [entity for entity in self.entities if entity["Type"] != "Exit"]
        with self.assertRaisesRegex(ValidationError, "ровно один Exit"):
            self.create(without_exit)
        with self.assertRaisesRegex(ValidationError, "ровно один Exit"):
            self.create(self.entities + [{"Id": 5, "Type": "Exit", "X": 3, "Y": 0}])

    def test_rejects_duplicate_coordinates_and_ids(self):
        same_cell = self.entities + [{"Id": 5, "Type": "Item", "X": 0, "Y": 0}]
        with self.assertRaisesRegex(ValidationError, "занята несколькими сущностями"):
            self.create(same_cell)
        duplicate_id = [{**item, "Id": 1} if item["Type"] == "Wall" else item for item in self.entities]
        with self.assertRaisesRegex(ValidationError, "ID сущности 1"):
            self.create(duplicate_id)

    def test_rejects_entities_outside_bounds_and_non_positive_sizes(self):
        outside = [{**item, "X": 4} if item["Type"] == "Item" else item for item in self.entities]
        with self.assertRaisesRegex(ValidationError, "за границами карты"):
            self.create(outside)
        with self.assertRaises(ValidationError):
            self.create(width=0)

    def test_rejects_player_exit_or_item_on_wall(self):
        for entity_type, coords in (("Player", (0, 0)), ("Exit", (3, 3)), ("Item", (1, 1))):
            with self.subTest(entity_type=entity_type):
                wall = {"Id": 9, "Type": "Wall", "X": coords[0], "Y": coords[1]}
                with self.assertRaisesRegex(ValidationError, f"{entity_type} не может находиться"):
                    self.create(self.entities + [wall], {**self.mechanics, "WallCollision": False})

    def test_rejects_uncollectable_required_items_but_allows_empty_required_set(self):
        with self.assertRaisesRegex(ValidationError, "предметы нельзя собрать"):
            self.create(mechanics={**self.mechanics, "CollectItems": False})
        no_items = [entity for entity in self.entities if entity["Type"] != "Item"]
        self.create(no_items, {**self.mechanics, "CollectItems": False})

    def test_update_revalidates_bounds_when_map_is_resized(self):
        with self.assertRaisesRegex(ValidationError, "за границами карты"):
            GameLevelUpdateDTO(width=2, height=2, entities=self.entities, mechanics=self.mechanics)

    def test_mechanics_must_be_booleans(self):
        with self.assertRaisesRegex(ValidationError, "CollectItems"):
            self.create(mechanics={**self.mechanics, "CollectItems": "true"})


if __name__ == "__main__":
    unittest.main()
