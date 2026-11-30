# 🎧 Model Card: VibeMatch 1.0

## 1. Model Name

VibeMatch 1.0 is a music recommender. This is the applied AI version of my earlier Music Recommender Simulation. It adds retrieval of related genres and moods, input guardrails, confidence labels, logging and an evaluation script.

---

## 2. Intended Use

**Goal:** VibeMatch ranks songs from a small CSV catalog for one listener profile. The profile has a favorite genre, a favorite mood and a target energy from 0 to 1. For each song it predicts how well the song fits that profile, and it shows the top five with reasons.

**Assumption:** a listener's taste can be described by a genre, a mood and an energy level.

**Intended use:** classroom exploration of how content-based recommenders, retrieval and reliability checks work.

**Non-intended use:**

- It is not a tool for real listeners or a real streaming service.
- It should not be used to judge anyone's taste or to decide what music is good.
- It should not be trusted for tastes that the 18-song catalog does not cover.

---

## 3. How the Model Works

1. **Check the profile.** The model first checks the listener profile. It rejects a profile with a missing field or an energy that is not a number. It fixes an energy outside 0 to 1 by moving it to the nearest end, and it warns about it. It also warns if the favorite genre or mood is not in the catalog. For a mood like "sad", it suggests a close mood from the catalog ("melancholic"), but it does not swap the mood on its own.
2. **Look up related genres and moods.** The model has two small knowledge files. They say which genres and which moods are related, and how strongly. For example, metal is related to rock, and angry is related to intense.
3. **Score every song.** A song gets 0.35 points for a genre match and 0.35 points for a mood match. If the genre or mood is only related, the song gets partial credit: 0.35 times how strongly they are related. A song gets up to 0.30 points for energy, and the closer it is to the target, the more points it gets. An exact match always beats a related match. The best possible score is 1.0.
4. **Rank and explain.** The model sorts the songs, shows the top five, and lists the reasons for each score. Related matches quote the note from the knowledge file.
5. **Rate its own confidence.** The model labels each list High, Medium or Low. It looks at the top score and at how many of the top five songs are strong matches (a score of 0.60 or more). Any warning lowers the label by one level.
6. **Log what happened.** Each run writes timestamped notes about every profile to a log file.

**What changed from the starter logic:** the starter only matched genre and mood by exact label and trusted any input. This version adds partial credit from retrieval, input checks, confidence labels, logging and an evaluation script. The weights (0.35, 0.35 and 0.30) did not change.

---

## 4. Data

The catalog has 18 songs in `data/songs.csv`. Each song has a title, artist, genre, mood, energy, tempo, valence, danceability and acousticness. There are 15 genres and 14 moods. Thirteen genres and 11 moods appear on only one song. Eight of the 18 songs were written by an AI, so their numbers are plausible guesses, not measured audio features.

The model also uses two knowledge files that I added for this version:

- `data/genre_relations.json` lists, for each of the 15 genres, a few related genres. Each has a similarity from 0.25 to 0.65 and a one-sentence reason.
- `data/mood_descriptions.json` gives each of the 14 moods a one-sentence description and a few related moods with similarities and reasons.

I wrote these files with Copilot's help and checked every entry against the catalog. They are guesses about how genres and moods relate, not facts learned from listeners.

The model uses only genre, mood and energy. It does not use `likes_acoustic`, tempo, valence, danceability or acousticness. Many kinds of musical taste are missing from the catalog.

---

## 5. Strengths

The model gives strong matches when the catalog has songs that fit the profile. A Chill Lofi listener gets five good results (0.99, 0.99, 0.81, 0.75 and 0.63). High-Energy Pop puts Sunrise City first at 0.98, and Deep Intense Rock puts Storm Runner first at 1.00.

Retrieval fixed a real weakness. Iron Comet (metal, angry) now scores 0.70 for the rock listener instead of 0.29, and Rooftop Lights (indie pop) now scores 0.84 for the pop listener instead of 0.61. These results match my intuition.

Each result lists its reasons, so the score is easy to explain. The guardrails also turn bad input into a clear warning or a clear rejection, and the model never crashes on one bad profile. The same profile always gives the same results.

---

## 6. Limitations and Bias

The system still works much better for listeners whose tastes are well covered by the catalog. A chill lofi listener gets five strong matches and a High confidence label. A deep intense rock listener gets only three (1.00, 0.70 and 0.65) and a Medium label, because 13 of the 15 genres and 11 of the 14 moods appear on only one song. Retrieval helps rock because metal counts as related, but one song cannot be replaced by a better guess. The rest of that list is ranked mostly by energy.

