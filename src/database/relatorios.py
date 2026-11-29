from src.database.conexao import conectar


# Quanto saiu (consumo) de cada insumo entre duas datas
def consultar_consumo(inicio, fim):
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT i.id, i.nome, i.unidade, SUM(m.quantidade) "
        "FROM movimentacoes m JOIN insumos i ON i.id = m.insumo_id "
        "WHERE m.tipo = 'saida' AND m.data BETWEEN ? AND ? "
        "GROUP BY i.id, i.nome, i.unidade",
        (inicio.isoformat(), fim.isoformat())
    )
    resultado = cursor.fetchall()
    conn.close()
    return resultado


# Movimentações somadas por dia, insumo e tipo (as mais novas primeiro)
def consultar_historico(inicio, fim):
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT m.data, i.nome, i.unidade, m.tipo, SUM(m.quantidade), m.motivo "
        "FROM movimentacoes m JOIN insumos i ON i.id = m.insumo_id "
        "WHERE m.data BETWEEN ? AND ? "
        "GROUP BY m.data, i.id, i.nome, i.unidade, m.tipo, m.motivo "
        "ORDER BY m.data DESC, i.nome",
        (inicio.isoformat(), fim.isoformat())
    )
    resultado = cursor.fetchall()
    conn.close()
    return resultado


# Quantas movimentações de cada tipo aconteceram entre duas datas
def contar_movimentacoes(inicio, fim):
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT tipo, COUNT(*) FROM movimentacoes WHERE data BETWEEN ? AND ? GROUP BY tipo",
        (inicio.isoformat(), fim.isoformat())
    )
    resultado = cursor.fetchall()
    conn.close()
    return resultado
