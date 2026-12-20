<h1 align="center">RegMind AI</h1>

<p align="center">
  <strong>
    A retrieval-augmented compliance assistant that answers questions about the RBI KYC Master
    Direction and checks internal policy clauses against it, with cited, validated evidence.
  </strong>
</p>

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white">
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white">
  <img alt="Groq" src="https://img.shields.io/badge/Groq-F55036?style=flat-square">
  <img alt="Pinecone" src="https://img.shields.io/badge/Pinecone-000000?style=flat-square">
  <img alt="FastEmbed" src="https://img.shields.io/badge/FastEmbed-ONNX-005CED?style=flat-square">
  <img alt="XGBoost" src="https://img.shields.io/badge/XGBoost-189FDD?style=flat-square">
  <img alt="React" src="https://img.shields.io/badge/React-20232A?style=flat-square&logo=react&logoColor=61DAFB">
  <img alt="Vite" src="https://img.shields.io/badge/Vite-646CFF?style=flat-square&logo=vite&logoColor=white">
</p>

<p align="center">
  <a href="https://regmind-ai.vercel.app"><img alt="Live demo" src="https://img.shields.io/badge/Live_demo-regmind--ai.vercel.app-2E7D32?style=for-the-badge&logo=vercel&logoColor=white"></a>
  <a href="https://regmind-ai.onrender.com/"><img alt="API status" src="https://img.shields.io/badge/API-status-1F4E89?style=for-the-badge&logo=render&logoColor=white"></a>
</p>

<p align="center">
  <a href="#what-it-is">Overview</a> ·
  <a href="#key-capabilities">Capabilities</a> ·
  <a href="#system-architecture">Architecture</a> ·
  <a href="#retrieval-pipeline">Retrieval</a> ·
  <a href="#policy-conflict-detection">Conflict Detection</a> ·
  <a href="#technology-stack">Tech Stack</a> ·
  <a href="#testing-and-evaluation">Evaluation</a> ·
  <a href="#getting-started">Getting Started</a>
</p>

## System architecture

```mermaid
flowchart LR
    U[React SPA<br/>Vercel] -->|POST /ask-ai| A[FastAPI<br/>Render]
    U -->|POST /detect-conflict| A

    A --> M[Session memory<br/>last 10 messages]
    M --> R[Question rewriter<br/>Groq]
    R --> H[Hybrid search]
    H --> X[Query expansion<br/>video KYC ↔ V-CIP]
    X --> V[Pinecone dense<br/>top 5]
    X --> B[BM25 keyword<br/>top 5]
    V & B --> F[Reciprocal Rank Fusion<br/>k = 60, top 5]
    F --> G[Answer generation<br/>GPT-OSS-120B, strict JSON]
    G --> C{Citation + schema<br/>validation}

    A --> D[Dense retrieval<br/>Pinecone rbi, top 5]
    D --> K[Conflict classifier<br/>GPT-OSS-120B, strict JSON]
    K --> W{Fail-closed<br/>validation}
    W -- invalid --> UN[UNCLEAR + manual review]
```

## What it is

Compliance teams at banks and other regulated entities constantly need to know two things: *what
does the RBI regulation actually require*, and *does our internal policy meet it?* Reading a
107-page Master Direction for every question is slow, and generic chatbots answer confidently
without showing where the rule comes from.

RegMind AI answers both questions from the **RBI Master Direction on KYC** itself. Every
statement cites the retrieved passage it relies on (`[S1]`, `[S2]`, …) with its page range, and
every model response is validated against the retrieved evidence before it is shown. When the
output cannot be verified, the system says *manual review required* instead of giving a false
all-clear.

## Key capabilities

| Capability | Implementation |
|---|---|
| **Regulatory Q&A** | Ask questions in plain language; answers cite retrieved RBI passages inline and list key compliance points. |
| **Policy conflict detection** | Paste an internal policy clause; it is classified as **CONFLICT**, **STRICTER**, **ALIGNED** or **UNCLEAR** against the governing RBI provision, quoted verbatim. |
| **Hybrid retrieval** | Pinecone dense search and BM25 keyword search, merged with Reciprocal Rank Fusion (Ask AI). |
| **Clause-aware chunking** | Chunks split between numbered and lettered clauses, keep page ranges across page breaks, and drop page headers and footnotes. |
| **Citation validation** | Cited source IDs are checked against the evidence actually retrieved; unknown IDs are removed and reported. |
| **Fail-closed output** | Any parse, schema or citation failure in conflict detection becomes UNCLEAR with manual review, never "no conflict". |
| **Conversational follow-ups** | Session memory plus an LLM question rewriter turn "what about trusts?" into a standalone retrieval query. |
| **Domain query expansion** | Informal terms are expanded to the regulation's wording (video KYC ↔ V-CIP, CKYC ↔ CKYCR, PEP, OVD, BO). |
| **Citation cards** | The UI shows each source's document, page range, clause marker and an expandable excerpt; raw JSON stays behind a toggle. |

## Retrieval pipeline

