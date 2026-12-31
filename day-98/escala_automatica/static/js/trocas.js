/* Trocas de plantão: lista candidatos, valida e pede senhas quando necessário. */
(function () {
  const { api, toast } = window.Escala;
  const selPlantao = document.getElementById("troca-plantao");
  const selDestino = document.getElementById("troca-destino");
  const blocoSenhas = document.getElementById("bloco-senhas");
  const lista = document.getElementById("lista-candidatos");
  const erroEl = document.getElementById("troca-erro");
  const form = document.getElementById("form-troca");

  function cardCandidato(c) {
    const div = document.createElement("div");
    div.className = "candidato" + (c.permitido ? "" : " bloqueado");

    const nome = document.createElement("strong");
    nome.textContent = c.nome;

    const meta = document.createElement("small");
    meta.textContent = `${c.horas_mes} h no mês`;

    const badge = document.createElement("span");
    badge.className = "badge " + (c.permitido ? (c.exige_senhas ? "badge-alerta" : "badge-ok") : "badge-erro");
    badge.textContent = c.permitido ? (c.exige_senhas ? "Exige senhas" : "Disponível") : "Bloqueado";

    div.append(nome, meta, badge);
    if (c.motivos && c.motivos.length) {
      const motivo = document.createElement("small");
      motivo.textContent = c.motivos.join(" · ");
      div.appendChild(motivo);
    }
    return div;
  }

  function resetarDestino(texto) {
    selDestino.innerHTML = "";
    const opt = document.createElement("option");
    opt.value = "";
    opt.textContent = texto;
    selDestino.appendChild(opt);
    selDestino.disabled = true;
    blocoSenhas.hidden = true;
  }

  selPlantao.addEventListener("change", async () => {
    erroEl.hidden = true;
    if (!selPlantao.value) {
      resetarDestino("Escolha primeiro o plantão");
      lista.innerHTML = '<p class="vazio">Escolha um plantão para ver os candidatos.</p>';
      return;
    }
    resetarDestino("Carregando…");
    try {
      const candidatos = await api(`/api/plantoes/${selPlantao.value}/candidatos`);
      resetarDestino("Selecione o médico…");
      selDestino.disabled = false;
      lista.innerHTML = "";
      candidatos.forEach((c) => {
        const opt = document.createElement("option");
        opt.value = c.id;
        opt.dataset.senhas = c.exige_senhas ? "1" : "0";
        opt.textContent = c.permitido
          ? `${c.nome}${c.exige_senhas ? " (exige senhas)" : ""}`
          : `${c.nome} (bloqueado)`;
        opt.disabled = !c.permitido;
        selDestino.appendChild(opt);
        lista.appendChild(cardCandidato(c));
      });
    } catch (erro) {
      resetarDestino("Não foi possível carregar");
      toast(erro.message, "erro");
    }
  });

  selDestino.addEventListener("change", () => {
    const opt = selDestino.selectedOptions[0];
    blocoSenhas.hidden = !(opt && opt.dataset.senhas === "1");
  });

  form.addEventListener("submit", async (evento) => {
    evento.preventDefault();
    erroEl.hidden = true;
    if (!selPlantao.value || !selDestino.value) {
      erroEl.textContent = "Selecione o plantão e quem vai assumir.";
      erroEl.hidden = false;
      return;
    }
    const corpo = { plantao_id: Number(selPlantao.value), destino_id: Number(selDestino.value) };
    if (!blocoSenhas.hidden) {
      corpo.senha_origem = document.getElementById("senha-origem").value;
      corpo.senha_destino = document.getElementById("senha-destino").value;
    }
    try {
      await api("/api/trocas", { method: "POST", body: corpo });
      window.Escala.depoisDoRecarregar("Troca realizada com sucesso!");
      window.location.reload();
    } catch (erro) {
      if (erro.dados && erro.dados.codigo === "SENHAS_NECESSARIAS") blocoSenhas.hidden = false;
      const motivos = (erro.dados && erro.dados.motivos) || [];
      erroEl.textContent = [erro.message, ...motivos].join(" ");
      erroEl.hidden = false;
    }
  });
})();
