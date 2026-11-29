// Busca pratos e ingredientes no backend e preenche a tela de Pratos.

// Lista de pratos que veio do servidor
let pratos = [];
// Id do prato aberto no painel da direita
let pratoSelecionadoId = null;
// true quando o modal está editando, false quando está criando
let modoEdicaoPrato = false;
// Ingredientes do prato aberto no painel
let ingredientes = [];
// Id do ingrediente sendo editado (null quando está adicionando)
let ingredienteEditandoId = null;

// Troca caracteres especiais por texto seguro, para não quebrar o HTML
function escapar(texto) {
  const div = document.createElement("div");
  div.textContent = texto;
  return div.innerHTML;
}
// Formata como o Texto aparece no front
function textoIngredientes(total) {
  return total === 1 ? "1 ingrediente" : `${total} ingredientes`;
}

// Formata o preço como R$ 29,90
function formatarPreco(valor) {
  return "R$ " + Number(valor).toFixed(2).replace(".", ",");
}

// Envia dados em JSON para o servidor (POST ou PUT) e devolve se deu certo
async function enviarJson(url, metodo, corpo) {
  const resposta = await fetch(url, {
    method: metodo,
    headers: { "Content-Type": "application/json" },
    body: corpo ? JSON.stringify(corpo) : undefined,
  });
  let dados = {};
  try {
    dados = await resposta.json();
  } catch (erro) {}
  return { ok: resposta.ok, dados };
}

// ---------- lista da esquerda ----------

// Desenha a lista de pratos na esquerda, já filtrada pela busca
function renderizarLista() {
  const termo = document.getElementById("busca-prato").value.trim().toLowerCase();
  const filtrados = pratos.filter((p) => p.nome.toLowerCase().includes(termo));
  const caixa = document.getElementById("lista-pratos");

  if (filtrados.length === 0) {
    caixa.innerHTML = '<div class="painel-vazio">Nenhum prato encontrado.</div>';
    return;
  }

  let html = "";
  for (const prato of filtrados) {
    const ativo = prato.id === pratoSelecionadoId ? " ativo" : "";
    html += `
      <div class="item-prato${ativo}" data-id="${prato.id}">
        <div class="foto-mini">
          <svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M8 8v3a1 1 0 002 0V8"/><path d="M9 11v5"/><path d="M15 8c-1 0-1.5 1-1.5 2s.5 2 1.5 2v4"/></svg>
        </div>
        <div>
          <div class="item-nome">${escapar(prato.nome)}</div>
          <div class="item-sub">${formatarPreco(prato.preco)} · ${textoIngredientes(prato.total_ingredientes)}</div>
        </div>
      </div>`;
  }
  caixa.innerHTML = html;
}

// Busca os pratos no servidor e atualiza a lista e o painel
async function carregarPratos() {
  try {
    const resposta = await fetch("/api/pratos");
    pratos = await resposta.json();
  } catch (erro) {
    console.error("Não foi possível carregar os pratos:", erro);
    return;
  }

  if (!pratos.some((p) => p.id === pratoSelecionadoId)) {
    pratoSelecionadoId = pratos.length ? pratos[0].id : null;
  }
  renderizarLista();
  carregarPainel();
}

// ---------- painel da direita ----------

