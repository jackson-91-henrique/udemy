/* Gráficos da análise espacial. Chart.js é carregado antes deste arquivo. */
(function () {
  'use strict';

  const alerta = document.querySelector('[data-aviso-graficos]');
  const origem = document.getElementById('dados-analise');

  function avisar(texto) {
    if (!alerta) return;
    alerta.textContent = texto;
    alerta.hidden = false;
  }

  if (typeof Chart === 'undefined') {
    avisar('Os gráficos precisam de internet para carregar o Chart.js. As tabelas e os números abaixo continuam disponíveis.');
    return;
  }
  if (!origem) return;

  const dados = JSON.parse(origem.textContent);
  const cores = {
    texto: '#9AA7C2',
    grade: '#1F2B47',
    chama: '#FF7A3D',
    azul: '#7CB8FF',
    verde: '#6EE7B7',
    vermelho: '#FF6B7A',
    ambar: '#FFC86B',
    areia: '#E8EEF8',
  };

  Chart.defaults.font.family = "'Instrument Sans', system-ui, sans-serif";
  Chart.defaults.color = cores.texto;
  Chart.defaults.borderColor = cores.grade;

  function desenhar(id, configuracao) {
    const tela = document.getElementById(id);
    if (tela) {
      new Chart(tela, configuracao);
    }
  }

  const anos = dados.anos;

  function linha(rotulo, valores, cor) {
    return {
      label: rotulo,
      data: valores,
      borderColor: cor,
      backgroundColor: cor,
      pointRadius: 0,
      borderWidth: 2,
      tension: 0.25,
      spanGaps: true,
    };
  }

  desenhar('grafico-organizacoes', {
    type: 'bar',
    data: {
      labels: dados.top_organizacoes.map((item) => item.nome),
      datasets: [{
        label: 'Lançamentos',
        data: dados.top_organizacoes.map((item) => item.lancamentos),
        backgroundColor: cores.azul,
        borderRadius: 4,
      }],
    },
    options: {
      indexAxis: 'y',
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
    },
  });

  desenhar('grafico-paises', {
    type: 'bar',
    data: {
      labels: dados.top_paises.map((item) => item.nome),
      datasets: [{
        label: 'Lançamentos',
        data: dados.top_paises.map((item) => item.lancamentos),
        backgroundColor: cores.verde,
        borderRadius: 4,
      }],
    },
    options: {
      indexAxis: 'y',
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
    },
  });

  desenhar('grafico-anos', {
    type: 'line',
    data: {
      labels: anos.rotulos,
      datasets: [
        linha('Total', anos.lancamentos, cores.areia),
        linha('EUA', anos.eua, cores.chama),
        linha('Bloco soviético (Rússia e Cazaquistão)', anos.urss, cores.azul),
      ],
    },
    options: {
      maintainAspectRatio: false,
      interaction: { mode: 'index', intersect: false },
      scales: { x: { ticks: { maxTicksLimit: 14 } } },
    },
  });

  desenhar('grafico-falhas', {
    type: 'line',
    data: {
      labels: anos.rotulos,
      datasets: [linha('Falhas (%)', anos.taxa_falha_pct, cores.vermelho)],
    },
    options: {
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        x: { ticks: { maxTicksLimit: 10 } },
        y: { ticks: { callback: (valor) => valor + '%' } },
      },
    },
  });

  desenhar('grafico-precos', {
    type: 'line',
    data: {
      labels: anos.rotulos,
      datasets: [linha('Preço médio (US$ milhões)', anos.preco_medio, cores.ambar)],
    },
    options: {
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: { x: { ticks: { maxTicksLimit: 10 } } },
    },
  });

  desenhar('grafico-meses', {
    type: 'bar',
    data: {
      labels: dados.meses.rotulos,
      datasets: [{
        label: 'Lançamentos',
        data: dados.meses.lancamentos,
        backgroundColor: cores.chama,
        borderRadius: 4,
      }],
    },
    options: {
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
    },
  });
})();
