// Busca os insumos no backend e preenche a tela de Estoque.

// Quantos dias antes de vencer o insumo aparece como "Próximo do vencimento"
const DIAS_ALERTA_VENCIMENTO = 5;

// Lista de insumos que veio do servidor
let insumos = [];

// Troca caracteres especiais por texto seguro, para não quebrar o HTML
function escapar(texto) {
  const div = document.createElement("div");
  div.textContent = texto;
  return div.innerHTML;
}

// Converte a data de AAAA-MM-DD para DD/MM/AAAA
function formatarData(iso) {
  if (!iso) return "-";
  const [ano, mes, dia] = iso.split("-");
  return `${dia}/${mes}/${ano}`;
}

// Quantos dias faltam para a data (negativo quer dizer que já passou)
function diasAte(iso) {
  const [ano, mes, dia] = iso.split("-").map(Number);
  const hoje = new Date();
  hoje.setHours(0, 0, 0, 0);
  return Math.round((new Date(ano, mes - 1, dia) - hoje) / 86400000);
}

// Decide a cor e o texto da etiqueta de situação do insumo
function calcularStatus(insumo) {
  if (insumo.quantidade <= 0) {
    return { classe: "vermelho", texto: "Em falta" };
  }
  const dias = insumo.validade ? diasAte(insumo.validade) : null;
  if (dias !== null && dias < 0) {
    return { classe: "vermelho", texto: "Vencido" };
  }
  if (insumo.quantidade <= insumo.quantidade_minima) {
    return { classe: "laranja", texto: "Baixo" };
  }
  if (dias !== null && dias <= DIAS_ALERTA_VENCIMENTO) {
    return { classe: "roxo", texto: "Próximo do vencimento" };
  }
  return { classe: "verde", texto: "Normal" };
}

// Desenha a tabela de insumos com a lista recebida
function renderizarInsumos(lista) {
  const caixa = document.getElementById("lista-insumos");

  if (lista.length === 0) {
    caixa.innerHTML = '<div class="linha-estoque"><div>Nenhum insumo encontrado.</div></div>';
    return;
  }

  let html = "";
  for (const insumo of lista) {
    const status = calcularStatus(insumo);
    html += `
      <div class="linha-estoque">
        <div>${escapar(insumo.nome)}</div>
        <div data-label="Unidade">${escapar(insumo.unidade)}</div>
        <div data-label="Quantidade">${insumo.quantidade}</div>
        <div data-label="Qtd. mínima">${insumo.quantidade_minima}</div>
        <div data-label="Validade">${formatarData(insumo.validade)}</div>
        <div data-label="Status"><span class="badge ${status.classe}">${status.texto}</span></div>
        <div class="col-acoes">
          <span class="acao-icone-tabela editar" data-id="${insumo.id}"><svg viewBox="0 0 24 24"><path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 013 3L7 19l-4 1 1-4z"/></svg></span>
          <span class="acao-icone-tabela excluir" data-id="${insumo.id}"><svg viewBox="0 0 24 24"><polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14a2 2 0 01-2 2H8a2 2 0 01-2-2L5 6"/><path d="M10 11v6"/><path d="M14 11v6"/><path d="M9 6V4a1 1 0 011-1h4a1 1 0 011 1v2"/></svg></span>
        </div>
      </div>`;
  }
  caixa.innerHTML = html;
}

// Filtra os insumos pelo texto da busca e redesenha a tabela
function aplicarFiltro() {
  const termo = document.getElementById("busca-insumo").value.trim().toLowerCase();
  const filtrados = termo
    ? insumos.filter((insumo) => insumo.nome.toLowerCase().includes(termo))
    : insumos;
  renderizarInsumos(filtrados);
}

// Busca os insumos no servidor e atualiza a tabela
async function carregarInsumos() {
  try {
    const resposta = await fetch("/api/insumos");
    insumos = await resposta.json();
    aplicarFiltro();
  } catch (erro) {
    console.error("Não foi possível carregar os insumos:", erro);
  }
}

// Elementos do modal (janela) de adicionar e editar insumo
const modal = document.getElementById("modal-insumo");
const formInsumo = document.getElementById("form-insumo");
const modalErro = document.getElementById("modal-erro");

// Abre o modal, vazio para adicionar ou preenchido para editar
function abrirModal(insumo) {
  formInsumo.reset();
  modalErro.textContent = "";

  if (insumo) {
    document.getElementById("modal-titulo").textContent = "Editar insumo";
    document.getElementById("campo-id").value = insumo.id;
    document.getElementById("campo-nome").value = insumo.nome;
    document.getElementById("campo-unidade").value = insumo.unidade;
    document.getElementById("campo-quantidade").value = insumo.quantidade;
    document.getElementById("campo-quantidade-minima").value = insumo.quantidade_minima;
    document.getElementById("campo-validade").value = insumo.validade || "";
  } else {
    document.getElementById("modal-titulo").textContent = "Adicionar insumo";
    document.getElementById("campo-id").value = "";
  }

  modal.classList.add("aberto");
  document.getElementById("campo-nome").focus();
}

// Esconde o modal
function fecharModal() {
  modal.classList.remove("aberto");
}

