import sqlite3
import os

CAMINHO_BANCO = os.path.join(os.path.dirname(__file__), "bisteca.db")
CAMINHO_SCHEMA = os.path.join(os.path.dirname(__file__), "schema.sql")


def conectar():
    conn = sqlite3.connect(CAMINHO_BANCO)
    return conn


def inicializar_banco():
    conn = conectar()
    with open(CAMINHO_SCHEMA, "r", encoding="utf-8") as arquivo:
        script_sql = arquivo.read()

    cursor = conn.cursor()
    cursor.executescript(script_sql)

    # Bancos criados antes do preço não têm a coluna: acrescenta se faltar
    colunas = [coluna[1] for coluna in cursor.execute("PRAGMA table_info(pratos)")]
    if "preco" not in colunas:
        cursor.execute("ALTER TABLE pratos ADD COLUMN preco REAL NOT NULL DEFAULT 0")

    conn.commit()
    conn.close()
