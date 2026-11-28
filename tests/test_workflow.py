"""Check ranking, coverage decisions, and the actual command-line interface."""

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from src.main import CATALOG
from src.recommender import load_songs, recommend_songs
from src.workflow import ListeningRequest, recommend
import test_recommender


class RecommendationTests(unittest.TestCase):
    def setUp(self):
        self.songs = load_songs(CATALOG)

    def test_original_ranker(self):
        test_recommender.test_recommend_returns_songs_sorted_by_score()
        test_recommender.test_explain_recommendation_returns_non_empty_string()

    def test_covered_request_returns_only_full_matches(self):
        result = recommend(ListeningRequest("lofi", "chill", 0.40), self.songs)
        self.assertEqual((result.status, result.exact_count), ("matched", 2))
        self.assertEqual([track.title for track in result.tracks], ["Midnight Coding", "Library Rain"])
        self.assertEqual([track.score for track in result.tracks], [99.40, 98.50])
        self.assertTrue(all(not track.tradeoffs for track in result.tracks))

    def test_matching_result_does_not_pad_with_alternatives(self):
        result = recommend(ListeningRequest("pop", "happy", 0.80, True), self.songs)
        self.assertEqual([track.title for track in result.tracks], ["Sunrise City"])

    def test_original_failure_is_blocked(self):
        original = recommend_songs({"genre": "pop", "mood": "sad", "energy": 0.90}, self.songs)
        self.assertEqual(original[0][0]["title"], "Gym Hero")
        result = recommend(ListeningRequest("pop", "sad", 0.90), self.songs)
        self.assertEqual((result.status, result.tracks), ("no_match", ()))
        self.assertIn("Interpreted mood 'sad' as 'melancholic'.", result.notes)

    def test_opt_in_discloses_tradeoffs(self):
        result = recommend(ListeningRequest("pop", "sad", 0.90, True), self.songs)
        self.assertEqual((result.status, result.exact_count, len(result.tracks)), ("alternatives", 0, 5))
        self.assertTrue(all(track.tradeoffs for track in result.tracks))
        self.assertEqual(result.tracks[0].title, "Low Lantern")
        self.assertEqual(
            result.tracks[0].tradeoffs,
            ("genre trip hop instead of pop", "energy gap 0.45 exceeds 0.20"),
        )

    def test_unrecognized_mood_is_reported(self):
        result = recommend(ListeningRequest("pop", "cosmic", 0.80), self.songs)
        self.assertEqual(result.status, "no_match")
        self.assertIn("The catalog has no tracks labeled 'cosmic'.", result.notes)

    def test_normalization_and_exact_label_precedence(self):
        request = ListeningRequest("  TRIP   HOP ", " SAD ", 0.45)
        self.assertEqual(recommend(request, self.songs).tracks[0].title, "Low Lantern")
        with_exact_label = self.songs + [dict(self.songs[0], id=99, genre="trip hop", mood="sad", energy=0.45)]
        self.assertEqual(recommend(request, with_exact_label).notes, ())
        self.assertEqual(recommend(request, with_exact_label).tracks[0].title, "Sunrise City")

    def test_energy_boundary(self):
        song = dict(self.songs[0], energy=0.70)
        request = ListeningRequest("pop", "happy", 0.90)
        self.assertEqual(recommend(request, [song]).status, "matched")
        self.assertEqual(recommend(request, [dict(song, energy=0.69)]).status, "no_match")

    def test_ties_and_repeated_runs(self):
        request = ListeningRequest("pop", "happy", 0.80)
        songs = [dict(self.songs[0], id=99, title="Higher ID"), self.songs[0]]
        result = recommend(request, songs)
        self.assertEqual(result, recommend(request, songs[::-1]))
        self.assertEqual([track.title for track in result.tracks], ["Sunrise City", "Higher ID"])

    def test_empty_catalog_stays_empty_even_with_opt_in(self):
        result = recommend(ListeningRequest("pop", "happy", 0.80, True), [])
        self.assertEqual((result.status, result.notes, result.tracks), ("no_match", ("The catalog is empty.",), ()))

    def test_invalid_input_and_catalog_rows_are_rejected(self):
        for energy in (float("nan"), float("inf"), -0.01, 1.01):
            with self.subTest(energy=energy), self.assertRaisesRegex(ValueError, "Target energy"):
                recommend(ListeningRequest("pop", "happy", energy), self.songs)
        with self.assertRaisesRegex(ValueError, "Provide both"):
            recommend(ListeningRequest(" ", "happy", 0.80), self.songs)
        with self.assertRaisesRegex(ValueError, "positive and unique"):
            recommend(ListeningRequest("pop", "happy", 0.80), [self.songs[0]] * 2)


class CommandLineTests(unittest.TestCase):
    def run_cli(self, *arguments):
        return subprocess.run(
            [sys.executable, "-m", "src.main", *arguments],
            cwd=CATALOG.parents[1], capture_output=True, text=True, check=False,
        )

    def test_custom_request_uses_live_coverage_check(self):
        result = self.run_cli("--genre", "pop", "--mood", "sad", "--energy", "0.90", "--verbose")
        self.assertEqual(result.returncode, 0)
        self.assertIn("Status: no_match (0/18", result.stdout)
        self.assertNotIn("Gym Hero", result.stdout)
        self.assertIn("INFO status=no_match catalog=18 matches=0 shown=0", result.stderr)

    def test_invalid_preferences_fail_without_traceback(self):
        for arguments in (("--genre", "pop"), ("--genre", "pop", "--mood", "sad", "--energy", "nan")):
            with self.subTest(arguments=arguments):
                result = self.run_cli(*arguments)
                self.assertEqual(result.returncode, 2)
                self.assertNotIn("Traceback", result.stderr)

    def test_missing_and_malformed_catalog_fail_cleanly(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.csv"
            for malformed in (False, True):
                with self.subTest(malformed=malformed):
                    if malformed:
                        path.write_text("id,title\ninvalid,broken\n", encoding="utf-8")
                    result = self.run_cli("--catalog", str(path))
                    self.assertEqual(result.returncode, 2)
                    self.assertIn("Could not load a valid catalog", result.stderr)
                    self.assertNotIn("Traceback", result.stderr)
