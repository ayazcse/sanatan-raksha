"""
A small, deterministic, CLEARLY SYNTHETIC labelled evaluation set for the
duplicate-report detector.

Why this exists: at this early stage the platform does not yet have a large
enough volume of real, moderator-confirmed duplicate pairs to evaluate a
classifier against (see docs/KNOWN_LIMITATIONS.md). Training and evaluating
on literally nothing would mean either skipping evaluation (dishonest — the
spec requires real metrics) or fabricating numbers (explicitly forbidden).
This module instead builds a small labelled set by hand, from paraphrased
variants of invented incident templates, so that precision/recall/F1 are
genuinely computed against a known ground truth. It is NOT a benchmark of
real-world duplicate-detection accuracy, and every string in it is tagged
[SYNTHETIC EVAL] so it can never be mistaken for a real report if it ever
leaked into a listing (it is never written to the `incident_reports` table).

As real moderator-confirmed duplicates accumulate (via
IncidentReport.duplicate_of_report_id), docs/ML_TRAINING_GUIDE.md describes
how to swap this synthetic set for a held-out split of real labelled pairs.
"""

TAG = "[SYNTHETIC EVAL] "

# Each template has two human-paraphrased variants describing the SAME
# invented incident. Vocabulary overlap is intentionally partial (synonym
# swaps, reordering, added/removed detail) so the task isn't trivial exact-
# match detection.
_DUPLICATE_TEMPLATE_PAIRS: list[tuple[str, str]] = [
    (
        "The outer boundary wall of the temple complex was found damaged near "
        "the eastern gate, with visible cracks appearing after recent heavy rain.",
        "Cracks have appeared in the temple's eastern boundary wall after the "
        "recent rains, and the wall near the east gate looks structurally damaged.",
    ),
    (
        "A brass bell kept in the main hall of the shrine appears to be missing "
        "since last week, and no one at the site could explain where it went.",
        "The brass bell from the shrine's main hall has gone missing over the "
        "past week; nobody on site knows what happened to it.",
    ),
    (
        "Visitors report that the only accessible ramp to the temple entrance is "
        "blocked by construction debris, making it difficult for elderly devotees.",
        "The access ramp at the temple's entrance is obstructed by leftover "
        "construction material, creating difficulty for elderly visitors.",
    ),
    (
        "Graffiti was spray-painted on the side wall of the pilgrimage rest-house "
        "overnight, and the local caretaker has not yet cleaned it.",
        "Someone spray-painted graffiti on the pilgrimage rest-house's side wall "
        "during the night; the caretaker has still not removed it.",
    ),
    (
        "An old stone inscription near the temple courtyard has worn away "
        "further due to uncontrolled foot traffic walking directly over it.",
        "Because pilgrims keep walking directly over it, the ancient stone "
        "inscription in the courtyard has eroded even more than before.",
    ),
    (
        "A dispute has arisen over a plot of land adjoining the temple that a "
        "private party claims was wrongly included in the temple's boundary.",
        "A private party is disputing the temple's boundary, claiming an "
        "adjoining plot of land was wrongly marked as temple property.",
    ),
    (
        "The public drinking-water tap outside the temple has stopped working "
        "and devotees have been asking the trust to repair it for weeks.",
        "Devotees have repeatedly asked the temple trust to fix the public "
        "drinking-water tap outside the premises, which stopped working weeks ago.",
    ),
    (
        "Unknown individuals were seen removing small stone fragments from a "
        "ruined section of the monastery late at night.",
        "Late at night, unidentified people were seen taking small stone pieces "
        "from a ruined part of the monastery.",
    ),
]

# Clearly distinct invented incidents, used to build negative (non-duplicate) pairs.
_DISTINCT_TEMPLATES: list[str] = [
    "A new signboard giving the temple's visiting hours was installed near the main gate this month.",
    "The annual chariot festival procession route was changed slightly this year due to road repairs.",
    "A local school group visited the heritage site for an educational tour organised by the trust.",
    "The temple management announced a fresh coat of paint for the main gopuram ahead of the festival season.",
    "A researcher documented a previously uncatalogued manuscript stored in the temple's archive room.",
    "The temple's annual accounts were published on the trust's noticeboard as required by the by-laws.",
]


def build_labelled_pairs() -> list[tuple[str, str, int]]:
    """
    Returns a list of (text_a, text_b, label) where label=1 means "the same
    underlying incident, described twice" and label=0 means "different
    incidents". All text is prefixed with the SYNTHETIC EVAL tag.
    """
    pairs: list[tuple[str, str, int]] = []

    for a, b in _DUPLICATE_TEMPLATE_PAIRS:
        pairs.append((TAG + a, TAG + b, 1))

    # Negative pairs: one variant from a duplicate-template pair, matched
    # against an unrelated distinct template. Sampled (not exhaustive) to
    # keep the evaluation set roughly balanced between classes.
    all_variants = [TAG + a for a, _ in _DUPLICATE_TEMPLATE_PAIRS]
    distinct = [TAG + t for t in _DISTINCT_TEMPLATES]
    for i, variant in enumerate(all_variants):
        distinct_text = distinct[i % len(distinct)]
        pairs.append((variant, distinct_text, 0))

    # A few distinct-vs-distinct negative pairs too, so the negative class
    # isn't entirely "duplicate-template vs distinct-template".
    for i in range(len(distinct) - 1):
        pairs.append((distinct[i], distinct[i + 1], 0))

    return pairs


def all_texts() -> list[str]:
    """Every unique sentence in the synthetic set, for fitting the vectorizer."""
    texts: list[str] = []
    for a, b in _DUPLICATE_TEMPLATE_PAIRS:
        texts.append(TAG + a)
        texts.append(TAG + b)
    texts.extend(TAG + t for t in _DISTINCT_TEMPLATES)
    return texts
