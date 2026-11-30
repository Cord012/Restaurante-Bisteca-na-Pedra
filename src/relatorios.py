import math
from datetime import date, timedelta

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


# Transforma "AAAA-MM" no primeiro dia do mês (None se for inválido ou um mês que ainda não chegou)
def ler_mes(texto):
    try:
        dia = date.fromisoformat(f"{texto}-01")
    except ValueError:
        return None
    return dia if dia <= hoje() else None


# mes é o primeiro dia do mês escolhido na tela (sem ele, usa o mês atual)
def montar_relatorio(mes=None):
    data_de_hoje = hoje()
    mes_atual = data_de_hoje.replace(day=1)
    inicio_mes = mes or mes_atual
    # último dia do mês escolhido (no mês atual, vai só até hoje)
    proximo_mes = (inicio_mes + timedelta(days=32)).replace(day=1)
    fim_mes = min(proximo_mes - timedelta(days=1), data_de_hoje)
    fim_anterior = inicio_mes - timedelta(days=1)
    inicio_anterior = fim_anterior.replace(day=1)

    # no mês atual o histórico mostra os últimos dias; em um mês antigo, o mês inteiro
    eh_mes_atual = inicio_mes == mes_atual
    inicio_historico = data_de_hoje - timedelta(days=DIAS_HISTORICO - 1) if eh_mes_atual else inicio_mes
    # a sugestão de compra sempre usa o consumo recente, qualquer que seja o mês escolhido
    inicio_media = data_de_hoje - timedelta(days=DIAS_MEDIA - 1)

    # busca de uma vez, desde a data mais antiga que o relatório precisa
    movimentos, insumos, meses = consultar_dados_relatorio(
        min(inicio_anterior, inicio_historico, inicio_media), data_de_hoje
    )

    comparativo = montar_comparativo(
        somar_consumo(movimentos, inicio_anterior, fim_anterior),
        somar_consumo(movimentos, inicio_mes, fim_mes),
    )
    consumo_recente = somar_consumo(movimentos, inicio_media, data_de_hoje)

    historico = []
    perdas = []
    totais = {"entrada": 0, "saida": 0, "perda": 0}
    for data, _insumo_id, nome, unidade, tipo, motivo, total, vezes in movimentos:
        item = {"data": data, "nome": nome, "unidade": unidade, "quantidade": round(total, 2), "motivo": motivo}
        if inicio_historico.isoformat() <= data <= fim_mes.isoformat():
            historico.append({**item, "tipo": tipo})
        if inicio_mes.isoformat() <= data <= fim_mes.isoformat():
            totais[tipo] += vezes
        if tipo == "perda" and inicio_anterior.isoformat() <= data <= fim_mes.isoformat():
            perdas.append(item)

    # meses que aparecem na lista: os que têm movimentação e o atual, do mais novo ao mais antigo
    meses_da_lista = sorted(set(meses) | {mes_atual.isoformat()[:7]}, reverse=True)

    return {
        "periodo": {
            "anterior": inicio_anterior.isoformat(),
            "atual": inicio_mes.isoformat(),
            "hoje": fim_mes.isoformat(),
            "mes_atual": eh_mes_atual,
        },
        "meses": meses_da_lista,
        "comparativo": comparativo,
        "reposicao": sugerir_compras(insumos, consumo_recente),
        "dias_media": DIAS_MEDIA,
        "dias_cobertura": DIAS_COBERTURA,
        "dias_historico": DIAS_HISTORICO,
        "historico": historico,
        "totais": totais,
        "perdas": perdas,
    }