| Stage | Implementation |
|---|---|
| Parsing | PyMuPDF, page by page (`backend/ingest/pdf_parser.py`) |
| Cleaning | Page-number headers and footnote blocks removed only when they match the RBI layout exactly |
| Chunking | `RecursiveCharacterTextSplitter`, 900 characters, 150 overlap, regex separators for clause starts (`34.`, `33A.`, `(a)`, `(iv)`); pages joined first so clauses crossing a page stay whole |
| Embeddings | `sentence-transformers/all-MiniLM-L6-v2`, 384 dimensions; FastEmbed (ONNX) at query time, so no PyTorch in production |
| Vector store | Pinecone serverless index `regmind-ai`, cosine, namespaces `rbi` and `internal_policy` |
| Keyword search | BM25 (`rank-bm25`) over the same chunks, with a tokenizer that maps `%` to "percent", splits hyphens, drops stopwords and folds plurals |
| Fusion | Reciprocal Rank Fusion, `score = Σ 1 / (60 + rank)`; ranks only, so cosine and BM25 scores never need calibrating |

**Knowledge base:**

| Namespace | Source | Pages | Chunks |
|---|---|---:|---:|
| `rbi` | RBI Master Direction – KYC (`data/raw/rbi_kyc.pdf`) | 107 | **329** |
| `internal_policy` | Sample internal KYC policy (not in the repository) | 47 | **117** |

## Policy conflict detection

```mermaid
flowchart LR
    A[Policy clause] --> B[Query expansion]
    B --> C[Pinecone rbi<br/>top 5, labelled S1–S5]
    C --> D[GPT-OSS-120B<br/>strict JSON schema]
    D --> E{Validator}
    E -- valid + cited --> F[CONFLICT / STRICTER / ALIGNED]
    E -- no provision found --> G[UNCLEAR]
    E -- parse, schema or citation error --> H[UNCLEAR<br/>needs review]
```

| Label | Meaning | Risk level |
|---|---|---|
| **CONFLICT** | Weaker than, or violates, the applicable RBI requirement | Medium, or High if it weakens identification, due diligence or monitoring |
| **STRICTER** | More stringent than the RBI requirement | Low |
| **ALIGNED** | Meets or matches the RBI requirement | Low |
| **UNCLEAR** | Governing provision not in the retrieved evidence, or too ambiguous | Medium (human review) |

The output schema orders the fields so the model quotes the provision, states both requirements
and compares them **before** it chooses a label. The prompt encodes the domain rules that trip
up generic models:
- entity-specific beneficial-ownership thresholds (companies, partnerships, trusts)
- boundary wording ("more than 10%" vs "10% or more")
- review periods as minimum frequencies

## Key engineering decisions

| Engineering decision | Rationale |
|---|---|
| **Hybrid retrieval with RRF** | Regulations turn on exact tokens ("10 percent", "CKYCR", clause numbers) that dense vectors blur, while BM25 misses paraphrases. Rank fusion combines both without score calibration. |
| **Clause-aware chunking** | Splitting between clauses keeps each obligation intact, and preserved page ranges make every citation traceable to the PDF. |
| **Request-local source IDs** | Evidence is labelled S1–Sn for each request, so every citation in the output can be checked against what was actually retrieved. |
| **Strict JSON schema + validation** | The schema guarantees shape; validation checks meaning: source IDs exist, quotes are verbatim, the risk level is consistent with the label. |
| **Fail-closed classification** | In compliance a false "no conflict" is worse than "please review", so every failure falls toward human attention. |
| **FastEmbed for query embeddings** | The same MiniLM model through ONNX gives matching vectors (cosine 1.0 on checked queries) without PyTorch, keeping the API within a 512 MB instance. |
| **Retrieval-only query expansion** | Synonyms improve recall for informal terms, while the LLM still answers the user's original wording. |

## Technology stack

| Layer | Technologies |
|---|---|
| Backend | Python, FastAPI, Pydantic, Uvicorn |
| LLM | Groq API, `openai/gpt-oss-120b` with strict JSON-schema output |
| Retrieval | Pinecone, FastEmbed (all-MiniLM-L6-v2), rank-bm25, Reciprocal Rank Fusion |
| Document processing | PyMuPDF, LangChain text splitters, sentence-transformers (ingestion) |
| Experimental ML | XGBoost, scikit-learn, pandas |
| Frontend | React 19, Vite, React Router, lucide-react |
| Deployment | Render (API), Vercel (frontend) |

## Testing and evaluation

| Artifact | Contents |
|---|---|
| `backend/evaluation/ground_truth.json` | 13 policy clauses with their original labels |
| `backend/evaluation/ground_truth_validated.json` | 11 clauses re-labelled by reading the RBI PDF (5 STRICTER, 5 ALIGNED, 1 CONFLICT) |
| `backend/evaluation/evaluate.py` | Four-label evaluator against the running API: confusion matrix, exact matches, validation failures, uncited labels |
| `backend/evaluation/step3_gpt-oss-120b_C04_C06_2026-12-17/` | Recorded real-model runs: C04 (trust 15% threshold) → **CONFLICT**, C06 (3-monthly high-risk review) → **STRICTER**, both citing S1 and matching the validated labels |

