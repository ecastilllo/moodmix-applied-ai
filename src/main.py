"""Run the MoodMix music recommender from the command line."""

import argparse
import csv
import logging
from pathlib import Path

from .recommender import load_songs
from .workflow import ListeningRequest, recommend, validate_catalog


LOGGER = logging.getLogger(__name__)
CATALOG = Path(__file__).resolve().parents[1] / "data" / "songs.csv"
PROFILES = {
    "High-Energy Pop": ListeningRequest("pop", "happy", 0.80),
    "Chill Lofi": ListeningRequest("lofi", "chill", 0.40),
    "Intense Rock": ListeningRequest("rock", "intense", 0.90),
    "High-Energy Sad Pop": ListeningRequest("pop", "sad", 0.90),
}


def print_recommendations(request: ListeningRequest, songs: list[dict]) -> None:
    result = recommend(request, songs)
    print(f"Request: {request.genre.strip()} / {request.mood.strip()} / energy {request.energy:.2f}")
    print(f"Status: {result.status} ({result.exact_count}/{result.catalog_size} tracks meet all preferences)")
    for note in result.notes:
        print(note)
    for rank, track in enumerate(result.tracks, start=1):
        print(f"{rank}. {track.title} by {track.artist} - {track.score:.2f}/100")
        print(f"   Score breakdown: {track.explanation}")
        if track.tradeoffs:
            print(f"   Tradeoffs: {'; '.join(track.tradeoffs)}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--genre", help="Preferred genre, such as lofi or indie pop.")
    parser.add_argument("--mood", help="Preferred track mood, such as chill or happy.")
    parser.add_argument("--energy", type=float, help="Target energy on a 0 to 1 scale.")
    parser.add_argument(
        "--allow-alternatives", action="store_true",
        help="Show labeled partial matches when no track meets all preferences.",
    )
    parser.add_argument("--evaluate", action="store_true", help="Run the four original evaluation profiles.")
    parser.add_argument("--catalog", type=Path, default=CATALOG, help="Path to a catalog CSV.")
    parser.add_argument("--verbose", action="store_true", help="Log match counts and result status to stderr.")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO if args.verbose else logging.WARNING, format="%(levelname)s %(message)s")

    preferences = (args.genre, args.mood, args.energy)
    supplied = sum(value is not None for value in preferences)
    if supplied not in (0, 3):
        parser.error("--genre, --mood, and --energy must be supplied together.")
    if args.evaluate and (supplied or args.allow_alternatives):
        parser.error("--evaluate uses fixed profiles and cannot be combined with custom preferences or alternatives.")

    try:
        songs = load_songs(args.catalog)
        validate_catalog(songs)
    except (OSError, csv.Error, KeyError, TypeError, ValueError) as error:
        LOGGER.error("Could not load a valid catalog (%s). Check the path and CSV fields.", type(error).__name__)
        return 2

    try:
        if args.evaluate:
            for name, request in PROFILES.items():
                print(f"\n=== {name} ===")
                print_recommendations(request, songs)
        else:
            genre, mood, energy = preferences if supplied else ("pop", "happy", 0.80)
            print_recommendations(ListeningRequest(genre, mood, energy, args.allow_alternatives), songs)
    except ValueError as error:
        LOGGER.error("%s", error)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
