import pytest

from src.guardrails import rate_confidence, validate_profile


SONGS = [
    {"genre": "pop", "mood": "happy"},
    {"genre": "lofi", "mood": "chill"},
    {"genre": "classical", "mood": "melancholic"},
]

KNOWLEDGE = {
    "mood_descriptions": {
        "happy": {"description": "A cheerful mood."},
        "chill": {"description": "A calm mood."},
        "melancholic": {"description": "A subdued, thoughtful mood with a touch of sadness."},
    }
}


def test_energy_above_one_is_clamped_with_warning():
    prefs = {"favorite_genre": "pop", "favorite_mood": "happy", "target_energy": 2.0}

    clean, warnings = validate_profile(prefs, SONGS, KNOWLEDGE)

    assert clean["target_energy"] == 1.0
    assert any("2.0" in warning and "1.0" in warning for warning in warnings)


def test_missing_field_raises_value_error():
    prefs = {"favorite_genre": "pop", "favorite_mood": "happy"}

    with pytest.raises(ValueError, match="target_energy"):
        validate_profile(prefs, SONGS, KNOWLEDGE)


def test_non_numeric_energy_raises_value_error():
    prefs = {"favorite_genre": "pop", "favorite_mood": "happy", "target_energy": "loud"}

    with pytest.raises(ValueError, match="target_energy"):
        validate_profile(prefs, SONGS, KNOWLEDGE)


def test_unknown_sad_mood_warns_and_suggests_melancholic():
    prefs = {"favorite_genre": "pop", "favorite_mood": "sad", "target_energy": 0.5}

    _, warnings = validate_profile(prefs, SONGS, KNOWLEDGE)

    warning = " ".join(warnings)
    assert "sad" in warning
    assert "melancholic" in warning


def test_unknown_genre_warns():
    prefs = {"favorite_genre": "metal", "favorite_mood": "happy", "target_energy": 0.5}

    _, warnings = validate_profile(prefs, SONGS, KNOWLEDGE)

    assert any("metal" in warning and "genre" in warning.lower() for warning in warnings)


def test_original_profile_is_not_changed():
    prefs = {
        "favorite_genre": " POP ",
        "favorite_mood": " HAPPY ",
        "target_energy": 2.0,
    }
    original = dict(prefs)

    clean, _ = validate_profile(prefs, SONGS, KNOWLEDGE)

    assert prefs == original
    assert clean is not prefs
    assert clean["favorite_genre"] == "pop"
    assert clean["favorite_mood"] == "happy"


def test_three_confidence_labels():
    high = [({"title": str(i)}, 0.90 - i * 0.05, "") for i in range(5)]
    medium = [({"title": str(i)}, 0.70 - i * 0.05, "") for i in range(5)]
    low = [({"title": str(i)}, 0.50 - i * 0.05, "") for i in range(5)]

    assert rate_confidence(high, [])[0] == "High"
    assert rate_confidence(medium, [])[0] == "Medium"
    assert rate_confidence(low, [])[0] == "Low"


def test_warning_lowers_confidence_one_level():
    high = [({"title": str(i)}, 0.90 - i * 0.05, "") for i in range(5)]
    medium = [({"title": str(i)}, 0.70 - i * 0.05, "") for i in range(5)]

    assert rate_confidence(high, ["warning"])[0] == "Medium"
    assert rate_confidence(medium, ["warning"])[0] == "Low"
