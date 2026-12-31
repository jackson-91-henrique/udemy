/**
 * Utilidades compartilhadas pela tela de listas.
 */

/** Atalho para document.querySelector. */
export const $ = (seletor, raiz = document) => raiz.querySelector(seletor);

/** Escapa texto para uso seguro em HTML e em atributos. */
export function escaparHtml(valor) {
  return String(valor ?? '').replace(/[&<>"']/g, (caractere) => (
    { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[caractere]
  ));
}

/** Lê o token CSRF publicado na meta tag da página. */
export function obterCsrfToken() {
  const meta = document.querySelector('meta[name="csrf-token"]');
  return meta ? meta.content : '';
}

/** Lê o JSON embutido na página pelo servidor. */
export function lerDadosIniciais(id) {
  const elemento = document.getElementById(id);
  if (!elemento) return {};
  try {
    return JSON.parse(elemento.textContent) ?? {};
  } catch {
    return {};
  }
}

/** Mostra um aviso temporário no canto da tela. */
export function mostrarAviso(mensagem, tipo = 'sucesso') {
  const container = document.getElementById('avisos');
  if (!container) return;
  const aviso = document.createElement('div');
  aviso.className = `aviso aviso--${tipo}`;
  aviso.setAttribute('role', 'status');
  aviso.textContent = mensagem;
  container.append(aviso);
  setTimeout(() => aviso.remove(), 3200);
}

/**
 * Abre um diálogo modal com botões de escolha.
 * Resolve com o 'valor' do botão escolhido, ou null se a pessoa cancelar (Cancelar ou Esc).
 */
export function abrirDialogo({ titulo, mensagem = '', opcoes = [] }) {
  return new Promise((resolver) => {
    const dialogo = document.createElement('dialog');
    dialogo.className = 'dialogo';
    dialogo.setAttribute('aria-label', titulo);

    const botoes = opcoes.map((opcao) => (
      `<button type="submit" class="btn btn--${escaparHtml(opcao.estilo ?? 'primary')}" `
      + `value="${escaparHtml(opcao.valor)}">${escaparHtml(opcao.texto)}</button>`
    )).join('');

    dialogo.innerHTML = `
      <form method="dialog" class="dialogo__corpo">
        <h2 class="dialogo__titulo">${escaparHtml(titulo)}</h2>
        ${mensagem ? `<p class="texto-suave">${escaparHtml(mensagem)}</p>` : ''}
        <div class="dialogo__acoes">
          <button type="submit" class="btn btn--ghost" value="">Cancelar</button>
          ${botoes}
        </div>
      </form>`;

    dialogo.addEventListener('close', () => {
      const valor = dialogo.returnValue;
      dialogo.remove();
      resolver(valor || null);
    }, { once: true });

    document.body.append(dialogo);
    dialogo.showModal();
  });
}

/** Pergunta de confirmação. Resolve true só se a pessoa confirmar. */
export async function confirmar(mensagem, { titulo = 'Confirmar ação', textoBotao = 'Confirmar', perigo = false } = {}) {
  const valor = await abrirDialogo({
    titulo,
    mensagem,
    opcoes: [{ valor: 'confirmar', texto: textoBotao, estilo: perigo ? 'perigo' : 'primary' }],
  });
  return valor === 'confirmar';
}
