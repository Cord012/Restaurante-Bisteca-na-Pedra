"""Preenche o banco com dados de exemplo.

Como usar, na pasta do projeto:
    python -m src.database.dados_exemplo            (só preenche se o banco estiver vazio)
    python -m src.database.dados_exemplo --apagar   (apaga tudo e preenche de novo)
"""
import random
import sys
from datetime import timedelta

from src.database.conexao import conectar, inicializar_banco, usando_turso
from src.datas import hoje

# (nome, quantidade, unidade, quantidade mínima, dias até vencer)
INSUMOS = [
    ("Alcatra", 18, "kg", 10, 6), ("Picanha", 12, "kg", 6, 9), ("Costela bovina", 7, "kg", 8, 8),
    ("Linguiça toscana", 9, "kg", 5, 12), ("Frango (peito)", 15, "kg", 8, 3), ("Bacon", 0, "kg", 2, 15),
    ("Tomate", 3, "kg", 6, 2), ("Cebola", 0, "kg", 5, 20), ("Batata", 25, "kg", 10, 18),
    ("Alho", 2, "kg", 1, 40), ("Cheiro-verde", 4, "un", 3, 1), ("Limão", 8, "kg", 3, 10),
    ("Queijo coalho", 6, "kg", 3, 14), ("Queijo mussarela", 1, "kg", 4, 4), ("Leite", 10, "L", 6, 5),
    ("Manteiga", 4, "kg", 2, 30), ("Arroz branco", 30, "kg", 15, 240), ("Feijão carioca", 22, "kg", 12, 200),
    ("Óleo de soja", 2, "L", 6, 150), ("Sal grosso", 10, "kg", 3, 365), ("Molho de tomate", 6, "un", 8, 4),
    ("Carvão", 40, "kg", 20, None), ("Refrigerante lata", 0, "un", 24, 120),
    ("Água mineral", 60, "un", 30, 300), ("Suco de laranja (polpa)", 5, "kg", 6, 60),
]

# (nome do prato, preço, [(insumo, quantidade usada em um prato)])
PRATOS = [
    ("Bisteca na Pedra", 49.90, [("Alcatra", 0.4), ("Sal grosso", 0.01), ("Alho", 0.01), ("Manteiga", 0.02)]),
    ("Picanha na Pedra", 79.90, [("Picanha", 0.5), ("Sal grosso", 0.01), ("Alho", 0.01)]),
    ("Costela no Bafo", 64.90, [("Costela bovina", 0.6), ("Sal grosso", 0.01)]),
    ("Frango na Chapa", 38.90, [("Frango (peito)", 0.35), ("Limão", 0.05), ("Alho", 0.01)]),
    ("Linguiça Acebolada", 36.90, [("Linguiça toscana", 0.3), ("Cebola", 0.1)]),
    ("Feijão Tropeiro", 32.90, [("Feijão carioca", 0.2), ("Bacon", 0.08), ("Cebola", 0.05), ("Cheiro-verde", 0.5)]),
    ("Porção de Batata Frita", 24.90, [("Batata", 0.4), ("Óleo de soja", 0.1), ("Sal grosso", 0.005)]),
    ("Queijo Coalho na Brasa", 22.90, [("Queijo coalho", 0.2)]),
    ("Arroz Branco", 9.90, [("Arroz branco", 0.15)]),
    ("Suco de Laranja", 12.90, [("Suco de laranja (polpa)", 0.15)]),
    ("Refrigerante Lata", 7.90, [("Refrigerante lata", 1)]),
    ("Água Mineral", 5.00, [("Água mineral", 1)]),
]

# consumo médio de um dia comum, usado para inventar o histórico
CONSUMO_DIARIO = {
    "Alcatra": 3.5, "Picanha": 1.8, "Frango (peito)": 2.2, "Batata": 3.2,
    "Arroz branco": 2.1, "Feijão carioca": 1.6, "Tomate": 1.2, "Queijo mussarela": 0.8,
}
DIAS_DE_HISTORICO = 60


# Insere várias linhas com um comando só (bem mais rápido no banco da internet)
def inserir_varias(cursor, comando, linhas):
    marcas = "(" + ", ".join("?" * len(linhas[0])) + ")"
    valores = [valor for linha in linhas for valor in linha]
    cursor.execute(comando + " VALUES " + ", ".join([marcas] * len(linhas)), valores)


def preencher(apagar=False):
    inicializar_banco()
    conn = conectar()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM insumos")
    if cursor.fetchone()[0] and not apagar:
        conn.close()
        print("O banco já tem dados. Use --apagar para apagar tudo e preencher de novo.")
        return False

    # a ordem importa: primeiro o que aponta para outras tabelas
    for tabela in ("movimentacoes", "prato_ingredientes", "pratos", "insumos"):
        cursor.execute(f"DELETE FROM {tabela}")
    conn.commit()

    dia_zero = hoje()
    inserir_varias(
        cursor,
        "INSERT INTO insumos (nome, quantidade, unidade, quantidade_minima, validade)",
        [
            (nome, quantidade, unidade, minima,
             None if dias is None else (dia_zero + timedelta(days=dias)).isoformat())
            for nome, quantidade, unidade, minima, dias in INSUMOS
        ],
    )
    inserir_varias(cursor, "INSERT INTO pratos (nome, preco)", [(nome, preco) for nome, preco, _ in PRATOS])
    conn.commit()

    cursor.execute("SELECT nome, id FROM insumos")
    id_insumo = dict(cursor.fetchall())
    cursor.execute("SELECT nome, id FROM pratos")
    id_prato = dict(cursor.fetchall())

    inserir_varias(
        cursor,
        "INSERT INTO prato_ingredientes (prato_id, insumo_id, quantidade)",
        [
            (id_prato[prato], id_insumo[insumo], quantidade)
            for prato, _, ingredientes in PRATOS
            for insumo, quantidade in ingredientes
        ],
    )
    conn.commit()

    sorteio = random.Random(42)  # sempre sorteia os mesmos números
    movimentacoes = []
    for dias_atras in range(DIAS_DE_HISTORICO, 0, -1):
        data = dia_zero - timedelta(days=dias_atras)
        fim_de_semana = 1.4 if data.weekday() >= 4 else 1.0
        for insumo, media in CONSUMO_DIARIO.items():
            quantidade = round(media * fim_de_semana * sorteio.uniform(0.7, 1.3), 1)
            movimentacoes.append((id_insumo[insumo], "saida", quantidade, None, data.isoformat()))
            if dias_atras % 7 == 0:  # uma compra por semana
                movimentacoes.append((id_insumo[insumo], "entrada", round(media * 8), None, data.isoformat()))
    for insumo, quantidade, motivo, dias_atras in (
        ("Tomate", 1.5, "Vencimento", 2), ("Queijo mussarela", 0.5, "Descarte", 9), ("Tomate", 2, "Vencimento", 33),
    ):
        data = (dia_zero - timedelta(days=dias_atras)).isoformat()
        movimentacoes.append((id_insumo[insumo], "perda", quantidade, motivo, data))

    inserir_varias(
        cursor, "INSERT INTO movimentacoes (insumo_id, tipo, quantidade, motivo, data)", movimentacoes
    )
    conn.commit()
    conn.close()

    onde = "no Turso (internet)" if usando_turso() else "no banco local"
    print(f"Pronto {onde}: {len(INSUMOS)} insumos, {len(PRATOS)} pratos e {len(movimentacoes)} movimentações.")
    return True


if __name__ == "__main__":
    preencher(apagar="--apagar" in sys.argv)
