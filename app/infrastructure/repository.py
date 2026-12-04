from dataclasses import asdict

from sqlalchemy import Engine, insert, select, update
from sqlalchemy.exc import SQLAlchemyError

from ..domain import Deadline, NewDeadline
from .database import deadlines


class SqlDeadlineRepository:
    def __init__(self, engine: Engine):
        self.engine = engine

    def list_by_due(self) -> list[Deadline]:
        query = select(deadlines).order_by(deadlines.c.due, deadlines.c.id)
        with self.engine.connect() as conn:
            return [Deadline(**row) for row in conn.execute(query).mappings()]

    def add(self, deadline: NewDeadline) -> Deadline:
        query = insert(deadlines).values(**asdict(deadline)).returning(deadlines)
        with self.engine.begin() as conn:
            return Deadline(**conn.execute(query).mappings().one())

    def mark_submitted(self, deadline_id: int) -> Deadline | None:
        query = (
            update(deadlines)
            .where(deadlines.c.id == deadline_id)
            .values(submitted=True)
            .returning(deadlines)
        )
        with self.engine.begin() as conn:
            row = conn.execute(query).mappings().one_or_none()
            return Deadline(**row) if row is not None else None

    def is_ready(self) -> bool:
        query = select(deadlines.c.id).limit(1)
        try:
            with self.engine.connect() as conn:
                conn.execute(query)
        except SQLAlchemyError:
            return False
        return True
