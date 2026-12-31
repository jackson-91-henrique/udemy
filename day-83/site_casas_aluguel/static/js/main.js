/* Alugue Sua Casa · comportamentos do navegador.
   Tudo é opcional: o site funciona sem JavaScript; aqui só melhoramos a experiência. */
(function () {
  'use strict';

  // Menu hambúrguer (mobile)
  var navbar = document.querySelector('.navbar');
  var botaoMenu = document.querySelector('[data-menu]');
  if (navbar && botaoMenu) {
    botaoMenu.addEventListener('click', function () {
      var aberto = navbar.classList.toggle('aberta');
      botaoMenu.setAttribute('aria-expanded', aberto ? 'true' : 'false');
    });
  }

  // Alternar tema claro/escuro (lembrado no navegador)
  var botaoTema = document.querySelector('[data-alternar-tema]');
  if (botaoTema) {
    botaoTema.addEventListener('click', function () {
      var novo = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
      document.documentElement.dataset.theme = novo;
      try { localStorage.setItem('tema', novo); } catch (e) { /* navegador sem armazenamento */ }
    });
  }

  // Fechar mensagens (flash)
  document.querySelectorAll('.alerta-fechar').forEach(function (botao) {
    botao.addEventListener('click', function () {
      botao.closest('.alerta').remove();
    });
  });

  // Confirmação antes de ações destrutivas (ex.: remover anúncio)
  document.querySelectorAll('form[data-confirmar]').forEach(function (form) {
    form.addEventListener('submit', function (evento) {
      if (!window.confirm(form.dataset.confirmar)) {
        evento.preventDefault();
      }
    });
  });

  // Galeria: trocar a foto principal ao clicar numa miniatura
  var fotoPrincipal = document.getElementById('foto-principal');
  document.querySelectorAll('[data-galeria-miniatura]').forEach(function (miniatura) {
    miniatura.addEventListener('click', function () {
      if (fotoPrincipal) fotoPrincipal.src = miniatura.dataset.src;
      document.querySelectorAll('[data-galeria-miniatura]').forEach(function (m) {
        m.classList.toggle('ativa', m === miniatura);
      });
    });
  });

  // Pré-visualização das fotos antes de enviar (com limites do servidor)
  document.querySelectorAll('input[type="file"][data-preview]').forEach(function (campo) {
    campo.addEventListener('change', function () {
      var area = document.getElementById(campo.dataset.preview);
      var maximo = parseInt(campo.dataset.max || '10', 10);
      var limiteBytes = 5 * 1024 * 1024;
      if (!area) return;
      area.innerHTML = '';
      var arquivos = Array.from(campo.files || []);

      if (arquivos.length > maximo) {
        window.alert('Envie no máximo ' + maximo + ' ' + (maximo === 1 ? 'foto' : 'fotos') + '.');
        campo.value = '';
        return;
      }
      for (var i = 0; i < arquivos.length; i++) {
        if (arquivos[i].size > limiteBytes) {
          window.alert('"' + arquivos[i].name + '" passa de 5 MB. Escolha uma imagem menor.');
          campo.value = '';
          return;
        }
        var img = document.createElement('img');
        img.src = URL.createObjectURL(arquivos[i]);
        img.alt = 'Prévia de ' + arquivos[i].name;
        area.appendChild(img);
      }
    });
  });

  // Autocompletar de bairros (usa a API /api/bairros)
  var campoBairro = document.querySelector('input[list="lista-bairros"]');
  var listaBairros = document.getElementById('lista-bairros');
  if (campoBairro && listaBairros && window.fetch) {
    var temporizador = null;
    campoBairro.addEventListener('input', function () {
      clearTimeout(temporizador);
      temporizador = setTimeout(function () {
        fetch('/api/bairros?q=' + encodeURIComponent(campoBairro.value))
          .then(function (resposta) { return resposta.json(); })
          .then(function (dados) {
            listaBairros.innerHTML = '';
            (dados.bairros || []).forEach(function (bairro) {
              var opcao = document.createElement('option');
              opcao.value = bairro;
              listaBairros.appendChild(opcao);
            });
          })
          .catch(function () { /* sem sugestões, sem problema */ });
      }, 250);
    });
  }
})();
