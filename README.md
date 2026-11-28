# MoodMix 2.0 · Applied AI Music Recommender

MoodMix recommends tracks for a listener’s preferred genre, mood, and energy. It checks whether the ranked tracks meet the request, explains their scores, and lets the listener decide whether to see alternatives when the catalog comes up short.

## Original project

[Music Recommender Simulation (Module 3)](https://github.com/ecastilllo/ai110-module3show-musicrecommendersimulation-starter) was built to demonstrate content-based music recommendations. MoodMix 1.0 ranked 18 fictional tracks by mood, genre, and energy, explained each score, and compared its results across four sample profiles. It returned five tracks even when none matched the requested mood.

## Architecture

The command-line interface loads the catalog and passes the listener’s preferences to the recommendation workflow. The original ranker scores catalog tracks. The new coverage check filters the ranked tracks before they reach the user and reports any mismatches when alternatives are enabled. Tests exercise both the workflow and the command-line entry point. [Mermaid architecture diagram](diagrams/architecture.md)

## Setup

1. Clone this repository and enter its folder.

   ```sh
   git clone https://github.com/ecastilllo/moodmix-applied-ai.git
   cd moodmix-applied-ai
   ```

2. Make sure Python 3.10 or later is available. The application and tests use the Python standard library.

   ```sh
   python --version
   ```

3. Run the default profile or view the available options.

   ```sh
   python -m src.main
   python -m src.main --help
   ```

Use `py` in place of `python` if you use the Windows Python launcher. For a custom request, provide `--genre`, `--mood`, and `--energy` together. Energy ranges from 0 to 1. Use `--verbose` to log the decision status and counts to standard error.

## Sample interactions

**Chill lofi with two catalog matches**

```text
$ python -m src.main --genre lofi --mood chill --energy 0.40
Request: lofi / chill / energy 0.40
Status: matched (2/18 tracks meet all preferences)
1. Midnight Coding by LoRoom - 99.40/100
   Score breakdown: Mood match (chill, +40.00); Genre match (lofi, +30.00); Energy similarity (0.42 vs target 0.40, +29.40)
2. Library Rain by Paper Lanterns - 98.50/100
   Score breakdown: Mood match (chill, +40.00); Genre match (lofi, +30.00); Energy similarity (0.35 vs target 0.40, +28.50)
```

**High-energy sad pop with a catalog gap**

```text
$ python -m src.main --genre pop --mood sad --energy 0.90
Request: pop / sad / energy 0.90
Status: no_match (0/18 tracks meet all preferences)
Interpreted mood 'sad' as 'melancholic'.
No tracks meet all preferences. Use --allow-alternatives to see partial matches.
```

**The same request with alternatives enabled** (output excerpt)

```text
$ python -m src.main --genre pop --mood sad --energy 0.90 --allow-alternatives
Request: pop / sad / energy 0.90
Status: alternatives (0/18 tracks meet all preferences)
Interpreted mood 'sad' as 'melancholic'.
No tracks meet all preferences. Alternatives with the requested mood appear first.
1. Low Lantern by Dusk Assembly - 56.50/100
   Score breakdown: Mood match (melancholic, +40.00); Energy similarity (0.45 vs target 0.90, +16.50)
   Tradeoffs: genre trip hop instead of pop; energy gap 0.45 exceeds 0.20
```

## Design decisions

- **Retain explainable scoring.** The ranker awards 40 points for mood, 30 for genre, and up to 30 for energy similarity. Song ID breaks score ties. A score measures fit under these rules.
- **Verify the request after ranking.** A track must match the genre and resolved mood and be within 0.20 of the requested energy. This threshold is a project design choice. Stricter filtering often yields shorter lists.
- **Disclose mood aliases and fallback.** The workflow uses a small, explicit alias list when the original label is absent and the mapped label exists. If there are no full matches, opt-in alternatives favor the resolved mood first and use the original score within each group. Every alternative lists its mismatches.
- **Keep requests local.** The CLI reads a local CSV, validates the catalog and preferences, and reports input errors without a traceback. Its optional decision logs contain counts and status. There is no account, API key, or listening history.

## Testing summary

```sh
python -m unittest discover -s tests -v
python -m src.main --evaluate
```

All **14 automated tests** passed on Python 3.12, including command-line tests for invalid input and unreadable catalogs. The four original profiles returned **1, 2, 1, and 0** full matches. Initially, sorting alternatives only by score still put Gym Hero ahead of the mood match for sad pop. The revised fallback ordering surfaces the mood match and discloses the genre and energy gaps. The suite validates the documented behavior on the supplied catalog and constructed cases. [Evaluation and responsible-AI reflection](model_card.md)

## Reflection

The original ranking experiment showed how a convincing score can hide a failed preference. Adding a separate coverage decision made the result easier to test and gave the listener a way to decide which compromises were acceptable.
