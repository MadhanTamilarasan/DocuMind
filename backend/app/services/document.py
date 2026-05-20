import fitz  # PyMuPDF
import os
from typing import List, Dict, Any

class DocumentService:
    @staticmethod
    def extract_text_from_pdf(file_path: str) -> List[Dict[str, Any]]:
        """
        Extracts text from a PDF page-by-page.
        Returns a list of dicts: [{'page_number': int, 'text': str}]
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")
            
        doc = fitz.open(file_path)
        pages = []
        
        for i, page in enumerate(doc):
            text = page.get_text("text") or ""
            pages.append({
                "page_number": i + 1,
                "text": text.strip()
            })
            
        doc.close()
        return pages

    @staticmethod
    def chunk_pages(pages: List[Dict[str, Any]], chunk_size: int = 1000, chunk_overlap: int = 200) -> List[Dict[str, Any]]:
        """
        Chunks the page texts while retaining page number mapping.
        Returns a list of dicts: [{'text': str, 'page_number': int}]
        """
        chunks = []
        
        for page in pages:
            text = page["text"]
            page_num = page["page_number"]
            
            if not text:
                continue
                
            # If text is smaller than chunk size, add it as a single chunk
            if len(text) <= chunk_size:
                chunks.append({
                    "text": text,
                    "page_number": page_num
                })
                continue
                
            # Sliding window chunking
            start = 0
            while start < len(text):
                end = start + chunk_size
                chunk_text = text[start:end]
                chunks.append({
                    "text": chunk_text.strip(),
                    "page_number": page_num
                })
                start += (chunk_size - chunk_overlap)
                
        return chunks
