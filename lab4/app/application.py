from datetime import date
from typing import Protocol

from .domain import Deadline, NewDeadline


class DeadlineRepository(Protocol):
    def list_by_due(self) -> list[Deadline]: ...
    def add(self, deadline: NewDeadline) -> Deadline: ...
    def mark_submitted(self, deadline_id: int) -> Deadline | None: ...


class DeadlineNotFound(Exception):
    pass


class DeadlineTracker:
    def __init__(self, repository: DeadlineRepository):
        self.repository = repository

    def deadlines(self) -> list[Deadline]:
        return self.repository.list_by_due()

    def add(self, course: str, title: str, due: date) -> Deadline:
        return self.repository.add(NewDeadline(course, title, due))

    def submit(self, deadline_id: int) -> Deadline:
        deadline = self.repository.mark_submitted(deadline_id)
        if deadline is None:
            raise DeadlineNotFound(deadline_id)
        return deadline
