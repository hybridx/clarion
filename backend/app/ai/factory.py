"""Factory for creating AI providers."""

from functools import lru_cache

from ..config import get_settings
from .base import AIProvider
from .ollama import OllamaProvider
from .openai_provider import OpenAIProvider


def create_provider(provider_type: str, **kwargs) -> AIProvider:
    """
    Create an AI provider instance.
    
    Args:
        provider_type: Type of provider ("ollama", "openai")
        **kwargs: Provider-specific configuration
        
    Returns:
        Configured AIProvider instance
        
    Raises:
        ValueError: If provider type is not supported
    """
    providers = {
        "ollama": OllamaProvider,
        "openai": OpenAIProvider,
    }
    
    if provider_type not in providers:
        available = ", ".join(providers.keys())
        raise ValueError(f"Unknown provider '{provider_type}'. Available: {available}")
    
    return providers[provider_type](**kwargs)


@lru_cache
def get_ai_provider() -> AIProvider:
    """
    Get the configured AI provider singleton.
    
    Reads configuration from environment and returns the appropriate provider.
    """
    settings = get_settings()
    
    if settings.ai_provider == "ollama":
        return OllamaProvider(
            base_url=settings.ollama_base_url,
            model=settings.ollama_model,
            embedding_model=settings.ollama_embedding_model,
        )
    elif settings.ai_provider == "openai":
        return OpenAIProvider(
            api_key=settings.openai_api_key,
            base_url=settings.openai_base_url,
            model=settings.openai_model,
            embedding_model=settings.openai_embedding_model,
        )
    else:
        raise ValueError(f"Unknown AI provider: {settings.ai_provider}")


# Convenience alias
ai_provider = get_ai_provider

