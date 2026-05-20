# DocuMind — AI Document Intelligence Engine & Dashboard

DocuMind is an enterprise-grade document parsing, metadata extraction, and semantic Q&A engine designed as a complete, recruiter-ready full-stack product. It allows users to upload complex PDFs (contracts, research papers, financial statements) and instantly extracts structured schemas, compiles executive summaries, maps key entities, and performs high-precision semantic RAG search with confidence ratings and source citations.

The backend is fully powered by the **Cohere Command R+** model family (specifically optimized for RAG, long context processing, and agentic workflows) coupled with local vector store indexes.

---

## 🚀 Key Features

* **Asynchronous Processing Pipeline**: Upload large documents without request/response connection timeouts. Track tasks through four stages (Upload, Text Extraction, AI Analysis, Semantic Indexing) via a visual progress tracker.
* **Smart Document Sampling**: Effortlessly handles massive multi-page documents. Smart sampling extracts the first and last segments of large files to compile executive summaries and titles, while preserving 100% of pages in the vector indexing database for Q&A.
* **Structured Information Extraction**: Extracts document metadata, key bullet takeaways, and critical entities (Organizations, Dates, Persons, Currencies, Locations) including extraction context and confidence levels.
* **High-Precision RAG Q&A**: Submits semantic queries to the local index and returns citations mapped with exact 1-indexed page numbers and source text snippets, alongside confidence ratings.
* **Premium Dark Mode UI**: OVERHAULED with a high-end, obsidian-dark glassmorphism theme (`#030712`) featuring glowing neon accents, micro-animations, and centered layouts.
* **Interactive API Sandbox**: Real-time console that updates depending on selected endpoint paths, showing active curl instructions and live JSON output.
* **SQLite Persistence Store**: Tasks, summaries, chunk indexes, and processing states are stored in a local SQLite database file, enabling instant reloads.

---

## 🛠️ Technology Stack

* **Backend Framework**: FastAPI (Asynchronous Python)
* **LLM Core**: Cohere API Client (`langchain-cohere` using `command-r-plus-08-2024`)
* **Embeddings**: Cohere English Embeddings (`embed-english-v3.0`)
* **Vector Store**: FAISS (Facebook AI Similarity Search) via LangChain
* **Parser**: PyMuPDF (fitz)
* **Frontend**: Modern Vanilla JavaScript, HTML5, Custom Glassmorphic CSS (Zero Tailwind/Bootstrap dependencies)
* **Containerization**: Docker, Docker Compose

---

## 🏗️ Architecture Flow

```mermaid
graph TD
    A[User PDF Upload] -->|FastAPI Upload Endpoint| B(Save PDF to Disk)
    B -->|Create Task Entry| C[SQLite Database]
    B -->|Spawn Background Worker| D(PyMuPDF Text Extractor)
    D -->|Generate Overlapping Chunks| E(FAISS Vector Store)
    D -->|Smart Sampling: First/Last Sections| F(Cohere Command R+)
    F -->|Extract Structured Schema| G[Save to SQLite DB]
    G -->|Update Status to COMPLETED| C
    H[User Q&A Query] -->|Similarity Search| E
    E -->|Retrieve Top Context Chunks| I[Cohere RAG Chain]
    I -->|Structure Answer + Citations| J[Render to Dashboard UI]
```

---

## 📦 Directory Structure

```text
DocuMind/
│
├── backend/
│   └── app/
│       ├── main.py              # FastAPI main router & background worker config
│       ├── config.py            # System configuration & environment loading
│       ├── models.py            # Pydantic schemas (DocumentAnalysis, QueryResponse, etc.)
│       │
│       ├── services/
│       │   ├── ai.py            # Cohere LLM and Embeddings interface
│       │   ├── document.py      # PyMuPDF parser and chunk splitter
│       │   └── task_store.py    # SQLite local DB operations
│       │
│       └── static/              # SPA Frontend Assets
│           ├── index.html       # Dashboard HTML structure
│           ├── style.css        # Premium Dark Mode theme styling
│           └── app.js           # Client polling and UI rendering logic
│
├── verify_pipeline.py           # Verification script for local API validation
├── requirements.txt             # Python project dependencies
├── Dockerfile                   # Docker build instructions
├── docker-compose.yml           # Multi-container orchestrator config
└── README.md                    # Documentation
```

