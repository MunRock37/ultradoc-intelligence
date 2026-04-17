from pydantic import BaseModel
from typing import Optional, List

class UploadResponse(BaseModel):
    doc_id: str
    filename: str
    num_chunks: int
    file_type: str
    status: str

class AskRequest(BaseModel):
    doc_id: str
    question: str

class SourceChunk(BaseModel):
    text: str
    chunk_index: int
    similarity_score: float

class AskResponse(BaseModel):
    answer: str
    source_chunks: List[SourceChunk]
    confidence_score: float
    confidence_label: str  # HIGH / MEDIUM / LOW
    retrieval_passed: bool

class ExtractRequest(BaseModel):
    doc_id: str

class ExtractResponse(BaseModel):
    shipment_id: Optional[str]
    shipper: Optional[str]
    consignee: Optional[str]
    pickup_datetime: Optional[str]
    delivery_datetime: Optional[str]
    equipment_type: Optional[str]
    mode: Optional[str]
    rate: Optional[float]
    currency: Optional[str]
    weight: Optional[str]
    carrier_name: Optional[str]