// Envia o formulário do insumo: cria (POST) ou edita (PUT)
async function salvarInsumo(evento) {
  evento.preventDefault();
  modalErro.textContent = "";

  const id = document.getElementById("campo-id").value;
  const corpo = {
    nome: document.getElementById("campo-nome").value.trim(),
    unidade: document.getElementById("campo-unidade").value.trim(),
    quantidade: Number(document.getElementById("campo-quantidade").value),
    quantidade_minima: Number(document.getElementById("campo-quantidade-minima").value),
    validade: document.getElementById("campo-validade").value || null,
  };

  const url = id ? `/api/insumos/${id}` : "/api/insumos";
  const metodo = id ? "PUT" : "POST";

  try {
    const resposta = await fetch(url, {
      method: metodo,
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(corpo),
    });

    if (!resposta.ok) {
      const erro = await resposta.json();
      modalErro.textContent = erro.erro || "Não foi possível salvar o insumo.";
      return;
    }

    fecharModal();
    carregarInsumos();
  } catch (erro) {
    modalErro.textContent = "Não foi possível conectar ao servidor.";
  }
}

// Pede confirmação e remove o insumo
async function excluirInsumo(id) {
  const insumo = insumos.find((item) => item.id === Number(id));
  const pergunta = `Remover "${insumo?.nome}" do estoque? O histórico dele e o uso nos pratos também serão apagados.`;
  if (!insumo || !confirm(pergunta)) return;

  await fetch(`/api/insumos/${id}`, { method: "DELETE" });
  carregarInsumos();
}

// Liga os botões e o formulário do modal às suas funções
document.getElementById("botao-adicionar-insumo").addEventListener("click", () => abrirModal(null));
document.getElementById("modal-cancelar").addEventListener("click", fecharModal);
document.getElementById("modal-fechar").addEventListener("click", fecharModal);
modal.addEventListener("click", (evento) => {
  if (evento.target === modal) fecharModal();
});
formInsumo.addEventListener("submit", salvarInsumo);

// Filtra a tabela a cada letra digitada na busca
document.getElementById("busca-insumo").addEventListener("input", aplicarFiltro);

// Ao clicar no lápis abre a edição, e ao clicar na lixeira remove
document.getElementById("lista-insumos").addEventListener("click", (evento) => {
  const editar = evento.target.closest(".editar");
  const excluir = evento.target.closest(".excluir");
  if (editar) abrirModal(insumos.find((item) => item.id === Number(editar.dataset.id)));
  if (excluir) excluirInsumo(excluir.dataset.id);
});

// ---------- entrada, saída e perda ----------

const modalMovimento = document.getElementById("modal-movimento");
const formMovimento = document.getElementById("form-movimento");
const movimentoErro = document.getElementById("movimento-erro");
const TITULOS_MOVIMENTO = { entrada: "Registrar entrada", saida: "Registrar saída", perda: "Registrar perda" };

// "entrada", "saida" ou "perda", conforme o botão clicado
let tipoMovimento = "entrada";

// Mostra uma mensagem no topo da tela (laranja quando é um alerta)
function mostrarAviso(texto, alerta) {
  const aviso = document.getElementById("aviso-estoque");
  aviso.textContent = texto;
  aviso.className = alerta ? "aviso-topo visivel alerta" : "aviso-topo visivel";
}

// Abre a janela de movimentação com a lista de insumos
function abrirMovimento(tipo) {
  tipoMovimento = tipo;
  formMovimento.reset();
  movimentoErro.textContent = "";
  document.getElementById("movimento-titulo").textContent = TITULOS_MOVIMENTO[tipo];
  document.getElementById("movimento-campo-motivo").hidden = tipo !== "perda";
  document.getElementById("movimento-insumo").innerHTML = [...insumos]
    .sort((a, b) => a.nome.localeCompare(b.nome))
    .map((i) => `<option value="${i.id}">${escapar(i.nome)} (${i.quantidade} ${escapar(i.unidade)})</option>`)
    .join("");
  modalMovimento.classList.add("aberto");
}

// Esconde a janela de movimentação
function fecharMovimento() {
  modalMovimento.classList.remove("aberto");
}

// Envia a entrada, saída ou perda para o servidor
async function salvarMovimento(evento) {
  evento.preventDefault();
  movimentoErro.textContent = "";

  const id = document.getElementById("movimento-insumo").value;
  const corpo = { quantidade: Number(document.getElementById("movimento-quantidade").value) };
  if (tipoMovimento === "perda") corpo.motivo = document.getElementById("movimento-motivo").value;

  // trava o botão para não registrar duas vezes enquanto o servidor responde
  const botao = formMovimento.querySelector("button[type=submit]");
  botao.disabled = true;
  try {
    const resposta = await fetch(`/api/insumos/${id}/${tipoMovimento}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(corpo),
    });
    const dados = await resposta.json();
    if (!resposta.ok) {
      movimentoErro.textContent = dados.erro || "Não foi possível registrar.";
      return;
    }
    fecharMovimento();
    mostrarAviso(dados.aviso ? `${dados.mensagem} ${dados.aviso}` : dados.mensagem, Boolean(dados.aviso));
    carregarInsumos();
  } catch (erro) {
    movimentoErro.textContent = "Não foi possível conectar ao servidor.";
  } finally {
    botao.disabled = false;
  }
}

// Liga os botões Entrada, Saída e Perda e a janela às suas funções
document.querySelectorAll("[data-movimento]").forEach((botao) => {
  botao.addEventListener("click", () => abrirMovimento(botao.dataset.movimento));
});
document.querySelectorAll("[data-fechar-movimento]").forEach((el) => {
  el.addEventListener("click", fecharMovimento);
});
modalMovimento.addEventListener("click", (evento) => {
  if (evento.target === modalMovimento) fecharMovimento();
});
formMovimento.addEventListener("submit", salvarMovimento);

// Ao abrir a página, carrega os insumos. Se veio da tela Início com ?acao=, abre a janela
carregarInsumos().then(() => {
  const acao = new URLSearchParams(window.location.search).get("acao");
  if (TITULOS_MOVIMENTO[acao]) abrirMovimento(acao);
});