The evaluation set is small and imbalanced, so it is used as a **regression check, not an
accuracy estimate**. The labels come from a developer's reading of the regulation, not a legal
review. `backend/test_*.py` are manual smoke scripts for each pipeline stage (parser, chunker,
BM25, fusion, retrieval, generation, memory); they are not an automated test suite.

## Getting started

<details>
<summary><strong>Prerequisites</strong></summary>

<br>

- Python 3.12 and Node.js 20.19+ (or 22.12+)
- A Pinecone account with an index named `regmind-ai` (384 dimensions, cosine)
- A Groq API key

</details>

<details>
<summary><strong>Backend setup</strong></summary>

<br>

```powershell
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
# create .env with PINECONE_API_KEY and GROQ_API_KEY
.\venv\Scripts\python.exe -m uvicorn backend.api.main:app --reload --port 8000
```

The BM25 index is built in memory from `data/raw/rbi_kyc.pdf` on the first request.

</details>

<details>
<summary><strong>Building the knowledge base</strong></summary>

<br>

Ingestion embeds with sentence-transformers, so it needs the development requirements:

```powershell
.\venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\venv\Scripts\python.exe -m backend.ingest_all
```

This writes the `rbi` namespace from `data/raw/rbi_kyc.pdf` and the `internal_policy` namespace
from `data/raw/internal_policy.pdf`. The internal-policy PDF is not in the repository: supply
your own, or remove that call.

</details>

<details>
<summary><strong>Frontend setup</strong></summary>

<br>

```powershell
cd frontend
npm install
npm run dev          # http://localhost:5173, calls http://localhost:8000 by default
npm run build        # production build in frontend/dist
```

</details>

<details>
<summary><strong>Environment variables</strong></summary>

<br>

Never commit real values.

| Variable | Purpose |
|---|---|
| `PINECONE_API_KEY` | Pinecone vector index access |
| `GROQ_API_KEY` | LLM calls (answers, question rewriting, conflict classification) |
| `VITE_API_URL` (frontend) | Backend URL for production builds (see `frontend/.env.example`) |

</details>

<details>
<summary><strong>Running the evaluation</strong></summary>

<br>

With the API running on port 8000 (each case makes one real Groq call):

```powershell
.\venv\Scripts\python.exe -m backend.evaluation.evaluate                     # validated labels
.\venv\Scripts\python.exe -m backend.evaluation.evaluate --dataset original  # original labels
```

Results are written to `backend/evaluation/results_4label_<dataset>.json`.

</details>

<details>
<summary><strong>Deployment configuration</strong></summary>

<br>

| Service | Configuration |
|---|---|
| Render (backend) | Build `pip install -r requirements.txt && python -c "from fastembed import TextEmbedding; from backend.config import EMBEDDING_MODEL; TextEmbedding(model_name=EMBEDDING_MODEL, cache_dir='models_cache')"` · Start `uvicorn backend.api.main:app --host 0.0.0.0 --port $PORT` |
| Vercel (frontend) | Root directory `frontend` · Vite preset · `VITE_API_URL=<backend URL>` · SPA rewrites in `frontend/vercel.json` |

CORS allows the production frontend, local development and this project's Vercel preview URLs
(`backend/api/main.py`).

</details>

## API

| Method | Endpoint | Request | Returns |
|---|---|---|---|
| `GET` | `/` | – | Service status |
| `POST` | `/ask-ai` | `{ "session_id", "query" }` | Answer, compliance points, summary, cited source IDs, grounding flag, source evidence, rewritten query, timing |
| `POST` | `/detect-conflict` | `{ "query" }` | Classification, risk level, reason, provision quote, RBI vs policy requirement, comparison, recommendation, citations, validation errors and warnings |

Each `source_evidence` item carries `source_id`, `document`, `page_range`, `clause_marker`,
`cited` and a short `snippet`.

## Current limitations

- **Not legal advice and not production-ready:** outputs support, and do not replace, review by a compliance professional.
- **Small evaluation set:** 11 validated clauses with one CONFLICT; no accuracy figure is claimed.
- **Conflict detection uses dense retrieval only:** if the governing provision is not in the top 5, the result is UNCLEAR or a comparison with the wrong clause. Hybrid search and a reranker are the next step.
- **Clauses are pasted, not scanned:** the `internal_policy` namespace is indexed but not yet used for automatic policy-wide checks.
- **In-memory conversation history:** lost on restart and not shared across instances.
- **No authentication or rate limiting** on the API.
- **Experimental risk score:** the Ask AI risk card comes from an XGBoost classifier over keyword features, trained on 148 hand-written sentences. It is shown for exploration only and is not used in any decision.
- **Free-tier hosting:** the Render instance sleeps when idle, so the first request after a pause is slow.

## Author

| Contributor | Responsibility |
|---|---|
| [Kanalpreet Kaur](https://github.com/Kanalpreet) | Design, backend, retrieval and AI engineering, frontend |

## Disclaimer

RegMind AI is a research and portfolio project for regulatory information retrieval. It is not
legal or compliance advice, its classifications have not been legally reviewed, and it must not
be the sole basis for any compliance decision. Always confirm requirements against the official
RBI Master Direction.
