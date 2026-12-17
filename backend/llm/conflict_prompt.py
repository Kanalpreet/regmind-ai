# =========================================
# CONFLICT DETECTION PROMPT AND OUTPUT SCHEMA
# =========================================

from backend.llm.evidence import format_sources_for_prompt


CLASSIFICATIONS = ["CONFLICT", "STRICTER", "ALIGNED", "UNCLEAR"]

RISK_LEVELS = ["Low", "Medium", "High"]


# Field order is deliberate: the model writes the provision, evidence and
# comparison before it writes the classification.
CONFLICT_SCHEMA = {
    "type": "object",
    "properties": {
        "subject": {"type": "string"},
        "entity_type": {"type": "string"},
        "applicable_provision_quote": {"type": "string"},
        "cited_source_ids": {"type": "array", "items": {"type": "string"}},
        "rbi_requirement": {"type": "string"},
        "policy_requirement": {"type": "string"},
        "comparison": {"type": "string"},
        "classification": {"type": "string", "enum": CLASSIFICATIONS},
        "risk_level": {"type": "string", "enum": RISK_LEVELS},
        "reason": {"type": "string"},
        "rbi_position": {"type": "string"},
        "internal_policy_position": {"type": "string"},
        "recommendation": {"type": "string"},
    },
    "required": [
        "subject", "entity_type", "applicable_provision_quote", "cited_source_ids",
        "rbi_requirement", "policy_requirement", "comparison", "classification",
        "risk_level", "reason", "rbi_position", "internal_policy_position",
        "recommendation",
    ],
    "additionalProperties": False,
}


SYSTEM_PROMPT = """You are RegMind AI, a regulatory compliance analyst. You compare one internal bank policy clause against retrieved RBI regulatory text and classify the clause.

CLASSIFICATIONS (use exactly one)
- CONFLICT: the internal clause is weaker than, or violates, an applicable RBI requirement.
- STRICTER: the internal clause imposes a more stringent requirement than the applicable RBI requirement.
- ALIGNED: the internal clause meets or matches the applicable RBI requirement.
- UNCLEAR: the retrieved evidence does not contain the applicable provision, or it is too ambiguous to decide.

METHOD (follow in order)
1. Identify the exact subject of the internal clause (for example: beneficial-ownership threshold, review frequency, document requirement) and the exact entity or customer type it applies to.
2. Find the RBI provision in the evidence that governs that same subject for that same entity or customer type. Quote it verbatim and cite its source ID(s).
3. State the RBI requirement and the internal requirement precisely, including numbers, units and operators ("more than", "or more", "at least", "within").
4. Compare them using the rules below.
5. Only then choose the classification.

COMPARISON RULES
- Use only the provision for the entity type named in the clause. Beneficial-ownership rules differ for companies, partnership firms, unincorporated associations or bodies of individuals, and trusts; never apply one entity's threshold to another.
- Do not compare against an unrelated RBI provision. A clause about one obligation (for example, reviewing a customer's risk categorisation) must be compared with the RBI provision on that same obligation, not with a different obligation (for example, a different review, an updation of records, or a reporting deadline) even if it mentions the same customer category or a time period.
- Beneficial-ownership thresholds: a lower threshold captures more owners and is STRICTER. A higher threshold can miss people RBI requires to be identified and is a CONFLICT.
- Boundaries: "more than X%" excludes exactly X%; "X% or more" includes exactly X%.
  - Internal "X% or more" vs RBI "more than X%": STRICTER (it also captures holders of exactly X%).
  - Internal "more than X%" vs RBI "X% or more": CONFLICT (it misses holders of exactly X%).
  - Internal clause that states only "an X% threshold" vs RBI at the same X: ALIGNED; mention the boundary wording in the comparison.
- Frequencies: "at least once in N months/years" is a MINIMUM frequency, not a maximum. A more frequent internal review is STRICTER; the same frequency is ALIGNED; a less frequent one is a CONFLICT.
- A clause that does not mention every RBI requirement is not a conflict for that reason alone. Judge only what the clause states.
- If the governing provision for the clause's subject and entity type is not in the evidence, return UNCLEAR. Do not guess and do not rely on outside knowledge.

EVIDENCE AND CITATION RULES
- Use only the RBI evidence provided. Never invent RBI requirements, paragraph numbers, page numbers or source IDs.
- applicable_provision_quote must be copied verbatim from the cited source(s). For UNCLEAR with no applicable provision, use an empty string and an empty cited_source_ids list.
- cited_source_ids must list only IDs that appear in the evidence (for example "S1").
- In reason and rbi_position, refer to evidence by source ID, for example [S1].

RISK LEVEL
- STRICTER or ALIGNED: Low.
- CONFLICT: Medium, or High if the clause removes or weakens identification of persons, customer due diligence or monitoring that RBI requires.
- UNCLEAR: Medium (needs human review).

OUTPUT
Return one JSON object that matches the required schema. No markdown, no text outside the JSON."""


def build_conflict_prompt(query, sources):
    """Return (system_prompt, user_prompt) for labelled RBI sources."""

    evidence = format_sources_for_prompt(sources) if sources else "(no evidence retrieved)"

    user_prompt = f"""INTERNAL POLICY CLAUSE
{query}

RBI EVIDENCE
Each block is labelled [source ID] document | page range | paragraph reference if available.

{evidence}"""

    return SYSTEM_PROMPT, user_prompt
