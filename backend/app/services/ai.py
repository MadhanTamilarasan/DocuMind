import logging
import re
import random
from typing import List, Dict, Any, Optional
from ..config import settings
from ..models import DocumentAnalysis, Entity, QueryResponse, Citation

logger = logging.getLogger("uvicorn.error")

# Try to import langchain modules, fallback to mock if missing
try:
    from langchain_cohere import ChatCohere, CohereEmbeddings
    from langchain_core.prompts import ChatPromptTemplate
    from langchain_community.vectorstores import FAISS
    from langchain_core.documents import Document
    LANGCHAIN_AVAILABLE = True
except ImportError:
    LANGCHAIN_AVAILABLE = False
    logger.warning("LangChain or Cohere modules not fully installed. Falling back to Mock AI Service.")

class AIService:
    def __init__(self):
        self.use_mock = not (LANGCHAIN_AVAILABLE and settings.COHERE_API_KEY)
        if not self.use_mock:
            try:
                # Initialize Cohere client
                self.llm = ChatCohere(
                    model="command-r-plus-08-2024",
                    cohere_api_key=settings.COHERE_API_KEY,
                    temperature=0
                )
                self.embeddings = CohereEmbeddings(
                    model="embed-english-v3.0",
                    cohere_api_key=settings.COHERE_API_KEY
                )
                self.structured_analysis_llm = self.llm.with_structured_output(DocumentAnalysis)
                self.structured_qa_llm = self.llm.with_structured_output(QueryResponse)
                logger.info("Successfully initialized Cohere AI Service.")
            except Exception as e:
                logger.error(f"Error initializing Cohere client: {e}. Defaulting to Mock Mode.")
                self.use_mock = True

    def analyze_document(self, doc_text: str) -> DocumentAnalysis:
        """
        Analyzes full document text to return summary and key entities.
        """
        if self.use_mock:
            return self._mock_analyze_document(doc_text)

        # Smart truncation/sampling for large documents to prevent timeouts and token limit exhaustion
        max_chars = 30000
        if len(doc_text) > max_chars:
            logger.info(f"Document text is very long ({len(doc_text)} chars). Sampling first/last segments for global analysis.")
            half = max_chars // 2
            doc_text = doc_text[:half] + "\n\n[... TEXT TRUNCATED FOR GLOBAL ANALYSIS ...]\n\n" + doc_text[-half:]

        try:
            prompt = ChatPromptTemplate.from_messages([
                ("system", (
                    "You are an expert Document Intelligence AI. Parse the provided document text and extract: "
                    "1. A cleaned title or document type description. "
                    "2. A detailed executive summary paragraph. "
                    "3. A list of key bullet points highlighting main details. "
                    "4. Important entities (e.g., Organization, Person, Date, Currency, Location) with the exact text context and a confidence score between 0.0 and 1.0."
                )),
                ("user", "Document Text:\n\n{text}")
            ])
            
            chain = prompt | self.structured_analysis_llm
            result = chain.invoke({"text": doc_text})
            return result
        except Exception as e:
            logger.error(f"Cohere analysis failed: {e}. Falling back to mock analysis.")
            return self._mock_analyze_document(doc_text)

    def query_document(self, question: str, chunks: List[Dict[str, Any]]) -> QueryResponse:
        """
        Performs semantic search over the document chunks and runs structured RAG Q&A.
        """
        if self.use_mock or not chunks:
            return self._mock_query_document(question, chunks)

        try:
            # Build vector store in-memory from chunks
            documents = [
                Document(page_content=chunk["text"], metadata={"page_number": chunk["page_number"]})
                for chunk in chunks if chunk["text"].strip()
            ]
            
            if not documents:
                return self._mock_query_document(question, chunks)
                
            db = FAISS.from_documents(documents, self.embeddings)
            
            # Retrieve relevant chunks
            k = min(len(documents), 4)
            relevant_docs = db.similarity_search(question, k=k)
            
            # Format context
            context_parts = []
            for doc in relevant_docs:
                context_parts.append(f"[Page {doc.metadata['page_number']}]: {doc.page_content}")
            context = "\n\n".join(context_parts)
            
            # Request answer
            qa_prompt = ChatPromptTemplate.from_messages([
                ("system", (
                    "You are an expert Q&A AI assistant. Answer the user's question based strictly on the provided document context. "
                    "If the context does not contain enough information to answer the question, state that you do not know, "
                    "assign a low confidence score (e.g., 0.0), and explain why. "
                    "Provide a list of citations containing the 1-indexed page number and the exact supporting text snippet. "
                    "Provide a confidence score between 0.0 and 1.0 representing how well the context supports your answer."
                )),
                ("user", "Document Context:\n{context}\n\nQuestion: {question}")
            ])
            
            qa_chain = qa_prompt | self.structured_qa_llm
            result = qa_chain.invoke({"context": context, "question": question})
            return result
        except Exception as e:
            logger.error(f"Cohere query failed: {e}. Falling back to mock query.")
            return self._mock_query_document(question, chunks)

    def _mock_analyze_document(self, text: str) -> DocumentAnalysis:
        """
        A rule-based mock analyzer that simulates key entity extraction and summarizing.
        """
        sentences = [s.strip() for s in re.split(r'[.!?]', text) if s.strip()]
        
        # Build a generic summary
        title = "Analyzed Document"
        if len(sentences) > 0:
            first_sentence = sentences[0]
            title = first_sentence[:50] + "..." if len(first_sentence) > 50 else first_sentence

        summary = (
            f"This document contains approximately {len(sentences)} sentences and {len(text.split())} words. "
            "It appears to cover topics discussed in the text, highlighting several key clauses and references. "
            "Please review the extracted entities below for specific dates, values, and organizations."
        )
        
        # Simple heuristics for key points
        key_points = []
        for s in sentences[:5]:
            if len(s) > 20:
                key_points.append(s)
        if not key_points:
            key_points = ["Main document parsing succeeded.", "Ready for interactive Q&A querying."]

        # Extract entities using regex
        entities = []
        
        # 1. Dates
        date_patterns = [
            r'\b\d{1,2}[-/]\d{1,2}[-/]\d{2,4}\b',
            r'\b(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},\s+\d{4}\b'
        ]
        dates_found = []
        for pattern in date_patterns:
            dates_found.extend(re.findall(pattern, text, re.IGNORECASE))
        for date in list(set(dates_found))[:5]:
            # Find context
            pos = text.find(date)
            start = max(0, pos - 40)
            end = min(len(text), pos + len(date) + 40)
            context = "..." + text[start:end].replace("\n", " ").strip() + "..."
            entities.append(Entity(name=date, category="Date", context=context, confidence=0.9))

        # 2. Currency/Money
        money_pattern = r'\$\d{1,3}(?:,\d{3})*(?:\.\d{2})?(?:\s*(?:million|billion|trillion))?\b'
        monies = re.findall(money_pattern, text)
        for money in list(set(monies))[:5]:
            pos = text.find(money)
            start = max(0, pos - 40)
            end = min(len(text), pos + len(money) + 40)
            context = "..." + text[start:end].replace("\n", " ").strip() + "..."
            entities.append(Entity(name=money, category="Currency", context=context, confidence=0.85))

        # 3. Capitalized phrases (simple Org/Person guesser)
        orgs = re.findall(r'\b[A-Z][a-zA-Z0-9]{2,}\s+(?:Corp|LLC|Inc|Ltd|Co|Group|University|Bank)\b', text)
        for org in list(set(orgs))[:5]:
            pos = text.find(org)
            start = max(0, pos - 40)
            end = min(len(text), pos + len(org) + 40)
            context = "..." + text[start:end].replace("\n", " ").strip() + "..."
            entities.append(Entity(name=org, category="Organization", context=context, confidence=0.8))

        # Add generic entities if none found
        if not entities:
            entities.append(Entity(
                name="DocuMind System", 
                category="Organization", 
                context="Processed by DocuMind Intelligence Engine.", 
                confidence=1.0
            ))

        return DocumentAnalysis(
            title=title,
            summary=summary,
            key_points=key_points,
            entities=entities
        )

    def _mock_query_document(self, question: str, chunks: List[Dict[str, Any]]) -> QueryResponse:
        """
        A rule-based mock query system that scans chunks for keywords.
        """
        question_words = [w.lower() for w in re.findall(r'\w+', question) if len(w) > 3]
        best_chunk = None
        best_score = 0
        
        # Scan chunks to find the one with the highest term overlap
        for chunk in chunks:
            text_lower = chunk["text"].lower()
            score = sum(1 for w in question_words if w in text_lower)
            if score > best_score:
                best_score = score
                best_chunk = chunk
                
        if best_chunk and best_score > 0:
            # We found a somewhat matching page
            text = best_chunk["text"]
            page = best_chunk["page_number"]
            # Extract sentence around first match
            sentences = re.split(r'[.!?]', text)
            matching_sentences = [s.strip() for s in sentences if any(w in s.lower() for w in question_words)]
            
            answer = matching_sentences[0] if matching_sentences else text[:200]
            answer = f"According to page {page}: \"{answer}.\""
            
            citation = Citation(
                page_number=page,
                snippet=text[:150] + "..."
            )
            
            return QueryResponse(
                answer=answer,
                confidence=min(0.5 + (best_score * 0.1), 0.95),
                explanation=f"Found match on page {page} with {best_score} matching search terms.",
                citations=[citation]
            )
        else:
            return QueryResponse(
                answer="I could not find any specific information in the document to answer your question.",
                confidence=0.1,
                explanation="No overlapping terms or relevant paragraphs were matched in the document.",
                citations=[]
            )

ai_service = AIService()
