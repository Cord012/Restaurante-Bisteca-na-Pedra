from datetime import date

from flask import Flask, jsonify, request, send_from_directory

from src.datas import hoje
from src.insumos import Insumo
from src.login import configurar_login
from src.relatorios import ler_mes, montar_relatorio
from src.database.conexao import inicializar_banco
from src.database.insumos import (
    buscar_insumo_por_id,
    inserir_insumo,
    consultar_insumos,
    atualizar_insumo,
    deletar_insumo,
    contar_insumos,
    consultar_insumos_em_falta,
    consultar_insumos_estoque_baixo,
    consultar_insumos_a_vencer,
)

from src.database.movimentacoes import registrar_entrada, registrar_saida
from src.database.pratos import (
    inserir_prato,
    consultar_pratos,
    buscar_prato_por_id,
    atualizar_prato,
    deletar_prato,
    consultar_ingredientes,
    inserir_ingrediente,
    deletar_ingrediente,
    existe_prato_com_nome,
    existe_ingrediente,
    atualizar_ingrediente,
)

app = Flask(__name__)
configurar_login(app)

@app.route("/")
def pagina_inicial():
    return send_from_directory(".", "index.html")

@app.route("/css/<path:nome_arquivo>")
def arquivo_css(nome_arquivo):
    return send_from_directory("css", nome_arquivo)

@app.route("/img/<path:nome_arquivo>")
def arquivo_imagem(nome_arquivo):
    return send_from_directory("img", nome_arquivo)

@app.route("/js/<path:nome_arquivo>")
def arquivo_js(nome_arquivo):
    return send_from_directory("js", nome_arquivo)

@app.route("/pages/<path:nome_arquivo>")
def arquivo_pagina(nome_arquivo):
    return send_from_directory("pages", nome_arquivo)

def linha_para_dict(linha):
    return {
        "id": linha[0],
        "nome": linha[1],
        "quantidade": linha[2],
        "unidade": linha[3],
        "quantidade_minima": linha[4],
        "validade": linha[5],
    }

@app.route("/api/insumos", methods=["GET"])
def listar_insumos():
    linhas = consultar_insumos()
    return jsonify([linha_para_dict(linha) for linha in linhas])

@app.route("/api/resumo", methods=["GET"])
def resumo():
    # cada consulta é feita uma vez só (no banco da internet, cada uma leva um tempo)
    em_falta = consultar_insumos_em_falta()
    estoque_baixo = consultar_insumos_estoque_baixo()

    vencimentos = []
    for linha in consultar_insumos_a_vencer():
        item = linha_para_dict(linha)
        validade = date.fromisoformat(item["validade"])
        item["dias"] = (validade - hoje()).days
        vencimentos.append(item)

    atencao = []

    for linha in em_falta:
        item = linha_para_dict(linha)
        item["situacao"] = "em_falta"
        atencao.append(item)

    for linha in estoque_baixo:
        item = linha_para_dict(linha)
        item["situacao"] = "estoque_baixo"
        atencao.append(item)

    return jsonify({
        "total": contar_insumos(),
        "em_falta": len(em_falta),
        "a_vencer": len(vencimentos),
        "vencimentos": vencimentos,
        "estoque_baixo": len(estoque_baixo),
        "atencao": atencao,
    })

# Consumo, comparação entre meses, sugestão de compra, histórico e perdas
@app.route("/api/relatorios", methods=["GET"])
def relatorios():
    texto = request.args.get("mes")  # AAAA-MM; sem ele, mostra o mês atual
    if not texto:
        return jsonify(montar_relatorio())
    mes = ler_mes(texto)
    if mes is None:
        return jsonify({"erro": "Mês inválido."}), 400
    return jsonify(montar_relatorio(mes))

def ler_nome(dados):
    nome = (dados.get("nome") or "").strip()
    return nome or None

# Confere os campos do insumo e devolve a mensagem de erro, ou None se estiver tudo certo
def validar_insumo(dados):
    if ler_nome(dados) is None:
        return "Informe o nome do insumo."

    if not (dados.get("unidade") or "").strip():
        return "Informe a unidade do insumo."

    try:
        quantidade = float(dados["quantidade"])
    except (KeyError, TypeError, ValueError):
        return "Informe uma quantidade válida."
    if quantidade < 0:
        return "A quantidade não pode ser negativa."

    try:
        minima = float(dados.get("quantidade_minima") or 0)
    except (TypeError, ValueError):
        return "Informe uma quantidade mínima válida."
    if minima < 0:
        return "A quantidade mínima não pode ser negativa."

    validade = dados.get("validade")
    if validade:
        try:
            date.fromisoformat(validade)
        except (TypeError, ValueError):
            return "Validade inválida. Use o formato AAAA-MM-DD."

    return None