---

## 💻 Local Setup & Installation

### Prerequisites
* Python 3.10 to 3.12 installed.
* A free Cohere Developer API Key (takes 30 seconds to sign up at [Cohere Dashboard](https://dashboard.cohere.com/)).

### Step-by-Step Guide

1. **Clone the Repository**:
   ```bash
   git clone <your-repository-url>
   cd DocuMind
   ```

2. **Set Up a Virtual Environment**:
   ```bash
   python -m venv venv
   # Activate on Windows:
   .\venv\Scripts\activate
   # Activate on MacOS/Linux:
   source venv/bin/activate
   ```

3. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure Environment Variables**:
   Create a `.env` file in the root directory:
   ```env
   COHERE_API_KEY=your_cohere_developer_api_key_here
   PORT=8000
   HOST=0.0.0.0
   ```

5. **Verify the Pipeline**:
   Run the quick verification script to check your Cohere connection, Pydantic parses, and database initialization:
   ```bash
   python verify_pipeline.py
   ```

6. **Start the Development Server**:
   ```bash
   python -m uvicorn backend.app.main:app --reload
   ```

7. **Access the Application**:
   * **Dashboard**: Open `http://localhost:8000` in your web browser.
   * **Swagger OpenAPI Docs**: Navigate to `http://localhost:8000/docs`.

---

## 🐳 Running with Docker

You can run the entire service inside Docker containers without local Python installations:

1. **Build and Spin Up**:
   ```bash
   docker-compose up --build -d
   ```

2. **Access the Service**:
   * Dashboard is exposed at `http://localhost:8000`

---

## 📡 API Reference Schema

### 1. Upload PDF Document
* **Method & Route**: `POST /api/v1/documents/upload`
* **Content-Type**: `multipart/form-data`
* **Response**:
  ```json
  {
    "task_id": "90ecbee4-8bf8-48d1-9884-5a1706d6057e"
  }
  ```

### 2. Check Task Status & Results
* **Method & Route**: `GET /api/v1/tasks/{task_id}`
* **Response (COMPLETED)**:
  ```json
  {
    "task_id": "90ecbee4-8bf8-48d1-9884-5a1706d6057e",
    "status": "COMPLETED",
    "error": null,
    "created_at": 1716223405.12,
    "updated_at": 1716223412.87,
    "analysis": {
      "title": "Acme Mutual Non-Disclosure Agreement",
      "summary": "This document covers a mutual non-disclosure agreement protecting intellectual property...",
      "key_points": [
        "Specifies that confidential data encompasses proprietary schemas and source code.",
        "Requires returned or destroyed materials within 30 days of termination."
      ],
      "entities": [
        {
          "name": "Acme Corp",
          "category": "Organization",
          "context": "...entered into by and between Acme Corp and...",
          "confidence": 0.98
        }
      ]
    }
  }
  ```

### 3. Query Document Context (RAG)
* **Method & Route**: `POST /api/v1/documents/{doc_id}/query`
* **Payload**:
  ```json
  {
    "question": "What is the notice period for contract termination?"
  }
  ```
* **Response**:
  ```json
  {
    "answer": "The notice period for termination is thirty (30) days.",
    "confidence": 0.96,
    "explanation": "Stated explicitly under Section 8 (Termination) on Page 4.",
    "citations": [
      {
        "page_number": 4,
        "snippet": "Either party may terminate this Agreement upon thirty (30) days written notice."
      }
    ]
  }
  ```
