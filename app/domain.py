from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class NewDeadline:
    course: str
    title: str
    due: date


@dataclass(frozen=True)
class Deadline(NewDeadline):
    id: int
    submitted: bool
