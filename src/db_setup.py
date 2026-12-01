"""
Executa o script sql/01_create_tables.sql no banco PostgreSQL (Neon)
e verifica se todas as tabelas do Modelo Estrela foram criadas.
"""

import os
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")


def get_engine():
    database_url = os.getenv("DATABASE_URL", "").strip()
    if not database_url:
        raise ValueError("Variável DATABASE_URL não encontrada no arquivo .env.")
    if database_url.startswith("postgres://"):
        database_url = database_url.replace("postgres://", "postgresql://", 1)
    return create_engine(database_url)


def criar_tabelas():
    sql_path = PROJECT_ROOT / "sql" / "01_create_tables.sql"
    sql_script = sql_path.read_text(encoding="utf-8")

    engine = get_engine()
    # engine.begin() abre uma transação e faz COMMIT automaticamente se tudo der certo
    with engine.begin() as conn:
        conn.execute(text(sql_script))

    # Confirma no catálogo do PostgreSQL quais tabelas existem no schema 'public'
    with engine.connect() as conn:
        result = conn.execute(
            text(
                """
                SELECT table_name
                FROM information_schema.tables
                WHERE table_schema = 'public'
                  AND table_type = 'BASE TABLE'
                ORDER BY table_name;
                """
            )
        )
        tabelas = [row[0] for row in result]

    print(f"[OK] {len(tabelas)} tabelas prontas no PostgreSQL (Neon):")
    for t in tabelas:
        print(f"   - {t}")


if __name__ == "__main__":
    criar_tabelas()
