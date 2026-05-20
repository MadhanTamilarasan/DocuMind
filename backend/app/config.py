import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class Settings:
    COHERE_API_KEY: str = os.getenv("COHERE_API_KEY", "")
    HOST: str = os.getenv("HOST", "0.0.0.0")
    PORT: int = int(os.getenv("PORT", "8000"))
    
    # Directory to store uploaded PDFs temporarily
    UPLOAD_DIR: str = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "uploads")

settings = Settings()

# Ensure upload directory exists
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
