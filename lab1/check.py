"""Проверка API на запущенном тестовом контейнере с отдельным томом."""

import json
import sys
from urllib.error import HTTPError
from urllib.request import Request, urlopen


def request(path, method="GET", body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = Request(sys.argv[1] + path, data=data, method=method,
                  headers={"Content-Type": "application/json"})
    try:
        with urlopen(req, timeout=5) as response:
            return response.status, json.load(response)
    except HTTPError as error:
        return error.code, json.load(error)


assert request("/health/live") == (200, {"status": "ok"})
assert request("/health/ready") == (200, {"status": "ready"})
task = {"course": "Контейнеризация", "title": "Собрать образ", "due": "2026-12-10"}
status, created = request("/deadlines", "POST", task)
assert status == 201 and created == dict(task, id=created["id"], submitted=False)
path = f"/deadlines/{created['id']}/submitted"
submitted = dict(created, submitted=True)
assert request(path, "PUT") == request(path, "PUT") == (200, submitted)
status, earlier = request("/deadlines", "POST", dict(task, due="2026-12-01"))
assert status == 201
status, rows = request("/deadlines")
assert status == 200 and submitted in rows
assert rows.index(earlier) < rows.index(submitted)
assert rows == sorted(rows, key=lambda row: (row["due"], row["id"]))
assert request("/deadlines/-1/submitted", "PUT")[0] == 404
assert request("/deadlines", "POST", dict(task, title=" "))[0] == 422
assert request("/deadlines", "POST", dict(task, due="2026-02-31"))[0] == 422
print(f"Проверки прошли, задание {created['id']} сдано")
