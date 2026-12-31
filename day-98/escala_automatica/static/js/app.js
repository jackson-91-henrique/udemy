/* Funções compartilhadas: tema, modais, notificações e chamadas à API. */
(function () {
  const raiz = document.documentElement;
  const temaSalvo = localStorage.getItem("escala-tema");
  if (temaSalvo) raiz.dataset.tema = temaSalvo;

  function toast(mensagem, tipo = "ok") {
    let area = document.querySelector(".toast-area");
    if (!area) {
      area = document.createElement("div");
      area.className = "toast-area";
      document.body.appendChild(area);
    }
    const el = document.createElement("div");
    el.className = `toast toast-${tipo}`;
    el.textContent = mensagem;
    area.appendChild(el);
    setTimeout(() => el.classList.add("sair"), 3800);
    setTimeout(() => el.remove(), 4300);
  }

  function abrirModal(id) {
    const modal = document.getElementById(id);
    if (!modal) return;
    modal.classList.add("aberto");
    modal.setAttribute("aria-hidden", "false");
  }

  function fecharModal(modal) {
    if (!modal) return;
    modal.classList.remove("aberto");
    modal.setAttribute("aria-hidden", "true");
  }

  // Guarda uma mensagem para mostrar logo depois que a página recarregar.
  function depoisDoRecarregar(mensagem, tipo = "ok") {
    sessionStorage.setItem("escala-aviso", JSON.stringify({ mensagem, tipo }));
  }

  document.addEventListener("DOMContentLoaded", () => {
    const guardado = sessionStorage.getItem("escala-aviso");
    if (!guardado) return;
    sessionStorage.removeItem("escala-aviso");
    try {
      const { mensagem, tipo } = JSON.parse(guardado);
      toast(mensagem, tipo);
    } catch (erro) {
      // mensagem guardada inválida: simplesmente não é exibida
    }
  });

  async function api(url, opcoes = {}) {
    const config = { method: opcoes.method || "GET", headers: { Accept: "application/json" } };
    if (opcoes.body !== undefined) {
      config.headers["Content-Type"] = "application/json";
      config.body = JSON.stringify(opcoes.body);
    }
    const resposta = await fetch(url, config);
    const dados = await resposta.json().catch(() => ({}));
    if (!resposta.ok) {
      const erro = new Error(dados.erro || "Não foi possível concluir a operação.");
      erro.dados = dados;
      throw erro;
    }
    return dados;
  }

  window.Escala = { api, toast, abrirModal, fecharModal, depoisDoRecarregar };

  document.addEventListener("click", (evento) => {
    if (evento.target.closest("[data-toggle-tema]")) {
      const novo = raiz.dataset.tema === "escuro" ? "claro" : "escuro";
      raiz.dataset.tema = novo;
      localStorage.setItem("escala-tema", novo);
      return;
    }
    const abrir = evento.target.closest("[data-abrir-modal]");
    if (abrir) {
      abrirModal(abrir.dataset.abrirModal);
      return;
    }
    const fechar = evento.target.closest("[data-fechar-modal]");
    if (fechar) {
      fecharModal(fechar.closest(".modal"));
      return;
    }
    if (evento.target.classList.contains("modal")) fecharModal(evento.target);
  });

  document.addEventListener("keydown", (evento) => {
    if (evento.key === "Escape") {
      document.querySelectorAll(".modal.aberto").forEach((m) => fecharModal(m));
    }
  });
})();
