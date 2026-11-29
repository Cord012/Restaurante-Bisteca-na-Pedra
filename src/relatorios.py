import math
from datetime import timedelta

from src.database.relatorios import consultar_dados_relatorio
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


# Quanto saiu (consumo) de cada insumo entre duas datas: (id, nome, unidade, total)
def somar_consumo(movimentos, inicio, fim):
    totais = {}
    for data, insumo_id, nome, unidade, tipo, _motivo, total, _vezes in movimentos:
        if tipo == "saida" and inicio.isoformat() <= data <= fim.isoformat():
            anterior = totais.get(insumo_id, (insumo_id, nome, unidade, 0))[3]
            totais[insumo_id] = (insumo_id, nome, unidade, anterior + total)
    return [totais[insumo_id] for insumo_id in sorted(totais)]


def montar_relatorio():
    fim = hoje()
    inicio_atual = fim.replace(day=1)
    fim_anterior = inicio_atual - timedelta(days=1)
    inicio_anterior = fim_anterior.replace(day=1)
    inicio_historico = fim - timedelta(days=DIAS_HISTORICO - 1)

    # busca de uma vez o período mais antigo que o relatório precisa
    movimentos, insumos = consultar_dados_relatorio(min(inicio_anterior, inicio_historico), fim)

    comparativo = montar_comparativo(
        somar_consumo(movimentos, inicio_anterior, fim_anterior),
        somar_consumo(movimentos, inicio_atual, fim),
    )
    consumo_recente = somar_consumo(movimentos, fim - timedelta(days=DIAS_MEDIA - 1), fim)

    historico = []
    perdas = []
    totais = {"entrada": 0, "saida": 0, "perda": 0}
    for data, _insumo_id, nome, unidade, tipo, motivo, total, vezes in movimentos:
        item = {"data": data, "nome": nome, "unidade": unidade, "quantidade": round(total, 2), "motivo": motivo}
        if data >= inicio_historico.isoformat():
            historico.append({**item, "tipo": tipo})
        if data >= inicio_atual.isoformat():
            totais[tipo] += vezes
        if tipo == "perda" and data >= inicio_anterior.isoformat():
            perdas.append(item)

    return {
        "periodo": {
            "anterior": inicio_anterior.isoformat(),
            "atual": inicio_atual.isoformat(),
            "hoje": fim.isoformat(),
        },
        "comparativo": comparativo,
        "reposicao": sugerir_compras(insumos, consumo_recente),
        "dias_media": DIAS_MEDIA,
        "dias_cobertura": DIAS_COBERTURA,
        "dias_historico": DIAS_HISTORICO,
        "historico": historico,
        "totais": totais,
        "perdas": perdas,
    }
