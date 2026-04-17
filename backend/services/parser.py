import io
import fitz  # PyMuPDF
from docx import Document

def parse_pdf(file_bytes: bytes) -> str:
    text = []
    with fitz.open("pdf", stream=file_bytes) as doc:
        for page in doc:
            page_parts = [page.get_text("text", sort=True)]
            
            # Extract tables to preserve structural correlation
            tabs = page.find_tables()
            if tabs and tabs.tables:
                page_parts.append("\n--- EXTRACTED TABLES ---")
                for tab in tabs.tables:
                    extracted = tab.extract()
                    for row in extracted:
                        row_text = " | ".join([str(c).replace("\n", " ").strip() if c else "" for c in row])
                        if row_text.strip() and not all(c in " |" for c in row_text):
                            page_parts.append(row_text)
                page_parts.append("------------------------\n")
                
            text.append("\n".join(page_parts))
    return "\n\n".join(text)

def parse_docx(file_bytes: bytes) -> str:
    text = []
    doc = Document(io.BytesIO(file_bytes))
    for para in doc.paragraphs:
        if para.text.strip():
            text.append(para.text)
    
    for table in doc.tables:
        for row in table.rows:
            row_data = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if row_data:
                text.append(" | ".join(row_data))
                
    return "\n\n".join(text)

def parse_txt(file_bytes: bytes) -> str:
    try:
        return file_bytes.decode("utf-8")
    except UnicodeDecodeError:
        return file_bytes.decode("latin-1")

def parse(file_bytes: bytes, filename: str) -> str:
    """
    Detects file type from filename extension.
    Returns: single concatenated text string.
    """
    ext = filename.split('.')[-1].lower()
    if ext == 'pdf':
        return parse_pdf(file_bytes)
    elif ext == 'docx':
        return parse_docx(file_bytes)
    elif ext == 'txt':
        return parse_txt(file_bytes)
    else:
        raise ValueError(f"Unsupported file extension: {ext}")
