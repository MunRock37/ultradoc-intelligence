from fastapi import APIRouter, HTTPException
import os
import sys
import re
from models.schemas import AskRequest, AskResponse, SourceChunk
from services import embedder, vector_store, answerer, confidence
from dotenv import load_dotenv

# Prefer backend/.env for consistent local runs; fallback to default dotenv behavior.
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(BASE_DIR, ".env"))
load_dotenv()
SIMILARITY_THRESHOLD = float(os.getenv("SIMILARITY_THRESHOLD", "0.30"))

# Enable importing from backend
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

router = APIRouter()

_STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were", "what", "when", "who", "where", "why",
    "how", "to", "for", "of", "in", "on", "at", "by", "with", "and", "or", "id"
}

def _question_keywords(question: str) -> set[str]:
    tokens = re.findall(r"[a-z0-9]+", question.lower())
    return {t for t in tokens if len(t) > 2 and t not in _STOPWORDS}

def _keyword_overlap_score(question: str, chunk_text: str) -> float:
    keywords = _question_keywords(question)
    if not keywords:
        return 0.0
    chunk_tokens = set(re.findall(r"[a-z0-9]+", chunk_text.lower()))
    matched = sum(1 for kw in keywords if kw in chunk_tokens)
    return matched / len(keywords)

@router.post("/ask", response_model=AskResponse)
def ask_question(request: AskRequest):
    if not vector_store.doc_exists(request.doc_id):
        raise HTTPException(status_code=404, detail="Document ID not found.")
        
    try:
        # 1. Embed query
        query_vector = embedder.embed_query(request.question)
        
        # 2. Search
        retrieved_chunks = vector_store.search(request.doc_id, query_vector, top_k=5)
        
        # Guardrail 3: Empty Retrieval or weak similarity
        if not retrieved_chunks:
            return AskResponse(
                answer="Not found in document.",
                source_chunks=[],
                confidence_score=0.0,
                confidence_label="LOW",
                retrieval_passed=False
            )
            
        top_similarity = retrieved_chunks[0]["similarity_score"]
        
        # Hybrid fallback for OCR/noisy docs:
        # allow answering if lexical overlap is strong, even when dense similarity is low.
        overlap_scores = [_keyword_overlap_score(request.question, c["text"]) for c in retrieved_chunks]
        best_overlap = max(overlap_scores) if overlap_scores else 0.0
        retrieval_passed = top_similarity >= SIMILARITY_THRESHOLD or best_overlap >= 0.6

        # Guardrail 1: Similarity Threshold / lexical fallback
        if not retrieval_passed:
            # Map source chunks schema for debugging even on failure
            source_chunks_resp = [
                SourceChunk(
                    text=c["text"], 
                    chunk_index=c["chunk_index"], 
                    similarity_score=round(c["similarity_score"], 4)
                ) 
                for c in retrieved_chunks
            ]
            return AskResponse(
                answer="Not found in document.",
                source_chunks=source_chunks_resp,
                confidence_score=0.0,
                confidence_label="LOW",
                retrieval_passed=False
            )
            
        # 3. Answer
        answer = answerer.answer_question(request.question, retrieved_chunks)
        
        # 4. Confidence Score
        conf_data = confidence.compute_confidence(top_similarity, retrieved_chunks, answer)
        
        # Map source chunks schema
        source_chunks_resp = [
            SourceChunk(
                text=c["text"], 
                chunk_index=c["chunk_index"], 
                similarity_score=round(c["similarity_score"], 4)
            ) 
            for c in retrieved_chunks
        ]
        
        return AskResponse(
            answer=answer,
            source_chunks=source_chunks_resp,
            confidence_score=conf_data["score"],
            confidence_label=conf_data["label"],
            retrieval_passed=True
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
