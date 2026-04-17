from fastapi import APIRouter, HTTPException
import sys
import os
from models.schemas import ExtractRequest, ExtractResponse
from services import extractor, vector_store

# Enable importing from backend
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

router = APIRouter()

@router.post("/extract", response_model=ExtractResponse)
def extract_data(request: ExtractRequest):
    if not vector_store.doc_exists(request.doc_id):
        raise HTTPException(status_code=404, detail="Document ID not found.")
        
    try:
        # Get raw text
        raw_text = vector_store.get_full_text(request.doc_id)
        
        # Call extractor
        data = extractor.extract_structured(raw_text)
        
        # Mute potential schema mismatched fields
        return ExtractResponse(**data)
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
