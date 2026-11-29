// Código usado por todas as telas.

// Se o login expirar, o servidor responde 401: volta para a tela de senha.
const fetchOriginal = window.fetch;
window.fetch = async (...argumentos) => {
  const resposta = await fetchOriginal(...argumentos);
  if (resposta.status === 401) window.location.href = "/login";
  return resposta;
};
