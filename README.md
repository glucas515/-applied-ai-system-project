# 🎵 VibeMatch 1.0: Music Recommender (Applied AI System)

VibeMatch ranks songs from a small catalog for one listener profile and explains every score. This version extends my earlier **Music Recommender Simulation** into a more reliable applied AI system. It adds retrieval of related genres and moods, input guardrails, confidence labels, logging, and an evaluation script.

**Why it matters:** recommenders shape what people listen to, so their results should be explainable and checkable. VibeMatch shows how even a small system can explain every score, warn about bad input, say how sure it is, and be tested automatically.

---

## 1. Base Project and Original Scope

**Original project:** Music Recommender Simulation (AI110, Module 3), repo [`ai110-module3show-musicrecommendersimulation-starter`](https://github.com/glucas515/ai110-module3show-musicrecommendersimulation-starter).

**Summary of the original project:** the Music Recommender Simulation was a small content-based recommender. It loaded 18 songs from a CSV file, scored each one against a single listener profile (favorite genre, favorite mood and target energy) with a fixed rule, and showed the top 5 with the reasons for each score. Its goal was to show how a simple scoring rule turns data into recommendations, and where that rule goes wrong.

**Original goal:** recommend songs from a small CSV catalog to one listener, and explain why each song was picked.

**Original capabilities:**

- Loaded 18 songs from `data/songs.csv` (title, artist, genre, mood, energy, tempo, valence, danceability, acousticness).
- Took a listener profile with `favorite_genre`, `favorite_mood` and `target_energy`.
- Scored each song with a content-based rule: genre match +0.35, mood match +0.35, and up to +0.30 for how close the song's energy is to the target.
- Sorted songs by score and showed the top 5 with the reasons for each score.

**Original weaknesses that this version addresses:**

- Genre and mood only counted on **exact label matches**, so "indie pop" earned nothing for a pop fan and "metal" earned nothing for a rock fan.
- It did **not validate input**. A target energy of 2.0 gave every song a score of 0, listed in CSV order, with no warning.
- It could not say how **trustworthy** a list of recommendations was.
- It had no logs and no automated way to check its behavior.

---

## 2. What's New in This Version

| New feature | What it does | Where |
|---|---|---|
| **Retrieval (RAG)** | Before scoring, the system retrieves related genres and moods from two knowledge files. A related genre or mood earns partial credit (0.35 × similarity), and the retrieved note appears in the explanation. | `src/retriever.py`, `data/genre_relations.json`, `data/mood_descriptions.json` |
| **Guardrails** | Validates every profile. Rejects missing or non-numeric fields, clamps energy to 0 to 1, and warns about genres or moods that aren't in the catalog (and suggests a close mood). | `src/guardrails.py` |
| **Confidence labels** | Rates each list of recommendations as High, Medium or Low, and lowers the label when there are warnings. | `src/guardrails.py` |
| **Logging** | Writes timestamped INFO and WARNING entries for every profile to `logs/recommender.log`. | `src/main.py` |
| **Evaluation script** | Runs 11 predefined checks through the real pipeline and prints a pass/fail summary and a before/after retrieval comparison. | `src/evaluate.py` |

---

## 3. How the System Works

Real-world recommenders combine two ideas. Collaborative filtering looks at behavior: if listeners with tastes like yours liked a song, it may be recommended to you. Content-based filtering compares the songs themselves (genre, mood, tempo, energy) with music you already like. My version is content-based only, because it has a small catalog and a single user profile, with no listening history from other users to learn from.

### Features used

**Song** (loaded from `data/songs.csv`):

- Used in scoring: `genre`, `mood`, `energy`
- Available for later experiments: `tempo_bpm`, `valence`, `danceability`, `acousticness`
- Identifying only: `id`, `title`, `artist`

**Listener profile:**

- `favorite_genre`
- `favorite_mood`
- `target_energy` (0 to 1)
- `likes_acoustic` (True or False), stored but not used yet

### Scoring recipe

For each song, `score_song` adds up:

1. **Genre:** +0.35 for an exact match. If a related genre is retrieved, the song earns 0.35 × its similarity instead.
2. **Mood:** +0.35 for an exact match. If a related mood is retrieved, the song earns 0.35 × its similarity instead.
3. **Energy:** +0.30 × (1 − |song energy − target energy|), so a perfect match earns the full 0.30 and larger gaps earn less.

The maximum score is 1.0. An exact match always beats a related match. Calls that leave the knowledge out keep the original exact-match-only scoring.

### Retrieval (RAG)

The system has two small knowledge sources, drafted with Copilot and checked by me, covering every genre and mood in the catalog:

- `data/genre_relations.json`: for each genre, a list of related genres with a similarity (0.25 to 0.65) and a one-sentence note, such as *metal ~ rock (0.6): "Metal shares rock's guitar-led sound and driving rhythms."*
- `data/mood_descriptions.json`: for each mood, a short description plus related moods with similarities and notes, such as *angry ~ intense (0.55)*.

For every song, the scorer looks up the song's genre and mood in these files. If the song's genre or mood is related to the listener's favorite, the retrieved similarity changes the score and the retrieved note is shown in the reason. The retrieved data **changes the ranking**, so it is more than extra text next to the answer. The guardrails also use the mood descriptions to suggest a close catalog mood when the listener asks for one that doesn't exist.

---

## 4. System Architecture

The diagram's source is in [`diagrams/architecture.mmd`](diagrams/architecture.mmd). It follows the data from the input profile, through validation, retrieval and scoring, to the output, the log and the evaluation summary. The yellow boxes show where testing and a human check the AI's results: the evaluation script and its PASS / FAIL summary, the automated tests, and my own review of the output, warnings and log.

**How to read it:**

1. **Data:** the song catalog and the two knowledge files are loaded first. If a knowledge file is missing, the system carries on with exact matching only.
2. **Input:** a listener profile comes in from `main.py` (or a test profile from the evaluation script) and goes to the guardrails, which reject it, or clean it and add warnings.
3. **Retrieval and scoring:** for every song, the scorer adds genre, mood and energy points. The retriever supplies the related-genre and related-mood credit.
4. **Output:** the songs are sorted, the top 5 are kept with their reasons, and a confidence label is added.
5. **Logging:** warnings, rejections, top results and confidence labels go to the log file.
6. **Checking:** the evaluation script and the automated tests check the pipeline against expected results, and I read the output and log myself to check the AI's answers.

```mermaid
flowchart TD
    subgraph DATA["Data sources"]
        SONGS[("data/songs.csv<br/>18 songs")]
        GR[("data/genre_relations.json<br/>related genres")]
        MD[("data/mood_descriptions.json<br/>mood descriptions and related moods")]
    end

    IN["Listener profile<br/>favorite_genre, favorite_mood, target_energy<br/>(src/main.py)"]
    EV["Evaluation script<br/>src/evaluate.py<br/>11 predefined test cases"]

    SONGS --> LS["load_songs<br/>src/recommender.py"]
    GR --> LK["load_knowledge<br/>src/retriever.py"]
    MD --> LK
    LK -. "file missing or invalid" .-> NOK["Continue with knowledge = None<br/>exact matching only"]

    IN --> VAL
    EV -->|"test profiles"| VAL
    LS --> VAL["validate_profile<br/>src/guardrails.py<br/>clamp energy to 0-1, check genre and mood"]
    LK --> VAL

    VAL -->|"missing field or non-numeric energy"| REJ["Profile rejected<br/>ValueError caught in main.py"]
    VAL -->|"clean profile + warnings"| REC

    subgraph SCORING["recommend_songs: score_song for every song"]
        REC["recommend_songs<br/>src/recommender.py"]
        G["Genre: exact +0.35<br/>or related: 0.35 x similarity"]
        M["Mood: exact +0.35<br/>or related: 0.35 x similarity"]
        E["Energy: up to 0.30<br/>closer to target scores higher"]
        RET["Retrieval<br/>retrieve_related_genres / retrieve_related_moods<br/>src/retriever.py"]
        REC --> G
        REC --> M
        REC --> E
        RET -->|"related genre, similarity, note"| G
        RET -->|"related mood, similarity, note"| M
    end

    LK --> RET
    LS --> REC
    NOK -.-> REC

    G --> SORT
    M --> SORT
    E --> SORT["Sort by score, keep top 5<br/>each with its reasons"]
    SORT --> CONF["rate_confidence<br/>High / Medium / Low<br/>warnings lower the label"]
    CONF --> OUT["Output: top 5 songs, scores, reasons,<br/>warnings and confidence"]
    CONF -.->|"checked against expected results"| SUM["PASS / FAIL summary<br/>exit code"]
    EV -.-> SUM

    OUT --> LOG["logs/recommender.log<br/>INFO and WARNING entries"]
    REJ --> LOG

    TESTS["Automated tests<br/>pytest, 16 tests in tests/"]
    HUM["Human review<br/>I read the top 5, reasons, warnings and log,<br/>and compare them with the catalog"]

    TESTS -.->|"check validation, retrieval and scoring"| VAL
    OUT --> HUM
    LOG --> HUM
    SUM --> HUM

    classDef check fill:#fff4d6,stroke:#c98a00,color:#000
    class TESTS,HUM,EV,SUM check
```

### Project layout

```
.
├── data/
│   ├── songs.csv                 # 18-song catalog
│   ├── genre_relations.json      # retrieval source 1
│   └── mood_descriptions.json    # retrieval source 2
├── diagrams/architecture.mmd     # Mermaid source of the diagram above
├── src/
│   ├── main.py                   # runs the demo profiles end to end
│   ├── recommender.py            # loading, scoring and ranking
│   ├── retriever.py              # loads and searches the knowledge files
│   ├── guardrails.py             # profile validation and confidence labels
│   └── evaluate.py               # evaluation script
├── tests/                        # 16 automated tests
├── logs/                         # created at run time, not committed
├── model_card.md
└── requirements.txt
```

---

## 5. Setup and Running

Tested on Python 3.14; any recent Python 3 should work. The recommender itself only uses the Python standard library. `pytest` is the only package you need to run the tests. `requirements.txt` also lists `pandas` and `streamlit` from the starter template, which this project doesn't use.

1. **Clone the repo.** The repo name starts with a hyphen, so give the folder a name:

   ```bash
   git clone https://github.com/glucas515/-applied-ai-system-project.git applied-ai-system-final
   cd applied-ai-system-final
   ```

2. **Create a virtual environment** (optional but recommended):

   ```bash
   python -m venv .venv
   source .venv/bin/activate      # Mac or Linux
   .venv\Scripts\activate         # Windows
   ```

3. **Install dependencies:**

   ```bash
   pip install -r requirements.txt
   ```

4. **Run the recommender** (always from the project root, using `-m`):

   ```bash
   python -m src.main
   ```

5. **Run the evaluation script:**

   ```bash
   python -m src.evaluate
   ```

6. **Run the tests:**

   ```bash
   python -m pytest
   ```

After a run, the log is written to `logs/recommender.log`.

---

## 6. Sample Run (End to End)

Command:

```bash
python -m src.main
```

The program runs these 10 profiles. The last two are deliberately invalid.

| Profile | favorite_genre | favorite_mood | target_energy |
|---|---|---|---|
| High-Energy Pop | pop | happy | 0.90 |
| Chill Lofi | lofi | chill | 0.38 |
| Deep Intense Rock | rock | intense | 0.92 |
| Conflict: chill lofi at high energy | lofi | chill | 0.90 |
| Mood not in catalog | pop | sad | 0.90 |
| Genre and mood clash | classical | angry | 0.90 |
| Acoustic fan | pop | happy | 0.80 |
| Out-of-range energy | none | sad | 2.0 |
| Missing field | pop | happy | (missing) |
| Non-numeric energy | pop | happy | "loud" |

Here are the results for three of them. Each profile prints its warnings (if any) and a confidence label before the results.

```
Loaded songs: 18

Profile: High-Energy Pop
Confidence: Medium - The top score is 0.98, with 3 strong matches among the top 5.
Top recommendations:
1. Sunrise City by Neon Echo - Score: 0.98
  - genre match (+0.35)
  - mood match (+0.35)
  - energy 0.82 vs target 0.90 (+0.28)

2. Rooftop Lights by Indigo Parade - Score: 0.84
  - related genre: indie pop ~ pop (0.65, +0.23): Indie pop keeps pop melodies while using a more independent sound.
  - mood match (+0.35)
  - energy 0.76 vs target 0.90 (+0.26)

3. Gym Hero by Max Pulse - Score: 0.64
  - genre match (+0.35)
  - energy 0.93 vs target 0.90 (+0.29)

4. Crystal Current by Pixel Harbor - Score: 0.57
  - related genre: edm ~ pop (0.35, +0.12): Electronic dance music often uses catchy pop-oriented hooks.
  - related mood: euphoric ~ happy (0.45, +0.16): Euphoria shares happiness's positive emotional tone at greater intensity.
  - energy 0.88 vs target 0.90 (+0.29)

5. Sunrise on the Bay by Coral Avenue - Score: 0.41
  - related mood: uplifting ~ happy (0.55, +0.19): Both moods convey positive emotion and brightness.
  - energy 0.62 vs target 0.90 (+0.22)

Profile: Chill Lofi
Confidence: High - The top score is 0.99, with 5 strong matches among the top 5.
Top recommendations:
1. Library Rain by Paper Lanterns - Score: 0.99
  - genre match (+0.35)
  - mood match (+0.35)
  - energy 0.35 vs target 0.38 (+0.29)

2. Midnight Coding by LoRoom - Score: 0.99
  - genre match (+0.35)
  - mood match (+0.35)
  - energy 0.42 vs target 0.38 (+0.29)

3. Spacewalk Thoughts by Orbit Bloom - Score: 0.81
  - related genre: ambient ~ lofi (0.55, +0.19): Both styles favor spacious textures and a subdued feel.
  - mood match (+0.35)
  - energy 0.28 vs target 0.38 (+0.27)

4. Focus Flow by LoRoom - Score: 0.75
  - genre match (+0.35)
  - related mood: focused ~ chill (0.3, +0.10): A calm chill mood can support the concentration associated with focus.
  - energy 0.40 vs target 0.38 (+0.29)

5. Coffee Shop Stories by Slow Stereo - Score: 0.63
  - related genre: jazz ~ lofi (0.35, +0.12): Lofi often borrows mellow chords and instrumental colors from jazz.
  - related mood: relaxed ~ chill (0.6, +0.21): Both moods feel calm and free of tension.
  - energy 0.37 vs target 0.38 (+0.30)

Profile: Deep Intense Rock
Confidence: Medium - The top score is 1.00, with 3 strong matches among the top 5.
Top recommendations:
1. Storm Runner by Voltline - Score: 1.00
  - genre match (+0.35)
  - mood match (+0.35)
  - energy 0.91 vs target 0.92 (+0.30)

2. Iron Comet by Gravel Choir - Score: 0.70
  - related genre: metal ~ rock (0.6, +0.21): Metal shares rock's guitar-led sound and driving rhythms.
  - related mood: angry ~ intense (0.55, +0.19): Anger shares intensity's heightened emotional force.
  - energy 0.94 vs target 0.92 (+0.29)

3. Gym Hero by Max Pulse - Score: 0.65
  - mood match (+0.35)
  - energy 0.93 vs target 0.92 (+0.30)

4. Golden Hour Shuffle by The Brass Orchard - Score: 0.36
  - related mood: confident ~ intense (0.3, +0.10): A confident mood can share intense music's assertive energy.
  - energy 0.76 vs target 0.92 (+0.25)

5. Rooftop Lights by Indigo Parade - Score: 0.34
  - related genre: indie pop ~ rock (0.25, +0.09): Some indie pop draws on rock instrumentation and songwriting.
  - energy 0.76 vs target 0.92 (+0.25)
```

Running the same profile twice gives identical titles and scores. The evaluation script checks that.

---

## 7. Reliability and Guardrails

Every profile goes through `validate_profile` before any scoring. The table shows what happens with a bad or unusual input (the output lines are from a real run):

| Input | Behavior | Result |
|---|---|---|
| `target_energy = 2.0` (genre `none`, mood `sad`) | The energy is **clamped** to 1.0, and the unknown genre and mood each get a warning. | `Warning: target_energy 2.0 was clamped to 1.0`, `Warning: Favorite genre 'none' is not in the catalog`, `Warning: Favorite mood 'sad' is not in the catalog; suggested catalog mood: melancholic`. The scores are no longer all 0 (top result Iron Comet, 0.28). Confidence: **Low**. |
| Favorite mood `sad` (pop, energy 0.90) | The mood isn't in the catalog. The system **warns and suggests** a close mood from the retrieved mood descriptions, but doesn't swap it silently. | `Warning: Favorite mood 'sad' is not in the catalog; suggested catalog mood: melancholic`. Confidence goes from Medium to **Low** because of the warning. |
| `target_energy` missing | The profile is **rejected** with a clear message, and the run continues with the next profile. | `Profile rejected: Missing required profile field: target_energy` |
| `target_energy = "loud"` | The profile is **rejected**. | `Profile rejected: target_energy must be a number` |

Other guardrails:

- If either knowledge file is missing or isn't valid JSON, the program logs a warning, prints a short message and continues with exact-match scoring only.
- Only `ValueError` is caught while processing a profile, so real bugs are not hidden.

### Confidence labels

| Label | Rule |
|---|---|
| High | Top score at least 0.85 **and** at least 4 of the top 5 scores at least 0.60 |
| Medium | Top score at least 0.60 |
| Low | Anything else |

Any warning lowers the label by one level. In the demo run: Chill Lofi and the "Conflict" profile (lofi at energy 0.90) are High. High-Energy Pop, Deep Intense Rock, the genre-and-mood clash and the Acoustic fan are Medium. "Mood not in catalog" and "Out-of-range energy" are Low. This shows where the narrow catalog hurts: a rock listener gets only three strong matches, while a lofi listener gets five.

### Logging

Each run appends timestamped entries to `logs/recommender.log` (the `logs/` folder is not committed). A few real lines:

```
2026-11-29 21:59:03,145 WARNING recommender.main - Profile Mood not in catalog warning: Favorite mood 'sad' is not in the catalog; suggested catalog mood: melancholic
2026-11-29 21:59:03,145 INFO recommender.main - Profile Mood not in catalog: confidence=Low; reason=The top score is 0.64, with 2 strong matches among the top 5.
2026-11-29 21:59:03,148 WARNING recommender.main - Profile Out-of-range energy warning: target_energy 2.0 was clamped to 1.0
2026-11-29 21:59:03,149 WARNING recommender.main - Profile Missing field rejected: Missing required profile field: target_energy
```

---

## 8. Evaluation

`python -m src.evaluate` runs 11 predefined checks through the real pipeline (validation, retrieval, scoring and confidence). It prints PASS or FAIL for each, a before/after retrieval comparison and a summary, and exits with a non-zero code if any check fails. The tests include one that proves the script can fail, so a broken check can't pass by default.

```
[PASS] High-Energy Pop | top=Sunrise City (0.98), confidence=Medium
[PASS] Chill Lofi | top=Library Rain (0.99), confidence=High
[PASS] Deep Intense Rock | top=Storm Runner (1.00), confidence=Medium
[PASS] Conflict | top=Midnight Coding (0.86), confidence=High
[PASS] Mood not in catalog | top=Gym Hero (0.64), confidence=Low
[PASS] Genre and mood clash | top=Iron Comet (0.64), confidence=Medium
[PASS] Out-of-range energy | top=Iron Comet (0.28), confidence=Low
[PASS] Missing field | rejected with ValueError: Missing required profile field: target_energy
[PASS] Non-numeric energy | rejected with ValueError: target_energy must be a number
[PASS] Consistency | top=Library Rain (0.99), confidence=High; identical titles and scores on repeat
[PASS] Retrieval impact | top=Storm Runner (1.00), confidence=Medium; Iron Comet rank/score 3/0.29 -> 2/0.70

Retrieval impact
Profile                | knowledge=None                                                   | with retrieval
Deep Intense Rock      | Storm Runner (1.00), Gym Hero (0.65), Iron Comet (0.29)          | Storm Runner (1.00), Iron Comet (0.70), Gym Hero (0.65)
High-Energy Pop        | Sunrise City (0.98), Gym Hero (0.64), Rooftop Lights (0.61)      | Sunrise City (0.98), Rooftop Lights (0.84), Gym Hero (0.64)

Summary: 11/11 checks passed
```

The project also has 16 automated tests: the 6 recommender and retrieval tests, 8 guardrail tests and 2 evaluation tests.

```bash
python -m pytest
```

```
collected 16 items

tests\test_evaluate.py ..
tests\test_guardrails.py ........
tests\test_recommender.py ......

16 passed in 0.06s
```

### Human evaluation

**Testing in a few lines:** 11 of 11 evaluation checks and 16 of 16 automated tests passed. Across the 8 valid profiles the confidence labels were 2 High, 4 Medium and 2 Low, and both invalid profiles were rejected without stopping the run. In my human review, 7 of 10 cases passed, 2 were partial and 1 failed. Accuracy improved after adding retrieval (Iron Comet went from 0.29 to 0.70) and validation rules (energy 2.0 now gives real scores instead of all zeros).

I also reviewed the output myself, case by case, against the catalog. Here are the results.

| Test input | Evaluation criteria | Result |
|---|---|---|
| High-Energy Pop (pop, happy, energy 0.90) | The top 3 fit a bright, energetic pop listener, and the reasons make sense | Pass: Sunrise City, Rooftop Lights, Gym Hero |
| Chill Lofi (lofi, chill, energy 0.38) | The top results are calm and lofi-like | Pass: all five are calm songs (0.99 down to 0.63) |
| Deep Intense Rock (rock, intense, energy 0.92) | The top 3 are songs a rock listener would accept | Partial: Storm Runner and Iron Comet fit, but Gym Hero (a pop song) is still third |
| Conflict: lofi at energy 0.90 | Lofi-style songs still lead, and the list does not drift to loud songs from other genres | Pass: all five results are lofi, ambient or jazz-like |
| Classical/angry (energy 0.90) | The only classical song stays near the top | Fail: Winter Glass falls to fourth behind three songs that match only the mood |
| Pop/sad (mood not in the catalog) | The system warns and explains, and the results are still sensible | Pass: warns, suggests "melancholic", and rates confidence Low |
| Energy 2.0 | It handles the bad value without returning an all-zero list | Pass: clamped to 1.0 with a warning (the original version failed: every score was 0.00) |
| Missing target energy | It rejects the profile with a clear message and keeps running | Pass |
| Energy "loud" | It rejects the profile with a clear message and keeps running | Pass |
| Confidence labels | The labels match how well the catalog covers each taste | Partial: Chill Lofi High and Rock Medium make sense, but "Conflict" is High at 0.86, right at the cut-off |


### How retrieval improved the results

| Listener | Before (exact matching only) | After (with retrieval) | Why it makes sense |
|---|---|---|---|
| Deep Intense Rock | Iron Comet (metal, angry) scored **0.29**, third, behind Gym Hero (a pop song) | Iron Comet scores **0.70**, second | Metal is related to rock, and angry is related to intense. |
| High-Energy Pop | Rooftop Lights (indie pop, happy) scored **0.61**, third | Rooftop Lights scores **0.84**, second, ahead of Gym Hero | Indie pop is related to pop, and its mood is an exact match. |
| Chill Lofi | Spacewalk Thoughts (ambient, chill) scored **0.62** | Spacewalk Thoughts scores **0.81** | Ambient is related to lofi, and its mood is an exact match. |

Retrieval also has a cost. Weakly related songs now appear lower in some lists, such as Golden Hour Shuffle (0.36) for the rock listener through "confident ~ intense". The credit is small, so it doesn't beat real matches, but the relationships are hand-written guesses, not learned from listeners.

### Testing summary

**What worked:**

- All 11 evaluation checks and all 16 automated tests pass, and a fresh clone of the repo runs cleanly.
- Retrieval fixed the exact-match problem: Iron Comet went from 0.29 to 0.70 for the rock listener, and Rooftop Lights from 0.61 to 0.84 for the pop listener.
- Clamping turned the all-zero scores for energy 2.0 into real ones, and the two bad profiles are rejected without stopping the run.
- The same profile always gives identical results.

**What didn't work at first:**

- The first genre and mood relations only went one way, so a pop fan got credit for country songs but a country fan got none for pop songs. I added the missing reverse links.
- The first draft of the evaluation script printed PASS for a "should be rejected" case even if nothing was rejected. I made it fail any case with no checks and added a test that shows it can fail.
- Copilot added an import fallback that nothing needed, and I reverted it.

**What I still see as weak:**

- Retrieval has a side effect. For the classical/angry listener, two intense songs now rank above Winter Glass, the only classical song.
- The "Conflict" profile is rated High with a top score of 0.86, right at the 0.85 cut-off, so that label is borderline.
- A mood like "sad" gets a warning and a suggestion, but still earns no mood points.

**What I learned:** checking against real output catches problems that reading code does not, a test has to be able to fail to mean anything, and how well the catalog covers a listener matters more than the exact formula.

---

## 9. Experiments You Tried

### Experiment: weight shift (genre halved, energy doubled)

I changed the genre weight from 0.35 to 0.175 and the energy weight from 0.30 to 0.60, leaving mood at 0.35. The maximum score became 1.125 instead of 1.0. The ranking order changed for 4 of my 8 test profiles. The other 4 kept the same order with different scores.

- **High-Energy Pop:** Rooftop Lights (indie pop, happy) moved above Gym Hero (pop, intense). That seems more accurate for a pop/happy listener, because the mood match now counts for more than the genre match.
- **Chill Lofi:** Spacewalk Thoughts (ambient, chill) moved above Focus Flow (lofi, focused). That is different, but not clearly better.
- **Chill lofi at high energy:** after the two lofi songs, the rest of the list became high-energy songs from other genres (Storm Runner, Crystal Current, Gym Hero), so the energy preference overrode the lofi preference.
- **Classical/angry clash:** Winter Glass, the only classical song, dropped out of the top 5.

**Verdict:** the change made the system more energy-driven. A few results are arguably better, but most are just different. I reverted to 0.35 / 0.35 / 0.30 so the recipe and the 1.0 maximum stay accurate.

### Experiment: retrieval of related genres and moods

Retrieval fixed the same kind of problem that the weight shift only partly fixed. Rooftop Lights now rises above Gym Hero for the pop listener without changing any weights. See the before/after table in section 8.

---

## 10. Design Decisions and Trade-offs

| Decision | Why I built it this way | Trade-off |
|---|---|---|
| **Content-based scoring only** | The catalog is small and there is only one listener, so there is no listening history to learn from. | It can't learn from other listeners the way real recommenders do. |
| **Keep the 0.35 / 0.35 / 0.30 weights when adding retrieval** | The score stays easy to explain, the maximum stays 1.0, and an exact match always beats a related match. | Related credit is capped at 0.35 × similarity, so unusual but good matches rank lower. |
| **Retrieval from two small JSON files, not an embedding model or an outside API** | It runs offline, gives the same results every time, and each related match can quote its reason. | The relationships are my guesses, written for 15 genres and 14 moods, and would not cover new genres without more entries. |
| **Warn about an unknown mood and suggest a close one, but don't swap it** | The listener stays in control and the system is honest about what it doesn't know. | "sad" still earns no mood points. |
| **Clamp energy outside 0 to 1, but reject a missing or non-numeric energy** | A number outside the range has an obvious nearest value, so the results stay useful (with a warning). A missing or non-numeric value can't be guessed. | A clamped value can hide a typo if the listener ignores the warning. |
| **Simple rule-based confidence labels** | They are easy to explain and show where the catalog is thin: 4 of the top 5 must score 0.60 or more for High. | The cut-offs are my choice, and one profile sits right at the border. |
| **An evaluation script with expected values from checked runs** | It makes testing repeatable and prints a clear pass/fail summary. | If the catalog changes, the expected values have to be updated. |
| **Log to a file, not the screen** | The screen output stays readable and the log keeps a record of each run. | The log isn't committed, so graders see only the sample lines in this README. |

---

## 11. Limitations and Risks

- **Hand-authored relationships.** The genre and mood similarities are written by hand, not learned from listener behavior. Without loaded knowledge, genre and mood use exact matching only.
- **A small, uneven catalog.** There are 18 songs but 15 genres and 14 moods. 13 of the 15 genres and 11 of the 14 moods appear on only one song. A lofi listener gets more good choices than a rock listener, whose list falls off sharply after two or three results.
- **Machine-generated data.** Eight of the 18 songs were written by an AI, and their numbers are plausible guesses, not measured audio features.
- **Unused signals.** Tempo, valence, danceability and acousticness are not in the score, and `likes_acoustic` is stored but ignored.
- **One taste profile.** A single favorite genre and mood can't represent someone who likes several kinds of music.
- **Moods outside the catalog.** A mood like "sad" is flagged and a close mood is suggested, but the system doesn't map it to that mood automatically.

See [`model_card.md`](model_card.md) for the full model card.

---

## 12. Reflection

My full responsible-AI reflection is in [`model_card.md`](model_card.md), section 9. It covers how I used AI, a suggestion I accepted, suggestions I revised or rejected, and the limits of the system.

In short, this project taught me that AI tools are fast at writing code but cannot be trusted to check themselves. The useful habit was to compare every result with real output. It also taught me that a simple system can feel smart, and that how well the data covers a person matters as much as the formula.

---

## 13. Portfolio

**GitHub:** [github.com/glucas515/-applied-ai-system-project](https://github.com/glucas515/-applied-ai-system-project)

**What this project says about me as an AI engineer:** I treat AI as a fast collaborator whose work I have to check. I build systems that explain their answers, say how sure they are, and are tested against real output, and I am honest about the limits of my data. I can take a small prototype and turn it into a documented, tested system with retrieval, guardrails, logging and an evaluation script.
