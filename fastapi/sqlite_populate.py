"""Popula o banco SQLite da API (fastapi/database.db) com usuarios e predictions de exemplo.

Uso, de dentro da pasta fastapi/:

    python sqlite_populate.py

O schema e criado por sqlite_database.py (que tambem chama este modulo). Rodar este script sozinho garante
o schema (CREATE TABLE IF NOT EXISTS) e insere apenas o que ainda nao existe: e seguro executar mais de uma vez.
"""

import sqlite3
from datetime import datetime, timedelta, timezone

from config import DATABASE_PATH

# Hashes bcrypt (senha em claro nunca e armazenada).
# admin    -> "Infnet@2025"
# analista -> "Analista@2025"
SEED_USERS = (
    ("admin", "$2b$12$amXiNVuFpoj.05sIx9E.BeoPI.xU.osMtVU.1/NvfJRngJ5EreFMm", "admin"),
    ("analista", "$2b$12$R4xiCxmxZliY9LFV5kpVfOamNsI/sPe1dimuUi2.yO5J1E1oJXkly", "user"),
    ("agent", "$2b$12$R4xiCxmxZliY9LFV5kpVfOamNsI/sPe1dimuUi2.yO5J1E1oJXkly", "user"),
)

# (username do dono, texto, intencao, confianca, horas atras). Dados de exemplo, nao saida de modelo.
# admin fica com as predictions 1 e 2; analista com as 3, 4 e 5 (os testes de BOLA dependem disso).
SEED_PREDICTIONS = (
    ("admin", "My laptop stopped charging after the last update.", "Technical issue", 0.91, 30),
    ("admin", "I was charged twice for the same subscription this month.", "Billing inquiry", 0.88, 26),
    ("analista", "Please cancel my account effective immediately.", "Cancellation request", 0.95, 12),
    ("analista", "I want my money back, the product arrived damaged.", "Refund request", 0.84, 6),
    ("analista", "Does the premium plan include offline mode?", "Product inquiry", 0.79, 1),
)

SEED_MODEL_VERSION = "seed-fixture"
# Mesmo formato que o SQLAlchemy/SQLModel usa ao ler e gravar datetime no SQLite (UTC, sem fuso).
DATETIME_FORMAT = "%Y-%m-%d %H:%M:%S.%f"


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def seed_users(conn: sqlite3.Connection) -> None:
    now = utc_now().strftime(DATETIME_FORMAT)
    conn.executemany(
        "INSERT OR IGNORE INTO users (username, password_hash, role, created_at) VALUES (?, ?, ?, ?)",
        [(username, password_hash, role, now) for username, password_hash, role in SEED_USERS],
    )


def seed_predictions(conn: sqlite3.Connection) -> bool:
    """Insere as predictions de exemplo apenas se a tabela estiver vazia (evita duplicar a cada execucao)."""
    if conn.execute("SELECT COUNT(*) FROM predictions").fetchone()[0] > 0:
        return False

    owner_ids = dict(conn.execute("SELECT username, id FROM users").fetchall())
    now = utc_now()
    rows = [
        (
            owner_ids[username],
            text,
            intent,
            confidence,
            SEED_MODEL_VERSION,
            (now - timedelta(hours=hours_ago)).strftime(DATETIME_FORMAT),
        )
        for username, text, intent, confidence, hours_ago in SEED_PREDICTIONS
    ]
    conn.executemany(
        "INSERT INTO predictions (owner_id, text, intent, confidence, model_version, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        rows,
    )
    return True


def populate(conn: sqlite3.Connection) -> bool:
    """Semeia usuarios e predictions em uma unica transacao. Devolve False se as predictions ja existiam."""
    with conn:
        seed_users(conn)
        return seed_predictions(conn)


def print_summary(conn: sqlite3.Connection) -> None:
    rows = conn.execute(
        "SELECT u.id, u.username, u.role, COUNT(p.id) "
        "FROM users u LEFT JOIN predictions p ON p.owner_id = u.id "
        "GROUP BY u.id ORDER BY u.id"
    ).fetchall()
    for user_id, username, role, total in rows:
        print(f"  usuario #{user_id} {username!r} ({role}): {total} prediction(s)")


def main() -> None:
    from sqlite_database import create_schema  # import tardio: sqlite_database tambem importa este modulo

    conn = sqlite3.connect(DATABASE_PATH)
    try:
        conn.execute("PRAGMA foreign_keys = ON")
        create_schema(conn)
        seeded = populate(conn)
        print(f"Banco: {DATABASE_PATH}")
        print_summary(conn)
        if not seeded:
            print("Predictions ja existiam; nada foi duplicado.")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
