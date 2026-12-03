"""Дедлайны по курсам. Ближайшие задания идут первыми."""

import os
from datetime import date
from typing import Annotated

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, StringConstraints
from sqlalchemy import Boolean, Column, Date, Integer, String, URL, create_engine, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, declarative_base


def database_url():
    if "DB_HOST" not in os.environ:
        return "sqlite:////data/deadlines.db"
    return URL.create(
        "postgresql+psycopg",
        host=os.environ["DB_HOST"],
        port=int(os.getenv("DB_PORT", "5432")),
        database=os.environ["DB_NAME"],
        username=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        query={"connect_timeout": "2"},
    )


engine = create_engine(database_url(), pool_pre_ping=True)
Base = declarative_base()
app = FastAPI(title="Сроки сдачи по курсам")
Label = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]


class Deadline(Base):
    __tablename__ = "deadlines"
    id = Column(Integer, primary_key=True)
    course = Column(String(160), nullable=False)
    title = Column(String(160), nullable=False)
    due = Column(Date, nullable=False)
    submitted = Column(Boolean, nullable=False, default=False)


class Assignment(BaseModel):
    course: Label
    title: Label
    due: date


class AssignmentView(Assignment):
    id: int
    submitted: bool


@app.get("/health/live")
def live():
    return {"status": "ok"}


@app.get("/health/ready")
def ready():
    try:
        with engine.connect() as conn:
            conn.execute(select(Deadline.id).limit(1))
    except SQLAlchemyError:
        raise HTTPException(503, "Таблица дедлайнов недоступна")
    return {"status": "ready"}


@app.get("/deadlines", response_model=list[AssignmentView])
def deadlines():
    with Session(engine) as session:
        return session.scalars(select(Deadline).order_by(Deadline.due, Deadline.id)).all()


@app.post("/deadlines", status_code=201, response_model=AssignmentView)
def add(assignment: Assignment):
    with Session(engine, expire_on_commit=False) as session:
        row = Deadline(**assignment.model_dump())
        session.add(row)
        session.commit()
        return row


@app.put("/deadlines/{deadline_id}/submitted", response_model=AssignmentView)
def submit(deadline_id: int):
    with Session(engine, expire_on_commit=False) as session:
        row = session.get(Deadline, deadline_id)
        if row is None:
            raise HTTPException(404, "Задание не найдено")
        row.submitted = True
        session.commit()
        return row
