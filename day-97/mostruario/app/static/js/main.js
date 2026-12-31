/* Comportamento progressivo: sem JavaScript, os formulários continuam funcionando
   pelo servidor. Com JavaScript, o carrinho é atualizado sem recarregar a página. */
(() => {
  "use strict";

  const metaCsrf = document.querySelector('meta[name="csrf-token"]');
  const tokenCsrf = metaCsrf ? metaCsrf.content : "";
  const aviso = document.getElementById("aviso");
  let temporizador = null;

  function mostrarAviso(mensagem, tipo = "ok") {
    if (!aviso) return;
    aviso.textContent = mensagem;
    aviso.className = `aviso aviso-${tipo} is-visible`;
    clearTimeout(temporizador);
    temporizador = setTimeout(() => aviso.classList.remove("is-visible"), 3200);
  }

  function atualizarContador(total) {
    document.querySelectorAll("[data-cart-count]").forEach((elemento) => {
      elemento.textContent = total;
    });
  }

  async function chamarApi(url, opcoes = {}) {
    const cabecalhos = { Accept: "application/json", ...(opcoes.headers || {}) };
    if (opcoes.body) cabecalhos["Content-Type"] = "application/json";
    if (opcoes.method && opcoes.method !== "GET") cabecalhos["X-CSRFToken"] = tokenCsrf;

    const resposta = await fetch(url, {
      ...opcoes,
      headers: cabecalhos,
      credentials: "same-origin",
    });
    const dados = await resposta.json().catch(() => ({}));
    if (!resposta.ok) {
      throw new Error(dados.erro || "Não foi possível concluir a ação.");
    }
    return dados;
  }

  // Formulários marcados com data-once (ex.: finalizar compra) desabilitam o botão
  // ao enviar, para não criar dois pedidos com um duplo clique.
  document.addEventListener("submit", (evento) => {
    const formulario = evento.target.closest("form[data-once]");
    if (!formulario) return;
    const botao = formulario.querySelector('button[type="submit"]');
    if (botao) setTimeout(() => { botao.disabled = true; }, 0);
  });

  // Botão "Copiar" dos cartões de teste
  document.addEventListener("click", async (evento) => {
    const botao = evento.target.closest("[data-copiar]");
    if (!botao) return;
    const numero = botao.dataset.copiar;
    try {
      await navigator.clipboard.writeText(numero);
      mostrarAviso("Número copiado. Cole na página do Stripe.");
    } catch (erro) {
      mostrarAviso("Não consegui copiar. Selecione o número e copie manualmente.", "erro");
    }
  });

  document.addEventListener("submit", async (evento) => {
    const formulario = evento.target.closest("form[data-ajax-cart]");
    if (!formulario) return;
    evento.preventDefault();

    const botao = formulario.querySelector("button");
    const campo = formulario.querySelector('[name="quantidade"]');
    const corpo = {
      foto_id: Number(formulario.dataset.photoId),
      quantidade: Number(campo ? campo.value : 1),
    };

    if (botao) botao.disabled = true;
    try {
      const dados = await chamarApi("/api/carrinho/itens", {
        method: "POST",
        body: JSON.stringify(corpo),
      });
      atualizarContador(dados.quantidade_total);
      mostrarAviso("Foto adicionada ao carrinho.");
    } catch (erro) {
      mostrarAviso(erro.message, "erro");
    } finally {
      if (botao) botao.disabled = false;
    }
  });
})();
