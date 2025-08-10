"""
Application configuration settings.
"""
from typing import List, Optional
from pydantic import Field
from pydantic_settings import BaseSettings
import os
from pathlib import Path

class Settings(BaseSettings):
    """Application settings."""
    
    # API Settings
    API_V1_STR: str = "/api/v1"
    PROJECT_NAME: str = "Quant Research Assistant"
    VERSION: str = "1.0.0"
    DESCRIPTION: str = "AI-powered research assistant for arXiv portfolio management papers"
    
    # Security
    SECRET_KEY: str = Field(default="development-secret-key-change-in-production", env="SECRET_KEY")
    ALGORITHM: str = Field(default="HS256", env="ALGORITHM")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=30, env="ACCESS_TOKEN_EXPIRE_MINUTES")
    
    # Debug
    DEBUG: bool = Field(default=False, env="DEBUG")
    LOG_LEVEL: str = Field(default="INFO", env="LOG_LEVEL")
    
    # CORS
    CORS_ORIGINS: List[str] = Field(
        default=["http://localhost:3000"], 
        env="CORS_ORIGINS"
    )
    CORS_CREDENTIALS: bool = Field(default=True, env="CORS_CREDENTIALS")
    CORS_METHODS: List[str] = Field(default=["*"], env="CORS_METHODS")
    CORS_HEADERS: List[str] = Field(default=["*"], env="CORS_HEADERS")
    
    # Database
    DATABASE_URL: str = Field(default="sqlite:///../quant_sys.db", env="DATABASE_URL")
    
    # Silicon Flow API
    SILICON_FLOW_API_KEY: str = Field(default="your-api-key-here", env="SILICON_FLOW_API_KEY")
    SILICON_FLOW_BASE_URL: str = Field(
        default="https://api.siliconflow.cn/v1", 
        env="SILICON_FLOW_BASE_URL"
    )
    SILICON_FLOW_EMBEDDING_MODEL: str = Field(
        default="text-embedding-ada-002", 
        env="SILICON_FLOW_EMBEDDING_MODEL"
    )
    SILICON_FLOW_CHAT_MODEL: str = Field(
        default="gpt-3.5-turbo", 
        env="SILICON_FLOW_CHAT_MODEL"
    )
    
    # Vector Database
    CHROMA_PERSIST_DIRECTORY: str = Field(
        default="../data/chroma", 
        env="CHROMA_PERSIST_DIRECTORY"
    )
    CHROMA_COLLECTION_NAME: str = Field(
        default="arxiv_papers", 
        env="CHROMA_COLLECTION_NAME"
    )
    
    # Redis
    REDIS_URL: str = Field(default="redis://localhost:6379/0", env="REDIS_URL")
    
    # arXiv Configuration
    ARXIV_BASE_URL: str = Field(
        default="http://export.arxiv.org/api/query", 
        env="ARXIV_BASE_URL"
    )
    ARXIV_CATEGORIES: List[str] = Field(
        default=["q-fin.PM", "q-fin.GN", "q-fin.ST"], 
        env="ARXIV_CATEGORIES"
    )
    MAX_PAPERS_PER_REQUEST: int = Field(default=100, env="MAX_PAPERS_PER_REQUEST")
    PAPERS_DOWNLOAD_DIR: str = Field(default="../data/papers", env="PAPERS_DOWNLOAD_DIR")
    CRAWL_SCHEDULE_HOUR: int = Field(default=0, env="CRAWL_SCHEDULE_HOUR")
    CRAWL_SCHEDULE_MINUTE: int = Field(default=0, env="CRAWL_SCHEDULE_MINUTE")
    
    # Text Processing
    CHUNK_SIZE: int = Field(default=1000, env="CHUNK_SIZE")
    CHUNK_OVERLAP: int = Field(default=200, env="CHUNK_OVERLAP")
    MAX_CHUNK_SIZE: int = Field(default=1500, env="MAX_CHUNK_SIZE")
    MIN_CHUNK_SIZE: int = Field(default=100, env="MIN_CHUNK_SIZE")
    
    # Retrieval Configuration
    TOP_K_RETRIEVAL: int = Field(default=5, env="TOP_K_RETRIEVAL")
    SIMILARITY_THRESHOLD: float = Field(default=0.7, env="SIMILARITY_THRESHOLD")
    MAX_CONTEXT_LENGTH: int = Field(default=4000, env="MAX_CONTEXT_LENGTH")
    
    # Evaluation
    RAGAS_METRICS: List[str] = Field(
        default=["context_precision", "context_recall", "faithfulness", "answer_relevancy"],
        env="RAGAS_METRICS"
    )
    EVALUATION_DATASET_SIZE: int = Field(default=100, env="EVALUATION_DATASET_SIZE")
    
    # File Storage
    UPLOAD_DIR: str = Field(default="../data/uploads", env="UPLOAD_DIR")
    PROCESSED_DIR: str = Field(default="../data/processed", env="PROCESSED_DIR")
    TEMP_DIR: str = Field(default="../data/temp", env="TEMP_DIR")
    MAX_FILE_SIZE: int = Field(default=50, env="MAX_FILE_SIZE")  # MB
    
    # Rate Limiting
    RATE_LIMIT_REQUESTS: int = Field(default=100, env="RATE_LIMIT_REQUESTS")
    RATE_LIMIT_WINDOW: int = Field(default=60, env="RATE_LIMIT_WINDOW")
    
    # Monitoring
    ENABLE_METRICS: bool = Field(default=True, env="ENABLE_METRICS")
    METRICS_PORT: int = Field(default=8001, env="METRICS_PORT")
    
    class Config:
        env_file = [".env", "dev.env"]
        case_sensitive = True
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Ensure data directories exist
        self._create_directories()
    
    def _create_directories(self):
        """Create necessary directories if they don't exist."""
        directories = [
            self.PAPERS_DOWNLOAD_DIR,
            self.UPLOAD_DIR,
            self.PROCESSED_DIR,
            self.TEMP_DIR,
            self.CHROMA_PERSIST_DIRECTORY,
            os.path.dirname(self.CHROMA_PERSIST_DIRECTORY)
        ]
        
        for directory in directories:
            Path(directory).mkdir(parents=True, exist_ok=True)
    
    @property
    def database_url_sync(self) -> str:
        """Get synchronous database URL."""
        if self.DATABASE_URL.startswith("sqlite"):
            return self.DATABASE_URL
        return self.DATABASE_URL.replace("postgresql://", "postgresql+psycopg2://")
    
    @property
    def database_url_async(self) -> str:
        """Get asynchronous database URL."""
        if self.DATABASE_URL.startswith("sqlite"):
            return self.DATABASE_URL.replace("sqlite://", "sqlite+aiosqlite://")
        return self.DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://")

# Global settings instance
settings = Settings()
