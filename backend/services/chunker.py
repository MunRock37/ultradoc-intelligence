import tiktoken
import re

# Use OpenAI's cl100k_base tokenizer for accurate token counting
encoding = tiktoken.get_encoding("cl100k_base")

def count_tokens(text: str) -> int:
    return len(encoding.encode(text, disallowed_special=()))

def split_into_sentences(text: str) -> list[str]:
    # A simple regex to split text into sentences based on ., !, ?
    # while trying to handle common abbreviations
    text = re.sub(r'([a-z])\.([A-Z])', r'\1. \2', text)  # Fix missing spaces after periods
    # Regex to split on . ! ? followed by space and capital letter, or end of string
    sentences = re.split(r'(?<=[.!?])\s+(?=[A-Z])', text)
    return sentences

def chunk(text: str, chunk_size: int = 400, overlap: int = 60) -> list[dict]:
    """
    Returns list of dicts:
    [
      {
        "chunk_index": 0,
        "text": "...",
        "token_count": 387,
        "start_char": 0,
        "end_char": 1420
      },
      ...
    ]
    """
    sentences = split_into_sentences(text)
    chunks = []
    
    current_chunk_sentences = []
    current_length = 0
    start_char_idx = 0
    chunk_index = 0
    
    # We will track characters by looking up the full text
    current_char_offset = 0

    for sentence in sentences:
        sentence_tokens = count_tokens(sentence)
        
        if current_length + sentence_tokens > chunk_size and current_chunk_sentences:
            # Finalize current chunk
            chunk_text = " ".join(current_chunk_sentences)
            chunk_tokens = count_tokens(chunk_text)
            
            # Find exact character indices in the original text
            start_idx = text.find(chunk_text, start_char_idx)
            if start_idx == -1:
                 # Fallback if modification broke matching
                 start_idx = start_char_idx
                 
            end_idx = start_idx + len(chunk_text)
            
            chunks.append({
                "chunk_index": chunk_index,
                "text": chunk_text,
                "token_count": chunk_tokens,
                "start_char": start_idx,
                "end_char": end_idx
            })
            chunk_index += 1
            
            # Advance start_char_idx based roughly on where we are
            start_char_idx = start_idx
            
            # Handle overlap - keep some sentences from the end
            overlap_sentences = []
            overlap_length = 0
            for s in reversed(current_chunk_sentences):
                s_len = count_tokens(s)
                if overlap_length + s_len <= overlap:
                    overlap_sentences.insert(0, s)
                    overlap_length += s_len
                else:
                    break
                    
            current_chunk_sentences = overlap_sentences
            current_length = overlap_length
            
            # Update start_char_idx roughly for text finding
            if current_chunk_sentences:
                 start_char_idx = text.find(current_chunk_sentences[0], start_char_idx)
                 if start_char_idx == -1: start_char_idx = 0
        
        current_chunk_sentences.append(sentence)
        current_length += sentence_tokens

    # Add the last chunk
    if current_chunk_sentences:
        chunk_text = " ".join(current_chunk_sentences)
        chunk_tokens = count_tokens(chunk_text)
        
        start_idx = text.find(chunk_text, start_char_idx)
        if start_idx == -1:
             start_idx = start_char_idx
        end_idx = start_idx + len(chunk_text)
        
        chunks.append({
            "chunk_index": chunk_index,
            "text": chunk_text,
            "token_count": chunk_tokens,
            "start_char": start_idx,
            "end_char": end_idx
        })

    return chunks
