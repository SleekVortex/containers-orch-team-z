"""Сервис заметок: хранит заметки в базе, адрес базы берется из DATABASE_URL."""
import os
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from sqlalchemy import Column, DateTime, Integer, String, create_engine, select, text
from sqlalchemy.orm import Session, declarative_base

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:////data/notes.db")

engine = create_engine(DATABASE_URL)
Base = declarative_base()


class Note(Base):
    __tablename__ = "notes"
    id = Column(Integer, primary_key=True)
    text = Column(String(1000), nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class NoteIn(BaseModel):
    text: str


@asynccontextmanager
async def lifespan(app):
    Base.metadata.create_all(engine)
    yield


app = FastAPI(title="notes", lifespan=lifespan)


@app.get("/health")
def health():
    with engine.connect() as conn:
        conn.execute(text("select 1"))
    return {"status": "ok"}


@app.get("/notes")
def list_notes():
    with Session(engine) as s:
        notes = s.scalars(select(Note).order_by(Note.id)).all()
        return [{"id": n.id, "text": n.text, "created_at": n.created_at} for n in notes]


@app.post("/notes", status_code=201)
def add_note(note: NoteIn):
    if not note.text.strip():
        raise HTTPException(400, "пустая заметка")
    with Session(engine) as s:
        n = Note(text=note.text)
        s.add(n)
        s.commit()
        return {"id": n.id, "text": n.text}
