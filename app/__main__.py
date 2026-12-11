"""Команды контейнера для запуска API и создания таблиц."""

import argparse

import uvicorn

from .infrastructure.database import build_engine, metadata


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["serve", "migrate"])
    if parser.parse_args().command == "serve":
        uvicorn.run("app.main:app", host="0.0.0.0", port=8000)
    else:
        engine = build_engine()
        try:
            metadata.create_all(engine)
        finally:
            engine.dispose()


if __name__ == "__main__":
    main()
