/* Painel da escala: gerar, confirmar e ajustar plantões. */
(function () {
  const { api, toast, abrirModal, fecharModal, depoisDoRecarregar } = window.Escala;
  const ano = Number(document.body.dataset.ano);
  const mes = Number(document.body.dataset.mes);

  document.querySelectorAll("[data-acao]").forEach((botao) => {
    botao.addEventListener("click", async () => {
      botao.disabled = true;
      try {
        if (botao.dataset.acao === "gerar") {
          const { resumo } = await api("/api/escala/gerar", { method: "POST", body: { ano, mes } });
          const aviso = resumo.descobertos
            ? `${resumo.descobertos} vaga(s) sem médico.`
            : "Todas as vagas cobertas.";
          depoisDoRecarregar(`Escala gerada: ${resumo.criados} plantões. ${aviso}`,
                             resumo.descobertos ? "aviso" : "ok");
        } else {
          const r = await api("/api/escala/confirmar", { method: "POST", body: { ano, mes } });
          depoisDoRecarregar(`${r.confirmados} plantões confirmados.`);
        }
        window.location.reload();
      } catch (erro) {
        toast(erro.message, "erro");
        botao.disabled = false;
      }
    });
  });

  document.querySelectorAll("[data-ajustar]").forEach((botao) => {
    botao.addEventListener("click", () => {
      document.getElementById("ajuste-id").value = botao.dataset.ajustar;
      document.getElementById("ajuste-titulo").textContent = `Ajustar · ${botao.dataset.titulo}`;
      document.getElementById("ajuste-medico").value = botao.dataset.medico || "";
      document.getElementById("ajuste-erro").hidden = true;
      abrirModal("modal-ajuste");
    });
  });

  document.getElementById("form-ajuste").addEventListener("submit", async (evento) => {
    evento.preventDefault();
    const id = document.getElementById("ajuste-id").value;
    const valor = document.getElementById("ajuste-medico").value;
    const erroEl = document.getElementById("ajuste-erro");
    try {
      await api(`/api/plantoes/${id}`, {
        method: "PATCH",
        body: { medico_id: valor ? Number(valor) : null },
      });
      fecharModal(document.getElementById("modal-ajuste"));
      depoisDoRecarregar("Ajuste salvo com sucesso.");
      window.location.reload();
    } catch (erro) {
      const motivos = (erro.dados && erro.dados.motivos) || [];
      erroEl.textContent = [erro.message, ...motivos].join(" ");
      erroEl.hidden = false;
    }
  });
})();
