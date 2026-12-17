import re
from bisect import bisect_right

from langchain_text_splitters import RecursiveCharacterTextSplitter

from backend.config import CHUNK_SIZE, CHUNK_OVERLAP


# ======================================================
# PAGE CLEANING PATTERNS
# ======================================================

# RBI PDFs separate the page body from its footnotes with a line made only of
# spaces (the rendered footnote rule).
FOOTNOTE_RULE = re.compile(r"\n[ \t]{20,}\n")

# A footnote block must start with a footnote number, e.g. "9  Amended vide ...".
FOOTNOTE_START = re.compile(r"^\s*\d{1,3}\s+\S")

# ======================================================
# CLAUSE-START SEPARATOR
# ======================================================

# One combined regex for every clause start, so the splitter can pack
# neighbouring clauses together and only cuts *between* clauses:
#   34.  33A.          numbered paragraphs
#   (a)  a.            lettered sub-clauses
#   (iv)  iv)  iv.     roman-numeral sub-clauses
_ROMAN = (
    r"(?:i|ii|iii|iv|v|vi|vii|viii|ix|x|xi|xii|xiii|xiv|xv"
    r"|xvi|xvii|xviii|xix|xx)"
)

CLAUSE_START = (
    r"\n(?=\s*(?:"
    r"\d{1,3}[A-Z]?\."
    r"|\([a-z]{1,2}\)"
    r"|[a-z]\."
    r"|\(?" + _ROMAN + r"\)"
    r"|" + _ROMAN + r"\."
    r")\s)"
)

SEPARATORS = [
    CLAUSE_START,
    r"\n",
    r"\.\s",
    r";",
    r",",
    r"\s",
    ""
]


# ======================================================
# DETECT TOPIC
# ======================================================

def detect_topic(text):

    text = text.lower()

    if "beneficial owner" in text or "beneficial ownership" in text:
        return "BENEFICIAL_OWNERSHIP"

    elif "know your customer" in text or "kyc" in text:
        return "KYC"

    elif "customer due diligence" in text:
        return "CDD"

    elif "aml" in text or "anti money laundering" in text:
        return "AML"

    elif "wire transfer" in text:
        return "WIRE_TRANSFER"

    elif "politically exposed person" in text or "pep" in text:
        return "PEP"

    elif "risk" in text:
        return "RISK"

    return "GENERAL"


# ======================================================
# DETECT ENTITY TYPE
# ======================================================

def detect_entity(text):

    text = text.lower()

    if "customer is a company" in text:
        return "COMPANY"

    elif "partnership firm" in text:
        return "PARTNERSHIP"

    elif "trust" in text:
        return "TRUST"

    elif "unincorporated association" in text:
        return "UNINCORPORATED_ASSOCIATION"

    elif "body of individuals" in text:
        return "BODY_OF_INDIVIDUALS"

    elif "natural person" in text:
        return "NATURAL_PERSON"

    return "GENERAL"


# ======================================================
# DETECT CHUNK TYPE
# ======================================================

def detect_chunk_type(text):

    text = text.lower()

    if any(word in text for word in [
        "shall",
        "must",
        "required",
        "mandatory"
    ]):
        return "COMPLIANCE_CLAUSE"

    elif "penalty" in text or "fine" in text:
        return "PENALTY"

    elif any(word in text for word in [
        "procedure",
        "process",
        "steps"
    ]):
        return "PROCEDURE"

    elif "definition" in text or "means" in text:
        return "DEFINITION"

    return "GENERAL"


# ======================================================
# CLEAN PAGE TEXT
# ======================================================

def clean_page_text(text, page_number):
    """
    Remove the page-number header and the footnote block from one page.

    Returns (cleaned_text, removed) where `removed` lists every piece of
    text that was taken out, so callers can report it. Text is only
    removed when it matches the expected layout exactly; otherwise the
    page is returned unchanged.
    """

    removed = []

    # -------------------------------------
    # Page-number header: first line is
    # exactly this page's number
    # -------------------------------------

    lines = text.split("\n")

    if lines and lines[0].strip() == str(page_number):

        removed.append(lines[0].strip())

        text = "\n".join(lines[1:]).lstrip()

    # -------------------------------------
    # Footnote block: everything after the
    # footnote rule, if it starts with a
    # numbered footnote
    # -------------------------------------

    match = FOOTNOTE_RULE.search(text)

    if match:

        footnotes = text[match.end():]

        if FOOTNOTE_START.match(footnotes):

            removed.append(footnotes.strip())

            text = text[:match.start()]

    return text.strip(), removed


# ======================================================
# CHUNK DOCUMENTS
# ======================================================

def chunk_documents(documents):
    """
    Split pages into clause-aware chunks.

    Input : list of {document_name, page_number, text} (one per page),
            as returned by extract_text_from_pdf().
    Output: list of chunk dicts. Pages of the same document are joined
            before splitting, so a clause that continues onto the next
            page stays in one chunk. page_number is the page where the
            chunk starts; page_end is the page where it ends.
    """

    splitter = RecursiveCharacterTextSplitter(

        chunk_size=CHUNK_SIZE,

        chunk_overlap=CHUNK_OVERLAP,

        separators=SEPARATORS,

        is_separator_regex=True,

        add_start_index=True
    )

    # =====================================
    # GROUP PAGES BY DOCUMENT
    # =====================================

    grouped = {}

    for doc in documents:

        grouped.setdefault(doc["document_name"], []).append(doc)

    final_chunks = []

    for document_name, pages in grouped.items():

        pages = sorted(pages, key=lambda p: p["page_number"])

        # =================================
        # CLEAN PAGES + TRACK PAGE OFFSETS
        # =================================

        page_starts = []
        page_numbers = []
        cleaned_pages = []
        offset = 0

        headers_removed = 0
        footnote_blocks_removed = 0
        footnote_chars_removed = 0

        for page in pages:

            cleaned, removed = clean_page_text(
                page["text"],
                page["page_number"]
            )

            for piece in removed:

                if piece == str(page["page_number"]):
                    headers_removed += 1
                else:
                    footnote_blocks_removed += 1
                    footnote_chars_removed += len(piece)

            page_starts.append(offset)
            page_numbers.append(page["page_number"])
            cleaned_pages.append(cleaned)

            # +1 for the "\n" used to join pages
            offset += len(cleaned) + 1

        full_text = "\n".join(cleaned_pages)

        print(
            f"[chunker] {document_name}: removed {headers_removed} page headers, "
            f"{footnote_blocks_removed} footnote blocks "
            f"({footnote_chars_removed} chars)"
        )

        def page_at(char_offset):
            return page_numbers[bisect_right(page_starts, char_offset) - 1]

        # =================================
        # SPLIT + MAP CHUNKS TO PAGES
        # =================================

        page_chunk_counts = {}

        for split in splitter.create_documents([full_text]):

            raw = split.page_content

            chunk = raw.strip()

            if len(chunk) < 40:
                continue

            start = (
                split.metadata["start_index"]
                + len(raw) - len(raw.lstrip())
            )

            end = start + len(chunk) - 1

            page_number = page_at(start)

            page_end = page_at(end)

            i = page_chunk_counts.get(page_number, 0)

            page_chunk_counts[page_number] = i + 1

            chunk_data = {

                "document_name": document_name,

                "page_number": page_number,

                "page_end": page_end,

                "chunk_id": f"{page_number}_{i}",

                "chunk_text": chunk,

                "topic": detect_topic(chunk),

                "entity": detect_entity(chunk),

                "chunk_type": detect_chunk_type(chunk),

                "chunk_length": len(chunk)
            }

            final_chunks.append(chunk_data)

    return final_chunks