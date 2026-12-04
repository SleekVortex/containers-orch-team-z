from collections.abc import Callable
from datetime import date
from typing import Annotated

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, StringConstraints

from .application import DeadlineNotFound, DeadlineTracker
from .domain import Deadline

Label = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]


class Assignment(BaseModel):
    course: Label
    title: Label
    due: date


class AssignmentView(Assignment):
    id: int
    submitted: bool


def create_router(tracker: DeadlineTracker, is_ready: Callable[[], bool]) -> APIRouter:
    router = APIRouter()

    @router.get("/health/live")
    def live():
        return {"status": "ok"}

    @router.get("/health/ready")
    def ready():
        if not is_ready():
            raise HTTPException(503, "Таблица дедлайнов недоступна")
        return {"status": "ready"}

    @router.get("/deadlines", response_model=list[AssignmentView])
    def deadlines() -> list[Deadline]:
        return tracker.deadlines()

    @router.post("/deadlines", status_code=201, response_model=AssignmentView)
    def add(assignment: Assignment) -> Deadline:
        return tracker.add(assignment.course, assignment.title, assignment.due)

    @router.put("/deadlines/{deadline_id}/submitted", response_model=AssignmentView)
    def submit(deadline_id: int) -> Deadline:
        try:
            return tracker.submit(deadline_id)
        except DeadlineNotFound as error:
            raise HTTPException(404, "Задание не найдено") from error

    return router
