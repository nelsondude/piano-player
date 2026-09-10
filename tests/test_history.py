import json
import tempfile
import unittest

from piano_player.history import PieceHistory


class PieceHistoryTests(unittest.TestCase):
    def piece(self, seed):
        return {"seed": seed, "tonic": 0, "character": "flowing", "blueprint": "ground",
                "duration": 1.0, "notes": [], "pedals": []}

    def test_exact_score_roundtrip_and_invalid_id(self):
        with tempfile.TemporaryDirectory() as folder:
            history = PieceHistory(folder)
            settings = ("auto", .7, {"texture": .5}, "3/4", "auto")
            item = history.remember(self.piece(42), settings)
            piece, restored = history.load(item["id"])
            self.assertEqual(piece, self.piece(42))
            self.assertEqual(restored, settings)
            inspected = history.inspect(f"PP-{item['id'].upper()}")
            self.assertEqual(inspected["reference"], f"PP-{item['id']}")
            self.assertEqual(inspected["piece"]["seed"], 42)
            self.assertEqual(inspected["settings"], list(settings))
            with self.assertRaisesRegex(ValueError, "Invalid piece id"):
                history.load("../index.json")

    def test_current_mood_setting_roundtrips(self):
        with tempfile.TemporaryDirectory() as folder:
            history = PieceHistory(folder)
            settings = ("auto", .7, {}, "4/4", "auto", "smooth", "minor")
            item = history.remember(self.piece(42), settings)
            self.assertEqual(history.load(item["id"])[1], settings)

    def test_resonant_pieces_survive_recent_pruning(self):
        with tempfile.TemporaryDirectory() as folder:
            history = PieceHistory(folder, recent_limit=2)
            favorite = history.remember(self.piece(1), ("auto", .7, {}, "4/4", "auto"))
            history.set_resonated(favorite["id"], True)
            for seed in (2, 3, 4):
                history.remember(self.piece(seed), ("auto", .7, {}, "4/4", "auto"))
            index = json.loads((history.root / "index.json").read_text())
            self.assertEqual(len(index), 3)
            self.assertTrue(any(item["id"] == favorite["id"] and item["rating"] == "good" for item in index))
            self.assertEqual(history.load(favorite["id"])[0]["seed"], 1)

    def test_collects_positive_negative_and_timestamped_notes(self):
        with tempfile.TemporaryDirectory() as folder:
            history = PieceHistory(folder)
            good = history.remember(self.piece(1), ("auto", .7, {}, "4/4", "auto"))
            bad = history.remember(self.piece(2), ("auto", .7, {}, "4/4", "auto"))
            history.set_feedback(good["id"], "good", [{"seconds": 12.3456, "reason": "  Lovely turn  "}])
            history.set_feedback(bad["id"], "bad", [{"seconds": 31, "reason": "Bass felt too busy"}])
            collected = history.collect_feedback()
            self.assertEqual({item["rating"] for item in collected}, {"good", "bad"})
            self.assertEqual(next(item for item in collected if item["rating"] == "good")["notes"],
                             [{"seconds": 12.346, "reason": "Lovely turn"}])
            self.assertTrue(all(item["score_path"].endswith(f"{item['id']}.json") for item in collected))


if __name__ == "__main__":
    unittest.main()
