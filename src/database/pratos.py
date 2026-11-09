from src.database.conexao import conectar


def inserir_prato(nome):
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO pratos (nome) VALUES (?)", (nome,))
    conn.commit()
    novo_id = cursor.lastrowid
    conn.close()
    return novo_id


def consultar_pratos():
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT p.id, p.nome, COUNT(pi.id) "
        "FROM pratos p LEFT JOIN prato_ingredientes pi ON pi.prato_id = p.id "
        "GROUP BY p.id ORDER BY p.nome"
    )
    resultado = cursor.fetchall()
    conn.close()
    return resultado


def buscar_prato_por_id(prato_id):
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute("SELECT id, nome FROM pratos WHERE id = ?", (prato_id,))
    resultado = cursor.fetchone()
    conn.close()
    return resultado


def atualizar_prato(prato_id, nome):
    if buscar_prato_por_id(prato_id) is None:
        return False
    conn = conectar()
    conn.execute("UPDATE pratos SET nome = ? WHERE id = ?", (nome, prato_id))
    conn.commit()
    conn.close()
    return True


def deletar_prato(prato_id):
    if buscar_prato_por_id(prato_id) is None:
        return False
    conn = conectar()
    conn.execute("DELETE FROM prato_ingredientes WHERE prato_id = ?", (prato_id,))
    conn.execute("DELETE FROM pratos WHERE id = ?", (prato_id,))
    conn.commit()
    conn.close()
    return True


def consultar_ingredientes(prato_id):
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT pi.id, pi.insumo_id, i.nome, pi.quantidade, i.unidade "
        "FROM prato_ingredientes pi JOIN insumos i ON i.id = pi.insumo_id "
        "WHERE pi.prato_id = ? ORDER BY pi.id",
        (prato_id,)
    )
    resultado = cursor.fetchall()
    conn.close()
    return resultado


def inserir_ingrediente(prato_id, insumo_id, quantidade):
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute("SELECT 1 FROM insumos WHERE id = ?", (insumo_id,))
    if cursor.fetchone() is None:
        conn.close()
        return False
    cursor.execute(
        "INSERT INTO prato_ingredientes (prato_id, insumo_id, quantidade) VALUES (?, ?, ?)",
        (prato_id, insumo_id, quantidade)
    )
    conn.commit()
    conn.close()
    return True


def deletar_ingrediente(prato_id, ingrediente_id):
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute(
        "DELETE FROM prato_ingredientes WHERE id = ? AND prato_id = ?",
        (ingrediente_id, prato_id)
    )
    conn.commit()
    apagou = cursor.rowcount > 0
    conn.close()
    return apagou
