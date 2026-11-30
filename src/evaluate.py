"""Run deterministic evaluation checks against the music recommender pipeline."""

import logging
from pathlib import Path
import sys

from src.guardrails import rate_confidence, validate_profile
from src.recommender import load_songs, recommend_songs
from src.retriever import load_knowledge


CASES = [
    {
        "name": "High-Energy Pop",
        "profile": {
            "favorite_genre": "pop",
            "favorite_mood": "happy",
            "target_energy": 0.90,
            "likes_acoustic": False,
        },
        "expected": {"top_title": "Sunrise City", "confidence": "Medium"},
    },
    {
        "name": "Chill Lofi",
        "profile": {
            "favorite_genre": "lofi",
            "favorite_mood": "chill",
            "target_energy": 0.38,
            "likes_acoustic": True,
        },
        "expected": {
            "top_titles_set": ["Library Rain", "Midnight Coding"],
            "confidence": "High",
        },
    },
    {
        "name": "Deep Intense Rock",
        "profile": {
            "favorite_genre": "rock",
            "favorite_mood": "intense",
            "target_energy": 0.92,
            "likes_acoustic": False,
        },
        "expected": {
            "top_title": "Storm Runner",
            "top3_contains": "Iron Comet",
            "confidence": "Medium",
        },
    },
    {
        "name": "Conflict",
        "profile": {
            "favorite_genre": "lofi",
            "favorite_mood": "chill",
            "target_energy": 0.90,
            "likes_acoustic": True,
        },
        "expected": {"top_genre": "lofi"},
    },
    {
        "name": "Mood not in catalog",
        "profile": {
            "favorite_genre": "pop",
            "favorite_mood": "sad",
            "target_energy": 0.90,
            "likes_acoustic": False,
        },
        "expected": {"warning_contains": "melancholic", "confidence": "Low"},
    },
    {
        "name": "Genre and mood clash",
        "profile": {
            "favorite_genre": "classical",
            "favorite_mood": "angry",
            "target_energy": 0.90,
            "likes_acoustic": False,
        },
        "expected": {"top_title": "Iron Comet", "no_warnings": True},
    },
    {
        "name": "Out-of-range energy",
        "profile": {
            "favorite_genre": "none",
            "favorite_mood": "sad",
            "target_energy": 2.0,
            "likes_acoustic": True,
        },
        "expected": {
            "warning_contains": "clamped",
            "top_score_positive": True,
            "confidence": "Low",
        },
    },
    {
        "name": "Missing field",
        "profile": {
            "favorite_genre": "pop",
            "favorite_mood": "happy",
            "likes_acoustic": False,
        },
        "expected": {"rejection": "ValueError"},
    },
    {
        "name": "Non-numeric energy",
        "profile": {
            "favorite_genre": "pop",
            "favorite_mood": "happy",
            "target_energy": "loud",
            "likes_acoustic": False,
        },
        "expected": {"rejection": "ValueError"},
    },
    {
        "name": "Consistency",
        "profile": {
            "favorite_genre": "lofi",
            "favorite_mood": "chill",
            "target_energy": 0.38,
            "likes_acoustic": True,
        },
        "expected": {"consistent": True},
    },
    {
        "name": "Retrieval impact",
        "profile": {
            "favorite_genre": "rock",
            "favorite_mood": "intense",
            "target_energy": 0.92,
            "likes_acoustic": False,
        },
        "expected": {"retrieval_song": "Iron Comet"},
    },
]


def _configure_logging():
    log_directory = Path("logs")
    log_directory.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s - %(message)s",
        handlers=[
            logging.FileHandler(log_directory / "recommender.log", encoding="utf-8")
        ],
    )
    return logging.getLogger("recommender.evaluate")


def _run_pipeline(profile, songs, knowledge):
    clean_profile, warnings = validate_profile(profile, songs, knowledge)
    recommendations = recommend_songs(
        clean_profile,
        songs,
        k=5,
        knowledge=knowledge,
    )
    confidence, reason = rate_confidence(recommendations, warnings)
    return {
        "warnings": warnings,
        "recommendations": recommendations,
        "confidence": confidence,
        "confidence_reason": reason,
    }


def _format_recommendation(result):
    if not result["recommendations"]:
        return "no recommendations"
    song, score, _ = result["recommendations"][0]
    return f"top={song['title']} ({score:.2f}), confidence={result['confidence']}"


