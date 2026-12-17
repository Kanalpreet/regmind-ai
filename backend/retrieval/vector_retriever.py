import os

from pinecone import Pinecone
from dotenv import load_dotenv
from fastembed import TextEmbedding

from backend.config import (
    PINECONE_INDEX,
    EMBEDDING_MODEL
)

# =========================================
# LOAD ENV
# =========================================

load_dotenv()  

# =========================================
# INITIALIZE PINECONE
# =========================================  

pc = Pinecone(
    api_key=os.getenv("PINECONE_API_KEY")
)

# ======================================
# CONNECT INDEX
# ======================================

index = pc.Index(
    PINECONE_INDEX
)

# ================================
# QUERY EMBEDDING MODEL (FastEmbed, ONNX, no torch)
# Loaded lazily on first query. Ingestion still uses sentence-transformers.
# ================================

# FastEmbed needs full Hugging Face names for some models.
FASTEMBED_MODEL_NAMES = {
    "all-MiniLM-L6-v2": "sentence-transformers/all-MiniLM-L6-v2",
    "paraphrase-multilingual-MiniLM-L12-v2": "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
}

# Project-relative cache so the model can be downloaded at build time
# (see the Render build command) instead of on the first query.
FASTEMBED_CACHE_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "models_cache"
)

_model = None


def get_model():

    global _model

    if _model is None:

        _model = TextEmbedding(
            model_name=FASTEMBED_MODEL_NAMES.get(
                EMBEDDING_MODEL,
                EMBEDDING_MODEL
            ),
            cache_dir=FASTEMBED_CACHE_DIR
        )

    return _model


def embed_query(text):

    return next(iter(get_model().embed([text]))).tolist()

# ========================================
# RETRIEVE CHUNKS
# ========================================

def retrieve_chunks(
    query,
    namespace,
    top_k=5,
    topic_filter=None,
    chunk_type_filter=None
):

    print("\n========================================")
    print("QUERY")
    print(query)
    print("========================================\n")

    # =====================================
    # QUERY EMBEDDING
    # =====================================

    query_embedding = embed_query(query)

    # =====================================
    # METADATA FILTER
    # =====================================

    metadata_filter = {}

    if topic_filter:
        metadata_filter["topic"] = topic_filter

    if chunk_type_filter:
        metadata_filter["chunk_type"] = chunk_type_filter

    # =====================================
    # PINECONE QUERY
    # =====================================

    results = index.query(
        vector=query_embedding,
        top_k=top_k,
        namespace=namespace,
        include_metadata=True,
        filter=metadata_filter if metadata_filter else None
    )

    # =====================================
    # FORMAT RESULTS
    # =====================================

    retrieved_chunks = []

    for match in results["matches"]:

        chunk_data = {

            "score": float(match["score"]),

            "chunk_text": match["metadata"]["chunk_text"],

            "metadata": {

                "document_name": match["metadata"]["document_name"],

                "page_number": match["metadata"]["page_number"],

                "page_end": match["metadata"].get(
                    "page_end",
                    match["metadata"]["page_number"]
                ),

                "topic": match["metadata"].get("topic"),

                "chunk_type": match["metadata"].get("chunk_type"),

                "namespace": namespace
            }
        }

        retrieved_chunks.append(chunk_data)

    # =====================================
    # DEBUG OUTPUT
    # =====================================

    print("\n========================================")
    print(f"Namespace : {namespace}")
    print(f"Retrieved : {len(retrieved_chunks)} chunks")
    print("========================================")

    for i, chunk in enumerate(retrieved_chunks):

        print(f"\n-------- RESULT {i+1} --------")

        print(f"Similarity Score : {chunk['score']:.4f}")

        print(f"Document         : {chunk['metadata']['document_name']}")

        print(f"Page             : {chunk['metadata']['page_number']}")

        if chunk["metadata"]["topic"]:
            print(f"Topic            : {chunk['metadata']['topic']}")

        if chunk["metadata"]["chunk_type"]:
            print(f"Chunk Type       : {chunk['metadata']['chunk_type']}")

        print("\nChunk Text:\n")

        print(chunk["chunk_text"])

        print("\n----------------------------------------")

    print("\n========================================\n")

    return retrieved_chunks