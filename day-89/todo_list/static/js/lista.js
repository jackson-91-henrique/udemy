/**
 * Tela "Listas": suas listas, listas prontas e listas da comunidade.
 *
 * Onde cada lista fica salva:
 * - Com conta: no banco de dados (tabela "listas"), pela API /api.
 * - Sem conta: no navegador desta pessoa (localStorage), somente neste aparelho.
 * - Listas públicas de outras pessoas: no banco de dados, somente leitura.
 */
import { ArmazenamentoApi, ArmazenamentoLocal } from './armazenamento.js';
import { $, abrirDialogo, confirmar, escaparHtml, lerDadosIniciais, mostrarAviso } from './comum.js';

const dados = lerDadosIniciais('dados-iniciais');
const autenticado = Boolean(dados.autenticado);
const modelos = Array.isArray(dados.modelos) ? dados.modelos : [];
const armazenamento = autenticado ? new ArmazenamentoApi() : new ArmazenamentoLocal(modelos);
const TAMANHO_LOTE_IMPORTACAO = 50;

const estado = {
  minhas: Array.isArray(dados.listas) ? dados.listas : [], // listas desta pessoa (banco ou navegador)
  publicas: Array.isArray(dados.publicas) ? dados.publicas : [], // todas as listas públicas
  selecao: null, // { tipo: 'minha' | 'publica' | 'modelo', id }
  ocupado: false,
};

// ---------- Utilidades ----------

const mesmoId = (a, b) => String(a) === String(b);
const concluidas = (lista) => lista.tarefas.filter((tarefa) => tarefa.concluida).length;
const contar = (quantidade, singular, plural = `${singular}s`) => `${quantidade} ${quantidade === 1 ? singular : plural}`;
const autorDe = (lista) => (lista.autor ? lista.autor : 'alguém');

function resumoConclusao(feitas, total) {
  if (total === 0) return 'Sem tarefas';
  if (feitas === total) return 'Tudo concluído';
  return `${feitas} de ${total} ${total === 1 ? 'concluída' : 'concluídas'}`;
}

const selo = (texto, variante = '') => (
  `<span class="selo${variante ? ` selo--${variante}` : ''}">${escaparHtml(texto)}</span>`
);

function seloDeVisibilidade(lista) {
  if (!autenticado) return selo('Neste navegador');
  return lista.publica ? selo('Pública', 'publica') : selo('Privada');
}

// ---------- Busca e seleção ----------

const minhaPorId = (id) => estado.minhas.find((lista) => mesmoId(lista.id, id)) ?? null;
const publicaDeOutroPorId = (id) => estado.publicas.find((lista) => !lista.minha && mesmoId(lista.id, id)) ?? null;
const modeloPorId = (id) => modelos.find((modelo) => mesmoId(modelo.id, id)) ?? null;

/** Modelo pronto no mesmo formato das listas, para exibir e criar cópias. */
function modeloComoLista(modelo) {
  return {
    id: modelo.id,
    nome: modelo.nome,
    descricao: modelo.descricao,
    publica: false,
    autor: '',
    tarefas: modelo.tarefas.map((texto) => ({ id: null, texto, concluida: false })),
  };
}

/** Item atualmente aberto no painel principal, ou null. */
function itemSelecionado() {
  const selecao = estado.selecao;
  if (!selecao) return null;
  if (selecao.tipo === 'minha') {
    const lista = minhaPorId(selecao.id);
    return lista ? { tipo: 'minha', lista } : null;
  }
  if (selecao.tipo === 'publica') {
    const lista = publicaDeOutroPorId(selecao.id);
    return lista ? { tipo: 'publica', lista } : null;
  }
  if (selecao.tipo === 'modelo') {
    const modelo = modeloPorId(selecao.id);
    return modelo ? { tipo: 'modelo', lista: modeloComoLista(modelo) } : null;
  }
  return null;
}

function adicionarMinha(lista) {
  estado.minhas = [...estado.minhas, lista];
  estado.selecao = { tipo: 'minha', id: lista.id };
}

function substituirMinha(atualizada) {
  estado.minhas = estado.minhas.map((lista) => (mesmoId(lista.id, atualizada.id) ? atualizada : lista));
}

