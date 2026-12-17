# backend/config.py

# =========================
# CHUNKING CONFIG
# =========================

CHUNK_SIZE = 900
CHUNK_OVERLAP = 150
# Pinecone

PINECONE_INDEX = "regmind-ai"
# =========================
# COLLECTIONS
# =========================
# Single model for every LLM workflow (answer generation, question rewriting,
# conflict detection). llama-3.1-8b-instant is no longer available to this key.
GROQ_MODEL = "openai/gpt-oss-120b"
REGULATION_COLLECTION = "external_regulations"
POLICY_COLLECTION = "internal_policies"

# =========================
# EMBEDDING MODEL
# =========================

EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"