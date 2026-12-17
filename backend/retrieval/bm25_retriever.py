import re

from rank_bm25 import BM25Okapi

from backend.ingest.pdf_parser import extract_text_from_pdf

from backend.ingest.chunker import chunk_documents


# =========================================
# CORPUS
# =========================================

# The BM25 corpus is the same PDF that backend/ingest_all.py
# ingests into the Pinecone namespace "rbi".
BM25_PDF_PATH = "data/raw/rbi_kyc.pdf"

BM25_NAMESPACE = "rbi"

# =========================================
# TOKENIZATION
# =========================================

# Function words that carry no retrieval signal. "shall" and "be" are
# included because they occur in most RBI chunks (about 240 and 200 of
# 329), so they only add noise. Negations ("not", "no") and modal words
# other than "shall" are kept on purpose.
STOPWORDS = {
    "a", "an", "the", "and", "or", "of", "to", "in", "on", "for",
    "by", "as", "at", "from", "with", "is", "are", "was", "were",
    "be", "it", "its", "this", "that", "which", "shall"
}


def _normalize_plural(token):
    """Conservative plural folding: trusts -> trust, companies -> company.
    Leaves words ending in -ss, -us, -is alone (process, status, basis)."""

    if len(token) > 4 and token.endswith("ies"):
        return token[:-3] + "y"

    if (
        len(token) > 3
        and token.endswith("s")
        and not token.endswith(("ss", "us", "is"))
    ):
        return token[:-1]

    return token


def tokenize(text):
    """Shared BM25 tokenizer, applied to both chunks and queries.

    - lowercase
    - "%" becomes the word "percent" (RBI text writes "10 percent")
    - punctuation and hyphens split words ("high-risk" == "high risk")
    - stopwords removed, plurals folded
    """

    text = text.lower().replace("%", " percent ")

    return [
        _normalize_plural(token)
        for token in re.findall(r"[a-z0-9]+", text)
        if token not in STOPWORDS
    ]


# =========================================
# GLOBAL CACHE
# =========================================

bm25 = None

chunks = None


# =========================================
# INITIALIZE BM25 ONCE
# =========================================

def initialize_bm25():

    global bm25

    global chunks

    # Avoid rebuilding
    if bm25 is not None:

        return

    print("\n[BM25] Initializing BM25 Retriever...\n")

    # =====================================
    # LOAD PDF
    # =====================================

    pages = extract_text_from_pdf(
        BM25_PDF_PATH
    )

    # =====================================
    # CHUNK DOCUMENTS
    # =====================================

    chunks = chunk_documents(
        pages
    )

    # =====================================
    # TOKENIZE
    # =====================================

    tokenized_chunks = [

        tokenize(chunk["chunk_text"])

        for chunk in chunks
    ]

    # =====================================
    # CREATE BM25
    # =====================================

    bm25 = BM25Okapi(
        tokenized_chunks
    )

    print("[BM25] Ready")


# =========================================
# BM25 SEARCH
# =========================================

def bm25_search(

    query,

    top_k=5
):

    global bm25

    global chunks

    # =====================================
    # ENSURE INITIALIZED
    # =====================================

    if bm25 is None:

        initialize_bm25()

    # =====================================
    # TOKENIZE QUERY
    # =====================================

    tokenized_query = tokenize(query)

    # =====================================
    # GET SCORES
    # =====================================

    scores = bm25.get_scores(
        tokenized_query
    )

    # =====================================
    # SORT RESULTS
    # =====================================

    ranked_results = sorted(

        enumerate(scores),

        key=lambda x: x[1],

        reverse=True
    )

    retrieved_chunks = []

    # =====================================
    # TOP K RESULTS
    # =====================================

    for idx, score in ranked_results[:top_k]:

        chunk_data = {

            "score": float(score),

            "chunk_text": chunks[idx]["chunk_text"],

            "metadata": {

                "document_name": chunks[idx]["document_name"],

                "page_number": chunks[idx]["page_number"],

                "page_end": chunks[idx].get(
                    "page_end",
                    chunks[idx]["page_number"]
                ),

                "topic": chunks[idx].get("topic"),

                "chunk_type": chunks[idx].get("chunk_type"),

                "namespace": BM25_NAMESPACE
            }
        }

        retrieved_chunks.append(
            chunk_data
        )

    return retrieved_chunks