/** Busca as listas públicas mais recentes no servidor (pode ser feito sem login). */
async function atualizarPublicas() {
  try {
    const resposta = await fetch('/api/listas/publicas', { headers: { Accept: 'application/json' } });
    if (resposta.ok) estado.publicas = await resposta.json();
  } catch {
    // Sem conexão: mantém a última lista conhecida.
  }
}

/** Executa uma ação assíncrona evitando cliques repetidos e mostrando erros. */
async function executar(acao) {
  if (estado.ocupado) return;
  estado.ocupado = true;
  try {
    await acao();
  } catch (erro) {
    mostrarAviso(erro.message || 'Algo deu errado. Tente novamente.', 'erro');
  } finally {
    estado.ocupado = false;
  }
}

/** Pergunta se a lista deve ficar pública. Visitantes não publicam: resolve false sem perguntar. */
async function escolherVisibilidade(titulo) {
  if (!autenticado) return false;
  const escolha = await abrirDialogo({
    titulo,
    mensagem: 'Listas públicas aparecem em Listas prontas para todas as pessoas. Você pode mudar isso a qualquer momento.',
    opcoes: [
      { valor: 'privada', texto: 'Manter privada', estilo: 'outline' },
      { valor: 'publica', texto: 'Tornar pública', estilo: 'primary' },
    ],
  });
  if (escolha === null) return null;
  return escolha === 'publica';
}

// ---------- Renderização: colunas laterais ----------

function itemHtml({ tipo, id, nome, meta, selos = '' }) {
  const ativo = Boolean(estado.selecao && estado.selecao.tipo === tipo && mesmoId(estado.selecao.id, id));
  return `
    <li>
      <button type="button" class="item-lista${ativo ? ' item-lista--ativo' : ''}"
              data-tipo="${tipo}" data-id="${escaparHtml(id)}"${ativo ? ' aria-current="true"' : ''}>
        <span class="item-lista__topo">
          <span class="item-lista__nome">${escaparHtml(nome)}</span>
          ${selos ? `<span class="item-lista__selos">${selos}</span>` : ''}
        </span>
        <span class="item-lista__meta">${escaparHtml(meta)}</span>
      </button>
    </li>`;
}

function renderizarSuasListas() {
  $('#contagem-suas-listas').textContent = String(estado.minhas.length);
  $('#sem-suas-listas').hidden = estado.minhas.length > 0;
  $('#lista-suas').innerHTML = estado.minhas.map((lista) => itemHtml({
    tipo: 'minha',
    id: lista.id,
    nome: lista.nome,
    meta: resumoConclusao(concluidas(lista), lista.tarefas.length),
    selos: seloDeVisibilidade(lista),
  })).join('');
}

function renderizarListasProntas() {
  // Listas públicas: as suas (vindas de 'minhas', sempre atualizadas) e as de outras pessoas.
  const suasPublicas = estado.minhas.filter((lista) => lista.publica);
  const deOutras = estado.publicas.filter((lista) => !lista.minha);

  const comunidade = [
    ...suasPublicas.map((lista) => itemHtml({
      tipo: 'minha',
      id: lista.id,
      nome: lista.nome,
      meta: `${contar(lista.tarefas.length, 'tarefa')} · por você`,
      selos: selo('Sua lista', 'sua'),
    })),
    ...deOutras.map((lista) => itemHtml({
      tipo: 'publica',
      id: lista.id,
      nome: lista.nome,
      meta: `${contar(lista.tarefas.length, 'tarefa')} · por ${autorDe(lista)}`,
    })),
  ];

  $('#modelos-prontos').innerHTML = modelos.map((modelo) => itemHtml({
    tipo: 'modelo',
    id: modelo.id,
    nome: modelo.nome,
    meta: `${contar(modelo.tarefas.length, 'tarefa')} · modelo pronto`,
  })).join('');

  $('#lista-comunidade').innerHTML = comunidade.join('');
  $('#sem-comunidade').hidden = comunidade.length > 0;
}

// ---------- Renderização: painel principal ----------

function selosDoDetalhe({ tipo, lista }) {
  if (tipo === 'modelo') return selo('Modelo pronto', 'modelo');
  if (tipo === 'publica') return selo('Pública', 'publica') + selo('Somente leitura');
  return seloDeVisibilidade(lista);
}

