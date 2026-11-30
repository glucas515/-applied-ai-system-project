"""
Command line runner for the Music Recommender Simulation.

This file helps you quickly run and test your recommender.

You will implement the functions in recommender.py:
- load_songs
- score_song
- recommend_songs
"""

import logging
from pathlib import Path
import json

try:
    from src.guardrails import rate_confidence, validate_profile
    from src.recommender import load_songs, recommend_songs
    from src.retriever import load_knowledge
except ModuleNotFoundError:
    from guardrails import rate_confidence, validate_profile
    from recommender import load_songs, recommend_songs
    from retriever import load_knowledge


PROFILES = {
    "High-Energy Pop": {
        "favorite_genre": "pop",
        "favorite_mood": "happy",
        "target_energy": 0.90,
        "likes_acoustic": False,
    },
    "Chill Lofi": {
        "favorite_genre": "lofi",
        "favorite_mood": "chill",
        "target_energy": 0.38,
        "likes_acoustic": True,
    },
    "Deep Intense Rock": {
        "favorite_genre": "rock",
        "favorite_mood": "intense",
        "target_energy": 0.92,
        "likes_acoustic": False,
    },
    "Conflict: chill lofi at high energy": {
        "favorite_genre": "lofi",
        "favorite_mood": "chill",
        "target_energy": 0.90,
        "likes_acoustic": True,
    },
    "Mood not in catalog": {
        "favorite_genre": "pop",
        "favorite_mood": "sad",
        "target_energy": 0.90,
        "likes_acoustic": False,
    },
    "Genre and mood clash": {
        "favorite_genre": "classical",
        "favorite_mood": "angry",
        "target_energy": 0.90,
        "likes_acoustic": False,
    },
    "Acoustic fan": {
        "favorite_genre": "pop",
        "favorite_mood": "happy",
        "target_energy": 0.80,
        "likes_acoustic": True,
    },
    "Out-of-range energy": {
        "favorite_genre": "none",
        "favorite_mood": "sad",
        "target_energy": 2.00,
        "likes_acoustic": True,
    },
    "Missing field": {
        "favorite_genre": "pop",
        "favorite_mood": "happy",
        "likes_acoustic": False,
    },
    "Non-numeric energy": {
        "favorite_genre": "pop",
        "favorite_mood": "happy",
        "target_energy": "loud",
        "likes_acoustic": False,
    },
}


def main() -> None:
    log_directory = Path("logs")
    log_directory.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s - %(message)s",
        handlers=[logging.FileHandler(log_directory / "recommender.log", encoding="utf-8")],
    )
    logger = logging.getLogger("recommender.main")

    songs = load_songs("data/songs.csv")
    knowledge = None
    try:
        knowledge = load_knowledge(
            "data/genre_relations.json",
            "data/mood_descriptions.json",
        )
    except (FileNotFoundError, json.JSONDecodeError) as error:
        logger.warning("Knowledge data could not be loaded: %s", error)
        print("Knowledge data unavailable; continuing without it.")

    print(f"Loaded songs: {len(songs)}")

    for profile_name, user_prefs in PROFILES.items():
        print(f"\nProfile: {profile_name}")
        try:
            clean_prefs, warnings = validate_profile(user_prefs, songs, knowledge)
            for warning in warnings:
                print(f"Warning: {warning}")
                logger.warning("Profile %s warning: %s", profile_name, warning)

            recommendations = recommend_songs(
                clean_prefs,
                songs,
                k=5,
                knowledge=knowledge,
            )
            confidence_label, confidence_reason = rate_confidence(
                recommendations,
                warnings,
            )
            print(f"Confidence: {confidence_label} - {confidence_reason}")

            top_result = recommendations[0] if recommendations else None
            if top_result:
                top_song, top_score, _ = top_result
                logger.info(
                    "Profile %s: top result=%s by %s; score=%.2f",
                    profile_name,
                    top_song["title"],
                    top_song["artist"],
                    top_score,
                )
            else:
                logger.info("Profile %s: no recommendations", profile_name)
            logger.info(
                "Profile %s: confidence=%s; reason=%s",
                profile_name,
                confidence_label,
                confidence_reason,
            )

            print("Top recommendations:")
            for index, (song, score, explanation) in enumerate(recommendations, start=1):
                print(
                    f"{index}. {song['title']} by {song['artist']} "
                    f"- Score: {score:.2f}"
                )
                if explanation:
                    for reason in explanation.split("; "):
                        print(f"  - {reason}")
                else:
                    print("  - no matching reasons")
                if index < len(recommendations):
                    print()
        except ValueError as error:
            message = str(error)
            print(f"Profile rejected: {message}")
            logger.warning("Profile %s rejected: %s", profile_name, message)


if __name__ == "__main__":
    main()
