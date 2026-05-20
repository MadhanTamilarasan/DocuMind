import os
import sys

def main():
    # Force UTF-8 encoding for stdout to handle unicode, or fallback to ASCII
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except AttributeError:
        pass

    print("=== DocuMind Verification Utility ===")
    
    # Add project root to path
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    
    # 1. Test Imports
    print("\n[1/4] Testing dependencies and imports...")
    try:
        import fastapi
        import uvicorn
        import fitz  # PyMuPDF
        import dotenv
        print("[OK] Basic dependencies (FastAPI, Uvicorn, PyMuPDF, Dotenv) imported successfully.")
    except ImportError as e:
        print(f"[ERROR] Failed importing basic dependencies: {e}")
        sys.exit(1)
        
    try:
        from langchain_cohere import ChatCohere
        from langchain_community.vectorstores import FAISS
        print("[OK] LangChain and Cohere packages imported successfully.")
    except ImportError as e:
        print(f"[WARN] LangChain or Cohere packages not fully ready: {e}")
        print("  (Falling back to Mock AI Service).")

    # 2. Test Configuration & API Key
    print("\n[2/4] Verifying settings and API credentials...")
    try:
        from backend.app.config import settings
        print(f"[OK] Settings loaded. Host: {settings.HOST}, Port: {settings.PORT}")
        if settings.COHERE_API_KEY:
            # Mask API Key for security
            masked_key = settings.COHERE_API_KEY[:6] + "..." + settings.COHERE_API_KEY[-4:]
            print(f"[OK] COHERE_API_KEY found: {masked_key}")
        else:
            print("[WARN] COHERE_API_KEY not set. The application will run in Mock/Demo Mode.")
    except Exception as e:
        print(f"[ERROR] Configuration error: {e}")
        sys.exit(1)

    # 3. Test Database Initialization
    print("\n[3/4] Initializing Database Task Store...")
    try:
        from backend.app.services.task_store import task_store
        task_id = "test-verification-id"
        task_store.create_task(task_id)
        task = task_store.get_task(task_id)
        if task and task.status == "PENDING":
            print("[OK] SQLite database initialized and test task entry created successfully.")
            # Clean up test entry
            with task_store._get_conn() as conn:
                conn.execute("DELETE FROM tasks WHERE task_id = ?", (task_id,))
                conn.commit()
        else:
            print("[ERROR] Database task creation verification failed.")
            sys.exit(1)
    except Exception as e:
        print(f"[ERROR] Database initialization error: {e}")
        sys.exit(1)

    # 4. Test AI Services
    print("\n[4/4] Verifying AI Service (Mock/Gemini)...")
    try:
        from backend.app.services.ai import ai_service
        print(f"[OK] AI service initialized. Running in {'MOCK' if ai_service.use_mock else 'COHERE'} mode.")
        
        # Test analysis extraction
        sample_text = "DocuMind is founded on May 20, 2026 by Acme Corp. It provides REST APIs."
        print("  - Running quick analysis on sample text...")
        analysis = ai_service.analyze_document(sample_text)
        print("[OK] Analysis results:")
        print(f"    Title: {analysis.title}")
        print(f"    Summary: {analysis.summary}")
        print(f"    Entities Extracted: {[{'name': e.name, 'category': e.category} for e in analysis.entities]}")
        
    except Exception as e:
        print(f"[ERROR] AI Service testing error: {e}")
        sys.exit(1)

    print("\n=== Verification Successful ===")
    print("Everything is set up properly. Run the server using:")
    print("  C:\\Users\\madha\\AppData\\Local\\Programs\\Python\\Python312\\python.exe -m uvicorn backend.app.main:app --reload")

if __name__ == "__main__":
    main()