function textoDeAjuda({ tipo, lista }) {
  if (tipo === 'modelo') return 'Crie uma lista a partir deste modelo e depois personalize as tarefas.';
  if (tipo === 'publica') {
    return `Lista pública de ${autorDe(lista)}. Copie para as suas listas para marcar tarefas e personalizar.`;
  }
  if (!autenticado) return 'Fica salva somente neste navegador. Entre ou crie uma conta para publicá-la.';
  return lista.publica
    ? 'Qualquer pessoa pode ver e copiar esta lista em Listas prontas.'
    : 'Só você vê esta lista. Torne-a pública para aparecer em Listas prontas.';
}

function resumoDoDetalhe({ tipo, lista }) {
  if (tipo === 'minha') return resumoConclusao(concluidas(lista), lista.tarefas.length);
  if (tipo === 'modelo') return `${contar(lista.tarefas.length, 'tarefa')} neste modelo`;
  return `${contar(lista.tarefas.length, 'tarefa')} · por ${autorDe(lista)}`;
}

function tarefaEditavelHtml(tarefa) {
  const texto = escaparHtml(tarefa.texto);
  return `
    <li class="tarefa${tarefa.concluida ? ' tarefa--concluida' : ''}" data-tarefa-id="${escaparHtml(tarefa.id)}">
      <label class="tarefa__rotulo">
        <input type="checkbox" class="visualmente-oculto" data-acao="alternar"${tarefa.concluida ? ' checked' : ''}>
        <span class="tarefa__caixa" aria-hidden="true"></span>
        <span class="tarefa__texto">${texto}</span>
      </label>
      <button type="button" class="btn btn--ghost btn--icone tarefa__excluir" data-acao="excluir"
              aria-label="Excluir a tarefa ${texto}" title="Excluir tarefa">&times;</button>
    </li>`;
}

function tarefaLeituraHtml(tarefa) {
  return `
    <li class="tarefa tarefa--leitura${tarefa.concluida ? ' tarefa--concluida' : ''}">
      <span class="tarefa__marca" aria-hidden="true"></span>
      <span class="tarefa__texto">${escaparHtml(tarefa.texto)}</span>
    </li>`;
}

function renderizarDetalhe() {
  const item = itemSelecionado();
  $('#estado-sem-lista').hidden = Boolean(item);
  $('#detalhe').hidden = !item;
  if (!item) return;

  const { tipo, lista } = item;
  const editavel = tipo === 'minha';
  const total = lista.tarefas.length;
  const feitas = concluidas(lista);

  $('#selos-detalhe').innerHTML = selosDoDetalhe(item);
  $('#titulo-detalhe').textContent = lista.nome;
  $('#resumo-detalhe').textContent = resumoDoDetalhe(item);
  $('#ajuda-detalhe').textContent = textoDeAjuda(item);

  // Botão de publicar/tirar de público: em cada lista da pessoa logada.
  const botaoPublicar = $('#btn-publicar');
  botaoPublicar.hidden = !(editavel && autenticado);
  if (!botaoPublicar.hidden) {
    botaoPublicar.textContent = lista.publica ? 'Tirar de público' : 'Tornar pública';
    botaoPublicar.className = lista.publica
      ? 'btn btn--outline btn--pequeno'
      : 'btn btn--primary btn--pequeno';
  }

  const botaoCopiar = $('#btn-copiar');
  botaoCopiar.hidden = editavel;
  botaoCopiar.textContent = tipo === 'modelo' ? 'Criar esta lista' : 'Copiar para minhas listas';

  $('#btn-limpar-concluidas').hidden = !editavel;
  $('#btn-limpar-concluidas').disabled = feitas === 0;
  $('#btn-excluir-lista').hidden = !editavel;

  $('#progresso').hidden = !editavel;
  $('#barra-progresso').style.width = total && editavel ? `${Math.round((feitas / total) * 100)}%` : '0%';
  $('#form-tarefa').hidden = !editavel;

  $('#tarefas').innerHTML = lista.tarefas
    .map((tarefa) => (editavel ? tarefaEditavelHtml(tarefa) : tarefaLeituraHtml(tarefa)))
    .join('');
  $('#sem-tarefas').hidden = total > 0;
  $('#sem-tarefas').textContent = editavel
    ? 'Nenhuma tarefa por aqui. Adicione a primeira acima.'
    : 'Esta lista ainda não tem tarefas.';
}

function renderizarTudo() {
  renderizarSuasListas();
  renderizarListasProntas();
  renderizarDetalhe();
}

