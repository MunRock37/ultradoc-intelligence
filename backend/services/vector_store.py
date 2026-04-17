import faiss
import numpy as np
from typing import List, Dict
from backend.models.state import get_doc_store

def create_index(doc_id: str, vectors: np.ndarray, chunks: List[Dict], raw_text: str, filename: str):
    """
    Normalizes vectors (L2 norm) for cosine similarity.
    Creates FAISS IndexFlatIP.
    Adds vectors to index.
    Stores index + chunks in memory dict.
    """
    # Normalize vectors for cosine similarity
    faiss.normalize_L2(vectors)
    
    dim = vectors.shape[1]
    index = faiss.IndexFlatIP(dim)
    index.add(vectors)
    
    store = get_doc_store()
    store[doc_id] = {
        "index": index,
        "chunks": chunks,
        "raw_text": raw_text,
        "filename": filename
    }

def search(doc_id: str, query_vector: np.ndarray, top_k: int = 5) -> List[Dict]:
    """
    Normalizes query vector.
    Runs faiss index.search(query, top_k).
    Returns list of dicts with text + similarity_score.
    """
    # Normalize query vector
    query_vector = query_vector.reshape(1, -1)
    faiss.normalize_L2(query_vector)
    
    store = get_doc_store()
    if doc_id not in store:
        raise ValueError("Document ID not found in store")
        
    index = store[doc_id]["index"]
    chunks = store[doc_id]["chunks"]
    
    # We might have fewer chunks than top_k
    k = min(top_k, index.ntotal)
    if k == 0:
        return []
        
    distances, indices = index.search(query_vector, k)
    
    results = []
    for dist, idx in zip(distances[0], indices[0]):
        if idx != -1:
            chunk_data = chunks[idx]
            results.append({
                "text": chunk_data["text"],
                "chunk_index": chunk_data["chunk_index"],
                "similarity_score": float(dist)
            })
            
    return results

def get_full_text(doc_id: str) -> str:
    """Returns raw_text for a doc_id (used by /extract)."""
    store = get_doc_store()
    if doc_id not in store:
        raise ValueError("Document ID not found")
    return store[doc_id]["raw_text"]

def doc_exists(doc_id: str) -> bool:
    """Returns True if doc_id is in memory store."""
    return doc_id in get_doc_store()