@app.route("/api/insumos", methods=["POST"])
def criar_insumo():
    dados = request.get_json() or {}
    erro = validar_insumo(dados)
    if erro:
        return jsonify({"erro": erro}), 400
    novo = Insumo(
        None,
        dados["nome"],
        dados["quantidade"],
        dados["unidade"],
        dados.get("quantidade_minima", 0),
        dados.get("validade"),
    )
    inserir_insumo(novo)
    return jsonify({"mensagem": "Insumo cadastrado com sucesso."}), 201

@app.route("/api/insumos/<int:insumo_id>", methods=["PUT"])
def editar_insumo(insumo_id):
    dados = request.get_json() or {}
    erro = validar_insumo(dados)
    if erro:
        return jsonify({"erro": erro}), 400
    editado = Insumo(
        insumo_id,
        dados["nome"],
        dados["quantidade"],
        dados["unidade"],
        dados.get("quantidade_minima", 0),
        dados.get("validade"),
    )
    if not atualizar_insumo(editado):
        return jsonify({"erro": "Insumo não encontrado."}), 404
    return jsonify({"mensagem": "Insumo atualizado com sucesso."})

@app.route("/api/insumos/<int:insumo_id>", methods=["DELETE"])
def remover_insumo(insumo_id):
    if not deletar_insumo(insumo_id):
        return jsonify({"erro": "Insumo não encontrado."}), 404
    return jsonify({"mensagem": "Insumo removido com sucesso."})

def ler_quantidade(dados):
    # devolve a quantidade se for um número maior que zero, senão None
    try:
        quantidade = float(dados["quantidade"])
    except (TypeError, KeyError, ValueError):
        return None
    return quantidade if quantidade > 0 else None

@app.route("/api/insumos/<int:insumo_id>/entrada", methods=["POST"])
def entrada_insumo(insumo_id):
    quantidade = ler_quantidade(request.get_json() or {})
    if quantidade is None:
        return jsonify({"erro": "Informe uma quantidade maior que zero."}), 400

    if registrar_entrada(insumo_id, quantidade) == "nao_encontrado":
        return jsonify({"erro": "Insumo não encontrado."}), 404
    return jsonify({"mensagem": "Entrada registrada com sucesso."}), 201

@app.route("/api/insumos/<int:insumo_id>/saida", methods=["POST"])
def saida_insumo(insumo_id):
    quantidade = ler_quantidade(request.get_json() or {})
    if quantidade is None:
        return jsonify({"erro": "Informe uma quantidade maior que zero."}), 400

    resultado = registrar_saida(insumo_id, quantidade)
    return responder_baixa(insumo_id, resultado, "Saída registrada com sucesso.")

# Registra o que foi jogado fora, separado do consumo normal
@app.route("/api/insumos/<int:insumo_id>/perda", methods=["POST"])
def perda_insumo(insumo_id):
    dados = request.get_json() or {}
    quantidade = ler_quantidade(dados)
    if quantidade is None:
        return jsonify({"erro": "Informe uma quantidade maior que zero."}), 400

    motivo = str(dados.get("motivo") or "").strip()
    if not motivo:
        return jsonify({"erro": "Informe o motivo da perda."}), 400

    resultado = registrar_saida(insumo_id, quantidade, tipo="perda", motivo=motivo)
    return responder_baixa(insumo_id, resultado, "Perda registrada com sucesso.")

# Monta a resposta de uma saída ou perda, com aviso se o estoque ficou baixo
def responder_baixa(insumo_id, resultado, mensagem):
    if resultado == "nao_encontrado":
        return jsonify({"erro": "Insumo não encontrado."}), 404

    insumo = linha_para_dict(buscar_insumo_por_id(insumo_id))
    sobrou = f"{insumo['quantidade']:g} {insumo['unidade']}"
    if resultado == "estoque_insuficiente":
        return jsonify({"erro": f"Estoque insuficiente: só há {sobrou}."}), 409

    resposta = {"mensagem": mensagem}
    if insumo["quantidade"] <= 0:
        resposta["aviso"] = f"Atenção: {insumo['nome']} acabou."
    elif insumo["quantidade"] <= insumo["quantidade_minima"]:
        resposta["aviso"] = f"Atenção: {insumo['nome']} está com estoque baixo ({sobrou})."
    return jsonify(resposta), 201

def ingrediente_para_dict(linha):
    return {
        "id": linha[0],
        "insumo_id": linha[1],
        "nome": linha[2],
        "quantidade": linha[3],
        "unidade": linha[4],
    }

# Devolve o preço com 2 casas (0 se não vier), ou None se for inválido ou negativo
def ler_preco(dados):
    try:
        preco = float(dados.get("preco") or 0)
    except (TypeError, ValueError):
        return None
    return round(preco, 2) if preco >= 0 else None