// Mostra o nome e os ingredientes do prato selecionado
async function carregarPainel() {
  const painel = document.getElementById("painel-prato");

  if (pratoSelecionadoId === null) {
    painel.style.display = "none";
    return;
  }
  painel.style.display = "";

  let prato;
  try {
    const resposta = await fetch(`/api/pratos/${pratoSelecionadoId}`);
    prato = await resposta.json();
  } catch (erro) {
    console.error("Não foi possível carregar o prato:", erro);
    return;
  }

  document.getElementById("prato-nome").textContent = prato.nome;
  document.getElementById("prato-sub").textContent =
    `${formatarPreco(prato.preco)} · ${textoIngredientes(prato.ingredientes.length)}`;

  ingredientes = prato.ingredientes;
  const caixa = document.getElementById("lista-ingredientes");
  if (prato.ingredientes.length === 0) {
    caixa.innerHTML = '<div class="painel-vazio">Este prato ainda não tem ingredientes.</div>';
    return;
  }

  let html = "";
  for (const ing of prato.ingredientes) {
    html += `
      <div class="linha-ing">
        <div>${escapar(ing.nome)}</div>
        <div>${ing.quantidade}</div>
        <div>${escapar(ing.unidade)}</div>
        <div class="acoes-ing">
          <span class="editar-ingrediente" data-id="${ing.id}" title="Editar quantidade">
            <svg viewBox="0 0 24 24"><path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 013 3L7 19l-4 1 1-4z"/></svg>
          </span>
          <span class="remover-ingrediente" data-id="${ing.id}" title="Remover">
            <svg viewBox="0 0 24 24"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
          </span>
        </div>
      </div>`;
  }
  caixa.innerHTML = html;
}

// ---------- modais ----------

// Mostra uma janela (modal) pelo id
function abrirModal(id) {
  document.getElementById(id).classList.add("aberto");
}

// Esconde uma janela (modal) pelo id
function fecharModal(id) {
  document.getElementById(id).classList.remove("aberto");
}

// Abre o modal do prato             (vazio para criar ou preenchido para editar)
function abrirModalPrato(editar) {
  modoEdicaoPrato = editar;
  document.getElementById("modal-prato-erro").textContent = "";
  document.getElementById("modal-prato-titulo").textContent = editar ? "Editar prato" : "Adicionar prato";
  const atual = pratos.find((p) => p.id === pratoSelecionadoId);
  document.getElementById("campo-prato-nome").value = editar && atual ? atual.nome : "";
  document.getElementById("campo-prato-preco").value = editar && atual ? atual.preco : "";
  abrirModal("modal-prato");
  document.getElementById("campo-prato-nome").focus();
}

// Envia o formulário do prato: cria (POST) ou edita (PUT)
async function salvarPrato(evento) {
  evento.preventDefault();
  const erro = document.getElementById("modal-prato-erro");
  const nome = document.getElementById("campo-prato-nome").value.trim();
  const preco = Number(document.getElementById("campo-prato-preco").value);

  const url = modoEdicaoPrato ? `/api/pratos/${pratoSelecionadoId}` : "/api/pratos";
  const metodo = modoEdicaoPrato ? "PUT" : "POST";

  try {
    const { ok, dados } = await enviarJson(url, metodo, { nome, preco });
    if (!ok) {
      erro.textContent = dados.erro || "Não foi possível salvar o prato.";
      return;
    }
    if (!modoEdicaoPrato) pratoSelecionadoId = dados.id;
    fecharModal("modal-prato");
    carregarPratos();
  } catch (e) {
    erro.textContent = "Não foi possível conectar ao servidor.";
  }
}

// Pede confirmação e remove o prato selecionado
async function excluirPrato() {
  const atual = pratos.find((p) => p.id === pratoSelecionadoId);
  if (!atual || !confirm(`Remover o prato "${atual.nome}"?`)) return;

  await fetch(`/api/pratos/${atual.id}`, { method: "DELETE" });
  carregarPratos();
}

// Abre o modal de ingrediente: sem parâmetro adiciona, com um ingrediente edita a quantidade
async function abrirModalIngrediente(ingrediente) {
  const erro = document.getElementById("modal-ingrediente-erro");
  erro.textContent = "";
  ingredienteEditandoId = ingrediente ? ingrediente.id : null;
  document.getElementById("modal-ingrediente-titulo").textContent = ingrediente ? "Editar quantidade" : "Adicionar ingrediente";
  document.getElementById("botao-salvar-ingrediente").textContent = ingrediente ? "Salvar" : "Adicionar";
  document.getElementById("campo-ingrediente-quantidade").value = ingrediente ? ingrediente.quantidade : "";

  const select = document.getElementById("campo-insumo");
  try {
    const resposta = await fetch("/api/insumos");
    const insumos = await resposta.json();
    select.innerHTML = insumos
      .map((i) => `<option value="${i.id}" data-unidade="${escapar(i.unidade)}">${escapar(i.nome)}</option>`)
      .join("");
  } catch (e) {
    erro.textContent = "Não foi possível carregar os insumos.";
  }

  // na edição o insumo não muda, só a quantidade
  select.disabled = Boolean(ingrediente);
  if (ingrediente) select.value = ingrediente.insumo_id;

  atualizarUnidade();
  abrirModal("modal-ingrediente");
}

