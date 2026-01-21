"""Abstract base class for AI providers."""

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class AIConfig:
    """Configuration for AI generation."""
    temperature: float = 0.1
    seed: int = 42  # For reproducibility
    max_tokens: int = 2048


class AIProvider(ABC):
    """
    Abstract base class for AI providers.
    
    Implement this interface to add support for new AI backends
    (OpenAI, Anthropic, Groq, local models, etc.)
    """
    
    @abstractmethod
    async def expand_note(self, title: str, raw_text: str, config: AIConfig | None = None) -> str:
        """
        Expand a note using the LLM.
        
        Args:
            title: The note title
            raw_text: The original note content
            config: Optional AI configuration overrides
            
        Returns:
            Expanded explanation of the note
        """
        pass
    
    @abstractmethod
    async def generate_embedding(self, text: str) -> list[float]:
        """
        Generate embedding vector for text.
        
        Args:
            text: Text to embed
            
        Returns:
            Embedding vector (dimensions depend on model)
        """
        pass
    
    @abstractmethod
    async def check_health(self) -> bool:
        """
        Check if the AI provider is available.
        
        Returns:
            True if the provider is healthy and ready
        """
        pass
    
    @abstractmethod
    async def get_status(self) -> dict:
        """
        Get detailed status of the provider.
        
        Returns:
            Dictionary with provider status details
        """
        pass
    
    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Return the name of this provider."""
        pass
    
    @property
    @abstractmethod
    def embedding_dimensions(self) -> int:
        """Return the embedding vector dimensions for this provider."""
        pass


def build_expansion_prompt(title: str, raw_text: str) -> str:
    """
    Build the standard prompt for note expansion.
    
    Shared across providers for consistency.
    """
    return f"""You are a technical knowledge assistant. Your task is to expand and clarify the following rough technical note while preserving its core meaning.

Title: {title}

Original Note:
{raw_text}

Instructions:
1. Expand abbreviations and technical shorthand
2. Add context and explanation where helpful
3. Maintain technical accuracy
4. Keep the same structure and intent as the original
5. Be concise but thorough
6. Do not add information that contradicts the original
7. Format using markdown for clarity

Expanded Note:"""