What is still limited:

- **Hand-written relationships.** The similarities are my guesses, not learned from what people listen to. A different author would write different numbers.
- **Side effects of related credit.** For the classical/angry profile, two intense songs (Storm Runner and Gym Hero) now rank above Winter Glass, the only classical song, because intense is related to angry.
- **Unused features.** The model ignores `likes_acoustic`, tempo, valence and danceability.
- **Moods outside the catalog.** A mood like "sad" gets a warning and a suggestion, but it still earns no mood points.
- **One taste.** A single genre and mood cannot describe someone who likes several kinds of music.
- **Small, AI-written data.** Eight songs were written by an AI, and their numbers are guesses.

### Could this AI be misused, and how would I prevent it?

**Ways it could be misused:**

- Someone could treat its output as a judgment of a person's taste or personality. It only compares three labels with 18 songs.
- Someone could use it in a real product, where it would push people toward narrow taste, because only a few genres have real choices.
- Someone could edit the knowledge files to quietly favor some genres or songs, so the rankings are biased.
- If it were used with real listeners, the log could end up holding personal listening preferences.
- Someone could present the AI-written catalog and my guessed similarities as real data.

**How I prevent or limit this:**

- This card states the intended use (classroom only) and the non-intended uses.
- Every result lists its reasons, and the warnings and confidence labels show when the system is unsure.
- The knowledge files are plain JSON in the repo, so any change shows up in the git history and can be reviewed.
- The log holds only profile names and results, with no personal data, and the `logs/` folder is not committed.
- Before any real use I would add consent for logging, many more songs and genres, more variety in the top five, and a human review of the knowledge files.

---

## 7. Evaluation

### 7.1 Final version

#### How I tested the final version

I ran 8 listener profiles through the final system: High-Energy Pop, Chill Lofi, Deep Intense Rock, Chill Lofi at energy 0.90, Pop/sad, Classical/angry, an Acoustic fan and an out-of-range energy of 2.0. I also tried two bad profiles: one with no energy, and one with the energy "loud". I looked for sensible top results, clear reasons, and sensible warnings and confidence labels.

#### Automated checks

The evaluation script (`python -m src.evaluate`) runs 11 checks through the real pipeline. Its result was **11 out of 11 passed**. There are also 16 automated tests, and all of them pass. The checks cover the top songs and confidence labels for each profile, the warnings, the two rejections, repeatable results, and the effect of retrieval. One test shows that the script can fail, so a broken check cannot pass by default.

#### Retrieval before and after

The first column is the original exact-match scoring, and the second is the final version with retrieval.

| Profile | Before (exact matching only) | After (with retrieval) |
|---|---|---|
| Deep Intense Rock | Storm Runner 1.00, Gym Hero 0.65, Iron Comet 0.29 | Storm Runner 1.00, Iron Comet 0.70, Gym Hero 0.65 |
| High-Energy Pop | Sunrise City 0.98, Gym Hero 0.64, Rooftop Lights 0.61 | Sunrise City 0.98, Rooftop Lights 0.84, Gym Hero 0.64 |
| Chill Lofi | 0.99, 0.99, Focus Flow 0.64, Spacewalk Thoughts 0.62 | 0.99, 0.99, Spacewalk Thoughts 0.81, Focus Flow 0.75, Coffee Shop Stories 0.63 |
| Energy 2.0 | Every song scored 0.00, in CSV order | Energy is moved to 1.0 with a warning, and the top song (Iron Comet) scores 0.28 |
| Pop/sad | No warning | Same top two songs, plus a warning that suggests "melancholic" |

#### Confidence labels

The labels follow how well the catalog covers each taste.

| Profile | Confidence | Why |
|---|---|---|
| Chill Lofi | High | Top score 0.99 and 5 strong matches |
| Chill Lofi at energy 0.90 | High | Top score 0.86 and 4 strong matches |
| High-Energy Pop | Medium | Only 3 strong matches |
| Deep Intense Rock | Medium | Only 3 strong matches |
| Acoustic fan | Medium | Only 3 strong matches |
| Classical/angry | Medium | Top score 0.64 and 1 strong match |
| Pop/sad | Low | Medium, lowered by the mood warning |
| Energy 2.0 | Low | No strong matches and three warnings |

#### What surprised me while testing reliability

