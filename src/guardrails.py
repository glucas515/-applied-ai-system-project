"""Validation, warning, and confidence helpers for the music recommender."""

import logging
from numbers import Real
from typing import Dict, Iterable, List, Optional, Tuple


logger = logging.getLogger("recommender.guardrails")


def validate_profile(
    user_prefs: Dict,
    songs: Iterable[Dict],
    knowledge: Optional[Dict] = None,
) -> Tuple[Dict, List[str]]:
    """Return a normalized copy of a profile and any catalog warnings."""
    warnings: List[str] = []

    for field in ("favorite_genre", "favorite_mood", "target_energy"):
        if field not in user_prefs:
            raise ValueError("Missing required profile field: " + field)

    target_energy = user_prefs["target_energy"]
    if isinstance(target_energy, bool) or not isinstance(target_energy, Real):
        raise ValueError("target_energy must be a number")

    clean_prefs = dict(user_prefs)
    clean_prefs["favorite_genre"] = str(clean_prefs["favorite_genre"]).strip().casefold()
    clean_prefs["favorite_mood"] = str(clean_prefs["favorite_mood"]).strip().casefold()

    clamped_energy = min(1.0, max(0.0, float(target_energy)))
    if clamped_energy != float(target_energy):
        warnings.append(
            f"target_energy {float(target_energy)} was clamped to "
            f"{clamped_energy}"
        )
    clean_prefs["target_energy"] = clamped_energy

    song_catalog = list(songs)
    catalog_genres = {
        str(song["genre"]).strip().casefold()
        for song in song_catalog
        if "genre" in song
    }
    catalog_moods = {
        str(song["mood"]).strip().casefold()
        for song in song_catalog
        if "mood" in song
    }

    if clean_prefs["favorite_genre"] not in catalog_genres:
        warnings.append(
            f"Favorite genre '{clean_prefs['favorite_genre']}' is not in the catalog"
        )

    favorite_mood = clean_prefs["favorite_mood"]
    if favorite_mood not in catalog_moods:
        warning = f"Favorite mood '{favorite_mood}' is not in the catalog"
        descriptions = (
            knowledge.get("mood_descriptions", {})
            if knowledge is not None
            else {}
        )
        suggestions = []
        for catalog_mood in sorted(catalog_moods):
            record = next(
                (
                    value
                    for key, value in descriptions.items()
                    if str(key).strip().casefold() == catalog_mood
                ),
                None,
            )
            if record and favorite_mood in str(record.get("description", "")).casefold():
                suggestions.append(catalog_mood)
        if suggestions:
            warning += "; suggested catalog mood: " + ", ".join(suggestions)
        warnings.append(warning)

    logger.debug("Validated profile; warnings: %s", warnings)
    return clean_prefs, warnings


def rate_confidence(
    recommendations: List,
    warnings: List[str],
) -> Tuple[str, str]:
    """Return a confidence label and one-sentence explanation."""
    if recommendations:
        first = recommendations[0]
        top_score = float(first[1] if isinstance(first, tuple) else first.get("score", 0.0))
    else:
        top_score = 0.0

    strong_matches = 0
    for recommendation in recommendations[:5]:
        score = (
            recommendation[1]
            if isinstance(recommendation, tuple)
            else recommendation.get("score", 0.0)
        )
        if float(score) >= 0.60:
            strong_matches += 1

    if top_score >= 0.85 and strong_matches >= 4:
        label = "High"
    elif top_score >= 0.60:
        label = "Medium"
    else:
        label = "Low"

    if warnings:
        label = {"High": "Medium", "Medium": "Low", "Low": "Low"}[label]

    reason = (
        f"The top score is {top_score:.2f}, with {strong_matches} strong matches "
        "among the top 5."
    )
    return label, reason
