from typing import Dict, Any

# Global in-memory store
# doc_store = {
#   "doc_id": {
#     "index": faiss.IndexFlatIP,   # Inner Product (cosine after L2 norm)
#     "chunks": [list of chunk dicts],
#     "raw_text": "full document text",
#     "filename": "file.pdf"
#   }
# }

doc_store: Dict[str, Any] = {}

def get_doc_store() -> Dict[str, Any]:
    return doc_store
