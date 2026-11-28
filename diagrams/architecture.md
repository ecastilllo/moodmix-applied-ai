# MoodMix architecture

```mermaid
flowchart TD
    Listener["Listener preferences"] --> CLI["CLI and input validation"]
    Catalog["Local song catalog"] --> Retrieve["Load and validate tracks"]
    CLI --> Resolve["Normalize labels and resolve mood"]
    Retrieve --> Resolve
    Resolve --> Rank["MoodMix 1.0 weighted ranker"]
    Rank --> Check{"Any full matches?"}
    Check -- Yes --> Matches["Show matching tracks and score breakdowns"]
    Check -- No --> OptIn{"Alternatives enabled and tracks available?"}
    OptIn -- Yes --> Alternatives["Show labeled alternatives and tradeoffs"]
    OptIn -- No --> Gap["Explain the catalog gap"]
    Matches --> Review["Listener reviews results"]
    Alternatives --> Review
    Gap --> Review
    Tests["Automated tests"] -.-> CLI
    Tests -.-> Rank
    Tests -.-> Check
    Tests -.-> OptIn
```

The CLI is the entry point for listener preferences and evaluation profiles. The coverage check runs on every recommendation request. The listener can revise the input or opt in to fallback results after reviewing a catalog gap.
