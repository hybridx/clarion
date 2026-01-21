"""Clarion - Personal Knowledge Base API."""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .routers.notes import router as notes_router, relations_router
from .ai import get_ai_provider
from .config import get_settings

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    print("Starting Clarion...")
    
    # Check AI provider health
    ai = get_ai_provider()
    print(f"AI Provider: {ai.provider_name}")
    
    status = await ai.get_status()
    
    if status.get("connected"):
        print(f"✓ {ai.provider_name} connection successful")
        if status.get("llm_available", True):
            print(f"✓ LLM model ready")
        else:
            print(f"⚠ LLM model not available")
        if status.get("embedding_available", True):
            print(f"✓ Embedding model ready")
        else:
            print(f"⚠ Embedding model not available")
    else:
        print(f"⚠ {ai.provider_name} not available. AI features will fail.")
        if status.get("error"):
            print(f"  Error: {status['error']}")
    
    yield
    
    print("Shutting down Clarion...")


app = FastAPI(
    title="Clarion",
    description="Personal Knowledge Base with AI-powered expansion and semantic search",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS middleware for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, restrict to specific origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(notes_router)
app.include_router(relations_router)


@app.get("/")
def root():
    """API root - basic info."""
    ai = get_ai_provider()
    return {
        "name": "Clarion",
        "description": "Personal Knowledge Base",
        "version": "1.0.0",
        "ai_provider": ai.provider_name,
        "docs": "/docs",
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    ai = get_ai_provider()
    status = await ai.get_status()
    
    return {
        "status": "healthy",
        "ai": status,
    }