The confidence labels showed the catalog bias without me asking: a lofi listener gets High, while a rock listener gets Medium. I also did not expect retrieval to help one profile and hurt another. It lifted Iron Comet for the rock listener, but it pushed the only classical song, Winter Glass, down for the classical/angry listener.

#### Guardrail examples


- *Input:* energy 2.0 with genre "none" and mood "sad". *Behavior:* energy is moved to 1.0, and there are warnings for the clamp, the unknown genre and the unknown mood. *Result:* real scores (top 0.28) and a Low label, instead of all zeros.
- *Input:* no target energy. *Behavior:* the profile is rejected and the run continues. *Result:* "Profile rejected: Missing required profile field: target_energy".
- *Input:* energy "loud". *Behavior:* the profile is rejected. *Result:* "Profile rejected: target_energy must be a number".

#### Human evaluation

**Testing in a few lines:** 11 of 11 evaluation checks and 16 of 16 automated tests passed. Across the 8 valid profiles the confidence labels were 2 High, 4 Medium and 2 Low, and both invalid profiles were rejected without stopping the run. In my human review, 7 of 10 cases passed, 2 were partial and 1 failed. Accuracy improved after adding retrieval (Iron Comet went from 0.29 to 0.70) and validation rules (energy 2.0 now gives real scores instead of all zeros).

I reviewed the output myself, case by case, against the catalog. Here are the results.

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

### 7.2 Baseline evaluation (the original exact-match version)

These notes are from before retrieval and guardrails were added. I kept them to show what the final version improved.

#### What I noticed

- Ordinary profiles gave sensible top results, such as Sunrise City for pop/happy and Library Rain and Midnight Coding for chill lofi.
- Genre and mood together are worth 0.70 of the score, so they can outweigh a large energy mismatch. A chill lofi listener asking for energy 0.90 still gets the calm lofi songs first.
- A mood that isn't in the catalog ("sad") contributes nothing, so the results fall back to genre and energy and include a happy song.
- Beyond the first two or three results, scores drop to about 0.3 and the list is effectively "songs with similar energy."
- `likes_acoustic` is stored in the profile but isn't used, so an acoustic fan gets the same results as everyone else.
- A target energy outside 0 to 1 isn't rejected. It produces all-zero scores in CSV order.

#### Does it feel right?

For High-Energy Pop, the results feel right: Sunrise City first, then Gym Hero and Rooftop Lights. A workout pop track and a bright indie-pop track both fit that listener.

For Deep Intense Rock, Storm Runner first is right, but Gym Hero second feels off. It's a pop song that gets there through the "intense" mood and high energy. Iron Comet (metal, angry, energy 0.94) is arguably closer to rock, yet it scores only 0.29 because the scoring treats "metal" and "rock" as completely different.

The same song doesn't win every list, because the #1 result changes with the profile. But Gym Hero and Storm Runner each appear in the top 5 of 5 of the 7 meaningful profiles, and four songs never appear at all. That comes from the small catalog and from energy being the only graded signal, which fills the lower positions with high-energy songs.

Storm Runner scores 0.997 for the Deep Intense Rock profile (0.35 genre + 0.35 mood + 0.297 energy), and Gym Hero scores 0.647 (0.35 mood + 0.297 energy) without a genre match. The scoring never penalizes a mismatch, so a pop song can rank second for a rock listener just by matching the mood and the energy.

#### What surprised me

I was surprised that Gym Hero could rank near the top for several very different profiles, including Pop/sad and Deep Intense Rock. Its high energy and intense mood help it score well even when its genre or mood is not the profile's match. I also expected raising Chill Lofi's energy to 0.90 to change the results more, but the two lofi songs still lead. The acoustic preference did not create a noticeably different set of recommendations, which fits with the fact that the model does not use that preference.

#### Comparing profile pairs

