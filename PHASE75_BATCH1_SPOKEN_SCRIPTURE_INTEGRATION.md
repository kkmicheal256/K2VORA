# K2VORA Phase 75 — Spoken Scripture Resolution Integration

## Scope delivered

This update continues Batch 1 (AI Bible Intelligence + Advanced Voice Recognition and Translation) using the Phase 74 project.

### Operator-selected Bible edition priority

- Live sermon scripture resolution now receives the Bible edition selected in the Bible Operator.
- If a specific edition is selected, that edition is searched first, followed by other installed editions within the existing cross-edition comparison limit.
- An unavailable or uninstalled edition is ignored; the resolver only returns text actually present in the local Bible library.

### Stronger evidence for explicit spoken references

- Explicit resolution results now preserve the recognized transcript that triggered the match.
- Each resolved verse range includes its individual verified verse numbers and text, as well as the combined display text.
- Complete-range validation remains in force: if any requested verse is missing from an edition, that incomplete range is not returned.

### Explicit vs thematic results

- Live preacher suggestions continue to label exact spoken citations as `explicit` and semantic retrieval as `thematic`.
- A thematic suggestion matching the same book, chapter, verse and edition as an explicit citation is suppressed to avoid presenting the same passage twice under two evidence types.
- All results remain operator-review suggestions. Nothing is automatically projected or sent to the audience.

## Verification

- `python -m compileall -q k2vora tests` — passed.
- Full suite with project root explicitly available: `PYTHONPATH=. python -m pytest -q` — 405 passed.
- ZIP integrity check — passed after packaging.

## Acceptance boundaries

- This is not a claim that every speech language/provider is available or equally accurate.
- The Windows PySide6 interface, real microphone input, and provider-specific recognition still require acceptance testing on the target Windows computer.
- Bible text is retrieved only from editions imported by the operator. Confirm each edition's licence and attribution before redistribution.
- Explicit reference recognition is not doctrinal interpretation; verify the passage and surrounding context before projection.
