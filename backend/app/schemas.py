"""Pydantic schemas for request/response validation."""

from datetime import datetime
from uuid import UUID
from typing import Optional
from pydantic import BaseModel, Field


# --- Note Schemas ---

class NoteCreate(BaseModel):
    """Schema for creating a new note."""
    title: str = Field(..., min_length=1, max_length=500)
    raw_text: str = Field(..., min_length=1)


class NoteUpdate(BaseModel):
    """Schema for updating a note (only title can be updated, raw_text is immutable)."""
    title: Optional[str] = Field(None, min_length=1, max_length=500)


class NoteBase(BaseModel):
    """Base note schema with common fields."""
    id: UUID
    title: str
    raw_text: str
    ai_text: Optional[str]
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class NoteResponse(NoteBase):
    """Full note response including AI-expanded content."""
    pass


class NoteSummary(BaseModel):
    """Condensed note for listings and related notes."""
    id: UUID
    title: str
    created_at: datetime
    
    class Config:
        from_attributes = True


class RelatedNote(BaseModel):
    """Note with similarity score for vector search results."""
    id: UUID
    title: str
    similarity: float
    
    class Config:
        from_attributes = True


# --- Relation Schemas ---

class RelationCreate(BaseModel):
    """Schema for creating a relation between notes."""
    from_note_id: UUID
    to_note_id: UUID
    relation_type: str = Field(default="related", max_length=100)


class RelationResponse(BaseModel):
    """Full relation response."""
    id: UUID
    from_note_id: UUID
    to_note_id: UUID
    relation_type: str
    created_at: datetime
    
    class Config:
        from_attributes = True


# --- Composite Schemas ---

class NoteWithRelations(NoteBase):
    """Note with its explicit and similarity-based relations."""
    explicit_relations: list[RelationResponse] = []
    similar_notes: list[RelatedNote] = []


class ExpandRequest(BaseModel):
    """Request to expand a note using AI."""
    pass  # Empty body - expansion uses existing note content


class ExpandResponse(BaseModel):
    """Response after AI expansion."""
    id: UUID
    ai_text: str
    expanded_at: datetime

