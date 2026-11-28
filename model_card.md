# Model card · MoodMix 2.0

## Intended use

MoodMix is a rule-based, content-based recommender for exploring music preferences in a classroom or portfolio demo. Its 18 fictional tracks come from the Module 3 simulation. The listener supplies a preferred track genre, track mood, and energy. The runtime matches those preferences to catalog metadata and generates score explanations from the scoring rules.

## Limitations and bias

The catalog’s coverage determines who gets useful recommendations. It includes two chill lofi tracks but no pop track labeled melancholic. A different catalog could produce different coverage even with identical logic. Genre and mood tags reflect the catalog author’s choices. The English aliases `sad → melancholic` and `upbeat → happy` are approximations, and altered interpretations are shown in the output. The system ranks metadata and cannot infer musical qualities from audio, hear how someone interprets a track, or adapt to listening behavior.

Mood receives the largest single scoring weight and takes priority among alternatives. Some listeners may prefer to preserve genre instead. The 0.20 energy tolerance is a fixed heuristic. Score and match counts measure agreement with catalog fields under that policy. User satisfaction and fairness across listening communities have not been measured.

## Possible misuse and prevention

Someone could use a track preference to infer a listener’s emotional state or use scores as proof of music quality. The interface asks for a track mood and uses it only to match song metadata. The program runs locally, keeps no listener profile or history, and limits optional logs to operational counts and status. Results show the scoring breakdown, label any mood substitution, and require opt-in before displaying partial matches. Any deployment that collects real listening data would need consent, retention rules, and additional evaluation with representative catalogs and listeners.

## Reliability findings and surprises

| Scenario | MoodMix 1.0 | MoodMix 2.0 observed |
| --- | --- | --- |
| Happy pop, energy 0.80 | Sunrise City led a list of five | Sunrise City was the only full match |
| Chill lofi, energy 0.40 | Midnight Coding led a list of five | Midnight Coding and Library Rain were the two full matches |
| Intense rock, energy 0.90 | Storm Runner led a list of five | Storm Runner was the only full match |
| Sad pop, energy 0.90 | Gym Hero ranked first at 59.10 | No full match and no tracks shown by default |
| Sad pop with alternatives enabled | No opt-in option | Low Lantern ranked first as a mood match with genre and energy tradeoffs |
| Missing or malformed catalog | No dedicated CLI handling | Exit code 2 with an error message and no traceback |

A surprising result came from the first fallback test. Even after `sad` resolved to `melancholic`, Gym Hero still scored 59.10 and Low Lantern scored 56.50. Preserving mood at the top of the fallback list required an explicit ordering rule. The test failed under the original ordering and passed after the rule changed. All 14 final automated tests passed. These checks establish repeatable behavior for the tested scenarios, with listener preference and catalog quality still open questions.

## Collaboration with AI

I chose to build on my Module 3 music recommender and supplied the assignment requirements. I used AI to inspect the original scoring logic, trace the sad-pop example, draft the implementation and documentation, and run the tests.

One AI suggestion adopted in the implementation was adding a coverage check after ranking. It let me keep the original point breakdown while handling cases where every track misses at least one preference. One AI suggestion revised during testing was to use the original score order for all fallback tracks. That still put an intense workout track first for a sad request, so the final workflow surfaces tracks with the resolved mood first and uses the score to order tracks within each group. Alternatives still explain the preferences they miss.

## Future improvements

A larger, more balanced catalog would help distinguish gaps caused by the ranking policy from gaps caused by the data. I would test the same requests against several catalogs, track full-match coverage by genre and mood, and ask listeners whether they prefer mood-first or genre-first alternatives before changing the fallback policy.
