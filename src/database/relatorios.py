from src.database.conexao import conectar


# Busca tudo que o relatório precisa usando uma conexão só
# (no banco da internet, abrir várias conexões deixa a tela lenta)
def consultar_dados_relatorio(inicio, fim):
    conn = conectar()
    cursor = conn.cursor()

    # movimentações somadas por dia, insumo, tipo e motivo (as mais novas primeiro)
    cursor.execute(
        "SELECT m.data, i.id, i.nome, i.unidade, m.tipo, m.motivo, SUM(m.quantidade), COUNT(*) "
        "FROM movimentacoes m JOIN insumos i ON i.id = m.insumo_id "
        "WHERE m.data BETWEEN ? AND ? "
        "GROUP BY m.data, i.id, i.nome, i.unidade, m.tipo, m.motivo "
        "ORDER BY m.data DESC, i.nome",
        (inicio.isoformat(), fim.isoformat())
    )
    movimentos = cursor.fetchall()

    cursor.execute("SELECT * FROM insumos")
    insumos = cursor.fetchall()

    conn.close()
    return movimentos, insumos
