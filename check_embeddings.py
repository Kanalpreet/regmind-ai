"""Compare sentence-transformers and FastEmbed query embeddings.

Pass = same dimensions and cosine similarity >= 0.99 for every query.
Local check only; not part of the deployed app.
"""
import numpy as np
from sentence_transformers import SentenceTransformer

from backend.config import EMBEDDING_MODEL
from backend.retrieval.vector_retriever import embed_query

QUERIES = [
    "For trusts, beneficial ownership shall be determined using a 15% ownership threshold.",
    "High-risk customer account shall be reviewed every three months.",
    "What documents are required for opening an account of a partnership firm?",
]

print(f"EMBEDDING_MODEL = {EMBEDDING_MODEL}")

old = SentenceTransformer(EMBEDDING_MODEL, local_files_only=True)

passed = True

for q in QUERIES:
    a = np.asarray(old.encode(q), dtype=np.float64)
    b = np.asarray(embed_query(q), dtype=np.float64)
    if a.shape != b.shape:
        print(f"FAIL dims old={a.shape[0]} fastembed={b.shape[0]} | {q}")
        passed = False
        continue
    cos = float(a @ b / (np.linalg.norm(a) * np.linalg.norm(b)))
    ok = cos >= 0.99
    passed &= ok
    print(f"{'PASS' if ok else 'FAIL'} dims old={a.shape[0]} fastembed={b.shape[0]} cosine={cos:.6f} | {q}")

print("RESULT:", "PASS" if passed else "FAIL")
