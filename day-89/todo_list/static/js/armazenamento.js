/**
 * Armazenamento das listas em dois modos, com a mesma interface:
 * - ArmazenamentoApi: pessoa com conta. As listas ficam no banco de dados.
 * - ArmazenamentoLocal: visitante sem conta. As listas ficam no navegador.
 */
import { obterCsrfToken } from './comum.js';

export const CHAVE_CONVIDADO = 'todolist.listas.convidado';

const mesmoId = (a, b) => String(a) === String(b);

export class ArmazenamentoApi {
  async _requisicao(metodo, caminho, corpo) {
    const resposta = await fetch(`/api${caminho}`, {
      method: metodo,
      credentials: 'same-origin',
      headers: {
        Accept: 'application/json',
        'Content-Type': 'application/json',
        'X-CSRFToken': obterCsrfToken(),
      },
      body: corpo === undefined ? undefined : JSON.stringify(corpo),
    });

    const conteudo = resposta.status === 204 ? null : await resposta.json().catch(() => null);
    if (!resposta.ok) {
      throw new Error(conteudo?.erro || 'Não foi possível concluir a ação. Tente novamente.');
    }
    return conteudo;
  }

  listar() {
    return this._requisicao('GET', '/listas');
  }

  criarLista({ nome, modeloId = null, publica = false }) {
    return this._requisicao('POST', '/listas', { nome, modelo: modeloId, publica });
  }

  copiarLista(lista, publica = false) {
    return this._requisicao('POST', `/listas/${lista.id}/copiar`, { publica });
  }

  alterarPublicacao(listaId, publica) {
    return this._requisicao('PATCH', `/listas/${listaId}`, { publica });
  }

  excluirLista(listaId) {
    return this._requisicao('DELETE', `/listas/${listaId}`);
  }

  limparConcluidas(listaId) {
    return this._requisicao('POST', `/listas/${listaId}/limpar-concluidas`, {});
  }

  adicionarTarefa(listaId, texto) {
    return this._requisicao('POST', `/listas/${listaId}/tarefas`, { texto });
  }

  alternarTarefa(tarefaId, concluida) {
    return this._requisicao('PATCH', `/tarefas/${tarefaId}`, { concluida });
  }

  excluirTarefa(tarefaId) {
    return this._requisicao('DELETE', `/tarefas/${tarefaId}`);
  }

  importar(listas) {
    return this._requisicao('POST', '/listas/importar', { listas });
  }
}

export class ArmazenamentoLocal {
  constructor(modelos = []) {
    this.modelos = modelos;
  }

  /** Lê as listas guardadas no navegador. */
  static lerNoNavegador() {
    try {
      const valor = JSON.parse(localStorage.getItem(CHAVE_CONVIDADO));
      return Array.isArray(valor) ? valor : [];
    } catch {
      return [];
    }
  }

  /** Remove da lista local somente as listas que já foram importadas com sucesso. */
  static removerNoNavegador(ids) {
    const restantes = ArmazenamentoLocal.lerNoNavegador()
      .filter((lista) => !ids.some((id) => mesmoId(id, lista.id)));
    if (restantes.length === 0) {
      localStorage.removeItem(CHAVE_CONVIDADO);
    } else {
      localStorage.setItem(CHAVE_CONVIDADO, JSON.stringify(restantes));
    }
  }

  _salvar(listas) {
    localStorage.setItem(CHAVE_CONVIDADO, JSON.stringify(listas));
  }

  _novoId() {
    return `${Date.now().toString(36)}${Math.random().toString(36).slice(2, 8)}`;
  }

  async listar() {
    return ArmazenamentoLocal.lerNoNavegador();
  }

  /** Visitantes não publicam listas: o parâmetro 'publica' é ignorado. */
  async criarLista({ nome, modeloId = null } = {}) {
    const modelo = modeloId ? this.modelos.find((item) => mesmoId(item.id, modeloId)) : null;
    const lista = {
      id: this._novoId(),
      nome,
      publica: false,
      tarefas: (modelo ? modelo.tarefas : []).map((texto) => ({
        id: this._novoId(),
        texto,
        concluida: false,
      })),
    };
    const listas = await this.listar();
    listas.push(lista);
    this._salvar(listas);
    return lista;
  }

  /** Copia uma lista (por exemplo, uma lista pública) para o navegador, com tarefas pendentes. */
  async copiarLista(lista) {
    const copia = {
      id: this._novoId(),
      nome: lista.nome,
      publica: false,
      tarefas: lista.tarefas.map((tarefa) => ({
        id: this._novoId(),
        texto: tarefa.texto,
        concluida: false,
      })),
    };
    const listas = await this.listar();
    listas.push(copia);
    this._salvar(listas);
    return copia;
  }

  async excluirLista(listaId) {
    const listas = (await this.listar()).filter((item) => !mesmoId(item.id, listaId));
    this._salvar(listas);
  }

  async limparConcluidas(listaId) {
    const listas = await this.listar();
    const lista = listas.find((item) => mesmoId(item.id, listaId));
    if (!lista) throw new Error('Lista não encontrada.');
    lista.tarefas = lista.tarefas.filter((tarefa) => !tarefa.concluida);
    this._salvar(listas);
    return lista;
  }

  async adicionarTarefa(listaId, texto) {
    const listas = await this.listar();
    const lista = listas.find((item) => mesmoId(item.id, listaId));
    if (!lista) throw new Error('Lista não encontrada.');
    const tarefa = { id: this._novoId(), texto, concluida: false };
    lista.tarefas.push(tarefa);
    this._salvar(listas);
    return tarefa;
  }

  async alternarTarefa(tarefaId, concluida) {
    const listas = await this.listar();
    const tarefa = listas.flatMap((lista) => lista.tarefas)
      .find((item) => mesmoId(item.id, tarefaId));
    if (!tarefa) throw new Error('Tarefa não encontrada.');
    tarefa.concluida = Boolean(concluida);
    this._salvar(listas);
    return tarefa;
  }

  async excluirTarefa(tarefaId) {
    const listas = await this.listar();
    listas.forEach((lista) => {
      lista.tarefas = lista.tarefas.filter((item) => !mesmoId(item.id, tarefaId));
    });
    this._salvar(listas);
  }
}
