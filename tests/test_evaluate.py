"""Tests for the end-to-end recommender evaluation cases."""

import logging

from src.evaluate import _evaluate_case, run_evaluation
from src.recommender import load_songs
from src.retriever import load_knowledge


def test_all_evaluation_cases_pass():
    """Run each predefined case and require every check to pass."""
    results = run_evaluation()

    assert all(result["passed"] for result in results)


def test_harness_fails_when_expected_rejection_is_accepted():
    """A valid profile must fail a case that expects a ValueError."""
    case = {
        "name": "Valid profile expected to reject",
        "profile": {
            "favorite_genre": "pop",
            "favorite_mood": "happy",
            "target_energy": 0.9,
        },
        "expected": {"rejection": "ValueError"},
    }
    songs = load_songs("data/songs.csv")
    knowledge = load_knowledge(
        "data/genre_relations.json",
        "data/mood_descriptions.json",
    )

    result = _evaluate_case(case, songs, knowledge, logging.getLogger(__name__))

    assert not result["passed"]
