import sqlite3
import os

CAMINHO_BANCO = os.path.join(os.path.dirname(__file__), "bisteca.db")
CAMINHO_SCHEMA = os.path.join(os.path.dirname(__file__), "schema.sql")
CAMINHO_ENV = os.path.join(os.path.dirname(__file__), "..", "..", ".env")


# Lê o arquivo .env (se existir) e guarda cada linha NOME=valor nas variáveis de ambiente
def carregar_env():
    if not os.path.exists(CAMINHO_ENV):
        return
    with open(CAMINHO_ENV, "r", encoding="utf-8-sig") as arquivo:
        for linha in arquivo:
            linha = linha.strip()
            if "=" in linha and not linha.startswith("#"):
                nome, valor = linha.split("=", 1)
                # setdefault: não troca uma variável que já existe no sistema
                os.environ.setdefault(nome.strip(), valor.strip())


carregar_env()


# Com a URL do Turso configurada, o banco usado é o da internet
def usando_turso():
    return bool(os.environ.get("TURSO_DATABASE_URL"))


def conectar():
    if usando_turso():
        import turso_serverless  # funciona do mesmo jeito que o sqlite3

        return turso_serverless.connect(
            os.environ["TURSO_DATABASE_URL"],
            auth_token=os.environ.get("TURSO_AUTH_TOKEN"),
        )
    return sqlite3.connect(CAMINHO_BANCO)


def inicializar_banco():
    conn = conectar()
    with open(CAMINHO_SCHEMA, "r", encoding="utf-8") as arquivo:
        script_sql = arquivo.read()

    cursor = conn.cursor()
    cursor.executescript(script_sql)

    # Bancos criados antes do preço não têm a coluna: acrescenta se faltar
    cursor.execute("PRAGMA table_info(pratos)")
    colunas = [coluna[1] for coluna in cursor.fetchall()]
    if "preco" not in colunas:
        cursor.execute("ALTER TABLE pratos ADD COLUMN preco REAL NOT NULL DEFAULT 0")

    conn.commit()
    conn.close()
