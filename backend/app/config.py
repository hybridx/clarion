"""Application configuration."""

from pydantic_settings import BaseSettings
from functools import lru_cache
from typing import Literal


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Database
    database_url: str = "postgresql://clarion:clarion@db:5432/clarion"
    
    # AI Provider Selection
    ai_provider: Literal["ollama", "openai"] = "ollama"
    
    # Ollama settings (default provider)
    ollama_base_url: str = "http://ollama:11434"
    ollama_model: str = "llama3.2"
    ollama_embedding_model: str = "nomic-embed-text"
    
    # OpenAI-compatible settings (alternative provider)
    openai_api_key: str = ""
    openai_base_url: str = "https://api.openai.com/v1"
    openai_model: str = "gpt-4o-mini"
    openai_embedding_model: str = "text-embedding-3-small"
    
    # Vector similarity settings
    similarity_threshold: float = 0.7
    max_related_notes: int = 10
    
    # AI generation settings (for reproducibility)
    ai_temperature: float = 0.1
    ai_seed: int = 42
    
    class Config:
        env_file = ".env"


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
