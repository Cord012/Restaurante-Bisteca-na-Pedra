// Busca os relatórios no backend e preenche as 4 abas da tela.

const MESES = ["Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho",
  "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro"];
const NOMES_TIPO = { entrada: "Entrada", saida: "Saída", perda: "Perda" };
const CORES_TIPO = { entrada: "verde", saida: "laranja", perda: "vermelho" };
// Lista de meses no topo da tela
const seletor = document.getElementById("seletor-mes");

// Troca caracteres especiais por texto seguro, para não quebrar o HTML
function escapar(texto) {
  const div = document.createElement("div");
  div.textContent = texto;
  return div.innerHTML;
}

// Mostra o número no formato brasileiro (3,5 em vez de 3.5)
function formatarNumero(valor) {
  return Number(valor).toLocaleString("pt-BR", { maximumFractionDigits: 2 });
}

// Quantidade com a unidade, como "3,5 kg"
function comUnidade(valor, unidade) {
  return `${formatarNumero(valor)} ${escapar(unidade)}`;
}

// Converte a data de AAAA-MM-DD para DD/MM
function formatarDia(iso) {
  const [, mes, dia] = iso.split("-");
  return `${dia}/${mes}`;
}

// Nome do mês de uma data AAAA-MM-DD
function nomeMes(iso) {
  return MESES[Number(iso.split("-")[1]) - 1];
}

// Monta uma tabela: títulos das colunas e uma lista de linhas já em HTML
function desenharTabela(id, colunas, linhas, mensagemVazia) {
  const caixa = document.getElementById(id);
  if (linhas.length === 0) {
    caixa.innerHTML = `<div class="vazio">${mensagemVazia}</div>`;
    return;
  }
  const classe = `linha tabela-${colunas.length}`;
  const cabecalho = `<div class="${classe} cabecalho">${colunas.map((c) => `<div>${c}</div>`).join("")}</div>`;
  const corpo = linhas
    // data-label guarda o nome da coluna, que as telas pequenas mostram em cima de cada valor
    .map((celulas) => `<div class="${classe}">${celulas.map((c, i) => `<div data-label="${colunas[i]}">${c}</div>`).join("")}</div>`)
    .join("");
  caixa.innerHTML = `<div class="rolagem">${cabecalho}${corpo}</div>`;
}

// Gráfico de barras (só o que é medido em kg, para as barras serem comparáveis)
function desenharGrafico(itens) {
  const caixa = document.getElementById("grafico");
  if (itens.length === 0) {
    caixa.innerHTML = '<div class="vazio">Ainda não há saídas registradas em kg.</div>';
    return;
  }

  const maiores = [...itens].sort((a, b) => b.atual + b.anterior - (a.atual + a.anterior)).slice(0, 6);
  const maximo = Math.ceil(Math.max(...maiores.map((i) => Math.max(i.atual, i.anterior))) / 4) * 4 || 4;
  const eixo = [4, 3, 2, 1, 0].map((n) => `<span>${formatarNumero((maximo / 4) * n)}</span>`).join("");

  const grupos = maiores
    .map((item) => `
      <div class="grupo">
        <div class="barras">
          <div class="barra azul" style="height:${(item.anterior / maximo) * 100}%" title="${formatarNumero(item.anterior)} kg"></div>
          <div class="barra laranja" style="height:${(item.atual / maximo) * 100}%" title="${formatarNumero(item.atual)} kg"></div>
        </div>
        <div class="rotulo" title="${escapar(item.nome)}">${escapar(item.nome.split(" ")[0])}</div>
      </div>`)
    .join("");

  caixa.innerHTML = `<div class="grafico"><div class="eixo-y">${eixo}</div><div class="barras-area">${grupos}</div></div>`;
}

// Os 5 insumos que mais saíram no mês atual
function desenharRanking(itens) {
  const maiores = itens.filter((i) => i.atual > 0).slice(0, 5);
  document.getElementById("ranking").innerHTML = maiores.length
    ? maiores
        .map((item, posicao) => `
          <div class="ranking-item">
            <span class="pos">${posicao + 1}.</span>
            <span class="nome-item">${escapar(item.nome)}</span>
            <span class="valor">${formatarNumero(item.atual)} kg</span>
          </div>`)
        .join("")
    : '<div class="vazio">Sem saídas neste mês.</div>';
}

// Texto da variação: seta para cima quando o consumo aumentou
function textoVariacao(variacao) {
  if (variacao === null) return "—";
  if (variacao === 0) return "0%";
  const subiu = variacao > 0;
  return `<span class="variacao ${subiu ? "alta" : "baixa"}">${subiu ? "↑" : "↓"} ${Math.abs(variacao)}%</span>`;
}

