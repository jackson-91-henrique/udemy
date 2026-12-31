/* Alimentação e dicas — pequenos comportamentos da interface */
(function () {
  "use strict";

  // 1) Menu do cabeçalho em telas pequenas
  var botaoMenu = document.querySelector("[data-menu-toggle]");
  var menu = document.querySelector("[data-menu]");

  if (botaoMenu && menu) {
    botaoMenu.addEventListener("click", function () {
      var aberto = menu.classList.toggle("aberto");
      botaoMenu.setAttribute("aria-expanded", String(aberto));
    });
  }

  // 2) Formulários com data-loading: mostram "Aguarde..." e evitam envio duplo
  document.querySelectorAll("form[data-loading]").forEach(function (formulario) {
    formulario.addEventListener("submit", function () {
      var botao = formulario.querySelector("button[type='submit']");
      if (!botao || botao.disabled) {
        return;
      }
      botao.dataset.textoOriginal = botao.textContent;
      botao.textContent = "Aguarde...";
      botao.disabled = true;
    });
  });

  // 3) Ao voltar pelo histórico do navegador, restaura os botões
  window.addEventListener("pageshow", function () {
    document.querySelectorAll("form[data-loading] button[type='submit']").forEach(function (botao) {
      if (botao.dataset.textoOriginal) {
        botao.textContent = botao.dataset.textoOriginal;
      }
      botao.disabled = false;
    });
  });

  // 4) Página de frutas: filtra a lista enquanto a pessoa digita (sem recarregar a página)
  var campoFiltro = document.querySelector("[data-filtro-lista]");
  if (campoFiltro) {
    var itens = document.querySelectorAll("[data-item]");
    var categorias = document.querySelectorAll("[data-categoria]");
    var avisoSemResultado = document.querySelector("[data-sem-resultado]");

    var normalizar = function (texto) {
      return texto.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().trim();
    };

    campoFiltro.addEventListener("input", function () {
      var termo = normalizar(campoFiltro.value);
      var encontrados = 0;

      categorias.forEach(function (categoria) {
        var visiveis = 0;
        categoria.querySelectorAll("[data-item]").forEach(function (item) {
          var combina = !termo || normalizar(item.dataset.nome).indexOf(termo) !== -1;
          item.hidden = !combina;
          if (combina) {
            visiveis += 1;
            encontrados += 1;
          }
        });
        categoria.hidden = visiveis === 0;
      });

      if (avisoSemResultado) {
        avisoSemResultado.hidden = !termo || encontrados > 0;
      }
    });
  }
})();
