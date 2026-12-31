/* Rex Automatizado: utilidades compartilhadas pelas páginas */
(() => {
  const api = async (caminho, opcoes = {}) => {
    const resposta = await fetch(`/api${caminho}`, {
      headers: { 'Content-Type': 'application/json' },
      ...opcoes,
    });
    const dados = await resposta.json().catch(() => ({}));
    if (!resposta.ok) throw new Error(dados.erro || `Erro ${resposta.status}`);
    return dados;
  };

  const formatarTempo = (segundos) => {
    const s = Number(segundos) || 0;
    const minutos = Math.floor(s / 60);
    const resto = (s % 60).toFixed(1).padStart(4, '0');
    return minutos ? `${minutos}m ${resto}s` : `${resto}s`;
  };

  const formatarData = (iso) =>
    new Date(iso).toLocaleString('pt-BR', { dateStyle: 'short', timeStyle: 'short' });

  const toast = (mensagem, tipo = 'ok') => {
    const area = document.getElementById('toasts');
    if (!area) return;
    const item = document.createElement('div');
    item.className = `toast toast-${tipo}`;
    item.textContent = mensagem;
    area.appendChild(item);
    setTimeout(() => item.remove(), 3800);
  };

  // Preenche qualquer elemento com data-stat (início e histórico)
  const preencherEstatisticas = async () => {
    const nodos = document.querySelectorAll('[data-stat]');
    if (!nodos.length) return;
    try {
      const est = await api('/estatisticas');
      nodos.forEach((el) => {
        const chave = el.dataset.stat;
        el.textContent = chave.includes('duracao') ? formatarTempo(est[chave]) : est[chave];
      });
    } catch (erro) {
      console.warn('Estatísticas indisponíveis:', erro);
    }
  };

  window.Rex = { api, toast, formatarTempo, formatarData };
  preencherEstatisticas();
})();
