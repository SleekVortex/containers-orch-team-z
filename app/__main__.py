"""Команды контейнера для запуска API и создания таблиц."""

import argparse

import uvicorn

from .main import Base, app, engine

parser = argparse.ArgumentParser()
parser.add_argument("command", choices=["serve", "migrate"])
command = parser.parse_args().command
if command == "migrate" or engine.dialect.name == "sqlite":
    Base.metadata.create_all(engine)
if command == "serve":
    uvicorn.run(app, host="0.0.0.0", port=8000)
