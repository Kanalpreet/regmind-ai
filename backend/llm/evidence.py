"""Shared helpers for labelling retrieved evidence and checking citations.

Every retrieved chunk gets a request-local source ID (S1, S2, ...) in
retrieval order. The same IDs are shown to the LLM and returned to the
caller, so citations in a model answer can be checked against the evidence
that was actually supplied.
"""

import json
import re


# A clause marker printed at the very start of a chunk, e.g. "37.", "d.",
# "(a)", "(iv)". This is only what the chunk text itself shows; the parent
# paragraph number is not stored in metadata, so no fuller reference is
# claimed.
_LEADING_MARKER = re.compile(
    r"^\s*(\d{1,3}[A-Z]?\.|\([a-z]{1,2}\)|[a-z]\.|\(?[ivx]{1,5}\)|[ivx]{1,5}\.)\s"
)

_INLINE_CITATION = re.compile(r"\[(S\d+)\]")


def _pretty_document(name):
    return (name or "Unknown Document").replace(".pdf", "").replace("_", " ").title()


def label_sources(chunks):
    """Return one source record per chunk, in retrieval order."""

    sources = []

    for i, chunk in enumerate(chunks, start=1):

        metadata = chunk.get("metadata", {})

        page = metadata.get("page_number", chunk.get("page_number"))
        page_end = metadata.get("page_end", chunk.get("page_end", page))

        if page_end is None or page_end == page:
            page_range = f"p.{page}"
        else:
            page_range = f"pp.{page}-{page_end}"

        marker = _LEADING_MARKER.match(chunk.get("chunk_text", ""))

        sources.append({
            "source_id": f"S{i}",
            "document_name": metadata.get("document_name", "Unknown Document"),
            "document": _pretty_document(metadata.get("document_name")),
            "page": page,
            "page_end": page_end,
            "page_range": page_range,
            "clause_marker": marker.group(1) if marker else None,
            "source": metadata.get("namespace", "Unknown"),
            "chunk_text": chunk.get("chunk_text", ""),
        })

    return sources


def format_sources_for_prompt(sources):
    """Render labelled evidence blocks for an LLM prompt."""

    blocks = []

    for s in sources:

        marker = (
            f"starts at clause marker \"{s['clause_marker']}\""
            if s["clause_marker"]
            else "no paragraph reference available"
        )

        blocks.append(
            f"[{s['source_id']}] {s['document_name']} | {s['page_range']} | {marker}\n"
            f"{s['chunk_text'].strip()}"
        )

    return "\n\n".join(blocks)


SNIPPET_CHARS = 600


def _snippet(text):
    text = " ".join((text or "").split())
    if len(text) <= SNIPPET_CHARS:
        return text
    return text[:SNIPPET_CHARS].rsplit(" ", 1)[0] + " ..."


def public_source(s, cited_ids=()):
    """Source record returned to API callers.

    `snippet` is a shortened excerpt of the retrieved chunk for display;
    the full chunk text is not returned.
    """

    return {
        "source_id": s["source_id"],
        "document": s["document"],
        "page": s["page"],
        "page_end": s["page_end"],
        "page_range": s["page_range"],
        "clause_marker": s["clause_marker"],
        "source": s["source"],
        "cited": s["source_id"] in cited_ids,
        "snippet": _snippet(s.get("chunk_text")),
    }


def check_citations(cited_ids, sources, extra_text=""):
    """Split cited IDs (plus any inline [Sx] in extra_text) into valid/invalid."""

    known = {s["source_id"] for s in sources}

    found = list(cited_ids or [])
    found += _INLINE_CITATION.findall(extra_text or "")

    valid, invalid = [], []

    for sid in found:
        target = valid if sid in known else invalid
        if sid not in target:
            target.append(sid)

    return valid, invalid


def extract_json_object(text):
    """Decode the first JSON object in text. Raises ValueError on failure."""

    if not text:
        raise ValueError("Empty model response")

    start = text.find("{")

    if start == -1:
        raise ValueError("No JSON object found in model response")

    try:
        parsed, _ = json.JSONDecoder().raw_decode(text[start:])
    except json.JSONDecodeError as e:
        raise ValueError(f"Malformed JSON: {e.msg}") from e

    if not isinstance(parsed, dict):
        raise ValueError("Model response JSON is not an object")

    return parsed
