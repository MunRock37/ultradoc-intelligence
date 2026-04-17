from fastapi import APIRouter, UploadFile, HTTPException, File
import uuid
import sys
import os
from backend.models.schemas import UploadResponse
from backend.services import parser, chunker, embedder, vector_store

# Enable importing from backend
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

router = APIRouter()

@router.post("/upload", response_model=UploadResponse)
async def upload_document(file: UploadFile = File(...)):
    filename = file.filename
    ext = filename.split('.')[-1].lower()
    
    if ext not in ['pdf', 'docx', 'txt']:
        raise HTTPException(status_code=400, detail="Unsupported file format. Only PDF, DOCX, and TXT are supported.")
        
    try:
        file_bytes = await file.read()
        
        # 1. Parse
        raw_text = parser.parse(file_bytes, filename)
        with open('raw_text.txt', 'w') as f:
            f.write(raw_text)
        
        if not raw_text.strip():
             raise HTTPException(status_code=400, detail="Document appears to be empty or contains no readable text.")

        # 2. Chunk
        chunks = chunker.chunk(raw_text)
        
        if not chunks:
             raise HTTPException(status_code=400, detail="Failed to chunk document.")

        # 3. Embed
        vectors = embedder.embed_chunks(chunks)

        # 4. Store
        doc_id = str(uuid.uuid4())
        vector_store.create_index(doc_id, vectors, chunks, raw_text, filename)

        return UploadResponse(
            doc_id=doc_id,
            filename=filename,
            num_chunks=len(chunks),
            file_type=ext,
            status="ready"
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
