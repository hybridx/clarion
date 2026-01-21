"""Ollama AI provider implementation."""

import httpx

from .base import AIProvider, AIConfig, build_expansion_prompt


class OllamaProvider(AIProvider):
    """
    Ollama provider for local LLM inference.
    
    Supports any model available in Ollama.
    Default: llama3.2 for text, nomic-embed-text for embeddings.
    """
    
    def __init__(
        self,
        base_url: str = "http://ollama:11434",
        model: str = "llama3.2",
        embedding_model: str = "nomic-embed-text",
    ):
        self.base_url = base_url
        self.model = model
        self.embedding_model = embedding_model
        self._embedding_dims = 768  # nomic-embed-text default
    
    @property
    def provider_name(self) -> str:
        return "ollama"
    
    @property
    def embedding_dimensions(self) -> int:
        return self._embedding_dims
    
    async def expand_note(self, title: str, raw_text: str, config: AIConfig | None = None) -> str:
        """Expand a note using Ollama."""
        if config is None:
            config = AIConfig()
        
        prompt = build_expansion_prompt(title, raw_text)
        
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "stream": False,
                    "options": {
                        "temperature": config.temperature,
                        "seed": config.seed,
                        "num_predict": config.max_tokens,
                    }
                }
            )
            response.raise_for_status()
            data = response.json()
            return data["response"].strip()
    
    async def generate_embedding(self, text: str) -> list[float]:
        """Generate embedding using Ollama."""
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                f"{self.base_url}/api/embeddings",
                json={
                    "model": self.embedding_model,
                    "prompt": text,
                }
            )
            response.raise_for_status()
            data = response.json()
            return data["embedding"]
    
    async def check_health(self) -> bool:
        """Check if Ollama is available."""
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(f"{self.base_url}/api/tags")
                return response.status_code == 200
        except Exception:
            return False
    
    async def get_status(self) -> dict:
        """Get Ollama status including available models."""
        status = {
            "provider": self.provider_name,
            "base_url": self.base_url,
            "connected": False,
            "llm_model": self.model,
            "embedding_model": self.embedding_model,
            "llm_available": False,
            "embedding_available": False,
        }
        
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(f"{self.base_url}/api/tags")
                response.raise_for_status()
                status["connected"] = True
                
                models = response.json().get("models", [])
                model_names = [m["name"].split(":")[0] for m in models]
                
                status["llm_available"] = self.model.split(":")[0] in model_names
                status["embedding_available"] = self.embedding_model.split(":")[0] in model_names
                status["available_models"] = model_names
        except Exception as e:
            status["error"] = str(e)
        
        return status

