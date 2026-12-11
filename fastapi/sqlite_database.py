"""Cria o banco SQLite da API (fastapi/database.db) e faz a populacao inicial, usando apenas sqlite3.

Uso, de dentro da pasta fastapi/:

    python sqlite_database.py            # cria o que faltar e semeia os dados se o banco estiver vazio
    python sqlite_database.py --reset    # apaga o arquivo e recria tudo do zero

Os dados de exemplo ficam em sqlite_populate.py. Estes dois scripts sao o unico lugar do projeto que usa
SQL direto. A API consulta o banco exclusivamente via SQLModel (ver db.py e models/tables.py), sem SQL raw.
"""

import argparse
import os
import sqlite3
from pathlib import Path

from config import DATABASE_PATH
from sqlite_populate import populate, print_summary

# Valores aceitos pelo enum Intent em models/predict.py.
INTENTS = (
    "Technical issue",
    "Billing inquiry",
    "Cancellation request",
    "Product inquiry",
    "Refund request",
)

SCHEMA = f"""
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT    NOT NULL UNIQUE,
    password_hash TEXT    NOT NULL,
    role          TEXT    NOT NULL DEFAULT 'user' CHECK (role IN ('admin', 'user')),
    created_at    TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS predictions (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    owner_id      INTEGER NOT NULL REFERENCES users (id),
    text          TEXT    NOT NULL CHECK (length(text) BETWEEN 3 AND 2000),
    intent        TEXT    NOT NULL CHECK (intent IN ({", ".join(repr(i) for i in INTENTS)})),
    confidence    REAL    NOT NULL CHECK (confidence BETWEEN 0 AND 1),
    model_version TEXT    NOT NULL,
    created_at    TEXT    NOT NULL
);

CREATE INDEX IF NOT EXISTS ix_predictions_owner_id ON predictions (owner_id);
"""


def create_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA)


def build_database(path: Path, reset: bool = False) -> bool:
    """Cria o schema e semeia os dados em `path`. Devolve False se as predictions ja existiam."""
    if reset and path.exists():
        path.unlink()

    conn = sqlite3.connect(path)
    try:
        conn.execute("PRAGMA foreign_keys = ON")
        create_schema(conn)
        seeded = populate(conn)
        print(f"Banco: {path}")
        print_summary(conn)
    finally:
        conn.close()

    try:
        os.chmod(path, 0o600)  # o arquivo guarda hashes de senha: so o dono le/escreve
    except OSError:
        pass  # em alguns sistemas de arquivos (ex.: Windows) o chmod nao se aplica
    return seeded


def main() -> None:
    parser = argparse.ArgumentParser(description="Cria e popula o banco SQLite da API.")
    parser.add_argument("--reset", action="store_true", help="apaga o banco existente antes de recriar")
    args = parser.parse_args()

    if not build_database(DATABASE_PATH, reset=args.reset):
        print("Predictions ja existiam; seed de predictions ignorado (use --reset para recriar).")


if __name__ == "__main__":
    main()
