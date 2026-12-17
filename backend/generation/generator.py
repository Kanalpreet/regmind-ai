import os

from groq import Groq
from dotenv import load_dotenv

from backend.config import GROQ_MODEL
from backend.ml.predict_risk import predict_risk
from backend.llm.evidence import (
    label_sources,
    format_sources_for_prompt,
    public_source,
    check_citations,
    extract_json_object,
)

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

ANSWER_SCHEMA = {
    "type": "object",
    "properties": {
        "answer": {"type": "string"},
        "compliance_points": {"type": "array", "items": {"type": "string"}},
        "cited_source_ids": {"type": "array", "items": {"type": "string"}},
        "summary": {"type": "string"},
    },
    "required": ["answer", "compliance_points", "cited_source_ids", "summary"],
    "additionalProperties": False,
}

# =========================================
# GENERATE RESPONSE
# =========================================

def generate_response(
    query,
    retrieved_chunks,
    conversation_history
):

    # =====================================
    # LABELLED EVIDENCE (S1, S2, ...)
    # =====================================

    sources = label_sources(retrieved_chunks)

    context = format_sources_for_prompt(sources)

    # =====================================
    # COMBINE TEXT FOR ML
    # =====================================

    combined_text = " ".join(
        [
            chunk["chunk_text"]
            for chunk in retrieved_chunks
        ]
    )

    # =====================================
    # ML RISK PREDICTION
    # Returned to the caller as risk_analysis, but no longer placed in the
    # prompt: it is a keyword classifier and was not informative there.
    # =====================================

    risk_result = predict_risk(
        combined_text
    )

    # =====================================
    # SOURCE PAGES
    # =====================================

    source_pages = list(
        set(
            [
                chunk.get("metadata", {}).get(
                    "page_number",
                    chunk.get("page_number")
                )
                for chunk in retrieved_chunks
            ]
        )
    )

    # =====================================
    # CONVERSATION HISTORY
    # =====================================

    history = ""

    for message in conversation_history:

        history += (
            f"{message['role'].capitalize()}: "
            f"{message['content']}\n"
        )

    # =====================================
    # PROMPT
    # =====================================

    system_prompt = """You are RegMind AI, an RBI compliance assistant.

Answer ONLY from the retrieved RBI evidence. Each evidence block is labelled [source ID] document | page range | paragraph reference if available.

Rules:
- Every factual statement about an RBI requirement must cite the source ID(s) it comes from inline, for example [S2].
- Use only source IDs that appear in the evidence. Never invent requirements, paragraph numbers, page numbers or source IDs.
- Keep thresholds, operators ("more than", "or more", "at least") and time periods exactly as the evidence states them.
- If the evidence does not answer the question, say so plainly in "answer", leave "compliance_points" empty and leave "cited_source_ids" empty.
- Use the conversation history only to understand what the question refers to, not as a source of RBI requirements.
- "cited_source_ids" must list every source ID cited in "answer" and "compliance_points".

Return one JSON object that matches the required schema. No markdown, no text outside the JSON."""

    user_prompt = f"""CONVERSATION HISTORY
{history if history else "(none)"}

RETRIEVED RBI EVIDENCE
{context if context else "(no evidence retrieved)"}

CURRENT USER QUESTION
{query}"""

    # =====================================
    # GROQ RESPONSE (strict JSON schema)
    # =====================================

    response = client.chat.completions.create(

        model=GROQ_MODEL,

        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],

        temperature=0.2,

        response_format={
            "type": "json_schema",
            "json_schema": {
                "name": "compliance_answer",
                "strict": True,
                "schema": ANSWER_SCHEMA,
            },
        },
    )

    llm_response = response.choices[0].message.content

    return build_answer_result(
        llm_response,
        sources,
        risk_result,
        source_pages
    )


# =========================================
# VALIDATE AND ASSEMBLE ANSWER
# =========================================

def build_answer_result(
    llm_response,
    sources,
    risk_result,
    source_pages
):

    errors = []

    try:

        parsed_response = extract_json_object(llm_response)

        if not isinstance(parsed_response.get("answer"), str):
            errors.append("missing_or_invalid: answer")

        if not isinstance(parsed_response.get("summary"), str):
            errors.append("missing_or_invalid: summary")

        points = parsed_response.get("compliance_points")

        if not isinstance(points, list) or not all(isinstance(p, str) for p in points):
            errors.append("missing_or_invalid: compliance_points")

        cited = parsed_response.get("cited_source_ids")

        if not isinstance(cited, list) or not all(isinstance(c, str) for c in cited):
            errors.append("missing_or_invalid: cited_source_ids")

    except ValueError as e:

        parsed_response = {}

        errors.append(f"parse_error: {e}")

    if errors:

        # Show the raw text, never present it as a validated answer.
        parsed_response = {

            "answer": llm_response,

            "compliance_points": [],

            "summary": "Parsing failed",

            "cited_source_ids": []
        }

    # =====================================
    # CITATION CHECK
    # =====================================

    inline_text = " ".join(
        [parsed_response["answer"] or ""] + list(parsed_response["compliance_points"])
    )

    valid_ids, invalid_ids = check_citations(
        parsed_response["cited_source_ids"],
        sources,
        inline_text
    )

    # =====================================
    # SOURCE EVIDENCE (one entry per retrieved chunk)
    # =====================================

    source_evidence = [
        public_source(s, valid_ids)
        for s in sources
    ]

    # =====================================
    # FINAL RESPONSE
    # =====================================

    return {

        "answer": parsed_response.get(
            "answer"
        ),

        "compliance_points": parsed_response.get(
            "compliance_points"
        ),

        "summary": parsed_response.get(
            "summary"
        ),

        "risk_analysis": risk_result,

        "source_pages": source_pages,

        "source_evidence": source_evidence,

        "cited_source_ids": valid_ids,

        "invalid_citations": invalid_ids,

        "grounded": bool(valid_ids) and not errors,

        "validation_errors": errors
    }
