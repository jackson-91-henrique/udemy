/* Página Jogar: passo a passo, jogo embutido, AI/Bot Mode e calibração pelos pixels */
(() => {
  const { api, toast, formatarTempo } = window.Rex;
  const $ = (id) => document.getElementById(id);
  const jogo = $('jogo');
  const overlay = $('overlay');
  const interruptor = $('modo-bot');
  const botaoComecar = $('btn-comecar');
  const botaoPausar = $('btn-pausar');
  const botaoCalibrar = $('iniciar-calibracao');
  const botaoPrevia = $('ver-previa');
  const dpr = () => window.devicePixelRatio || 1;

  const PASSOS_CALIBRACAO = [
    { titulo: 'Clique 1 de 3', texto: 'Clique no topo da cabeça do dinossauro.' },
    { titulo: 'Clique 2 de 3', texto: 'Clique na base dos pés, onde ele encosta no chão.' },
    { titulo: 'Clique 3 de 3', texto: 'Clique na frente do dinossauro, a ponta do focinho.' },
  ];
  const ROTULOS = { parado: 'Parado', contagem: 'Contagem', jogando: 'Jogando', aguardando: 'Reiniciando', erro: 'Erro' };
  const INSTRUCOES = {
    1: 'Passo 1: clique em "Começar o jogo", à direita do jogo. O dinossauro começa a correr.',
    2: 'Passo 2: clique em "Pausar o jogo" com o dinossauro no chão.',
    3: 'Passo 3: calibre a área do jogo com três cliques no dinossauro parado.',
    4: 'Passo 4: marque o AI/Bot Mode, à direita do jogo. O bot começa em 3 segundos.',
  };
  const AVISOS_JANELA = {
    sem_janela: 'Aguardando a página informar a posição do jogo...',
    fora_da_tela: 'O jogo saiu da área visível. Role a página até ele aparecer inteiro.',
    tamanho: 'O tamanho do jogo mudou (janela ou zoom). O bot tenta se ajustar sozinho ao ligar.',
  };
  const AVISO_FOCO = 'O jogo não está em primeiro plano. Clique nele ou na página para o bot continuar.';

  let calibracao = null;
  let estadoJanela = 'sem_calibracao';
  let comFoco = true;
  let botAtivo = false;
  let ocupado = false;
  let calibrando = null;
  // Progresso desta visita (só os passos de começar e pausar). A calibração não depende dele:
  // quando já está salva, o bot liga direto.
  const progresso = { comecou: false, pausou: false };

  // Posição, tamanho e foco do jogo, em pixels físicos. Vão ao servidor a cada 700 ms.
  const medidas = () => {
    const r = jogo.getBoundingClientRect();
    const k = dpr();
    const sx = window.screenX ?? window.screenLeft ?? 0;
    const sy = window.screenY ?? window.screenTop ?? 0;
    // A área visível começa abaixo do menu, que fica fixo no alto ao rolar a página
    const bordaTopo = document.querySelector('.topo')?.getBoundingClientRect().bottom ?? 0;
    let visivel = r.top >= bordaTopo && r.bottom <= window.innerHeight;
    if (calibracao) {
      // A caixa de captura, dentro do jogo, precisa estar inteira na área visível
      const topoCaixa = r.top + (calibracao.y - calibracao.origem.y) / k;
      const baseCaixa = topoCaixa + calibracao.altura / k;
      visivel = topoCaixa >= bordaTopo && baseCaixa <= window.innerHeight;
    }
    return {
      origem: { x: Math.round((sx + r.left) * k), y: Math.round((sy + r.top) * k) },
      x: Math.round((sx + r.left) * k),
      y: Math.round((sy + r.top) * k),
      w: Math.round(r.width * k),
      h: Math.round(r.height * k),
      visivel,
      // O jogo recebe a barra de espaço só se estiver com o foco da página
      foco: document.hasFocus() && document.activeElement === jogo,
    };
  };

  // Calibração salva no servidor: vale para ligar o bot sem recalibrar
  const calibradoAgora = () => Boolean(calibracao);

  const passoAtual = () => {
    if (calibradoAgora()) return 4;
    if (!progresso.comecou) return 1;
    if (!progresso.pausou) return 2;
    return 3;
  };

  const formatarEscala = (escala) => String(Math.round(escala * 100) / 100).replace('.', ',');

  const renderizar = (bot) => {
    const feitos = {
      1: progresso.comecou || calibradoAgora(),
      2: progresso.pausou || calibradoAgora(),
      3: calibradoAgora(),
      4: bot.ativo,
    };
    const atual = bot.ativo ? 0 : passoAtual();
    document.querySelectorAll('.passo').forEach((li) => {
      const n = Number(li.dataset.passo);
      li.dataset.estado = feitos[n] ? 'feito' : n === atual ? 'atual' : 'bloqueado';
    });

    botaoComecar.disabled = bot.ativo;
    botaoPausar.disabled = bot.ativo;
    botaoCalibrar.disabled = bot.ativo;
    interruptor.disabled = ocupado || (!bot.ativo && !calibradoAgora());

    $('texto-calibracao').textContent = calibradoAgora()
      ? `Calibração salva${calibracao.escala ? ` (escala ${formatarEscala(calibracao.escala)})` : ''}. Fica guardada: o bot se ajusta sozinho quando o tamanho muda.`
      : 'Três cliques no dinossauro parado.';

    let instrucao;
    if (bot.ativo) {
      instrucao = 'O bot está jogando. Para parar, desmarque o AI/Bot Mode.';
    } else if (calibradoAgora()) {
      instrucao = 'Calibração salva. Marque o AI/Bot Mode, à direita do jogo, para o bot jogar.';
    } else {
      instrucao = INSTRUCOES[atual];
    }
    $('instrucao').textContent = instrucao;

    // Avisos: erro do bot, área que deixou de valer, ou o jogo fora do foco
    let aviso = '';
    if (bot.fase === 'erro') aviso = bot.mensagem;
    else if (calibracao && estadoJanela !== 'ok') aviso = AVISOS_JANELA[estadoJanela] || '';
    else if (bot.ativo && !comFoco) aviso = AVISO_FOCO;
    $('alerta').textContent = aviso;
    $('alerta').hidden = !aviso;
  };

  const desenhar = (dados) => {
    const { bot, calibracao: cal, janela, estatisticas } = dados;
    calibracao = cal;
    estadoJanela = janela.estado;
    comFoco = janela.com_foco !== false;
    botAtivo = bot.ativo;

    if (!ocupado) interruptor.checked = bot.ativo;
    $('mensagem').textContent = bot.mensagem;

    const fase = $('fase');
    fase.textContent = ROTULOS[bot.fase] || bot.fase;
    fase.dataset.fase = bot.fase;
    $('contagem').textContent = bot.fase === 'contagem' && bot.restante ? `Começa em ${bot.restante}s` : '';
    $('tempo').textContent = formatarTempo(bot.tempo);
    $('saltos').textContent = bot.saltos;
    $('abaixadas').textContent = bot.abaixadas;
    $('melhor').textContent = estatisticas.total ? formatarTempo(estatisticas.melhor_duracao) : '—';

    renderizar(bot);
  };

  // Dá o foco ao jogo para a barra de espaço do bot chegar no dinossauro
  const focarJogo = () => {
    jogo.focus();
    try {
      jogo.contentWindow?.focus();
    } catch {
      /* o navegador pode recusar; clicar no jogo também resolve */
    }
  };

  const sincronizar = async () => {
    try {
      const m = medidas();
      const consulta = new URLSearchParams({
        x: m.x, y: m.y, w: m.w, h: m.h,
        visivel: m.visivel ? '1' : '0',
        foco: m.foco ? '1' : '0',
      });
      desenhar(await api(`/status?${consulta}`));
      // Com o bot ligado, a página devolve o foco ao jogo se ele se perdeu dentro da própria página
      if (botAtivo && document.hasFocus() && document.activeElement !== jogo) focarJogo();
    } catch {
      $('mensagem').textContent = 'Sem resposta do servidor. Confira se o "python run.py" está rodando.';
    }
  };

  // ----- Passo 1: começar o jogo -----
  botaoComecar.addEventListener('click', async () => {
    focarJogo();
    try {
      await api('/jogo/comecar', { method: 'POST' });
      progresso.comecou = true;
      toast('Jogo iniciado. Quando o dinossauro estiver no chão, clique em Pausar.');
    } catch (erro) {
      toast(erro.message, 'erro');
    }
    await sincronizar();
  });

  // ----- Passo 2: pausar -----
  botaoPausar.addEventListener('click', () => {
    // Clicar fora do jogo tira o foco dele, e o navegador pausa o dinossauro
    document.activeElement?.blur();
    progresso.pausou = true;
    toast('Jogo pausado. Se for recalibrar, clique em Calibrar a área do jogo.');
    sincronizar();
  });

  // ----- Passo 3: calibração com três cliques -----
  const mostrarPasso = () => {
    const passo = PASSOS_CALIBRACAO[calibrando.pontos.length];
    $('passo-titulo').textContent = passo.titulo;
    $('passo-texto').textContent = passo.texto;
  };

  const cancelarCalibracao = (mensagem = 'Calibração cancelada.') => {
    calibrando = null;
    overlay.hidden = true;
    toast(mensagem, 'aviso');
  };

  // Espera a tela repintar sem a sobreposição antes de o servidor olhar a área
  const esperarPintura = () => new Promise((resolve) => {
    requestAnimationFrame(() => requestAnimationFrame(() => setTimeout(resolve, 120)));
  });

  botaoCalibrar.addEventListener('click', () => {
    calibrando = { pontos: [] };
    mostrarPasso();
    overlay.hidden = false;
  });

  overlay.addEventListener('mousemove', (evento) => {
    const r = overlay.getBoundingClientRect();
    $('mira-h').style.top = `${evento.clientY - r.top}px`;
    $('mira-v').style.left = `${evento.clientX - r.left}px`;
  });

  overlay.addEventListener('click', async (evento) => {
    if (!calibrando || evento.target.closest('.overlay-banner')) return;
    calibrando.pontos.push({
      x: Math.round(evento.screenX * dpr()),
      y: Math.round(evento.screenY * dpr()),
    });
    if (calibrando.pontos.length < PASSOS_CALIBRACAO.length) {
      mostrarPasso();
      return;
    }
    const [topo, pe, frente] = calibrando.pontos;
    calibrando = null;
    overlay.hidden = true;
    const m = medidas();
    await esperarPintura();
    try {
      await api('/calibracao', {
        method: 'POST',
        body: JSON.stringify({ topo, pe, frente, origem: m.origem, tamanho: { w: m.w, h: m.h } }),
      });
      toast('Área do jogo calibrada e salva!');
      await sincronizar();
      await mostrarPrevia();
    } catch (erro) {
      toast(erro.message, 'erro');
    }
  });

  $('cancelar-calibracao').addEventListener('click', () => cancelarCalibracao());
  document.addEventListener('keydown', (evento) => {
    if (evento.key === 'Escape' && calibrando) cancelarCalibracao();
  });

  // ----- Passo 4: ligar e desligar o bot -----
  interruptor.addEventListener('change', async () => {
    ocupado = true;
    try {
      if (interruptor.checked) {
        // O clique no interruptor tira o foco do jogo. Devolve o foco e avisa o servidor antes de ligar:
        // senão ele recusa com "sem foco" por causa de uma leitura de antes do clique.
        focarJogo();
        await sincronizar();
        await api('/bot/iniciar', { method: 'POST' });
        focarJogo();
        toast('Bot ligado. Começa em 3 segundos.');
      } else {
        await api('/bot/parar', { method: 'POST' });
        toast('Bot desligado. A calibração continua salva para a próxima vez.', 'aviso');
      }
    } catch (erro) {
      interruptor.checked = !interruptor.checked;
      toast(erro.message, 'erro');
    } finally {
      ocupado = false;
      if (!interruptor.checked) interruptor.blur();
      await sincronizar();
    }
  });

  // ----- Prévia -----
  const mostrarPrevia = async () => {
    botaoPrevia.disabled = true;
    try {
      const dados = await api('/previa');
      $('previa-imagem').src = dados.imagem;
      $('previa-legenda').textContent =
        'Linha vermelha: frente do dinossauro. Verde: obstáculos para pular (cactos e pterodáctilos baixos). '
        + 'Amarelo: pterodáctilos na altura da cabeça (abaixar). Cinza: passam por cima e são ignorados. '
        + `Agora: pular ${dados.pular ? 'detectado' : 'livre'}, abaixar ${dados.abaixar ? 'detectado' : 'livre'}. `
        + `Imagem de referência: ${dados.referencia ? 'confere' : 'não confere'}.`;
      $('previa').hidden = false;
    } catch (erro) {
      toast(erro.message, 'erro');
    } finally {
      botaoPrevia.disabled = false;
    }
  };
  botaoPrevia.addEventListener('click', () => mostrarPrevia());

  sincronizar();
  setInterval(sincronizar, 700);
})();