def _evaluate_case(case, songs, knowledge, logger):
    expected = case["expected"]
    facts = ""
    try:
        result = _run_pipeline(case["profile"], songs, knowledge)
    except ValueError as error:
        if expected.get("rejection") == "ValueError":
            passed = True
            facts = f"rejected with ValueError: {error}"
            happened = facts
        else:
            passed = False
            happened = f"unexpected ValueError: {error}"
    else:
        recommendations = result["recommendations"]
        warnings = result["warnings"]
        facts = _format_recommendation(result)
        if "rejection" in expected:
            passed = False
            happened = "profile was accepted but should have been rejected"
        else:
            checks = []
            if "top_title" in expected:
                checks.append(
                    bool(recommendations)
                    and recommendations[0][0]["title"] == expected["top_title"]
                )
            if "top_titles_set" in expected:
                titles = {song["title"] for song, _, _ in recommendations[:2]}
                checks.append(titles == set(expected["top_titles_set"]))
            if "top3_contains" in expected:
                checks.append(
                    expected["top3_contains"]
                    in [song["title"] for song, _, _ in recommendations[:3]]
                )
            if "top_genre" in expected:
                checks.append(
                    bool(recommendations)
                    and recommendations[0][0]["genre"] == expected["top_genre"]
                )
            if "confidence" in expected:
                checks.append(result["confidence"] == expected["confidence"])
            if "warning_contains" in expected:
                warning_text = " ".join(warnings).casefold()
                checks.append(expected["warning_contains"].casefold() in warning_text)
            if expected.get("no_warnings"):
                checks.append(not warnings)
            if expected.get("top_score_positive"):
                checks.append(bool(recommendations) and recommendations[0][1] > 0)
            if expected.get("consistent"):
                repeated = _run_pipeline(case["profile"], songs, knowledge)[
                    "recommendations"
                ]
                first_results = [
                    (song["title"], score) for song, score, _ in recommendations
                ]
                repeated_results = [
                    (song["title"], score) for song, score, _ in repeated
                ]
                identical = first_results == repeated_results
                checks.append(identical)
                if identical:
                    facts += "; identical titles and scores on repeat"
                else:
                    facts += "; results differ on repeat"
            if "retrieval_song" in expected:
                song_title = expected["retrieval_song"]
                without_knowledge = _run_pipeline(
                    case["profile"], songs, None
                )["recommendations"]
                with_knowledge = recommendations
                without_item = next(
                    (
                        item
                        for item in without_knowledge
                        if item[0]["title"] == song_title
                    ),
                    None,
                )
                with_item = next(
                    (
                        item
                        for item in with_knowledge
                        if item[0]["title"] == song_title
                    ),
                    None,
                )
                checks.append(
                    without_item is not None
                    and with_item is not None
                    and with_item[1] > without_item[1]
                    and with_knowledge.index(with_item)
                    < without_knowledge.index(without_item)
                )
                if without_item and with_item:
                    facts += (
                        f"; {song_title} rank/score "
                        f"{without_knowledge.index(without_item) + 1}/"
                        f"{without_item[1]:.2f}"
                        f" -> {with_knowledge.index(with_item) + 1}/"
                        f"{with_item[1]:.2f}"
                    )
            if checks:
                passed = all(checks)
                happened = facts
            else:
                passed = False
                happened = "no checks ran"

    if passed:
        line = f"[PASS] {case['name']} | {facts}"
    else:
        line = (
            f"[FAIL] {case['name']} | expected={expected} | happened={happened}"
        )
    print(line)
    logger.info("%s", line)
    return {"name": case["name"], "passed": passed, "facts": facts}


def _print_retrieval_impact(songs, knowledge):
    print("\nRetrieval impact")
    print(f"{'Profile':<22} | {'knowledge=None':<64} | with retrieval")
    for case_name in ("Deep Intense Rock", "High-Energy Pop"):
        case = next(case for case in CASES if case["name"] == case_name)
        without = _run_pipeline(case["profile"], songs, None)["recommendations"][:3]
        with_knowledge = _run_pipeline(
            case["profile"], songs, knowledge
        )["recommendations"][:3]
        without_text = ", ".join(
            f"{song['title']} ({score:.2f})" for song, score, _ in without
        )
        with_text = ", ".join(
            f"{song['title']} ({score:.2f})" for song, score, _ in with_knowledge
        )
        print(f"{case_name:<22} | {without_text:<64} | {with_text}")


def run_evaluation():
    """Run all predefined checks, print a report, and return their results."""
    logger = _configure_logging()
    songs = load_songs("data/songs.csv")
    knowledge = load_knowledge(
        "data/genre_relations.json",
        "data/mood_descriptions.json",
    )

    results = [
        _evaluate_case(case, songs, knowledge, logger)
        for case in CASES
    ]
    _print_retrieval_impact(songs, knowledge)
    passed_count = sum(result["passed"] for result in results)
    print(f"\nSummary: {passed_count}/{len(results)} checks passed")
    return results


def main():
    results = run_evaluation()
    if not all(result["passed"] for result in results):
        sys.exit(1)


if __name__ == "__main__":
    main()
