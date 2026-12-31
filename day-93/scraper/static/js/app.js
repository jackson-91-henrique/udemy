/* Scraper · comportamento do site (sem bibliotecas externas) */
(() => {
  "use strict";

  const raiz = document.documentElement;

  /* ---------- Tema claro e escuro ---------- */
  const botaoTema = document.getElementById("btn-tema");
  const CHAVE_TEMA = "scraper-tema";

  function aplicarTema(tema) {
    raiz.setAttribute("data-theme", tema);
    if (botaoTema) {
      const escuro = tema === "dark";
      botaoTema.textContent = escuro ? "Tema claro" : "Tema escuro";
      botaoTema.setAttribute("aria-label", escuro ? "Ativar tema claro" : "Ativar tema escuro");
    }
  }

  aplicarTema(raiz.getAttribute("data-theme") || "light");

  botaoTema?.addEventListener("click", () => {
    const novoTema = raiz.getAttribute("data-theme") === "dark" ? "light" : "dark";
    try {
      localStorage.setItem(CHAVE_TEMA, novoTema);
    } catch (erro) {
      // Armazenamento indisponível: o tema vale só nesta página.
    }
    aplicarTema(novoTema);
  });

  /* ---------- Menu no celular ---------- */
  const botaoMenu = document.getElementById("btn-menu");
  const menu = document.getElementById("menu-principal");

  botaoMenu?.addEventListener("click", () => {
    const aberto = menu.classList.toggle("aberto");
    botaoMenu.setAttribute("aria-expanded", String(aberto));
  });

  /* ---------- Filtros que aplicam ao mudar a opção ---------- */
  document.querySelectorAll("select[data-auto-submit]").forEach((campo) => {
    campo.addEventListener("change", () => campo.form.submit());
  });

  /* ---------- Raspagem pela interface ---------- */
  const formulario = document.getElementById("form-raspagem");

  if (formulario) {
    const seletor = document.getElementById("max-livros");
    const botaoRaspar = document.getElementById("btn-raspar");
    const caixaStatus = document.getElementById("status-raspagem");
    const sobreposicao = document.getElementById("overlay-raspagem");

    function mostrarStatus(mensagem, tipo) {
      caixaStatus.hidden = false;
      caixaStatus.textContent = mensagem;
      caixaStatus.className = `status status-${tipo}`;
    }

    formulario.addEventListener("submit", async (evento) => {
      evento.preventDefault();
      botaoRaspar.disabled = true;
      sobreposicao.hidden = false;
      mostrarStatus("Raspando o catálogo...", "info");

      try {
        const resposta = await fetch("/api/raspar", {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Accept: "application/json",
          },
          body: JSON.stringify({ max_livros: Number(seletor.value) }),
        });

        const dados = await resposta.json().catch(() => ({}));
        if (!resposta.ok) {
          throw new Error(dados.erro || "A raspagem falhou. Tente novamente.");
        }

        mostrarStatus(
          `Concluído: ${dados.total} livros salvos em ${dados.arquivo}. Atualizando a página...`,
          "sucesso"
        );
        setTimeout(() => window.location.reload(), 1200);
      } catch (erro) {
        mostrarStatus(erro.message, "erro");
        botaoRaspar.disabled = false;
      } finally {
        sobreposicao.hidden = true;
      }
    });
  }
})();