- **High-Energy Pop vs. Chill Lofi:** High-Energy Pop puts Sunrise City first (0.98), followed by Gym Hero (0.64) and Rooftop Lights (0.61). Chill Lofi instead puts Library Rain and Midnight Coding first (both 0.99), then Focus Flow (0.64) and Spacewalk Thoughts (0.62). The pop and lofi profiles favor different genres and moods, so the change in leading songs makes sense.
- **High-Energy Pop vs. Deep Intense Rock:** Sunrise City leads for High-Energy Pop at 0.98, while Storm Runner leads for Deep Intense Rock at 1.00. Gym Hero appears in both lists (0.64 for Pop and 0.65 for Rock), while Iron Comet is third for Rock at 0.29. The rock profile's intense mood and genre favor Storm Runner, while Gym Hero's high energy and intense mood help it appear despite being pop.
- **Chill Lofi vs. Chill Lofi at energy 0.90:** With the regular Chill Lofi profile, Library Rain and Midnight Coding both score 0.99. At energy 0.90, Midnight Coding scores 0.86 and Library Rain 0.83. Their order switches and their scores are lower because the requested energy is higher than what these calm lofi songs offer.
- **Pop/happy vs. Pop/sad:** High-Energy Pop (pop, happy, energy 0.90) puts Sunrise City first at 0.98, then Gym Hero at 0.64 and Rooftop Lights at 0.61. Pop/sad asks for the same genre and energy but a "sad" mood, which no song in the catalog has, so Sunrise City drops to 0.63 and Gym Hero edges ahead at 0.64. The only thing that changed was the mood, and it cost Sunrise City its 0.35 mood bonus. Gym Hero keeps showing up for people who just want Happy Pop because it is a pop song with very high energy, and the system never penalizes it for having the wrong mood.
- **High-Energy Pop at 0.90 vs. Acoustic fan at 0.80:** The High-Energy Pop results are Sunrise City at 0.98, Gym Hero at 0.64, and Rooftop Lights at 0.61. The Acoustic fan profile (pop/happy at energy 0.80) gives Sunrise City 0.99, Rooftop Lights 0.64, and Gym Hero 0.61. Sunrise City leads both, while Rooftop Lights moves ahead of Gym Hero for the Acoustic fan; the model does not use the acoustic preference, and the different energy target helps explain the change in ordering and scores.

---

## 8. Future Work

- Use `likes_acoustic` and the other song features, such as tempo and valence.
- Learn the genre and mood similarities from listening data, so they are not just my guesses.
- Add many more songs, so genres like rock have real choices.
- Avoid filling the top five with very similar songs.
- Match an unknown mood like "sad" to the closest catalog mood, and show that choice to the listener.

---

## 9. Personal Reflection

### How I used AI

I used GitHub Copilot in Agent mode to write most of the code, the tests and the first drafts of my documents. I used a separate AI assistant (Claude) to plan each step, write my prompts for Copilot and review each change. For every step I gave Copilot a specific prompt with the facts it should use. Before I accepted any change, I checked every number, label and claim against the real catalog and a real run. After I accepted it, I ran the tests and the program.

### A suggestion I accepted

I accepted Copilot's design for retrieval: a separate retriever module, two knowledge files, partial credit of 0.35 times the similarity, and reason text that quotes the retrieved note. It fit the scoring I already had and kept the weights the same. I could also test it: exact matches still beat related matches, and the scores are identical when no knowledge is passed.

### Suggestions I revised or rejected

- **Revised:** Copilot's first genre and mood relations only went one way. A pop fan got credit for a country song, but a country fan got none for a pop song. I had it add the missing reverse links.
- **Revised:** the first evaluation script would have printed PASS for a "should be rejected" case even if nothing was rejected, because no check ran. I made it fail any case with no checks, and added a test that shows the script can fail.
- **Rejected:** Copilot wrapped an import in a fallback that nothing needed, and I reverted it.
- **Revised (earlier in the project):** Copilot described my experiment weights as if they were my final ones, and it left reason text with the old point values after I changed the weights. I caught both by running the program and comparing real scores with what was written.

### Limitations and what I would do next

The system is only as good as its small catalog and my hand-written relationships, and it can still treat listeners unequally: the same system is more sure about a lofi listener than a rock listener, only because it has more songs to choose from. I tried to make it honest about what it does not know. It warns about moods it does not have, labels its own confidence, and logs what it did. AI also wrote part of the data and the code, so I cannot treat any result as correct until I have checked it myself.

If I kept going, I would use the acoustic preference, learn the genre and mood similarities from real listening data, add many more songs, and match an unknown mood like "sad" to the closest one and show that choice to the listener.

### What I learned

My biggest learning moment was the weight experiment. I cut the genre weight in half and doubled the energy weight, and the top results barely changed. That showed me the small catalog matters as much as the formula. With only one song in most genres, no weights could fix the thin results.

What surprised me most is how a few simple rules can feel like real recommendations. When Chill Lofi gave me Library Rain at 0.99, it felt right, and the listed reasons made it feel explained. The illusion broke when Gym Hero, a pop song, showed up for a rock listener. It matched only the mood and the energy.

In the final version, retrieval made the recommendations better, but how much better depended on the catalog and on the relationships I wrote down. The confidence labels also showed me that fairness is about coverage, not only about the formula.
