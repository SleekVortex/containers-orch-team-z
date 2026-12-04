import unittest
from datetime import date
from unittest.mock import create_autospec

from app.application import DeadlineNotFound, DeadlineRepository, DeadlineTracker
from app.domain import Deadline, NewDeadline


class TrackerTest(unittest.TestCase):
    def setUp(self):
        self.repository = create_autospec(DeadlineRepository, instance=True, spec_set=True)
        self.tracker = DeadlineTracker(self.repository)

    def test_add_passes_assignment_to_repository(self):
        due = date(2026, 12, 10)
        saved = Deadline("Базы данных", "Отчет", due, id=1, submitted=False)
        self.repository.add.return_value = saved

        self.assertEqual(self.tracker.add(saved.course, saved.title, due), saved)
        self.repository.add.assert_called_once_with(NewDeadline(saved.course, saved.title, due))

    def test_submit_unknown_deadline(self):
        self.repository.mark_submitted.return_value = None
        with self.assertRaises(DeadlineNotFound):
            self.tracker.submit(42)
        self.repository.mark_submitted.assert_called_once_with(42)
