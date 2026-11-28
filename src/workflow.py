"""Retrieve, rank, and verify tracks against explicit listener preferences."""

import logging
import math
from dataclasses import dataclass

from .recommender import recommend_songs


LOGGER = logging.getLogger(__name__)
ENERGY_TOLERANCE = 0.20
TRACK_LIMIT = 5
MOOD_ALIASES = {"sad": "melancholic", "upbeat": "happy"}


@dataclass(frozen=True)
class ListeningRequest:
    genre: str
    mood: str
    energy: float
    allow_alternatives: bool = False


@dataclass(frozen=True)
class Track:
    title: str
    artist: str
    score: float
    explanation: str
    mood_match: bool
    tradeoffs: tuple[str, ...]


@dataclass(frozen=True)
class Result:
    status: str
    catalog_size: int
    exact_count: int
    notes: tuple[str, ...]
    tracks: tuple[Track, ...]


def _label(value: str) -> str:
    return " ".join(value.casefold().split())


def validate_catalog(songs: list[dict]) -> None:
    ids = set()
    for song in songs:
        if song["id"] <= 0 or song["id"] in ids:
            raise ValueError("Catalog track IDs must be positive and unique.")
        if any(not song[field].strip() for field in ("title", "artist", "genre", "mood")):
            raise ValueError("Catalog contains a track with missing text fields.")
        if not 0 <= song["energy"] <= 1:
            raise ValueError("Catalog track energy must be between 0 and 1.")
        ids.add(song["id"])


def _tradeoffs(song: dict, genre: str, mood: str, energy: float) -> tuple[str, ...]:
    gaps = []
    if song["mood"] != mood:
        gaps.append(f"mood {song['mood']} instead of {mood}")
    if song["genre"] != genre:
        gaps.append(f"genre {song['genre']} instead of {genre}")
    delta = round(abs(song["energy"] - energy), 12)
    if delta > ENERGY_TOLERANCE:
        gaps.append(f"energy gap {delta:.2f} exceeds {ENERGY_TOLERANCE:.2f}")
    return tuple(gaps)


def recommend(request: ListeningRequest, songs: list[dict]) -> Result:
    """Apply the coverage check to the live output of the original ranker."""
    genre, requested_mood = _label(request.genre), _label(request.mood)
    if not genre or not requested_mood:
        raise ValueError("Provide both a genre and a mood.")
    if not math.isfinite(request.energy) or not 0 <= request.energy <= 1:
        raise ValueError("Target energy must be a number between 0 and 1.")
    validate_catalog(songs)
    catalog = [
        dict(song, genre=_label(song["genre"]), mood=_label(song["mood"]))
        for song in songs
    ]
    moods = {song["mood"] for song in catalog}
    mood = requested_mood
    if requested_mood not in moods and MOOD_ALIASES.get(requested_mood) in moods:
        mood = MOOD_ALIASES[requested_mood]

    notes = []
    if mood != requested_mood:
        notes.append(f"Interpreted mood '{requested_mood}' as '{mood}'.")
    if not catalog:
        notes.append("The catalog is empty.")
    else:
        if mood not in moods:
            notes.append(f"The catalog has no tracks labeled '{mood}'.")
        if not any(song["genre"] == genre for song in catalog):
            notes.append(f"The catalog has no tracks in genre '{genre}'.")

    prefs = {"genre": genre, "mood": mood, "energy": request.energy}
    ranked = recommend_songs(prefs, catalog, k=len(catalog))
    checked = [
        Track(
            song["title"], song["artist"], score, reason, song["mood"] == mood,
            _tradeoffs(song, genre, mood, request.energy),
        )
        for song, score, reason in ranked
    ]
    exact = [track for track in checked if not track.tradeoffs]
    if exact:
        status, tracks = "matched", exact[:TRACK_LIMIT]
    elif checked and request.allow_alternatives:
        status = "alternatives"
        tracks = sorted(checked, key=lambda track: not track.mood_match)[:TRACK_LIMIT]
        notes.append("No tracks meet all preferences. Alternatives with the requested mood appear first.")
    else:
        status, tracks = "no_match", []
        if checked:
            notes.append("No tracks meet all preferences. Use --allow-alternatives to see partial matches.")

    LOGGER.info("status=%s catalog=%d matches=%d shown=%d", status, len(catalog), len(exact), len(tracks))
    return Result(status, len(catalog), len(exact), tuple(notes), tuple(tracks))
