import unittest

from piano_player.composition import _Harmony, _chord_pcs, compose


class CompositionTests(unittest.TestCase):
    def test_long_retreat_keeps_a_quiet_harmonic_thread(self):
        """A formal breath must not become an apparent playback dropout."""
        piece = compose(
            1509480177,
            72,
            style="driving",
            meter="3/4",
            coherence=1.0,
            customization={"pace": 0.8440824273697752,
                           "texture": 0.6882510335310663,
                           "touch": 0.186407701351532},
        )
        sounding_until = 0.0
        longest_gap = 0.0
        for note in piece["notes"]:
            longest_gap = max(longest_gap, note["start"] - sounding_until)
            sounding_until = max(sounding_until, note["start"] + note["duration"])
        self.assertLess(longest_gap, 2.0)

    def test_is_deterministic_and_json_shaped(self):
        piece = compose(741, bars=24, tonic=9)
        self.assertEqual(piece, compose(741, bars=24, tonic=9))
        self.assertEqual(piece["seed"], 741)
        self.assertEqual(piece["tonic"], 9)
        self.assertEqual(len(piece["bars"]), 24)
        self.assertGreater(piece["duration"], 40)

    def test_ten_seeds_are_distinct_and_non_degenerate(self):
        pieces = [compose(seed, 24) for seed in range(10)]
        signatures = {(p["tonic"], p["bpm"], tuple(n["pitch"] for n in p["notes"][:25]))
                      for p in pieces}
        self.assertEqual(len(signatures), 10)
        for piece in pieces:
            notes = piece["notes"]
            self.assertGreater(len(notes), 2 * len(piece["bars"]))
            self.assertGreaterEqual(len({n["bar"] for n in notes}), len(piece["bars"]) * 0.6)
            self.assertGreaterEqual(len({n["pitch"] for n in notes}), 12)
            self.assertGreaterEqual(len({n["role"] for n in notes}), 3)
            self.assertIn("development", {b["section"] for b in piece["bars"]})
            self.assertIn("coda", {b["section"] for b in piece["bars"]})

    def test_same_pitch_is_released_before_its_next_attack_across_seeds(self):
        for seed in range(30):
            active_until = {}
            for note in compose(seed, 24)["notes"]:
                self.assertGreaterEqual(note["start"] + 1e-6,
                                        active_until.get(note["pitch"], 0.0))
                active_until[note["pitch"]] = note["start"] + note["duration"]

    def test_minor_harmony_uses_diatonic_triads_and_harmonic_dominant(self):
        # C minor: i = C-Eb-G, iv = F-Ab-C, V = G-B-D.
        self.assertEqual(set(_chord_pcs(_Harmony(0), 0)), {0, 3, 7})
        self.assertEqual(set(_chord_pcs(_Harmony(3), 0)), {5, 8, 0})
        self.assertEqual(set(_chord_pcs(_Harmony(4), 0)), {7, 11, 2})
        self.assertEqual(_Harmony(4, True).label(), "V7")

    def test_each_supported_length_ends_in_a_tonic_coda(self):
        for bars in (16, 24, 48):
            piece = compose(16 + bars, bars=bars, tonic=0)
            self.assertEqual(len(piece["bars"]), bars)
            self.assertEqual(piece["bars"][-1]["section"], "coda")
            self.assertEqual(piece["bars"][-1]["root"], 0)
            resolution = [n for n in piece["notes"] if n["role"] == "resolution"]
            self.assertEqual(len(resolution), 1)
            self.assertEqual(resolution[0]["pitch"] % 12, 0)

    def test_story_plan_has_continuous_development_and_a_deliberate_retreat(self):
        piece = compose(41, 48)
        plan = piece["story"]["plan"]
        apex = [item for item in plan if item["section"] == "apex"]
        retreat = [item for item in plan if item["section"] == "retreat"]
        self.assertEqual(len(apex), 0)
        self.assertEqual(piece["story"]["intensity"]["last_bar"]-piece["story"]["intensity"]["first_bar"]+1,8)
        self.assertTrue(all(item["density"] == 0 for item in retreat))
        self.assertIn("question", piece["story"]["summary"])
        for metadata, item in zip(piece["bars"], plan):
            self.assertEqual(metadata["phrase"], item["phrase"])
            self.assertEqual(metadata["tension"], item["tension"])

    def test_motif_arrivals_belong_to_the_active_chord(self):
        piece = compose(83, 24, tonic=0)
        inspected = 0
        for bar, metadata in enumerate(piece["bars"]):
            arrivals = [n for n in piece["notes"] if n["bar"] == bar and n["role"] == "motif"
                        and abs(n["beat"] - bar * 4) < 0.001]
            if not arrivals:
                continue  # planned silences are part of the narrative
            inspected += 1
            quality = {"i": (3, 7), "ii°": (3, 6), "III": (4, 7),
                       "iv": (3, 7), "V": (4, 7), "V7": (4, 7, 10),
                       "VI": (4, 7), "VII": (4, 7), "I": (4, 7), "ii": (3, 7),
                       "iii": (3, 7), "IV": (4, 7), "vi": (3, 7), "vii°": (3, 6),
                       "v": (3, 7), "vi°": (3, 6), "iii°": (3, 6), "II": (4, 7), "#iv°": (3, 6), "vii": (3, 7)}[metadata["chord"]]
            tones = {(metadata["root"] + interval) % 12 for interval in (0, *quality)}
            self.assertIn(arrivals[0]["pitch"] % 12, tones)
        self.assertGreater(inspected, 8)

    def test_pianistic_timing_and_pedal_invariants(self):
        piece = compose(28, 32)
        notes = piece["notes"]
        self.assertEqual(notes, sorted(notes, key=lambda n: (n["start"], n["pitch"], n["role"])))
        last_end = {}
        for note in notes:
            self.assertGreaterEqual(note["pitch"], 29)
            self.assertLessEqual(note["pitch"], 96)
            self.assertGreater(note["duration"], 0)
            self.assertGreaterEqual(note["start"], 0)
            self.assertLessEqual(note["start"] + note["duration"], piece["duration"] + 0.001)
            self.assertGreaterEqual(note["grid_time"], 0)
            self.assertLessEqual(note["grid_time"], piece["duration"])
            self.assertLess(abs(note["start"] - note["grid_time"]), 0.09)
            if note["pitch"] in last_end:
                self.assertGreaterEqual(note["start"] + 1e-6, last_end[note["pitch"]])
            last_end[note["pitch"]] = note["start"] + note["duration"]
        pedals = piece["pedals"]
        self.assertEqual(pedals, sorted(pedals, key=lambda p: (p["time"], p["value"])))
        self.assertEqual(pedals[0]["value"], 0)
        self.assertEqual(pedals[-1]["value"], 0)
        self.assertGreater(sum(p["value"] == 127 for p in pedals), 4)
        for previous, bar in zip(piece["bars"], piece["bars"][1:]):
            if (bar["root"], bar["chord"]) == (previous["root"], previous["chord"]):
                continue
            self.assertTrue(any(p["value"] == 0 and 0 < bar["start"] - p["time"] < 0.12
                                for p in pedals), "pedal must clear before each harmony")

    def test_left_hand_releases_keys_before_wide_leaps(self):
        from piano_player.styles import STYLES
        right_hand = {"melody-harmony", "motif", "appoggiatura", "resolution", "inner-answer", "counter-melody",
                      "suspension-preparation", "suspension",
                      "suspension-resolution", "final-neighbor", "melodic-figure"}
        for style in STYLES:
            for seed in range(310, 320):
                piece = compose(seed, 48, style=style)
                held = []
                for note in piece["notes"]:
                    if note["role"] in right_hand:
                        continue
                    held = [n for n in held if n["start"] + n["duration"] > note["start"] + 1e-6]
                    for earlier in held:
                        self.assertLessEqual(abs(earlier["pitch"] - note["pitch"]), 16)
                    held.append(note)

    def test_sparse_devices_are_seeded_bounded_and_leave_recalled_motifs_exact(self):
        from piano_player.styles import STYLES
        seen = set()
        for style in STYLES:
            for seed in range(310, 330):
                piece = compose(seed, 48, style=style)
                roles = [note["role"] for note in piece["notes"]]
                seen.update(role for role in roles if role in {
                    "inner-answer", "suspension", "final-neighbor"})
                self.assertLessEqual(roles.count("inner-answer"), 4)
                self.assertLessEqual(roles.count("suspension"), 1)
                self.assertLessEqual(roles.count("final-neighbor"), 1)
                self.assertFalse(any(
                    device in {"inner-answer", "prepared-suspension"}
                    for bar in piece["bars"] if bar["section"] in ("retreat", "apex", "coda")
                    for device in bar["devices"]
                ))
        self.assertEqual(seen, {"inner-answer", "suspension", "final-neighbor"})

    def test_prepared_suspension_repeats_then_resolves_down_by_step(self):
        found = 0
        for seed in range(310, 350):
            piece = compose(seed, 48, style="driving")
            for index, bar in enumerate(piece["bars"]):
                if "prepared-suspension" not in bar["devices"]:
                    continue
                prep = [n for n in piece["notes"] if n["bar"] == index - 1
                        and n["role"] == "suspension-preparation"]
                held = [n for n in piece["notes"] if n["bar"] == index
                        and n["role"] == "suspension"]
                resolved = [n for n in piece["notes"] if n["bar"] == index
                            and n["role"] == "suspension-resolution"]
                self.assertEqual(len(prep), 1)
                self.assertEqual(len(held), 1)
                self.assertEqual(len(resolved), 1)
                self.assertEqual(prep[0]["pitch"], held[0]["pitch"])
                self.assertIn(held[0]["pitch"] - resolved[0]["pitch"], (1, 2))
                self.assertEqual(bar["chord"], "i")
                found += 1
        self.assertGreater(found, 20)

    def test_secondary_right_hand_notes_fit_with_sounding_melody(self):
        from piano_player.styles import STYLES
        secondary = {"melody-harmony", "inner-answer", "suspension-preparation", "suspension",
                     "suspension-resolution", "final-neighbor"}
        lead = {"motif", "appoggiatura", "resolution"}
        for style in STYLES:
            for bars in (16, 48, 96):
                for texture in (0, 1):
                    for seed in range(500, 517):
                        piece = compose(seed, bars, style=style,
                                        customization={"texture": texture})
                        suspension_counts = [sum(note["role"] == role for note in piece["notes"])
                                             for role in ("suspension-preparation", "suspension",
                                                          "suspension-resolution")]
                        self.assertIn(suspension_counts, ([0, 0, 0], [1, 1, 1]))
                        for note in piece["notes"]:
                            if note["role"] not in secondary:
                                continue
                            sounding = [other for other in piece["notes"]
                                        if other["role"] in lead
                                        and other["start"] <= note["start"] + 1e-6
                                        < other["start"] + other["duration"] - 1e-6]
                            for other in sounding:
                                self.assertLessEqual(abs(note["pitch"] - other["pitch"]), 16,
                                                     (style, bars, texture, seed, note, other))

    def test_development_has_local_arrivals_and_bounded_final_dominant(self):
        for bars in (32, 48, 80):
            piece = compose(310, bars, style="driving", harmonic_behavior="question")
            development = [b for b in piece["bars"] if b["section"] == "development"]
            self.assertTrue(any(b["cadence"] == "local-tonic" and b["chord"] == "i"
                                for b in development))
            run = 0
            for bar in development:
                run = run + 1 if bar["chord"] == "V7" else 0
                self.assertLessEqual(run, 2)

    def test_crest_preserves_phrase_rhythm_and_foreground(self):
        for style in ("spacious", "lyrical", "flowing", "driving", "unfolding"):
            for seed in range(100, 120):
                piece = compose(seed, 48, style=style)
                i=next(i for i,b in enumerate(piece['bars']) if b['section']=='release')
                for span in (range(i-2,i),range(i,i+2)):
                    lead=[n for n in piece['notes'] if n['bar'] in span and n['role']=='motif']
                    self.assertGreater(len(lead),1)
                    self.assertEqual(len(lead),len({n['beat'] for n in lead}))

    def test_rejects_undersized_form(self):
        with self.assertRaises(ValueError):
            compose(1, 15)

    def test_compressed_form_keeps_harmonic_motion(self):
        for seed in range(100):
            piece = compose(seed, 16)
            # A compact rocking/hovering piece may deliberately use a small
            # palette. It must still move and keep its actual closing cadence.
            self.assertGreaterEqual(len({bar['root'] for bar in piece['bars']}), 2)
            cadence = {'minor': ['V7', 'i'], 'major': ['V7', 'I'],
                       'dorian': ['IV', 'i'], 'mixolydian': ['VII', 'I'], 'lydian': ['II', 'I']}[piece.get('mode', 'minor')]
            self.assertEqual([b['chord'] for b in piece['bars'][-2:]], cadence)

    def test_profiles_have_materially_different_pace(self):
        slow = compose(41, 48, style="spacious")
        fast = compose(41, 48, style="driving")
        evolving = compose(41, 48, style="unfolding")
        self.assertGreater(slow["duration"], fast["duration"] * 1.7)
        self.assertGreater(len(fast["notes"]) / fast["duration"],
                           2 * len(slow["notes"]) / slow["duration"])
        tempi = [event["bpm"] for event in evolving["tempo_map"]]
        self.assertGreater(max(tempi) / min(tempi), 1.6)  # gradual travel without an isolated apex tempo jump
        self.assertEqual({compose(seed, 24)["character"] for seed in range(10)},
                         {"spacious", "lyrical", "flowing", "driving", "unfolding"})

    def test_seeded_arrangements_are_bounded_complete_and_repeatable(self):
        pieces = [compose(seed, 48, style="flowing") for seed in range(310, 320)]
        self.assertEqual({piece["arrangement"] for piece in pieces}, {"arch", "echo", "surge"})
        forms = {tuple(bar["section"] for bar in piece["bars"]) for piece in pieces}
        self.assertGreaterEqual(len(forms), 3)
        # Role order defines a form even when role capacities produce equal
        # duration lists. The labelled forms above must remain distinct.
        for seed, piece in zip(range(310, 320), pieces):
            self.assertEqual(piece, compose(seed, 48, style="flowing"))
            sections = [bar["section"] for bar in piece["bars"]]
            apex = sections.index("release") - 1
            self.assertEqual(sections.count("apex"), 0)
            self.assertGreaterEqual(apex, int(len(sections) * 0.58))
            self.assertLessEqual(apex, int(len(sections) * 0.76))
            self.assertEqual(sections[apex + 1:],
                             ["release"] * sections[apex + 1:].count("release")
                             + ["changed_return"] * sections[apex + 1:].count("changed_return")
                             + ["coda"] * sections[apex + 1:].count("coda"))
            self.assertEqual(piece["story"]["arrangement"], piece["arrangement"])
            self.assertTrue(all(bar["arrangement"] == piece["arrangement"] for bar in piece["bars"]))


if __name__ == "__main__":
    unittest.main()
