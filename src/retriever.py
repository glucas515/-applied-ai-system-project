"""Load and retrieve the recommender's genre and mood knowledge."""

import json
from typing import Dict, List, Tuple


def load_knowledge(genre_path: str, mood_path: str) -> Dict:
    """Load genre relations and mood descriptions into one knowledge dictionary."""
    with open(genre_path, encoding="utf-8") as genre_file:
        genre_relations = json.load(genre_file)
    with open(mood_path, encoding="utf-8") as mood_file:
        mood_descriptions = json.load(mood_file)
    return {
        "genre_relations": genre_relations,
        "mood_descriptions": mood_descriptions,
    }


def _find_label(records: Dict, label: str):
    """Find a mapping key without depending on label casing or surrounding spaces."""
    normalized_label = label.strip().casefold()
    return next(
        (value for key, value in records.items() if key.strip().casefold() == normalized_label),
        None,
    )


def _retrieve_related(records: List[Dict], label_field: str) -> List[Tuple[str, float, str]]:
    """Convert relation records to tuples ordered from highest to lowest similarity."""
    related = [
        (record[label_field], float(record["similarity"]), record["note"])
        for record in records
    ]
    return sorted(related, key=lambda relation: relation[1], reverse=True)


def retrieve_related_genres(genre: str, knowledge: Dict) -> List[Tuple[str, float, str]]:
    """Retrieve genres related to the given genre, most similar first."""
    relations = _find_label(knowledge["genre_relations"], genre)
    return _retrieve_related(relations or [], "genre")


def retrieve_related_moods(mood: str, knowledge: Dict) -> List[Tuple[str, float, str]]:
    """Retrieve moods related to the given mood, most similar first."""
    description = _find_label(knowledge["mood_descriptions"], mood)
    relations = description["related_moods"] if description else []
    return _retrieve_related(relations, "mood")
