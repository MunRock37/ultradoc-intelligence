import os
import numpy as np
from sentence_transformers import SentenceTransformer

# Load the local embedding model
model = SentenceTransformer('all-MiniLM-L6-v2')

def embed_chunks(chunks: list[dict]) -> np.ndarray:
    """
    Creates embeddings locally using sentence-transformers.
    Returns: numpy float32 array
    """
    texts = [c["text"] for c in chunks]
    
    # model.encode returns a numpy array directly by default
    embeddings = model.encode(texts, convert_to_numpy=True)
    
    return np.array(embeddings, dtype=np.float32)

def embed_query(question: str) -> np.ndarray:
    """
    Single embedding for the user's question locally.
    """
    embedding = model.encode(question, convert_to_numpy=True)
    return np.array(embedding, dtype=np.float32)