# Lista todos os pratos com o preço e o total de ingredientes de cada um
@app.route("/api/pratos", methods=["GET"])
def listar_pratos():
    return jsonify([
        {"id": linha[0], "nome": linha[1], "total_ingredientes": linha[2], "preco": linha[3]}
        for linha in consultar_pratos()
    ])

# Cadastra um prato novo e devolve o id dele
@app.route("/api/pratos", methods=["POST"])
def criar_prato():
    dados = request.get_json() or {}
    nome = ler_nome(dados)
    if nome is None:
        return jsonify({"erro": "Informe o nome do prato."}), 400
    preco = ler_preco(dados)
    if preco is None:
        return jsonify({"erro": "Informe um preço válido (0 ou mais)."}), 400
    if existe_prato_com_nome(nome):
        return jsonify({"erro": "Já existe um prato com esse nome."}), 409
    novo_id = inserir_prato(nome, preco)
    return jsonify({"mensagem": "Prato cadastrado com sucesso.", "id": novo_id}), 201

# Mostra um prato com a lista de ingredientes dele
@app.route("/api/pratos/<int:prato_id>", methods=["GET"])
def detalhar_prato(prato_id):
    prato = buscar_prato_por_id(prato_id)
    if prato is None:
        return jsonify({"erro": "Prato não encontrado."}), 404
    ingredientes = [ingrediente_para_dict(l) for l in consultar_ingredientes(prato_id)]
    return jsonify({"id": prato[0], "nome": prato[1], "preco": prato[2], "ingredientes": ingredientes})

# Edita o nome e o preço de um prato
@app.route("/api/pratos/<int:prato_id>", methods=["PUT"])
def editar_prato(prato_id):
    dados = request.get_json() or {}
    nome = ler_nome(dados)
    if nome is None:
        return jsonify({"erro": "Informe o nome do prato."}), 400
    preco = ler_preco(dados)
    if preco is None:
        return jsonify({"erro": "Informe um preço válido (0 ou mais)."}), 400
    if existe_prato_com_nome(nome, prato_id):
        return jsonify({"erro": "Já existe um prato com esse nome."}), 409
    if not atualizar_prato(prato_id, nome, preco):
        return jsonify({"erro": "Prato não encontrado."}), 404
    return jsonify({"mensagem": "Prato atualizado com sucesso."})

# Remove um prato e os ingredientes dele
@app.route("/api/pratos/<int:prato_id>", methods=["DELETE"])
def remover_prato(prato_id):
    if not deletar_prato(prato_id):
        return jsonify({"erro": "Prato não encontrado."}), 404
    return jsonify({"mensagem": "Prato removido com sucesso."})

# Adiciona um insumo e a quantidade dele como ingrediente do prato
@app.route("/api/pratos/<int:prato_id>/ingredientes", methods=["POST"])
def adicionar_ingrediente(prato_id):
    if buscar_prato_por_id(prato_id) is None:
        return jsonify({"erro": "Prato não encontrado."}), 404
    dados = request.get_json() or {}
    quantidade = ler_quantidade(dados)
    if quantidade is None:
        return jsonify({"erro": "Informe uma quantidade maior que zero."}), 400
    insumo_id = dados.get("insumo_id")
    if existe_ingrediente(prato_id, insumo_id):
        return jsonify({"erro": "Esse insumo já está no prato."}), 409
    if not inserir_ingrediente(prato_id, dados.get("insumo_id"), quantidade):
        return jsonify({"erro": "Insumo não encontrado."}), 404
    return jsonify({"mensagem": "Ingrediente adicionado com sucesso."}), 201

# Edita a quantidade de um ingrediente do prato
@app.route("/api/pratos/<int:prato_id>/ingredientes/<int:ingrediente_id>", methods=["PUT"])
def editar_ingrediente(prato_id, ingrediente_id):
    quantidade = ler_quantidade(request.get_json() or {})
    if quantidade is None:
        return jsonify({"erro": "Informe uma quantidade maior que zero."}), 400
    if not atualizar_ingrediente(prato_id, ingrediente_id, quantidade):
        return jsonify({"erro": "Ingrediente não encontrado."}), 404
    return jsonify({"mensagem": "Ingrediente atualizado com sucesso."})

# Remove um ingrediente do prato
@app.route("/api/pratos/<int:prato_id>/ingredientes/<int:ingrediente_id>", methods=["DELETE"])
def remover_ingrediente(prato_id, ingrediente_id):
    if not deletar_ingrediente(prato_id, ingrediente_id):
        return jsonify({"erro": "Ingrediente não encontrado."}), 404
    return jsonify({"mensagem": "Ingrediente removido com sucesso."})

if __name__ == "__main__":
    inicializar_banco()
    app.run(debug=True)