import os
import re

from groq import Groq
from dotenv import load_dotenv

from backend.retrieval.dual_retriever import dual_retrieve

from backend.llm.conflict_prompt import (
    build_conflict_prompt,
    CONFLICT_SCHEMA,
    CLASSIFICATIONS,
    RISK_LEVELS,
)

from backend.llm.evidence import (
    label_sources,
    public_source,
    check_citations,
    extract_json_object,
)

from backend.config import GROQ_MODEL


# =========================================
# LOAD ENV
# =========================================

load_dotenv()

# =========================================
# GROQ CLIENT
# =========================================

client = Groq(
    api_key=os.getenv("GROQ_API_KEY")
)

TEMPERATURE = 0.1

STRING_FIELDS = [
    "subject", "entity_type", "applicable_provision_quote", "rbi_requirement",
    "policy_requirement", "comparison", "reason", "rbi_position",
    "internal_policy_position", "recommendation",
]


def _norm(text):
    return re.sub(r"\s+", " ", text or "").strip().lower()


# =========================================
# VALIDATE MODEL OUTPUT
# =========================================

def validate_conflict_response(raw_response, sources):
    """Turn the raw model text into the API result.

    Never returns "no conflict" for output that failed validation: any parse
    or schema error yields classification UNCLEAR with needs_review=True and
    the errors listed.
    """

    errors, warnings = [], []

    try:
        parsed = extract_json_object(raw_response)
    except ValueError as e:
        parsed = None
        errors.append(f"parse_error: {e}")

    if parsed is not None:

        for field in STRING_FIELDS:
            if field not in parsed:
                errors.append(f"missing_field: {field}")
            elif not isinstance(parsed[field], str):
                errors.append(f"invalid_type: {field} must be a string")

        cited = parsed.get("cited_source_ids")
        if "cited_source_ids" not in parsed:
            errors.append("missing_field: cited_source_ids")
        elif not isinstance(cited, list) or not all(isinstance(c, str) for c in cited):
            errors.append("invalid_type: cited_source_ids must be a list of strings")

        if "classification" not in parsed:
            errors.append("missing_field: classification")
        elif parsed["classification"] not in CLASSIFICATIONS:
            errors.append(f"invalid_value: classification {parsed['classification']!r}")

        if "risk_level" not in parsed:
            errors.append("missing_field: risk_level")
        elif parsed["risk_level"] not in RISK_LEVELS:
            errors.append(f"invalid_value: risk_level {parsed['risk_level']!r}")

    parsed = parsed or {}
    model_classification = parsed.get("classification")

    # ---- citations (checked even when other fields are invalid)
    cited_list = parsed.get("cited_source_ids")
    cited_list = cited_list if isinstance(cited_list, list) else []
    inline_text = " ".join(
        str(parsed.get(f, "")) for f in ("reason", "rbi_position", "comparison")
    )
    valid_ids, invalid_ids = check_citations(
        [c for c in cited_list if isinstance(c, str)], sources, inline_text
    )

    if invalid_ids:
        warnings.append(f"unknown_source_ids_removed: {invalid_ids}")

    if not errors and model_classification != "UNCLEAR" and not valid_ids:
        errors.append(
            f"uncited_classification: {model_classification} given without any valid source ID"
        )

    # ---- quote must come from a cited source (warning only)
    quote = parsed.get("applicable_provision_quote")
    if not errors and isinstance(quote, str) and quote.strip():
        cited_text = " ".join(
            _norm(s["chunk_text"]) for s in sources if s["source_id"] in valid_ids
        )
        if _norm(quote) not in cited_text:
            warnings.append("quote_not_found_verbatim_in_cited_sources")

    # ---- risk consistency (warning only, model value kept)
    if not errors:
        risk = parsed["risk_level"]
        if model_classification in ("STRICTER", "ALIGNED") and risk != "Low":
            warnings.append(f"risk_inconsistent: {model_classification} with {risk}")
        if model_classification == "CONFLICT" and risk == "Low":
            warnings.append("risk_inconsistent: CONFLICT with Low")

    # ---- build result
    if errors:
        classification = "UNCLEAR"
        risk_level = "Medium"
        reason = (
            "The model output could not be validated, so no compliance conclusion "
            "was drawn. Manual review required. Errors: " + "; ".join(errors)
        )
        recommendation = "Review this clause manually against the cited RBI sources."
    else:
        classification = model_classification
        risk_level = parsed["risk_level"]
        reason = parsed["reason"]
        recommendation = parsed["recommendation"]

    result = {
        # Fields used by the current frontend and evaluate.py
        "conflict_detected": classification == "CONFLICT",
        "risk_level": risk_level,
        "reason": reason,
        "rbi_position": parsed.get("rbi_position", "") if not errors else "",
        "internal_policy_position": parsed.get("internal_policy_position", "") if not errors else "",
        "recommendation": recommendation,

        # New fields
        "classification": classification,
        "needs_review": bool(errors) or classification == "UNCLEAR",
        "subject": parsed.get("subject", "") if not errors else "",
        "entity_type": parsed.get("entity_type", "") if not errors else "",
        "applicable_provision_quote": quote if (not errors and isinstance(quote, str)) else "",
        "rbi_requirement": parsed.get("rbi_requirement", "") if not errors else "",
        "policy_requirement": parsed.get("policy_requirement", "") if not errors else "",
        "comparison": parsed.get("comparison", "") if not errors else "",
        "cited_source_ids": valid_ids,
        "invalid_citations": invalid_ids,
        "source_evidence": [public_source(s, valid_ids) for s in sources],
        "validation_errors": errors,
        "validation_warnings": warnings,
        "model": GROQ_MODEL,
    }

    if errors:
        result["model_classification"] = model_classification
        result["raw_model_response"] = raw_response

    return result


# =========================================
# DETECT CONFLICT
# =========================================

def detect_conflict(

    query,

    top_k=5
):

    # =====================================
    # RETRIEVAL
    # =====================================

    retrieval_results = dual_retrieve(

        query,

        top_k=top_k,
        retrieve_internal=False
    )

    sources = label_sources(retrieval_results["rbi_chunks"])

    # =====================================
    # BUILD PROMPT
    # =====================================

    system_prompt, user_prompt = build_conflict_prompt(
        query,
        sources
    )

    # =====================================
    # GROQ RESPONSE (strict JSON schema)
    # =====================================

    response = client.chat.completions.create(

        model=GROQ_MODEL,

        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],

        temperature=TEMPERATURE,

        response_format={
            "type": "json_schema",
            "json_schema": {
                "name": "conflict_assessment",
                "strict": True,
                "schema": CONFLICT_SCHEMA,
            },
        },
    )

    llm_response = response.choices[0].message.content

    print("\n========== RAW GROQ RESPONSE ==========\n")
    print(llm_response)
    print("\n=======================================\n")

    return validate_conflict_response(llm_response, sources)
