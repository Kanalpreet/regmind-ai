from backend.retrieval.vector_retriever import retrieve_chunks

from backend.retrieval.bm25_retriever import bm25_search

from backend.retrieval.fusion import reciprocal_rank_fusion

from backend.retrieval.query_expansion import expand_query


# =========================================
# HYBRID SEARCH
# =========================================

def hybrid_search(query, top_k=5):
    """
    Vector + BM25 retrieval fused with Reciprocal Rank Fusion.

    Each retriever still returns its own top 5 (unchanged), so RRF scores
    are exactly as before. top_k only limits how many fused chunks are
    returned: 5 by default; pass another number, or None for all.
    """

    # Add domain synonyms (e.g. video kyc -> V-CIP) for retrieval only.
    query = expand_query(query)

    # =====================================
    # VECTOR RETRIEVAL (RBI NAMESPACE)
    # =====================================

    vector_results = retrieve_chunks(

        query=query,

        namespace="rbi"
    )

    # =====================================
    # BM25 RETRIEVAL
    # =====================================

    bm25_results = bm25_search(

        query
    )

    # =====================================
    # RECIPROCAL RANK FUSION
    # =====================================

    fused_results = reciprocal_rank_fusion(

        vector_results,

        bm25_results
    )

    if top_k is None:

        return fused_results

    return fused_results[:top_k]