// Texto de uma opção da lista: o mês anterior e o escolhido, como "Outubro/2026 - Novembro/2026"
function textoPeriodo(mes) {
  const [ano, numero] = mes.split("-").map(Number);
  const anterior = numero === 1 ? `${MESES[11]}/${ano - 1}` : `${MESES[numero - 2]}/${ano}`;
  return `${anterior} - ${MESES[numero - 1]}/${ano}`;
}

// Monta a lista de meses e deixa marcado o que está na tela
function preencherSeletor(meses, escolhido) {
  seletor.innerHTML = meses.map((mes) => `<option value="${mes}">${textoPeriodo(mes)}</option>`).join("");
  seletor.value = escolhido;
}

// Preenche todas as abas com os dados recebidos
function preencher(dados) {
  const { anterior, atual, hoje, mes_atual: mesAtual } = dados.periodo;
  preencherSeletor(dados.meses, atual.slice(0, 7));
  document.getElementById("legenda-anterior").textContent = nomeMes(anterior);
  // no mês atual, avisa até que dia vão os dados
  document.getElementById("legenda-atual").textContent =
    mesAtual ? `${nomeMes(atual)} (até ${formatarDia(hoje)})` : nomeMes(atual);

  const emKg = dados.comparativo.filter((i) => i.unidade.toLowerCase() === "kg");
  desenharGrafico(emKg);
  desenharRanking(emKg);

  desenharTabela(
    "tabela-comparativo",
    ["Produto", nomeMes(anterior), nomeMes(atual), "Variação"],
    dados.comparativo.map((i) => [
      escapar(i.nome), comUnidade(i.anterior, i.unidade), comUnidade(i.atual, i.unidade), textoVariacao(i.variacao),
    ]),
    "Ainda não há saídas registradas."
  );

  document.getElementById("explicacao-reposicao").textContent =
    `Quanto comprar para os próximos ${dados.dias_cobertura} dias, usando a média de consumo dos últimos ` +
    `${dados.dias_media} dias e mantendo a quantidade mínima no estoque.`;
  desenharTabela(
    "tabela-reposicao",
    ["Produto", "Em estoque", "Mínimo", "Consumo por dia", "Comprar"],
    dados.reposicao.map((i) => [
      escapar(i.nome), comUnidade(i.quantidade, i.unidade), comUnidade(i.quantidade_minima, i.unidade),
      comUnidade(i.media_diaria, i.unidade), `<strong>${comUnidade(i.sugestao, i.unidade)}</strong>`,
    ]),
    "Nada precisa ser comprado agora."
  );

  document.getElementById("total-entradas").textContent = dados.totais.entrada;
  document.getElementById("total-saidas").textContent = dados.totais.saida;
  document.getElementById("total-perdas").textContent = dados.totais.perda;

  desenharTabela(
    "tabela-perdas",
    ["Data", "Produto", "Quantidade", "Motivo"],
    dados.perdas.map((p) => [
      formatarDia(p.data), escapar(p.nome), comUnidade(p.quantidade, p.unidade), escapar(p.motivo || "—"),
    ]),
    "Nenhuma perda registrada."
  );

  document.getElementById("titulo-historico").textContent = mesAtual
    ? `Histórico por dia (últimos ${dados.dias_historico} dias)`
    : `Histórico por dia (${nomeMes(atual)}/${atual.slice(0, 4)})`;
  desenharTabela(
    "tabela-historico",
    ["Data", "Produto", "Tipo", "Quantidade"],
    dados.historico.map((h) => [
      formatarDia(h.data), escapar(h.nome),
      `<span class="badge ${CORES_TIPO[h.tipo]}">${NOMES_TIPO[h.tipo]}</span>`,
      comUnidade(h.quantidade, h.unidade),
    ]),
    "Nenhuma movimentação no período."
  );
}

// Busca os relatórios no servidor (sem mês, vem o mês atual)
async function carregarRelatorios(mes) {
  // trava a lista enquanto carrega, para não misturar dois pedidos
  seletor.disabled = true;
  try {
    const resposta = await fetch(mes ? `/api/relatorios?mes=${mes}` : "/api/relatorios");
    if (!resposta.ok) throw new Error(`erro ${resposta.status}`);
    preencher(await resposta.json());
  } catch (erro) {
    console.error("Não foi possível carregar os relatórios:", erro);
    seletor.innerHTML = '<option value="">Erro ao carregar</option>';
  } finally {
    seletor.disabled = false;
  }
}

// Ao escolher outro mês na lista, busca os dados dele
seletor.addEventListener("change", () => carregarRelatorios(seletor.value));

// Troca a aba visível ao clicar
document.querySelectorAll(".aba").forEach((aba) => {
  aba.addEventListener("click", () => {
    document.querySelectorAll(".aba").forEach((outra) => outra.classList.toggle("ativa", outra === aba));
    document.querySelectorAll(".painel-aba").forEach((painel) => {
      painel.hidden = painel.id !== `aba-${aba.dataset.aba}`;
    });
  });
});

// Ao abrir a página, carrega os relatórios
carregarRelatorios();
