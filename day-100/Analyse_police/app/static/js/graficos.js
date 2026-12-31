/* Gráficos da página de análise, desenhados com Plotly.js (static/js/vendor/plotly.min.js).
 *
 * Cada elemento com data-grafico traz:
 *   data-grafico  -> nome do gráfico; deve ser uma chave de GRAFICOS em app/api/routes.py
 *   data-url      -> rota da API com os dados (gerada por url_for no template macros.html)
 *   data-variante -> opcional: escolhe a forma do gráfico (ex.: 'rosca', 'barras', 'tipos')
 */
(function () {
  'use strict';

  var CORES_RACA = {
    'Branca': '#3b82f6',
    'Negra': '#1e3a8a',
    'Hispânica': '#f59e0b',
    'Asiática': '#10b981',
    'Nativa americana': '#ef4444',
    'Outra': '#a855f7',
    'Não informado': '#94a3b8'
  };
  var CORES_GENERO = { 'Masculino': '#2563eb', 'Feminino': '#ec4899', 'Não informado': '#94a3b8' };
  var CORES_SERIE = ['#2563eb', '#ef4444', '#14b8a6', '#f59e0b', '#8b5cf6', '#64748b'];
  var CONFIG = { responsive: true, displaylogo: false, modeBarButtonsToRemove: ['lasso2d', 'select2d'] };

  function decimal(numero, casas) {
    return Number(numero).toFixed(casas).replace('.', ',');
  }

  function base(extra) {
    return Object.assign({
      paper_bgcolor: 'rgba(0,0,0,0)',
      plot_bgcolor: 'rgba(0,0,0,0)',
      font: { family: 'Inter, system-ui, "Segoe UI", sans-serif', size: 12, color: '#334155' },
      margin: { t: 16, r: 16, b: 56, l: 56 },
      legend: { orientation: 'h', y: -0.25 }
    }, extra || {});
  }

  function eixo(extra) {
    return Object.assign({
      gridcolor: '#e2e8f0',
      linecolor: '#cbd5e1',
      zerolinecolor: '#cbd5e1',
      automargin: true
    }, extra || {});
  }

  var RENDERIZADORES = {
    'pobreza-estados': function (d) {
      return {
        data: [{
          type: 'bar',
          x: d.itens.map(function (i) { return i.estado; }),
          y: d.itens.map(function (i) { return i.valor; }),
          marker: { color: d.itens.map(function (i) { return i.valor; }), colorscale: 'Blues' },
          hovertemplate: '<b>%{x}</b><br>Pobreza média: %{y:.1f}%<extra></extra>'
        }],
        layout: base({
          showlegend: false,
          xaxis: eixo({ tickangle: -60 }),
          yaxis: eixo({ title: 'Pobreza média (%)', ticksuffix: '%' })
        })
      };
    },

    'ensino-estados': function (d) {
      return {
        data: [{
          type: 'bar',
          x: d.itens.map(function (i) { return i.estado; }),
          y: d.itens.map(function (i) { return i.valor; }),
          marker: { color: d.itens.map(function (i) { return i.valor; }), colorscale: 'Greens' },
          hovertemplate: '<b>%{x}</b><br>Ensino médio concluído: %{y:.1f}%<extra></extra>'
        }],
        layout: base({
          showlegend: false,
          xaxis: eixo({ tickangle: -60 }),
          yaxis: eixo({ title: 'Concluíram o ensino médio (%)', ticksuffix: '%' })
        })
      };
    },

    'pobreza-ensino-linha': function (d) {
      return {
        data: [
          {
            type: 'scatter', mode: 'lines+markers', name: 'Pobreza (%)',
            x: d.estados, y: d.pobreza,
            line: { color: '#ef4444', width: 2 }, marker: { size: 6 },
            hovertemplate: '%{x}: %{y:.1f}%<extra>Pobreza</extra>'
          },
          {
            type: 'scatter', mode: 'lines+markers', name: 'Ensino médio (%)',
            x: d.estados, y: d.ensino, yaxis: 'y2',
            line: { color: '#2563eb', width: 2 }, marker: { size: 6 },
            hovertemplate: '%{x}: %{y:.1f}%<extra>Ensino médio</extra>'
          }
        ],
        layout: base({
          margin: { t: 16, r: 64, b: 64, l: 56 },
          xaxis: eixo({ tickangle: -60 }),
          yaxis: eixo({ title: 'Pobreza (%)', ticksuffix: '%' }),
          yaxis2: {
            title: 'Ensino médio (%)', overlaying: 'y', side: 'right',
            ticksuffix: '%', showgrid: false, automargin: true
          }
        })
      };
    },

    'pobreza-ensino-dispersao': function (d) {
      return {
        data: [
          {
            type: 'scatter', mode: 'markers+text', name: 'Estados',
            x: d.pontos.map(function (p) { return p.pobreza; }),
            y: d.pontos.map(function (p) { return p.ensino; }),
            text: d.pontos.map(function (p) { return p.estado; }),
            textposition: 'top center', textfont: { size: 9 },
            marker: { size: 9, color: '#2563eb', opacity: 0.85 },
            hovertemplate: '<b>%{text}</b><br>Pobreza: %{x:.1f}%<br>Ensino médio: %{y:.1f}%<extra></extra>'
          },
          {
            type: 'scatter', mode: 'lines', name: 'Regressão linear',
            x: d.reta.x, y: d.reta.y,
            line: { color: '#ef4444', width: 2, dash: 'dash' },
            hoverinfo: 'skip'
          }
        ],
        layout: base({
          xaxis: eixo({ title: 'Pobreza média (%)', ticksuffix: '%' }),
          yaxis: eixo({ title: 'Ensino médio concluído (%)', ticksuffix: '%' }),
          annotations: [{
            xref: 'paper', yref: 'paper', x: 0.01, y: 0.99,
            xanchor: 'left', yanchor: 'top', showarrow: false,
            text: 'r de Pearson = ' + decimal(d.correlacao, 2),
            font: { size: 13, color: '#0f172a' }
          }]
        })
      };
    },

    'composicao-racial': function (d) {
      return {
        data: Object.keys(d.series).map(function (raca) {
          return {
            type: 'bar', name: raca, x: d.estados, y: d.series[raca],
            marker: { color: CORES_RACA[raca] || '#64748b' },
            hovertemplate: '%{x} · ' + raca + ': %{y:.1f}%<extra></extra>'
          };
        }),
        layout: base({
          barmode: 'group',
          bargap: 0.25,
          margin: { t: 16, r: 16, b: 80, l: 56 },
          xaxis: eixo({ tickangle: -60 }),
          yaxis: eixo({ title: 'Participação média (%)', ticksuffix: '%' })
        })
      };
    },

    'mortes-raca': function (d, variante) {
      var cores = d.itens.map(function (i) { return CORES_RACA[i.raca] || '#64748b'; });
      if (variante === 'rosca') {
        return {
          data: [{
            type: 'pie', hole: 0.55, sort: false,
            labels: d.itens.map(function (i) { return i.raca; }),
            values: d.itens.map(function (i) { return i.mortes; }),
            marker: { colors: cores },
            textinfo: 'percent',
            hovertemplate: '<b>%{label}</b><br>%{value} mortes (%{percent})<extra></extra>'
          }],
          layout: base({ margin: { t: 8, r: 8, b: 8, l: 8 }, legend: { orientation: 'v', x: 1.02, y: 0.5 } })
        };
      }
      return {
        data: [{
          type: 'bar',
          x: d.itens.map(function (i) { return i.raca; }),
          y: d.itens.map(function (i) { return i.mortes; }),
          marker: { color: cores },
          hovertemplate: '%{x}: %{y} mortes<extra></extra>'
        }],
        layout: base({
          showlegend: false,
          xaxis: eixo(),
          yaxis: eixo({ title: 'Pessoas mortas' })
        })
      };
    },

    'mortes-genero': function (d) {
      return {
        data: [{
          type: 'bar',
          x: d.itens.map(function (i) { return i.genero; }),
          y: d.itens.map(function (i) { return i.mortes; }),
          marker: { color: d.itens.map(function (i) { return CORES_GENERO[i.genero] || '#64748b'; }) },
          text: d.itens.map(function (i) { return i.percentual.toFixed(1).replace('.', ',') + '%'; }),
          textposition: 'outside',
          hovertemplate: '%{x}: %{y} mortes<extra></extra>'
        }],
        layout: base({
          showlegend: false,
          yaxis: eixo({ title: 'Pessoas mortas' }),
          xaxis: eixo()
        })
      };
    },

    'idade-modo-genero': function (d) {
      var jaMostrados = {};
      return {
        data: d.grupos.map(function (g) {
          var mostrar = !jaMostrados[g.genero];
          jaMostrados[g.genero] = true;
          return {
            type: 'box', name: g.genero, legendgroup: g.genero, showlegend: mostrar,
            x: g.idades.map(function () { return g.modo; }),
            y: g.idades,
            marker: { color: CORES_GENERO[g.genero] || '#64748b' },
            boxmean: true,
            hovertemplate: '%{y} anos<extra>' + g.genero + '</extra>'
          };
        }),
        layout: base({
          boxmode: 'group',
          margin: { t: 16, r: 16, b: 80, l: 56 },
          xaxis: eixo({ title: 'Tipo de morte' }),
          yaxis: eixo({ title: 'Idade (anos)' })
        })
      };
    },

    'armas': function (d, variante) {
      if (variante === 'tipos') {
        return {
          data: [{
            type: 'bar', orientation: 'h',
            x: d.tipos.map(function (t) { return t.mortes; }),
            y: d.tipos.map(function (t) { return t.arma; }),
            marker: { color: '#2563eb' },
            hovertemplate: '%{y}: %{x} mortes<extra></extra>'
          }],
          layout: base({
            showlegend: false,
            margin: { t: 8, r: 16, b: 48, l: 150 },
            xaxis: eixo({ title: 'Mortes' }),
            yaxis: eixo({ autorange: 'reversed' })
          })
        };
      }
      return {
        data: [{
          type: 'pie', hole: 0.55, sort: false,
          labels: d.categorias.map(function (c) { return c.categoria; }),
          values: d.categorias.map(function (c) { return c.mortes; }),
          textinfo: 'percent',
          hovertemplate: '<b>%{label}</b><br>%{value} casos (%{percent})<extra></extra>'
        }],
        layout: base({ margin: { t: 8, r: 8, b: 8, l: 8 }, legend: { orientation: 'v', x: 1.02, y: 0.5 } })
      };
    },

    'idade-histograma': function (d) {
      return {
        data: [
          {
            type: 'bar', name: 'Frequência (densidade)',
            x: d.bordas.map(function (b) { return b + 2.5; }),
            y: d.densidade,
            width: 4.4,
            marker: { color: 'rgba(37,99,235,0.55)' },
            hovertemplate: 'Idade %{x:.0f}: densidade %{y:.3f}<extra></extra>'
          },
          {
            type: 'scatter', mode: 'lines', name: 'Estimativa de densidade (KDE)',
            x: d.kde.x, y: d.kde.y,
            line: { color: '#ef4444', width: 3, shape: 'spline' },
            hovertemplate: 'Idade %{x:.0f}: %{y:.3f}<extra></extra>'
          }
        ],
        layout: base({
          bargap: 0.05,
          xaxis: eixo({ title: 'Idade (anos)', range: [0, 100], dtick: 10 }),
          yaxis: eixo({ title: 'Densidade' })
        })
      };
    },

    'idade-raca': function (d) {
      return {
        data: d.series.map(function (s, i) {
          return {
            type: 'scatter', mode: 'lines',
            name: s.raca + ' (mediana ' + decimal(s.mediana, 0) + ' anos, n = ' + s.n + ')',
            x: d.x, y: s.y,
            line: { width: 2.5, color: CORES_RACA[s.raca] || CORES_SERIE[i % CORES_SERIE.length] },
            hovertemplate: '%{x:.0f} anos: %{y:.3f}<extra>' + s.raca + '</extra>'
          };
        }),
        layout: base({
          margin: { t: 16, r: 16, b: 110, l: 56 },
          xaxis: eixo({ title: 'Idade (anos)', range: [0, 100] }),
          yaxis: eixo({ title: 'Densidade estimada' })
        })
      };
    },

    'doenca-mental': function (d) {
      return {
        data: [{
          type: 'pie', hole: 0.6, sort: false,
          labels: ['Com sinais de doença mental', 'Sem sinais registrados'],
          values: [d.com_sinais, d.sem_sinais],
          marker: { colors: ['#8b5cf6', '#e2e8f0'] },
          textinfo: 'percent',
          hovertemplate: '%{label}: %{value} casos (%{percent})<extra></extra>'
        }],
        layout: base({ margin: { t: 8, r: 8, b: 8, l: 8 }, legend: { orientation: 'v', x: 1.02, y: 0.5 } })
      };
    },

    'top-cidades': function (d) {
      return {
        data: [{
          type: 'bar', orientation: 'h',
          x: d.itens.map(function (i) { return i.mortes; }),
          y: d.itens.map(function (i) { return i.cidade + ' (' + i.estado + ')'; }),
          marker: { color: '#2563eb' },
          hovertemplate: '%{y}: %{x} mortes<extra></extra>'
        }],
        layout: base({
          showlegend: false,
          margin: { t: 8, r: 16, b: 48, l: 150 },
          xaxis: eixo({ title: 'Mortes' }),
          yaxis: eixo({ autorange: 'reversed' })
        })
      };
    },

    'raca-cidades': function (d) {
      return {
        data: [{
          type: 'heatmap',
          z: d.matriz, x: d.racas, y: d.cidades,
          zmid: 1,
          colorscale: [[0, '#1d4ed8'], [0.5, '#f8fafc'], [1, '#dc2626']],
          colorbar: { title: { text: 'Índice' }, thickness: 14 },
          xgap: 2, ygap: 2,
          hovertemplate: '%{y}<br>%{x}: índice %{z:.2f}<extra></extra>'
        }],
        layout: base({
          showlegend: false,
          margin: { t: 16, r: 16, b: 96, l: 170 },
          xaxis: eixo({ tickangle: -20 }),
          yaxis: eixo({ autorange: 'reversed' })
        })
      };
    },

    'mapa-estados': function (d) {
      return {
        data: [{
          type: 'choropleth',
          locationmode: 'USA-states',
          locations: d.estados.map(function (e) { return e.estado; }),
          z: d.estados.map(function (e) { return e.mortes; }),
          colorscale: 'Blues',
          marker: { line: { color: '#ffffff', width: 0.6 } },
          colorbar: { title: { text: 'Mortes' }, thickness: 14 },
          hovertemplate: '<b>%{location}</b><br>%{z} mortes<extra></extra>'
        }],
        layout: base({
          showlegend: false,
          margin: { t: 0, r: 0, b: 0, l: 0 },
          geo: {
            scope: 'usa', bgcolor: 'rgba(0,0,0,0)',
            showlakes: true, lakecolor: '#dbeafe',
            showland: true, landcolor: '#f1f5f9'
          }
        })
      };
    },

    'tendencia-mensal': function (d) {
      return {
        data: [
          {
            type: 'bar', name: 'Mortes no mês',
            x: d.meses, y: d.mortes,
            marker: { color: 'rgba(37,99,235,0.45)' },
            hovertemplate: '%{x}: %{y} mortes<extra></extra>'
          },
          {
            type: 'scatter', mode: 'lines', name: 'Média móvel (3 meses)',
            x: d.meses, y: d.media_movel_3,
            line: { color: '#ef4444', width: 3 },
            hovertemplate: '%{x}: %{y:.1f}<extra>Média móvel</extra>'
          }
        ],
        layout: base({
          margin: { t: 16, r: 16, b: 80, l: 56 },
          xaxis: eixo({ tickangle: -45, nticks: 16 }),
          yaxis: eixo({ title: 'Mortes por mês' })
        })
      };
    }
  };

  function mostrarErro(el, mensagem) {
    el.classList.remove('carregando');
    el.classList.add('erro-grafico');
    el.textContent = 'Não foi possível carregar este gráfico. ' + mensagem;
  }

  function desenhar(el) {
    var nome = el.dataset.grafico;
    var renderizar = RENDERIZADORES[nome];
    if (!renderizar) {
      mostrarErro(el, 'Gráfico desconhecido: ' + nome + '.');
      return;
    }
    fetch(el.dataset.url, { headers: { Accept: 'application/json' } })
      .then(function (resposta) {
        if (!resposta.ok) {
          throw new Error('A API respondeu com status ' + resposta.status + '.');
        }
        return resposta.json();
      })
      .then(function (dados) {
        var figura = renderizar(dados, el.dataset.variante || '');
        return Plotly.newPlot(el, figura.data, figura.layout, CONFIG);
      })
      .then(function () {
        el.classList.remove('carregando');
      })
      .catch(function (erro) {
        mostrarErro(el, erro.message);
      });
  }

  if (typeof Plotly === 'undefined') {
    document.querySelectorAll('[data-grafico]').forEach(function (el) {
      mostrarErro(el, 'Biblioteca Plotly ausente em static/js/vendor/plotly.min.js.');
    });
    return;
  }

  document.querySelectorAll('[data-grafico]').forEach(desenhar);
})();
