# 🎵 Music Recommender Simulation

## Project Summary

In this project you will build and explain a small music recommender system.

Your goal is to:

- Represent songs and a user "taste profile" as data
- Design a scoring rule that turns that data into recommendations
- Evaluate what your system gets right and wrong
- Reflect on how this mirrors real world AI recommenders

Replace this paragraph with your own summary of what your version does.

---

## How The System Works

Explain your design in plain language.



Real-world recommenders like Spotify and YouTube combine two ideas. Collaborative filtering looks at behavior: if listeners with tastes like yours liked a song, it may be recommended to you, using signals such as likes, skips and playlists. Content-based filtering looks at the songs themselves, comparing attributes like genre, mood, tempo and energy with music you already like. Real platforms do this at a much larger scale, learning from millions of listeners and billions of plays, and they learn what to weigh from that data, while my version uses a handful of weights I chose by hand. My version is content-based only, because it has a small catalog and a single user profile, with no listening history from other users to learn from. Each song is compared with the user's taste profile and given a score. The score gives a genre match and a mood match equal weight, and the remaining weight goes to how close the song’s energy is to the user’s target energy.

### Features used

**`Song`** (loaded from `data/songs.csv`):
- Used in scoring: `genre`, `mood`, `energy`
- Available for later experiments: `tempo_bpm`, `valence`, `danceability`, `acousticness`
- Identifying only: `id`, `title`, `artist`

**`UserProfile`:**
- `favorite_genre`
- `favorite_mood`
- `target_energy` (0 to 1)
- `likes_acoustic` (True or False), reserved to pair with `acousticness` in later experiments

### Algorithm Recipe

For each song in `data/songs.csv`, `score_song` adds up:

1. **Genre:** +0.35 for an exact match; when knowledge is loaded, a related genre earns 0.35 × its similarity.
2. **Mood:** +0.35 for an exact match; when knowledge is loaded, a related mood earns 0.35 × its similarity.
3. **Energy:** +0.30 × (1 − |song `energy` − `target_energy`|), so a perfect match earns the full 0.30 and larger gaps earn less.

Genre, mood, and energy retain their 0.35 / 0.35 / 0.30 weights. `src/retriever.py` loads the catalog's genre and mood relationships from `data/genre_relations.json` and `data/mood_descriptions.json`; the command-line runner loads them once and uses them for every profile. Calls that omit knowledge retain exact-match-only genre and mood scoring. `recommend_songs` scores every song, sorts from highest to lowest, and returns the top `k` with an explanation of why each scored as it did.

### Potential biases

- **Hand-authored relationships.** Retrieved genre and mood similarities broaden exact matches, but the relationships and similarities are manually specified rather than learned from listener behavior. Without loaded knowledge, genre and mood still use exact matching only.
- **A small, uneven catalog.** There are 18 songs but 15 genres, so for most listeners only one song can match their genre. Lofi has three songs and most other genres have one, so a lofi listener gets more good choices than, say, a rock listener, whose list falls off sharply after the first result or two.
- **Machine-generated data.** Eight of the 18 songs were written by an AI, and their numbers are plausible guesses, not measured audio features.
- **Unused signals.** Tempo, valence, danceability and acousticness are not in the score, and `likes_acoustic` is stored but ignored.
- **One taste profile.** A single favorite genre and mood can't represent someone who likes several kinds of music.



---

## Getting Started

### Setup

1. Create a virtual environment (optional but recommended):

   ```bash
   python -m venv .venv
   source .venv/bin/activate      # Mac or Linux
   .venv\Scripts\activate         # Windows

2. Install dependencies

```bash
pip install -r requirements.txt
```

3. Run the app:

```bash
python -m src.main
```

### Running Tests

Run the starter tests with:

```bash
pytest
```

You can add more tests in `tests/test_recommender.py`.

---

## Sample Recommendation Output

Paste a sample of your recommender's output here as a text block so a reader can see what it produces:

```
Loaded songs: 18
User profile: genre=pop, mood=happy, target energy=0.8

Top recommendations:
1. Sunrise City by Neon Echo - Score: 0.99
  - genre match (+0.35)
  - mood match (+0.35)
  - energy 0.82 vs target 0.80 (+0.29)

2. Rooftop Lights by Indigo Parade - Score: 0.64
  - mood match (+0.35)
  - energy 0.76 vs target 0.80 (+0.29)

3. Gym Hero by Max Pulse - Score: 0.61
  - genre match (+0.35)
  - energy 0.93 vs target 0.80 (+0.26)

4. Golden Hour Shuffle by The Brass Orchard - Score: 0.29
  - energy 0.76 vs target 0.80 (+0.29)

5. Night Drive Loop by Neon Echo - Score: 0.28
  - energy 0.75 vs target 0.80 (+0.28)
```

**Screenshot or video** *(optional)*: <!-- Insert a screenshot or demo video link here -->

---

## Experiments You Tried

Use this section to document the experiments you ran. For example:

- What happened when you changed the weight on genre from 2.0 to 0.5
- What happened when you added tempo or valence to the score
- How did your system behave for different types of users
### Experiment: weight shift (genre halved, energy doubled)

I changed the genre weight from 0.35 to 0.175 and the energy weight from 0.30 to 0.60, leaving mood at 0.35. The maximum score became 1.125 instead of 1.0. The ranking order changed for 4 of my 8 test profiles. The other 4 kept the same order with different scores.

- **High-Energy Pop:** Rooftop Lights (indie pop, happy) moved above Gym Hero (pop, intense). That seems more accurate for a pop/happy listener, because the mood match now counts for more than the genre match.
- **Chill Lofi:** Spacewalk Thoughts (ambient, chill) moved above Focus Flow (lofi, focused). That is different, but not clearly better.
- **Chill lofi at high energy:** after the two lofi songs, the rest of the list became high-energy songs from other genres (Storm Runner, Crystal Current, Gym Hero), so the energy preference overrode the lofi preference.
- **Classical/angry clash:** Winter Glass, the only classical song, dropped out of the top 5.

**Verdict:** the change made the system more energy-driven. A few results are arguably better, but most are just different. I reverted to 0.35 / 0.35 / 0.30 so the README recipe and the 1.0 maximum stay accurate.

---

## Limitations and Risks

Summarize some limitations of your recommender.

Examples:

- It only works on a tiny catalog
- It does not understand lyrics or language
- It might over favor one genre or mood

You will go deeper on this in your model card.

---

## Reflection

Read and complete `model_card.md`:

[**Model Card**](model_card.md)

Write 1 to 2 paragraphs here about what you learned:

- about how recommenders turn data into predictions
- about where bias or unfairness could show up in systems like this