// ---------- Ações ----------

/** Traz a lista pública mais recente do servidor e atualiza o painel. */
function sincronizarComunidade() {
  return atualizarPublicas();
}

/** Converte as listas do navegador no formato aceito pela API de importação. */
function paraPayloadImportacao(listas) {
  return listas.map((lista) => ({
    nome: String(lista.nome ?? '').slice(0, 100),
    tarefas: (lista.tarefas ?? []).map((tarefa) => ({
      texto: String(tarefa.texto ?? '').slice(0, 200),
      concluida: tarefa.concluida === true,
    })),
  }));
}

function mostrarBannerImportacao() {
  if (autenticado && ArmazenamentoLocal.lerNoNavegador().length > 0) {
    $('#banner-importacao').hidden = false;
  }
}

// Criar lista pelo formulário da coluna "Suas listas"
$('#form-nova-lista').addEventListener('submit', (evento) => {
  evento.preventDefault();
  const campo = $('#nome-nova-lista');
  const nome = campo.value.trim();
  if (!nome) {
    mostrarAviso('Dê um nome para a sua lista.', 'erro');
    return;
  }
  executar(async () => {
    const publica = await escolherVisibilidade('Deixar esta lista pública?');
    if (publica === null) return;
    const lista = await armazenamento.criarLista({ nome, publica });
    adicionarMinha(lista);
    campo.value = '';
    await sincronizarComunidade();
    renderizarTudo();
    mostrarAviso(publica ? `Lista "${nome}" criada e publicada.` : `Lista "${nome}" criada.`);
  });
});

// Escolher uma lista em qualquer uma das duas colunas
$('.painel-lateral').addEventListener('click', (evento) => {
  const botao = evento.target.closest('.item-lista');
  if (!botao) return;
  estado.selecao = { tipo: botao.dataset.tipo, id: botao.dataset.id };
  renderizarTudo();
});

// Criar a partir de um modelo ou copiar uma lista pública
$('#btn-copiar').addEventListener('click', () => {
  const item = itemSelecionado();
  if (!item || item.tipo === 'minha') return;
  executar(async () => {
    const titulo = item.tipo === 'modelo' ? 'Deixar esta lista pública?' : 'Deixar esta cópia pública?';
    const publica = await escolherVisibilidade(titulo);
    if (publica === null) return;
    const lista = item.tipo === 'modelo'
      ? await armazenamento.criarLista({ nome: item.lista.nome, modeloId: item.lista.id, publica })
      : await armazenamento.copiarLista(item.lista, publica);
    adicionarMinha(lista);
    await sincronizarComunidade();
    renderizarTudo();
    mostrarAviso(`Lista "${lista.nome}" criada${publica ? ' e publicada' : ''}.`);
  });
});

// Tornar pública ou tirar de público (só para a dona, com login)
$('#btn-publicar').addEventListener('click', () => {
  const item = itemSelecionado();
  if (!item || item.tipo !== 'minha' || !autenticado) return;
  const { lista } = item;
  const novaPublica = !lista.publica;
  executar(async () => {
    const atualizada = await armazenamento.alterarPublicacao(lista.id, novaPublica);
    substituirMinha(atualizada);
    await sincronizarComunidade();
    renderizarTudo();
    mostrarAviso(novaPublica ? 'Lista publicada em Listas prontas.' : 'Lista tirada de público.');
  });
});

// Adicionar tarefa
$('#form-tarefa').addEventListener('submit', (evento) => {
  evento.preventDefault();
  const item = itemSelecionado();
  if (!item || item.tipo !== 'minha') return;
  const campo = $('#texto-tarefa');
  const texto = campo.value.trim();
  if (!texto) {
    mostrarAviso('Digite o texto da tarefa.', 'erro');
    return;
  }
  const { lista } = item;
  executar(async () => {
    const tarefa = await armazenamento.adicionarTarefa(lista.id, texto);
    lista.tarefas.push(tarefa);
    campo.value = '';
    renderizarTudo();
    campo.focus();
  });
});

