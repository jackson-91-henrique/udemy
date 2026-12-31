/* Interações gerais: menu no celular. */
(function () {
  'use strict';

  const botao = document.querySelector('[data-menu-botao]');
  const menu = document.querySelector('[data-menu]');

  if (botao && menu) {
    botao.addEventListener('click', function () {
      const aberto = menu.classList.toggle('is-aberto');
      botao.setAttribute('aria-expanded', String(aberto));
    });
  }
})();
