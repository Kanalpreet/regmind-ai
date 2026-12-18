"""Domain synonym expansion applied to queries before retrieval.

Users often write informal or abbreviated KYC terms ("video kyc", "CKYC",
"PEP") while the RBI KYC Master Direction uses formal names ("V-CIP",
"Central KYC Records Registry", "Politically Exposed Persons"). Neither
BM25 nor the embedding model reliably bridges that gap, so before retrieval
the query is extended with the equivalent terms. Only retrieval sees the
expanded text; the LLM still receives the user's original query.
"""

import re


# Each group lists equivalent terms. If any term in a group appears in the
# query (case-insensitive, whole word), the other terms of the group are
# appended to the retrieval query.
SYNONYM_GROUPS = [
    [
        "video kyc",
        "video-kyc",
        "vkyc",
        "v-cip",
        "vcip",
        "video based customer identification process",
    ],
    [
        "ckyc",
        "ckycr",
        "central kyc",
        "central kyc records registry",
    ],
    [
        "pep",
        "peps",
        "politically exposed person",
        "politically exposed persons",
    ],
    [
        "ovd",
        "ovds",
        "officially valid document",
        "officially valid documents",
    ],
    [
        "beneficial owner",
        "beneficial owners",
        "beneficial ownership",
        "bo",
    ],
]

# Short abbreviations that are too ambiguous to use as triggers on their
# own (e.g. "bo"); they are still added as expansion terms.
_EXPAND_ONLY = {"bo"}


def _pattern(term):
    # Whole-word match; hyphen and space are interchangeable.
    escaped = re.escape(term).replace(r"\-", r"[-\s]?").replace(r"\ ", r"[-\s]+")
    return re.compile(rf"(?<![\w-]){escaped}(?![\w-])", re.IGNORECASE)


_COMPILED = [
    [(term, _pattern(term)) for term in group]
    for group in SYNONYM_GROUPS
]


def expand_query(query):
    """Return the query with equivalent domain terms appended.

    Returns the query unchanged when no known term is present.
    """

    if not query:
        return query

    additions = []

    for group in _COMPILED:

        if not any(
            pattern.search(query)
            for term, pattern in group
            if term not in _EXPAND_ONLY
        ):
            continue

        for term, pattern in group:
            if not pattern.search(query) and term not in additions:
                additions.append(term)

    if not additions:
        return query

    return f"{query} ({'; '.join(additions)})"
