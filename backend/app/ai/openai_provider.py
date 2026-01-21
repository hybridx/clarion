"""OpenAI-compatible API provider implementation.

Works with:
- OpenAI API
- Azure OpenAI
- Any OpenAI-compatible API (Together, Anyscale, etc.)
"""

import httpx

from .base import AIProvider, AIConfig, build_expansion_prompt


class OpenAIProvider(AIProvider):
    """
    OpenAI-compatible provider.
    
    Supports any API that follows the OpenAI API format.
    """
    
    def __init__(
        self,
        api_key: str,
        base_url: str = "https://api.openai.com/v1",
        model: str = "gpt-4o-mini",
        embedding_model: str = "text-embedding-3-small",
    ):
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.embedding_model = embedding_model
        
        # Embedding dimensions by model
        self._embedding_dims_map = {
            "text-embedding-3-small": 1536,
            "text-embedding-3-large": 3072,
            "text-embedding-ada-002": 1536,
        }
        self._embedding_dims = self._embedding_dims_map.get(embedding_model, 1536)
    
    @property
    def provider_name(self) -> str:
        return "openai"
    
    @property
    def embedding_dimensions(self) -> int:
        return self._embedding_dims
    
    def _headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
    
    async def expand_note(self, title: str, raw_text: str, config: AIConfig | None = None) -> str:
        """Expand a note using OpenAI-compatible API."""
        if config is None:
            config = AIConfig()
        
        prompt = build_expansion_prompt(title, raw_text)
        
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(
                f"{self.base_url}/chat/completions",
                headers=self._headers(),
                json={
                    "model": self.model,
                    "messages": [
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": config.temperature,
                    "max_tokens": config.max_tokens,
                    "seed": config.seed,
                }
            )
            response.raise_for_status()
            data = response.json()
            return data["choices"][0]["message"]["content"].strip()
    
    async def generate_embedding(self, text: str) -> list[float]:
        """Generate embedding using OpenAI-compatible API."""
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                f"{self.base_url}/embeddings",
                headers=self._headers(),
                json={
                    "model": self.embedding_model,
                    "input": text,
                }
            )
            response.raise_for_status()
            data = response.json()
            return data["data"][0]["embedding"]
    
    async def check_health(self) -> bool:
        """Check if OpenAI API is available."""
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(
                    f"{self.base_url}/models",
                    headers=self._headers(),
                )
                return response.status_code == 200
        except Exception:
            return False
    
    async def get_status(self) -> dict:
        """Get OpenAI provider status."""
        status = {
            "provider": self.provider_name,
            "base_url": self.base_url,
            "connected": False,
            "llm_model": self.model,
            "embedding_model": self.embedding_model,
        }
        
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(
                    f"{self.base_url}/models",
                    headers=self._headers(),
                )
                status["connected"] = response.status_code == 200
                
                if status["connected"]:
                    models = response.json().get("data", [])
                    model_ids = [m["id"] for m in models]
                    status["llm_available"] = self.model in model_ids
                    status["embedding_available"] = self.embedding_model in model_ids
        except Exception as e:
            status["error"] = str(e)
        
        return status

