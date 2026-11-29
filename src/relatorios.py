import math
from datetime import timedelta

from src.database.insumos import consultar_insumos
from src.database.relatorios import consultar_consumo, consultar_historico, contar_movimentacoes
from src.datas import hoje

DIAS_MEDIA = 7       # quantos dias entram na média de consumo
DIAS_COBERTURA = 7   # para quantos dias a compra sugerida deve durar
DIAS_HISTORICO = 14  # quantos dias aparecem no histórico

# unidades que não dá para comprar pela metade
UNIDADES_INTEIRAS = {"un", "unidade", "unidades", "fardo", "maço", "pacote", "caixa"}


# Junta o consumo do mês anterior com o do mês atual e calcula a variação em %
def montar_comparativo(linhas_anterior, linhas_atual):
    itens = {}
    for periodo, linhas in (("anterior", linhas_anterior), ("atual", linhas_atual)):
        for insumo_id, nome, unidade, total in linhas:
            item = itens.setdefault(insumo_id, {"nome": nome, "unidade": unidade, "anterior": 0, "atual": 0})
            item[periodo] = round(total, 2)

    for item in itens.values():
        # sem consumo no mês anterior não dá para calcular porcentagem
        if item["anterior"] == 0:
            item["variacao"] = None
        else:
            item["variacao"] = round((item["atual"] - item["anterior"]) / item["anterior"] * 100)

    return sorted(itens.values(), key=lambda item: item["atual"], reverse=True)


# Arredonda a compra para cima: inteiro para unidades, uma casa decimal para peso e volume
def arredondar_compra(quantidade, unidade):
    quantidade = round(quantidade, 6)
    if unidade.strip().lower() in UNIDADES_INTEIRAS:
        return math.ceil(quantidade)
    return math.ceil(quantidade * 10) / 10


# Sugestão de compra = consumo previsto + quantidade mínima - o que já tem no estoque
def sugerir_compras(insumos, consumo_recente):
    total_por_insumo = {linha[0]: linha[3] for linha in consumo_recente}
    sugestoes = []
    for insumo_id, nome, quantidade, unidade, minima, _validade in insumos:
        media = total_por_insumo.get(insumo_id, 0) / DIAS_MEDIA
        necessario = media * DIAS_COBERTURA + minima - quantidade
        if necessario <= 0:
            continue
        sugestoes.append({
            "nome": nome,
            "unidade": unidade,
            "quantidade": quantidade,
            "quantidade_minima": minima,
            "media_diaria": round(media, 2),
            "sugestao": arredondar_compra(necessario, unidade),
        })
    return sorted(sugestoes, key=lambda item: item["nome"])


def montar_relatorio():
    fim = hoje()
    inicio_atual = fim.replace(day=1)
    fim_anterior = inicio_atual - timedelta(days=1)
    inicio_anterior = fim_anterior.replace(day=1)

    comparativo = montar_comparativo(
        consultar_consumo(inicio_anterior, fim_anterior),
        consultar_consumo(inicio_atual, fim),
    )
    consumo_recente = consultar_consumo(fim - timedelta(days=DIAS_MEDIA - 1), fim)

    historico = [
        {"data": data, "nome": nome, "unidade": unidade, "tipo": tipo,
         "quantidade": round(total, 2), "motivo": motivo}
        for data, nome, unidade, tipo, total, motivo
        in consultar_historico(fim - timedelta(days=DIAS_HISTORICO - 1), fim)
    ]

    totais = {"entrada": 0, "saida": 0, "perda": 0}
    totais.update(dict(contar_movimentacoes(inicio_atual, fim)))

    perdas = [
        {"data": data, "nome": nome, "unidade": unidade, "quantidade": round(total, 2), "motivo": motivo}
        for data, nome, unidade, tipo, total, motivo in consultar_historico(inicio_anterior, fim)
        if tipo == "perda"
    ]

    return {
        "periodo": {
            "anterior": inicio_anterior.isoformat(),
            "atual": inicio_atual.isoformat(),
            "hoje": fim.isoformat(),
        },
        "comparativo": comparativo,
        "reposicao": sugerir_compras(consultar_insumos(), consumo_recente),
        "dias_media": DIAS_MEDIA,
        "dias_cobertura": DIAS_COBERTURA,
        "dias_historico": DIAS_HISTORICO,
        "historico": historico,
        "totais": totais,
        "perdas": perdas,
    }
