(function () {
  const toast = document.getElementById("toast");
  const mensagem = document.getElementById("mensagem");
  const listaCores = document.getElementById("cores-salvas");
  const listaSalvas = document.getElementById("lista-salvas");
  const btnApagarCores = document.getElementById("btn-apagar-cores");
  const btnApagarConjuntos = document.getElementById("btn-apagar-conjuntos");
  const faixas = document.getElementById("cores-extraidas");
  const btnEscolhidas = document.getElementById("btn-salvar-escolhidas");
  let timer;

  function avisar(texto) {
    toast.textContent = texto;
    toast.classList.add("visivel");
    clearTimeout(timer);
    timer = setTimeout(() => toast.classList.remove("visivel"), 1600);
  }

  async function copiar(hex, botao) {
    try {
      await navigator.clipboard.writeText(hex);
    } catch (erro) {
      const area = document.createElement("textarea");
      area.value = hex;
      document.body.appendChild(area);
      area.select();
      document.execCommand("copy");
      area.remove();
    }
    botao.classList.remove("copiado");
    void botao.offsetWidth;
    botao.classList.add("copiado");
    avisar(`${hex} copiado!`);
  }

  function criarSwatch(hex) {
    const botao = document.createElement("button");
    botao.className = "swatch";
    botao.type = "button";
    botao.dataset.hex = hex;
    botao.style.background = hex;
    botao.title = `Copiar ${hex}`;
    const texto = document.createElement("span");
    texto.textContent = hex;
    botao.appendChild(texto);
    return botao;
  }

  function criarEscolha(classe, valor, texto) {
    const label = document.createElement("label");
    label.className = "escolha";
    const input = document.createElement("input");
    input.type = "checkbox";
    if (classe) input.className = classe;
    input.value = valor;
    label.append(input, ` ${texto}`);
    return label;
  }

  function criarItemSalvo(hex) {
    const item = document.createElement("div");
    item.className = "item-salvo";
    item.dataset.hex = hex;
    item.append(criarSwatch(hex), criarEscolha("sel-hex", hex, "Selecionar"));
    return item;
  }

  function criarCartaoSalvo(p) {
    const article = document.createElement("article");
    article.className = "paleta";
    article.dataset.id = p.id;
    const cabecalho = document.createElement("header");
    const titulo = document.createElement("h3");
    titulo.textContent = p.nome;
    cabecalho.append(titulo, criarEscolha("sel-conjunto", p.id, "Selecionar conjunto"));
    const grade = document.createElement("div");
    grade.className = "swatches";
    p.cores.forEach((hex) => {
      const item = document.createElement("div");
      item.className = "item-cor";
      item.append(criarSwatch(hex), criarEscolha("sel-cor", hex, "Selecionar"));
      grade.appendChild(item);
    });
    const acoes = document.createElement("div");
    acoes.className = "acoes";
    const botao = document.createElement("button");
    botao.className = "btn secundario btn-apagar-cartao";
    botao.type = "button";
    botao.disabled = true;
    botao.textContent = "Apagar cores selecionadas";
    acoes.appendChild(botao);
    article.append(cabecalho, grade, acoes);
    return article;
  }

  async function enviar(url, corpo) {
    const resposta = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(corpo),
    });
    const dados = await resposta.json().catch(() => ({}));
    if (!resposta.ok) throw new Error(dados.erro || "Não foi possível concluir a ação.");
    return dados;
  }

  function atualizarEscolhidas() {
    if (!faixas) return;
    const n = faixas.querySelectorAll("input:checked:not(:disabled)").length;
    btnEscolhidas.disabled = n === 0;
    btnEscolhidas.textContent = n ? `Salvar ${n} escolhida${n > 1 ? "s" : ""}` : "Salvar escolhidas";
  }

  function atualizarBotoesApagar() {
    const coresMarcadas = listaCores.querySelectorAll(".sel-hex:checked").length;
    btnApagarCores.disabled = coresMarcadas === 0;
    btnApagarCores.textContent = coresMarcadas
      ? `Apagar ${coresMarcadas} cor(es) selecionada(s)`
      : "Apagar cores selecionadas";

    const conjuntosMarcados = listaSalvas.querySelectorAll(".sel-conjunto:checked").length;
    btnApagarConjuntos.disabled = conjuntosMarcados === 0;
    btnApagarConjuntos.textContent = conjuntosMarcados
      ? `Apagar ${conjuntosMarcados} conjunto(s) selecionado(s)`
      : "Apagar conjuntos selecionados";

    listaSalvas.querySelectorAll(".paleta").forEach((card) => {
      const conjuntoMarcado = card.querySelector(".sel-conjunto").checked;
      const coresDoConjunto = card.querySelectorAll(".sel-cor:checked").length;
      const botao = card.querySelector(".btn-apagar-cartao");
      botao.disabled = !conjuntoMarcado && coresDoConjunto === 0;
      if (conjuntoMarcado) {
        botao.textContent = "Apagar conjunto";
      } else if (coresDoConjunto) {
        botao.textContent = `Apagar ${coresDoConjunto} cor(es) deste conjunto`;
      } else {
        botao.textContent = "Apagar cores selecionadas";
      }
      card.classList.toggle("selecionado", conjuntoMarcado);
    });
  }

  // Marcar o conjunto marca todas as cores dele; marcar todas as cores marca o conjunto.
  function sincronizarSelecao(alvo) {
    const card = alvo.closest(".paleta");
    if (!card) return;
    const cores = [...card.querySelectorAll(".sel-cor")];
    if (alvo.classList.contains("sel-conjunto")) {
      cores.forEach((cor) => { cor.checked = alvo.checked; });
    } else {
      card.querySelector(".sel-conjunto").checked = cores.length > 0 && cores.every((cor) => cor.checked);
    }
  }

  function adicionarCoresSalvas(hexes) {
    document.getElementById("vazio-cores")?.remove();
    hexes.forEach((hex) => {
      if (!listaCores.querySelector(`.item-salvo[data-hex="${hex}"]`)) listaCores.appendChild(criarItemSalvo(hex));
    });
    atualizarBotoesApagar();
  }

  function removerCoresSalvas(hexes) {
    hexes.forEach((hex) => {
      listaCores.querySelectorAll(`.item-salvo[data-hex="${hex}"]`).forEach((el) => el.remove());
      // Se a cor aparecer nos resultados da extração, libera para salvar de novo
      if (faixas) {
        faixas.querySelectorAll(`input[value="${hex}"]`).forEach((check) => {
          check.disabled = false;
          check.checked = false;
          check.closest("label").lastChild.textContent = " Escolher";
        });
      }
    });
    atualizarEscolhidas();
  }

  function verificarVazios() {
    if (!listaCores.querySelector(".item-salvo") && !document.getElementById("vazio-cores")) {
      const p = document.createElement("p");
      p.id = "vazio-cores";
      p.className = "vazio";
      p.textContent = "Nenhuma cor salva ainda.";
      listaCores.appendChild(p);
    }
    if (!listaSalvas.querySelector(".paleta") && !document.getElementById("vazio-paletas")) {
      const p = document.createElement("p");
      p.id = "vazio-paletas";
      p.className = "vazio";
      p.textContent = 'Nenhuma paleta salva ainda. Extraia cores de uma foto e clique em "Salvar conjunto".';
      listaSalvas.appendChild(p);
    }
  }

  document.addEventListener("click", (e) => {
    const botao = e.target.closest(".swatch");
    if (botao) copiar(botao.dataset.hex, botao);
  });

  document.addEventListener("change", (e) => {
    const alvo = e.target;
    if (alvo.matches(".sel-conjunto, .sel-cor")) sincronizarSelecao(alvo);
    if (alvo.matches(".sel-hex, .sel-cor, .sel-conjunto")) atualizarBotoesApagar();
    if (alvo.closest("#cores-extraidas")) atualizarEscolhidas();
  });

  btnApagarCores.addEventListener("click", async () => {
    const cores = [...listaCores.querySelectorAll(".sel-hex:checked")].map((i) => i.value);
    if (!cores.length || !confirm(`Apagar ${cores.length} cor(es) de Cores salvas? Essa ação não pode ser desfeita.`)) return;
    try {
      const dados = await enviar("/api/cores/apagar", { cores });
      removerCoresSalvas(dados.apagadas);
      verificarVazios();
      mensagem.textContent = `${dados.apagadas.length} cor(es) apagada(s).`;
    } catch (erro) {
      mensagem.textContent = erro.message;
    }
    atualizarBotoesApagar();
  });

  btnApagarConjuntos.addEventListener("click", async () => {
    const ids = [...listaSalvas.querySelectorAll(".sel-conjunto:checked")].map((i) => Number(i.value));
    if (!ids.length || !confirm(`Apagar ${ids.length} conjunto(s) inteiro(s)? Essa ação não pode ser desfeita.`)) return;
    try {
      const dados = await enviar("/api/paletas/apagar", { ids });
      dados.apagadas.forEach((id) => listaSalvas.querySelector(`.paleta[data-id="${id}"]`)?.remove());
      verificarVazios();
      mensagem.textContent = `${dados.apagadas.length} conjunto(s) apagado(s).`;
    } catch (erro) {
      mensagem.textContent = erro.message;
    }
    atualizarBotoesApagar();
  });

  // Botão dentro de cada conjunto: apaga o conjunto inteiro se ele estiver marcado,
  // ou só as cores marcadas caso contrário.
  listaSalvas.addEventListener("click", async (e) => {
    const botao = e.target.closest(".btn-apagar-cartao");
    if (!botao) return;
    const card = botao.closest(".paleta");
    const id = Number(card.dataset.id);
    try {
      if (card.querySelector(".sel-conjunto").checked) {
        if (!confirm("Apagar este conjunto inteiro? Essa ação não pode ser desfeita.")) return;
        const dados = await enviar("/api/paletas/apagar", { ids: [id] });
        if (dados.apagadas.includes(id)) {
          card.remove();
          mensagem.textContent = "Conjunto apagado.";
        } else {
          mensagem.textContent = "Esse conjunto não pode ser apagado.";
        }
      } else {
        const cores = [...card.querySelectorAll(".sel-cor:checked")].map((i) => i.value);
        if (!cores.length || !confirm("Tirar as cores selecionadas deste conjunto?")) return;
        const dados = await enviar(`/api/paletas/${id}/cores/apagar`, { cores });
        if (dados.removida) {
          card.remove();
          mensagem.textContent = "O conjunto ficou sem cores e foi apagado.";
        } else {
          card.replaceWith(criarCartaoSalvo(dados.paleta));
          mensagem.textContent = "Cores tiradas do conjunto.";
        }
      }
      verificarVazios();
    } catch (erro) {
      mensagem.textContent = erro.message;
    }
    atualizarBotoesApagar();
  });

  atualizarBotoesApagar();

  const form = document.getElementById("form-upload");
  if (!form) return;
  const input = document.getElementById("input-imagem");
  const area = document.getElementById("area-upload");
  const resultado = document.getElementById("resultado");
  const preview = document.getElementById("preview");
  const btnConjunto = document.getElementById("btn-salvar-conjunto");
  let coresAtuais = [];

  function criarItemExtraido(hex, salva) {
    const item = document.createElement("div");
    item.className = "item-cor";
    const label = criarEscolha("", hex, salva ? "Já salva" : "Escolher");
    const check = label.querySelector("input");
    check.checked = salva;
    check.disabled = salva;
    item.append(criarSwatch(hex), label);
    return item;
  }

  function mostrarResultado(dados) {
    coresAtuais = dados.cores;
    faixas.replaceChildren(...dados.cores.map((hex) => criarItemExtraido(hex, dados.salvas.includes(hex))));
    preview.src = dados.imagem_url;
    resultado.hidden = false;
    atualizarEscolhidas();
  }

  btnEscolhidas.addEventListener("click", async () => {
    const cores = [...faixas.querySelectorAll("input:checked:not(:disabled)")].map((i) => i.value);
    btnEscolhidas.disabled = true;
    try {
      const dados = await enviar("/api/cores/salvar", { cores });
      faixas.querySelectorAll("input").forEach((check) => {
        if (cores.includes(check.value)) {
          check.disabled = true;
          check.checked = true;
          check.closest("label").lastChild.textContent = " Já salva";
        }
      });
      adicionarCoresSalvas(dados.novas);
      mensagem.textContent = dados.novas.length
        ? `${dados.novas.length} cor(es) salva(s) em Cores salvas.`
        : "Essas cores já estavam salvas.";
    } catch (erro) {
      mensagem.textContent = erro.message;
    }
    atualizarEscolhidas();
  });

  btnConjunto.addEventListener("click", async () => {
    try {
      const dados = await enviar("/api/paletas/salvar", { cores: coresAtuais });
      if (dados.nova) {
        document.getElementById("vazio-paletas")?.remove();
        listaSalvas.prepend(criarCartaoSalvo(dados.paleta));
        mensagem.textContent = "Conjunto salvo em Paletas salvas.";
      } else {
        mensagem.textContent = "Esse conjunto já existe nas paletas.";
      }
    } catch (erro) {
      mensagem.textContent = erro.message;
    }
    atualizarBotoesApagar();
  });

  input.addEventListener("change", () => {
    mensagem.textContent = input.files[0] ? `Imagem escolhida: ${input.files[0].name}` : "";
  });

  ["dragenter", "dragover"].forEach((ev) =>
    area.addEventListener(ev, (e) => { e.preventDefault(); area.classList.add("ativo"); }));
  ["dragleave", "drop"].forEach((ev) =>
    area.addEventListener(ev, (e) => { e.preventDefault(); area.classList.remove("ativo"); }));
  area.addEventListener("drop", (e) => {
    input.files = e.dataTransfer.files;
    input.dispatchEvent(new Event("change"));
  });

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!input.files[0]) {
      mensagem.textContent = "Escolha uma imagem primeiro.";
      return;
    }
    mensagem.textContent = "Extraindo cores...";
    try {
      const resposta = await fetch("/api/extrair", { method: "POST", body: new FormData(form) });
      const dados = await resposta.json().catch(() => ({
        erro: "Falha no envio. A imagem pode ter mais de 8 MB.",
      }));
      if (!resposta.ok) throw new Error(dados.erro);
      mostrarResultado(dados);
      mensagem.textContent = `${dados.cores.length} cores encontradas. Escolha as que quer guardar.`;
    } catch (erro) {
      mensagem.textContent = erro.message || "Erro ao processar a imagem.";
    }
  });
})();
