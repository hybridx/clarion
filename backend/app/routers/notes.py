"""API routes for notes and relations."""

from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..database import get_db
from .. import crud, schemas
from ..ai import get_ai_provider

router = APIRouter(prefix="/notes", tags=["notes"])


@router.post("/", response_model=schemas.NoteResponse, status_code=status.HTTP_201_CREATED)
async def create_note(note: schemas.NoteCreate, db: Session = Depends(get_db)):
    """
    Create a new note.
    
    The raw_text is stored immutably. AI expansion and embedding generation
    are done separately via dedicated endpoints.
    """
    db_note = crud.create_note(db, note)
    return db_note


@router.get("/", response_model=list[schemas.NoteSummary])
def list_notes(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """List all notes with pagination."""
    notes = crud.get_notes(db, skip=skip, limit=limit)
    return notes


@router.get("/{note_id}", response_model=schemas.NoteResponse)
def get_note(note_id: UUID, db: Session = Depends(get_db)):
    """Get a single note by ID."""
    note = crud.get_note(db, note_id)
    if not note:
        raise HTTPException(status_code=404, detail="Note not found")
    return note


@router.get("/{note_id}/full", response_model=schemas.NoteWithRelations)
def get_note_with_relations(note_id: UUID, db: Session = Depends(get_db)):
    """
    Get a note with all its relations.
    
    Returns:
    - The note itself
    - Explicit relations (graph edges)
    - Similar notes (via vector similarity)
    """
    note = crud.get_note(db, note_id)
    if not note:
        raise HTTPException(status_code=404, detail="Note not found")
    
    # Get explicit relations
    explicit_relations = crud.get_relations_for_note(db, note_id)
    
    # Get similar notes via embedding similarity
    similar_notes_raw = crud.find_similar_notes(db, note_id)
    similar_notes = [
        schemas.RelatedNote(id=n.id, title=n.title, similarity=sim)
        for n, sim in similar_notes_raw
    ]
    
    return schemas.NoteWithRelations(
        id=note.id,
        title=note.title,
        raw_text=note.raw_text,
        ai_text=note.ai_text,
        created_at=note.created_at,
        updated_at=note.updated_at,
        explicit_relations=explicit_relations,
        similar_notes=similar_notes,
    )


@router.patch("/{note_id}", response_model=schemas.NoteResponse)
def update_note(note_id: UUID, note_update: schemas.NoteUpdate, db: Session = Depends(get_db)):
    """
    Update a note's title.
    
    Note: raw_text is immutable and cannot be updated.
    """
    note = crud.update_note(db, note_id, note_update)
    if not note:
        raise HTTPException(status_code=404, detail="Note not found")
    return note


@router.delete("/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_note(note_id: UUID, db: Session = Depends(get_db)):
    """Delete a note and all its relations."""
    if not crud.delete_note(db, note_id):
        raise HTTPException(status_code=404, detail="Note not found")


@router.post("/{note_id}/expand", response_model=schemas.ExpandResponse)
async def expand_note(note_id: UUID, db: Session = Depends(get_db)):
    """
    Expand a note using AI.
    
    Uses the configured AI provider (Ollama by default) to generate an 
    expanded explanation of the note. The original raw_text is preserved; 
    only ai_text is updated.
    
    Uses fixed temperature and seed for reproducible outputs.
    """
    note = crud.get_note(db, note_id)
    if not note:
        raise HTTPException(status_code=404, detail="Note not found")
    
    ai = get_ai_provider()
    
    try:
        ai_text = await ai.expand_note(note.title, note.raw_text)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"AI expansion failed: {str(e)}"
        )
    
    updated_note = crud.update_note_ai_text(db, note_id, ai_text)
    
    return schemas.ExpandResponse(
        id=updated_note.id,
        ai_text=updated_note.ai_text,
        expanded_at=updated_note.updated_at,
    )


@router.post("/{note_id}/embed", status_code=status.HTTP_200_OK)
async def generate_embedding(note_id: UUID, db: Session = Depends(get_db)):
    """
    Generate and store embedding for a note.
    
    Uses the combined title + raw_text + ai_text (if available) for embedding.
    """
    note = crud.get_note(db, note_id)
    if not note:
        raise HTTPException(status_code=404, detail="Note not found")
    
    # Combine all text for embedding
    text_parts = [note.title, note.raw_text]
    if note.ai_text:
        text_parts.append(note.ai_text)
    combined_text = "\n\n".join(text_parts)
    
    ai = get_ai_provider()
    
    try:
        embedding = await ai.generate_embedding(combined_text)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Embedding generation failed: {str(e)}"
        )
    
    crud.update_note_embedding(db, note_id, embedding)
    
    return {"message": "Embedding generated successfully", "note_id": str(note_id)}


@router.get("/{note_id}/similar", response_model=list[schemas.RelatedNote])
def find_similar_notes(
    note_id: UUID,
    threshold: float = None,
    limit: int = None,
    db: Session = Depends(get_db)
):
    """
    Find notes similar to the given note via vector similarity.
    
    Args:
        threshold: Minimum similarity score (0-1). Defaults to config value.
        limit: Maximum number of results. Defaults to config value.
    """
    note = crud.get_note(db, note_id)
    if not note:
        raise HTTPException(status_code=404, detail="Note not found")
    
    if note.embedding is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Note has no embedding. Call /embed first."
        )
    
    similar = crud.find_similar_notes(db, note_id, threshold=threshold, limit=limit)
    
    return [
        schemas.RelatedNote(id=n.id, title=n.title, similarity=sim)
        for n, sim in similar
    ]


# --- Relation Endpoints ---

relations_router = APIRouter(prefix="/relations", tags=["relations"])


@relations_router.post("/", response_model=schemas.RelationResponse, status_code=status.HTTP_201_CREATED)
def create_relation(relation: schemas.RelationCreate, db: Session = Depends(get_db)):
    """
    Create an explicit relation between two notes.
    
    Relations are directional: from_note -> to_note.
    """
    db_relation = crud.create_relation(db, relation)
    if not db_relation:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="One or both notes not found, or relation already exists"
        )
    return db_relation


@relations_router.delete("/{relation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_relation(relation_id: UUID, db: Session = Depends(get_db)):
    """Delete a relation."""
    if not crud.delete_relation(db, relation_id):
        raise HTTPException(status_code=404, detail="Relation not found")
