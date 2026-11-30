from src.recommender import Song, UserProfile, Recommender, score_song
from src.retriever import load_knowledge, retrieve_related_genres

def make_small_recommender() -> Recommender:
    songs = [
        Song(
            id=1,
            title="Test Pop Track",
            artist="Test Artist",
            genre="pop",
            mood="happy",
            energy=0.8,
            tempo_bpm=120,
            valence=0.9,
            danceability=0.8,
            acousticness=0.2,
        ),
        Song(
            id=2,
            title="Chill Lofi Loop",
            artist="Test Artist",
            genre="lofi",
            mood="chill",
            energy=0.4,
            tempo_bpm=80,
            valence=0.6,
            danceability=0.5,
            acousticness=0.9,
        ),
    ]
    return Recommender(songs)


def test_recommend_returns_songs_sorted_by_score():
    user = UserProfile(
        favorite_genre="pop",
        favorite_mood="happy",
        target_energy=0.8,
        likes_acoustic=False,
    )
    rec = make_small_recommender()
    results = rec.recommend(user, k=2)

    assert len(results) == 2
    # Starter expectation: the pop, happy, high energy song should score higher
    assert results[0].genre == "pop"
    assert results[0].mood == "happy"


def test_explain_recommendation_returns_non_empty_string():
    user = UserProfile(
        favorite_genre="pop",
        favorite_mood="happy",
        target_energy=0.8,
        likes_acoustic=False,
    )
    rec = make_small_recommender()
    song = rec.songs[0]

    explanation = rec.explain_recommendation(user, song)
    assert isinstance(explanation, str)
    assert explanation.strip() != ""


def test_related_genres_are_retrieved_in_similarity_order():
    knowledge = load_knowledge("data/genre_relations.json", "data/mood_descriptions.json")

    related = retrieve_related_genres(" POP ", knowledge)

    assert related == sorted(related, key=lambda relation: relation[1], reverse=True)
    assert related[0][0] == "indie pop"


def test_related_genre_scores_higher_with_knowledge():
    user = {"favorite_genre": "rock", "favorite_mood": "none", "target_energy": 0.5}
    song = {"genre": "metal", "mood": "none", "energy": 0.5}
    knowledge = load_knowledge("data/genre_relations.json", "data/mood_descriptions.json")

    without_knowledge, _ = score_song(user, song)
    with_knowledge, reasons = score_song(user, song, knowledge)

    assert with_knowledge > without_knowledge
    assert any(reason.startswith("related genre: metal ~ rock (0.6, +0.21):") for reason in reasons)


def test_exact_genre_match_still_outranks_related_match():
    user = {"favorite_genre": "rock", "favorite_mood": "none", "target_energy": 0.5}
    exact_song = {"genre": "rock", "mood": "none", "energy": 0.5}
    related_song = {"genre": "metal", "mood": "none", "energy": 0.5}
    knowledge = load_knowledge("data/genre_relations.json", "data/mood_descriptions.json")

    exact_score, _ = score_song(user, exact_song, knowledge)
    related_score, _ = score_song(user, related_song, knowledge)

    assert exact_score > related_score


def test_none_knowledge_preserves_existing_score():
    user = {"favorite_genre": "rock", "favorite_mood": "chill", "target_energy": 0.5}
    song = {"genre": "metal", "mood": "relaxed", "energy": 0.5}

    assert score_song(user, song, knowledge=None) == (
        0.3,
        ["energy 0.50 vs target 0.50 (+0.30)"],
    )