// Mostra a unidade (kg, L...) do insumo escolhido ao lado da quantidade
function atualizarUnidade() {
  const select = document.getElementById("campo-insumo");
  const opcao = select.options[select.selectedIndex];
  document.getElementById("campo-unidade-ingrediente").textContent = opcao ? `(${opcao.dataset.unidade})` : "";
}

// Envia o formulário: adiciona (POST) ou edita a quantidade (PUT)
async function salvarIngrediente(evento) {
  evento.preventDefault();
  const erro = document.getElementById("modal-ingrediente-erro");

  const corpo = {
    insumo_id: Number(document.getElementById("campo-insumo").value),
    quantidade: Number(document.getElementById("campo-ingrediente-quantidade").value),
  };

  try {
    const base = `/api/pratos/${pratoSelecionadoId}/ingredientes`;
    const url = ingredienteEditandoId ? `${base}/${ingredienteEditandoId}` : base;
    const metodo = ingredienteEditandoId ? "PUT" : "POST";
    const { ok, dados } = await enviarJson(url, metodo, corpo);
    if (!ok) {
      erro.textContent = dados.erro || "Não foi possível salvar o ingrediente.";
      return;
    }
    fecharModal("modal-ingrediente");
    carregarPratos();
  } catch (e) {
    erro.textContent = "Não foi possível conectar ao servidor.";
  }
}

// Remove um ingrediente do prato selecionado
async function removerIngrediente(id) {
  await fetch(`/api/pratos/${pratoSelecionadoId}/ingredientes/${id}`, { method: "DELETE" });
  carregarPratos();
}

// ---------- eventos ----------

// Liga cada botão, campo e formulário à sua função
document.getElementById("botao-adicionar-prato").addEventListener("click", () => abrirModalPrato(false));
document.getElementById("botao-editar-prato").addEventListener("click", () => abrirModalPrato(true));
document.getElementById("botao-excluir-prato").addEventListener("click", excluirPrato);
document.getElementById("botao-adicionar-ingrediente").addEventListener("click", () => abrirModalIngrediente(null));
document.getElementById("busca-prato").addEventListener("input", renderizarLista);
document.getElementById("campo-insumo").addEventListener("change", atualizarUnidade);
document.getElementById("form-prato").addEventListener("submit", salvarPrato);
document.getElementById("form-ingrediente").addEventListener("submit", salvarIngrediente);

// Fecha o modal ao clicar no X, em Cancelar ou no fundo escuro
document.querySelectorAll("[data-fechar]").forEach((el) => {
  el.addEventListener("click", () => fecharModal(el.dataset.fechar));
});
document.querySelectorAll(".overlay-modal").forEach((overlay) => {
  overlay.addEventListener("click", (evento) => {
    if (evento.target === overlay) fecharModal(overlay.id);
  });
});

// Ao clicar em um prato da lista, seleciona ele e abre no painel
document.getElementById("lista-pratos").addEventListener("click", (evento) => {
  const item = evento.target.closest(".item-prato");
  if (!item) return;
  pratoSelecionadoId = Number(item.dataset.id);
  renderizarLista();
  carregarPainel();
});

// Ao clicar no lápis edita o ingrediente, e no X remove ele
document.getElementById("lista-ingredientes").addEventListener("click", (evento) => {
  const editar = evento.target.closest(".editar-ingrediente");
  const remover = evento.target.closest(".remover-ingrediente");
  if (editar) abrirModalIngrediente(ingredientes.find((i) => i.id === Number(editar.dataset.id)));
  if (remover) removerIngrediente(remover.dataset.id);
});

// Ao abrir a página, carrega os pratos
carregarPratos();