// Marcar ou desmarcar tarefa
$('#tarefas').addEventListener('change', (evento) => {
  const campo = evento.target;
  if (!campo.matches('[data-acao="alternar"]')) return;
  const item = itemSelecionado();
  if (!item || item.tipo !== 'minha') return;

  const id = campo.closest('[data-tarefa-id]').dataset.tarefaId;
  const tarefa = item.lista.tarefas.find((registro) => mesmoId(registro.id, id));
  if (!tarefa) return;

  const anterior = tarefa.concluida;
  tarefa.concluida = campo.checked;
  renderizarTudo();
  armazenamento.alternarTarefa(tarefa.id, tarefa.concluida).catch((erro) => {
    tarefa.concluida = anterior;
    renderizarTudo();
    mostrarAviso(erro.message, 'erro');
  });
});

// Excluir tarefa
$('#tarefas').addEventListener('click', (evento) => {
  const botao = evento.target.closest('[data-acao="excluir"]');
  if (!botao) return;
  const item = itemSelecionado();
  if (!item || item.tipo !== 'minha') return;

  const tarefaId = botao.closest('[data-tarefa-id]').dataset.tarefaId;
  executar(async () => {
    await armazenamento.excluirTarefa(tarefaId);
    item.lista.tarefas = item.lista.tarefas.filter((tarefa) => !mesmoId(tarefa.id, tarefaId));
    renderizarTudo();
  });
});

// Limpar tarefas concluídas
$('#btn-limpar-concluidas').addEventListener('click', async () => {
  const item = itemSelecionado();
  if (!item || item.tipo !== 'minha' || concluidas(item.lista) === 0) return;

  const confirmado = await confirmar('As tarefas concluídas desta lista serão removidas.', {
    titulo: 'Limpar concluídas',
    textoBotao: 'Limpar',
  });
  if (!confirmado) return;

  executar(async () => {
    const atualizada = await armazenamento.limparConcluidas(item.lista.id);
    substituirMinha(atualizada);
    await sincronizarComunidade();
    renderizarTudo();
    mostrarAviso('Tarefas concluídas removidas.');
  });
});

// Excluir a lista inteira
$('#btn-excluir-lista').addEventListener('click', async () => {
  const item = itemSelecionado();
  if (!item || item.tipo !== 'minha') return;
  const { lista } = item;

  const confirmado = await confirmar(
    `A lista "${lista.nome}" e todas as suas tarefas serão excluídas. Esta ação não pode ser desfeita.`,
    { titulo: 'Excluir lista', textoBotao: 'Excluir lista', perigo: true },
  );
  if (!confirmado) return;

  executar(async () => {
    await armazenamento.excluirLista(lista.id);
    estado.minhas = estado.minhas.filter((registro) => !mesmoId(registro.id, lista.id));
    estado.selecao = estado.minhas[0] ? { tipo: 'minha', id: estado.minhas[0].id } : null;
    await sincronizarComunidade();
    renderizarTudo();
    mostrarAviso('Lista excluída.');
  });
});

// Importar as listas criadas sem conta (uma vez logada)
$('#btn-importar').addEventListener('click', () => {
  executar(async () => {
    const locais = ArmazenamentoLocal.lerNoNavegador();
    // Lote a lote: se algo falhar, só o que já foi salvo sai do navegador.
    for (let inicio = 0; inicio < locais.length; inicio += TAMANHO_LOTE_IMPORTACAO) {
      const lote = locais.slice(inicio, inicio + TAMANHO_LOTE_IMPORTACAO);
      await armazenamento.importar(paraPayloadImportacao(lote));
      ArmazenamentoLocal.removerNoNavegador(lote.map((lista) => lista.id));
    }

    estado.minhas = await armazenamento.listar();
    estado.selecao = estado.minhas[0] ? { tipo: 'minha', id: estado.minhas[0].id } : estado.selecao;
    $('#banner-importacao').hidden = true;
    renderizarTudo();
    mostrarAviso('Suas listas foram salvas na sua conta.');
  });
});

$('#btn-ignorar-importacao').addEventListener('click', () => {
  $('#banner-importacao').hidden = true;
});

// ---------- Inicialização ----------

async function iniciar() {
  try {
    if (!autenticado) {
      estado.minhas = await armazenamento.listar();
    }
  } catch (erro) {
    estado.minhas = [];
    mostrarAviso(erro.message, 'erro');
  }
  estado.selecao = estado.minhas[0] ? { tipo: 'minha', id: estado.minhas[0].id } : null;
  mostrarBannerImportacao();
  renderizarTudo();
}

iniciar();
