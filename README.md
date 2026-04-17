# Ultra Doc-Intelligence

Ultra Doc-Intelligence is a Proof-of-Concept RAG assistant for Transportation/Logistics documents.  
It supports upload + parsing + semantic retrieval + grounded Q&A + confidence scoring + structured shipment field extraction.

This project is built for the AI Engineer screening task and focuses on practical AI engineering choices over UI complexity.

## Architecture

- **Backend:** FastAPI (`/upload`, `/ask`, `/extract`)
- **Parsing:** PyMuPDF (PDF), python-docx (DOCX), UTF-8/latin-1 decode (TXT)
- **Chunking:** sentence-aware, token-based chunks using `tiktoken`
- **Embeddings:** local `sentence-transformers` model (`all-MiniLM-L6-v2`)
- **Vector Store:** FAISS `IndexFlatIP` with L2 normalization (cosine similarity)
- **LLM:** Gemini Flash for grounded answering and JSON extraction
- **Frontend:** minimal HTML/CSS/JavaScript single-page UI

```mermaid
graph TD
    A[UI] --> B[Upload Router]
    B --> C[Parser PDF DOCX TXT]
    C --> D[Chunker]
    D --> E[Local Embeddings]
    E --> F[FAISS In-Memory Index]

    A --> G[Ask Router]
    G --> H[Embed Query]
    H --> F
    F --> I{Similarity Guardrail}
    I --> J[Gemini Answerer]
    I --> K[Not found in document]

    A --> L[Extract Router]
    F --> M[Full Document Text]
    M --> N[Gemini JSON Extraction]
```

## Chunking Strategy

- **Strategy:** sentence-aware fixed-size chunking
- **Defaults:** `CHUNK_SIZE=400`, `CHUNK_OVERLAP=60`
- **Tokenization:** `tiktoken` (`cl100k_base`)
- **Why:** logistics docs are dense and field-heavy; overlap reduces boundary loss for rates/dates/names

## Retrieval Method

- Store embeddings in FAISS `IndexFlatIP`
- L2-normalize vectors before indexing/search
- Retrieve top-k chunks (`k=5`) per query
- Return chunk text + index + similarity score to UI for transparency

## Guardrails Approach

Implemented guardrails to reduce hallucinations:

1. **Similarity threshold gate** before LLM answer generation (`SIMILARITY_THRESHOLD`)
2. **Empty retrieval refusal** when no usable chunks are found
3. **Grounding prompt** instructing model to answer strictly from provided context
4. **Fallback handling** for model saturation (retry + fallback model)

If retrieval is weak, API returns:
- `answer: "Not found in document."`
- `retrieval_passed: false`

## Confidence Scoring Method

Confidence is computed with a weighted heuristic:

`confidence = 0.5 * top_similarity + 0.3 * avg_top3_similarity + 0.2 * coverage_bonus`

- **HIGH:** `>= 0.80`
- **MEDIUM:** `0.65 - 0.79`
- **LOW:** `< 0.65`

The UI displays confidence label + source chunk similarity.

## Structured Extraction

`POST /extract` returns:

- `shipment_id`
- `shipper`
- `consignee`
- `pickup_datetime`
- `delivery_datetime`
- `equipment_type`
- `mode`
- `rate`
- `currency`
- `weight`
- `carrier_name`

Missing fields are returned as `null`, then rendered as `—` in UI.

## API Endpoints

- `POST /upload` - Upload document (`pdf`, `docx`, `txt`) and build index
- `POST /ask` - Ask natural language question for a specific `doc_id`
- `POST /extract` - Extract structured shipment JSON for a specific `doc_id`

## Local Run

### 1) Setup

```bash
# from project root
python -m venv env
env\Scripts\activate
pip install -r backend/services/requirements.txt
pip install sentence-transformers
```

### 2) Environment

Create `backend/.env` from `backend/.env.example`:

```env
GEMINI_API_KEY=your_key_here
CHAT_MODEL=gemini-2.5-flash
FALLBACK_CHAT_MODEL=gemini-1.5-flash
SIMILARITY_THRESHOLD=0.30
MAX_CHUNKS=5
CHUNK_SIZE=400
CHUNK_OVERLAP=60
```

### 3) Run backend

```bash
# from project root (Windows PowerShell)
$env:PYTHONPATH='.;backend'
env\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Backend docs: `http://127.0.0.1:8000/docs`

### 4) Run frontend

```bash
cd frontend
..\env\Scripts\python.exe -m http.server 3000
```

Frontend URL: `http://127.0.0.1:3000`

## Failure Cases

- Scanned/image-only PDFs without OCR layer
- Non-logistics documents used with shipment extraction
- Very long docs can reduce extraction precision
- External LLM API saturation/rate limits can impact response latency

## Improvement Ideas

- Add OCR fallback (`pytesseract`/cloud OCR) for scanned docs
- Add persistent vector DB (Qdrant/Pinecone) for multi-session support
- Add reranker for better chunk precision on long docs
- Add async background ingestion + progress tracking for large files
- Add evaluation harness (golden Q/A + extraction accuracy metrics)

## Practical Notes for Reviewers

- This is intentionally a **POC** with in-memory storage to keep setup simple.
- Confidence and source chunks are exposed in UI to make grounding behavior auditable.
- Extraction returns null-safe JSON to preserve schema stability for downstream systems.
