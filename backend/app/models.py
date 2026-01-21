"""SQLAlchemy ORM models."""

from datetime import datetime
from uuid import uuid4
from sqlalchemy import Column, String, Text, DateTime, ForeignKey, CheckConstraint, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from pgvector.sqlalchemy import Vector

from .database import Base


class Note(Base):
    """Note model storing original and AI-expanded content."""
    
    __tablename__ = "notes"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    title = Column(String(500), nullable=False)
    raw_text = Column(Text, nullable=False)
    ai_text = Column(Text, nullable=True)
    embedding = Column(Vector(768), nullable=True)  # nomic-embed-text: 768 dimensions
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships for graph edges
    outgoing_relations = relationship(
        "Relation",
        foreign_keys="Relation.from_note_id",
        back_populates="from_note",
        cascade="all, delete-orphan"
    )
    incoming_relations = relationship(
        "Relation",
        foreign_keys="Relation.to_note_id",
        back_populates="to_note",
        cascade="all, delete-orphan"
    )


class Relation(Base):
    """Explicit relationship between notes (graph edge)."""
    
    __tablename__ = "relations"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    from_note_id = Column(UUID(as_uuid=True), ForeignKey("notes.id", ondelete="CASCADE"), nullable=False)
    to_note_id = Column(UUID(as_uuid=True), ForeignKey("notes.id", ondelete="CASCADE"), nullable=False)
    relation_type = Column(String(100), nullable=False, default="related")
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    
    # Relationships
    from_note = relationship("Note", foreign_keys=[from_note_id], back_populates="outgoing_relations")
    to_note = relationship("Note", foreign_keys=[to_note_id], back_populates="incoming_relations")
    
    __table_args__ = (
        UniqueConstraint("from_note_id", "to_note_id", "relation_type", name="unique_relation"),
        CheckConstraint("from_note_id != to_note_id", name="no_self_relation"),
    )

