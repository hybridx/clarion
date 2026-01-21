"""Database CRUD operations."""

from uuid import UUID
from typing import Optional
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from .models import Note, Relation
from .schemas import NoteCreate, NoteUpdate, RelationCreate
from .config import get_settings

settings = get_settings()


# --- Note Operations ---

def create_note(db: Session, note: NoteCreate) -> Note:
    """Create a new note."""
    db_note = Note(
        title=note.title,
        raw_text=note.raw_text,
    )
    db.add(db_note)
    db.commit()
    db.refresh(db_note)
    return db_note


def get_note(db: Session, note_id: UUID) -> Optional[Note]:
    """Get a note by ID."""
    return db.query(Note).filter(Note.id == note_id).first()


def get_notes(db: Session, skip: int = 0, limit: int = 100) -> list[Note]:
    """Get all notes with pagination."""
    return db.query(Note).order_by(Note.created_at.desc()).offset(skip).limit(limit).all()


def update_note(db: Session, note_id: UUID, note_update: NoteUpdate) -> Optional[Note]:
    """Update a note's title (raw_text is immutable)."""
    db_note = get_note(db, note_id)
    if not db_note:
        return None
    
    if note_update.title is not None:
        db_note.title = note_update.title
    
    db.commit()
    db.refresh(db_note)
    return db_note


def update_note_ai_text(db: Session, note_id: UUID, ai_text: str) -> Optional[Note]:
    """Update the AI-expanded text for a note."""
    db_note = get_note(db, note_id)
    if not db_note:
        return None
    
    db_note.ai_text = ai_text
    db.commit()
    db.refresh(db_note)
    return db_note


def update_note_embedding(db: Session, note_id: UUID, embedding: list[float]) -> Optional[Note]:
    """Update the embedding vector for a note."""
    db_note = get_note(db, note_id)
    if not db_note:
        return None
    
    db_note.embedding = embedding
    db.commit()
    db.refresh(db_note)
    return db_note


def delete_note(db: Session, note_id: UUID) -> bool:
    """Delete a note."""
    db_note = get_note(db, note_id)
    if not db_note:
        return False
    
    db.delete(db_note)
    db.commit()
    return True


def find_similar_notes(
    db: Session,
    note_id: UUID,
    threshold: float = None,
    limit: int = None
) -> list[tuple[Note, float]]:
    """
    Find notes similar to the given note using vector similarity.
    
    Returns list of (Note, similarity_score) tuples.
    """
    if threshold is None:
        threshold = settings.similarity_threshold
    if limit is None:
        limit = settings.max_related_notes
    
    note = get_note(db, note_id)
    if not note or note.embedding is None:
        return []
    
    # Use cosine similarity via pgvector
    # 1 - cosine_distance gives cosine similarity (higher is more similar)
    query = text("""
        SELECT id, title, 1 - (embedding <=> :embedding) as similarity
        FROM notes
        WHERE id != :note_id
          AND embedding IS NOT NULL
          AND 1 - (embedding <=> :embedding) >= :threshold
        ORDER BY similarity DESC
        LIMIT :limit
    """)
    
    # Convert numpy floats to Python floats for proper serialization
    embedding_list = [float(x) for x in note.embedding]
    
    result = db.execute(
        query,
        {
            "embedding": str(embedding_list),
            "note_id": str(note_id),
            "threshold": threshold,
            "limit": limit
        }
    )
    
    similar = []
    for row in result:
        similar_note = get_note(db, row.id)
        if similar_note:
            similar.append((similar_note, row.similarity))
    
    return similar


# --- Relation Operations ---

def create_relation(db: Session, relation: RelationCreate) -> Optional[Relation]:
    """Create a relation between two notes."""
    # Verify both notes exist
    from_note = get_note(db, relation.from_note_id)
    to_note = get_note(db, relation.to_note_id)
    
    if not from_note or not to_note:
        return None
    
    db_relation = Relation(
        from_note_id=relation.from_note_id,
        to_note_id=relation.to_note_id,
        relation_type=relation.relation_type,
    )
    db.add(db_relation)
    db.commit()
    db.refresh(db_relation)
    return db_relation


def get_relations_for_note(db: Session, note_id: UUID) -> list[Relation]:
    """Get all relations where the note is the source."""
    return db.query(Relation).filter(Relation.from_note_id == note_id).all()


def get_all_relations_for_note(db: Session, note_id: UUID) -> list[Relation]:
    """Get all relations involving a note (both directions)."""
    return db.query(Relation).filter(
        (Relation.from_note_id == note_id) | (Relation.to_note_id == note_id)
    ).all()


def delete_relation(db: Session, relation_id: UUID) -> bool:
    """Delete a relation."""
    relation = db.query(Relation).filter(Relation.id == relation_id).first()
    if not relation:
        return False
    
    db.delete(relation)
    db.commit()
    return True

