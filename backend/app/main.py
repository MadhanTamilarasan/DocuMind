import os
import uuid
import logging
import traceback
from fastapi import FastAPI, UploadFile, File, BackgroundTasks, HTTPException
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.responses import RedirectResponse
from fastapi.middleware.cors import CORSMiddleware
from typing import Dict, Any

from .config import settings
from .models import TaskResponse, QueryRequest, QueryResponse
from .services.task_store import task_store
from .services.document import DocumentService
from .services.ai import ai_service

# Configure logger
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("uvicorn.error")

app = FastAPI(
    title="DocuMind AI API",
    description="Structured document analysis and RAG Q&A API",
    version="1.0.0"
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Background processing task
def process_pdf_task(task_id: str, file_path: str):
    try:
        task_store.update_status(task_id, "PROCESSING")
        
        # 1. Extract text page-by-page
        logger.info(f"[{task_id}] Starting PDF text extraction...")
        pages = DocumentService.extract_text_from_pdf(file_path)
        if not pages:
            raise ValueError("No text could be extracted from the PDF. The file might be scanned or empty.")
        
        # 2. Chunk pages for RAG
        logger.info(f"[{task_id}] Chunking pages...")
        chunks = DocumentService.chunk_pages(pages)
        
        # 3. Compile full text for global analysis
        full_text = "\n\n".join([f"--- Page {p['page_number']} ---\n{p['text']}" for p in pages])
        
        # 4. Perform LLM analysis (summary, key points, entities)
        logger.info(f"[{task_id}] Requesting AI analysis from Gemini...")
        analysis = ai_service.analyze_document(full_text)
        
        # 5. Store completed results and chunks
        task_store.update_result(task_id, analysis, chunks)
        logger.info(f"[{task_id}] Document intelligence analysis completed successfully.")
        
    except Exception as e:
        error_msg = f"Analysis failed: {str(e)}"
        logger.error(f"[{task_id}] Error: {error_msg}\n{traceback.format_exc()}")
        task_store.update_status(task_id, "FAILED", error=error_msg)
    finally:
        # Clean up temporary uploaded file if desired, or keep for inspection
        pass

# API Endpoints
@app.post("/api/v1/documents/upload", response_model=Dict[str, str])
async def upload_document(background_tasks: BackgroundTasks, file: UploadFile = File(...)):
    """
    Upload a PDF document. Starts background analysis and returns a task_id immediately.
    """
    if not file.filename.lower().endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")
        
    task_id = str(uuid.uuid4())
    file_ext = os.path.splitext(file.filename)[1]
    saved_file_path = os.path.join(settings.UPLOAD_DIR, f"{task_id}{file_ext}")
    
    # Save file
    try:
        with open(saved_file_path, "wb") as f:
            f.write(await file.read())
    except Exception as e:
        logger.error(f"Failed to save file: {e}")
        raise HTTPException(status_code=500, detail="Failed to write file to disk.")
        
    # Initialize task entry
    task_store.create_task(task_id)
    
    # Run pipeline in background
    background_tasks.add_task(process_pdf_task, task_id, saved_file_path)
    
    return {"task_id": task_id}

@app.get("/api/v1/tasks/{task_id}", response_model=TaskResponse)
async def get_task_status(task_id: str):
    """
    Retrieve the processing status and results (once complete) of an uploaded document.
    """
    task = task_store.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found.")
    return task

@app.post("/api/v1/documents/{doc_id}/query", response_model=QueryResponse)
async def query_document(doc_id: str, request: QueryRequest):
    """
    Query the document's content using semantic RAG.
    """
    task = task_store.get_task(doc_id)
    if not task:
        raise HTTPException(status_code=404, detail="Document/Task not found.")
        
    if task.status != "COMPLETED":
        raise HTTPException(
            status_code=400, 
            detail=f"Document analysis is not complete. Current status is: {task.status}"
        )
        
    chunks = task_store.get_task_chunks(doc_id)
    if not chunks:
        raise HTTPException(status_code=500, detail="Document text index chunks are missing.")
        
    # Perform RAG Query
    try:
        response = ai_service.query_document(request.question, chunks)
        return response
    except Exception as e:
        logger.error(f"Failed to perform query: {e}")
        raise HTTPException(status_code=500, detail=f"Query engine failure: {str(e)}")

# Static directory path
static_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")

# Serve frontend index.html at root — MUST be defined BEFORE app.mount()
@app.get("/", response_class=HTMLResponse, include_in_schema=False)
async def read_index():
    index_file = os.path.join(static_dir, "index.html")
    if os.path.exists(index_file):
        return FileResponse(index_file, media_type="text/html")
    return HTMLResponse(content="<h1>DocuMind: index.html not found in app/static/</h1>", status_code=404)

# Mount static files LAST — mounts shadow all routes registered after them
app.mount("/static", StaticFiles(directory=static_dir), name="static")
