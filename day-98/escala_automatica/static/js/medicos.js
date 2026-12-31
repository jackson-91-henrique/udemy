/* Médicos: cadastrar, alterar senha e remover. */
(function () {
  const { api, abrirModal, fecharModal, depoisDoRecarregar } = window.Escala;

  function mostrarErro(elemento, erro) {
    const motivos = (erro.dados && erro.dados.motivos) || [];
    elemento.textContent = [erro.message, ...motivos].join(" ");
    elemento.hidden = false;
  }

  // ----- Cadastrar médico -----
  const formNovo = document.getElementById("form-novo-medico");
  const erroNovo = document.getElementById("novo-erro");

  document.getElementById("abrir-novo-medico").addEventListener("click", () => {
    formNovo.reset();
    erroNovo.hidden = true;
    abrirModal("modal-novo-medico");
  });

  formNovo.addEventListener("submit", async (evento) => {
    evento.preventDefault();
    const dados = new FormData(formNovo);
    const botao = formNovo.querySelector('button[type="submit"]');
    botao.disabled = true;
    try {
      const medico = await api("/api/medicos", {
        method: "POST",
        body: {
          nome: dados.get("nome"),
          crm_numero: dados.get("crm_numero"),
          uf: dados.get("uf"),
          especialidade: dados.get("especialidade"),
          senha: dados.get("senha"),
          confirmar_senha: dados.get("confirmar_senha"),
        },
      });
      fecharModal(document.getElementById("modal-novo-medico"));
      depoisDoRecarregar(`${medico.nome} cadastrado (${medico.crm}). Gere a escala para incluí-lo nos plantões.`);
      window.location.reload();
    } catch (erro) {
      mostrarErro(erroNovo, erro);
    } finally {
      botao.disabled = false;
    }
  });

  // ----- Alterar senha -----
  const formSenha = document.getElementById("form-senha");
  const erroSenha = document.getElementById("senha-erro");

  document.querySelectorAll("[data-senha]").forEach((botao) => {
    botao.addEventListener("click", () => {
      formSenha.reset();
      document.getElementById("senha-medico-id").value = botao.dataset.senha;
      document.getElementById("senha-medico-nome").textContent = `Médico: ${botao.dataset.nome}`;
      erroSenha.hidden = true;
      abrirModal("modal-senha");
    });
  });

  formSenha.addEventListener("submit", async (evento) => {
    evento.preventDefault();
    const id = document.getElementById("senha-medico-id").value;
    const dados = new FormData(formSenha);
    const botao = formSenha.querySelector('button[type="submit"]');
    botao.disabled = true;
    try {
      await api(`/api/medicos/${id}/senha`, {
        method: "POST",
        body: {
          senha_atual: dados.get("senha_atual"),
          senha_nova: dados.get("senha_nova"),
          confirmar_senha: dados.get("confirmar_senha"),
        },
      });
      fecharModal(document.getElementById("modal-senha"));
      depoisDoRecarregar("Senha alterada com sucesso.");
      window.location.reload();
    } catch (erro) {
      mostrarErro(erroSenha, erro);
    } finally {
      botao.disabled = false;
    }
  });

  // ----- Remover médico -----
  const erroRemover = document.getElementById("remover-erro");
  const botaoRemover = document.getElementById("btn-confirmar-remocao");
  let idParaRemover = null;

  document.querySelectorAll("[data-remover]").forEach((botao) => {
    botao.addEventListener("click", () => {
      idParaRemover = botao.dataset.remover;
      document.getElementById("remover-texto").textContent = `Remover ${botao.dataset.nome} do cadastro?`;
      erroRemover.hidden = true;
      abrirModal("modal-remover");
    });
  });

  botaoRemover.addEventListener("click", async () => {
    botaoRemover.disabled = true;
    try {
      const r = await api(`/api/medicos/${idParaRemover}`, { method: "DELETE" });
      fecharModal(document.getElementById("modal-remover"));
      const aviso = r.plantoes_liberados
        ? ` ${r.plantoes_liberados} plantão(ões) ficaram sem médico. Clique em "Gerar escala" para redistribuir.`
        : "";
      depoisDoRecarregar(r.mensagem + aviso, r.plantoes_liberados ? "aviso" : "ok");
      window.location.reload();
    } catch (erro) {
      mostrarErro(erroRemover, erro);
    } finally {
      botaoRemover.disabled = false;
    }
  });
})();
