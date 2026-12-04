import os

from sqlalchemy import (
    URL, Boolean, Column, Date, Engine, Integer, MetaData, String, Table, create_engine,
)


def database_url() -> str | URL:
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


def build_engine() -> Engine:
    return create_engine(database_url(), pool_pre_ping=True)


metadata = MetaData()
deadlines = Table(
    "deadlines",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("course", String(160), nullable=False),
    Column("title", String(160), nullable=False),
    Column("due", Date, nullable=False),
    Column("submitted", Boolean, nullable=False, default=False),
)
