/* Página Histórico: lista as partidas e permite apagar tudo */
(() => {
  const { api, toast, formatarTempo, formatarData } = window.Rex;
  const corpo = document.getElementById('corpo-tabela');

  const carregar = async () => {
    const { partidas } = await api('/partidas');
    corpo.innerHTML = partidas.length
      ? partidas.map((p) => `
          <tr>
            <td>#${p.id}</td>
            <td>${formatarData(p.iniciada_em)}</td>
            <td>${formatarTempo(p.duracao_s)}</td>
            <td>${p.saltos}</td>
            <td>${p.abaixadas}</td>
          </tr>`).join('')
      : '<tr><td colspan="5" class="vazio">Nenhuma partida registrada ainda. Ligue o AI/Bot Mode!</td></tr>';
  };

  document.getElementById('atualizar').addEventListener('click', () => carregar().catch((e) => toast(e.message, 'erro')));

  document.getElementById('apagar').addEventListener('click', async () => {
    if (!confirm('Apagar todo o histórico de partidas?')) return;
    try {
      await api('/partidas', { method: 'DELETE' });
      toast('Histórico apagado.');
      await carregar();
    } catch (erro) {
      toast(erro.message, 'erro');
    }
  });

  carregar().catch(() => toast('Não consegui carregar o histórico.', 'erro'));
})();
