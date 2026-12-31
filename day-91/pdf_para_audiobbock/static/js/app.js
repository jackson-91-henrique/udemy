/* PDF para Audiobook: lógica da interface, sem dependências externas.
   Conversa com a API em /api/v1 usando fetch. Todo texto vindo do servidor
   é inserido com textContent, nunca com innerHTML. */
(() => {
  "use strict";

  const API = "/api/v1";
  const POLL_INTERVAL_MS = 1500;
  const ACTIVE_STATUSES = new Set(["queued", "processing"]);
  const STATUS_TEXT = {
    queued: "Na fila",
    processing: "Convertendo",
    completed: "Pronto para ouvir",
    failed: "Não foi possível converter",
  };

  const $ = (selector) => document.querySelector(selector);
  const dom = {
    form: $("#conversion-form"),
    fileInput: $("#pdf-input"),
    dropzone: $("#dropzone"),
    dzTitle: $("#dz-title"),
    dzMeta: $("#dz-meta"),
    submit: $("#submit-btn"),
    speed: $("#speed"),
    speedOut: $("#speed-out"),
    volume: $("#volume"),
    volumeOut: $("#volume-out"),
    progress: $("#progress"),
    progressStage: $("#progress-stage"),
    progressValue: $("#progress-value"),
    progressFill: $("#progress-fill"),
    progressResult: $("#progress-result"),
    library: $("#library"),
    libraryEmpty: $("#library-empty"),
    refresh: $("#refresh-btn"),
    toast: $("#toast"),
  };

  const state = {
    file: null,
    activeId: null,
    voiceLabels: {},
    pollers: new Map(),
  };

  /* ---------- utilidades ---------- */

  const el = (tag, className, text) => {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  };

  const formatSpeed = (value) => `${Number(value).toFixed(2).replace(".", ",")}×`;

  const formatSize = (bytes) =>
    bytes < 1024 * 1024
      ? `${Math.max(1, Math.round(bytes / 1024))} KB`
      : `${(bytes / 1048576).toFixed(1).replace(".", ",")} MB`;

  const formatDate = (iso) =>
    new Date(iso).toLocaleString("pt-BR", { dateStyle: "short", timeStyle: "short" });

  let toastTimer = null;
  function toast(message) {
    dom.toast.textContent = message;
    dom.toast.classList.remove("hidden");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => dom.toast.classList.add("hidden"), 5000);
  }

  async function api(path, options = {}) {
    const response = await fetch(`${API}${path}`, options);
    if (response.status === 204) return null;
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) {
      throw new Error(payload.error || `O servidor respondeu com erro ${response.status}.`);
    }
    return payload;
  }

  function syncBusy() {
    document.body.classList.toggle("is-busy", state.pollers.size > 0);
  }

  /* ---------- arquivo e arrastar-e-soltar ---------- */

  function chooseFile(file) {
    if (!file) return;
    if (!file.name.toLowerCase().endsWith(".pdf")) {
      toast("Escolha um arquivo PDF.");
      return;
    }
    const maxBytes = Number(dom.form.dataset.maxBytes || 0);
    if (maxBytes && file.size > maxBytes) {
      toast(`Este arquivo passa do limite de ${maxBytes / 1048576} MB.`);
      return;
    }
    state.file = file;
    dom.dzTitle.textContent = file.name;
    dom.dzMeta.textContent = `${formatSize(file.size)}. Pronto para converter.`;
    dom.dropzone.classList.add("has-file");
  }

  ["dragenter", "dragover"].forEach((type) =>
    dom.dropzone.addEventListener(type, (event) => {
      event.preventDefault();
      dom.dropzone.classList.add("is-over");
    })
  );

  ["dragleave", "drop"].forEach((type) =>
    dom.dropzone.addEventListener(type, (event) => {
      event.preventDefault();
      dom.dropzone.classList.remove("is-over");
    })
  );

  dom.dropzone.addEventListener("drop", (event) => chooseFile(event.dataTransfer.files[0]));
  dom.fileInput.addEventListener("change", () => chooseFile(dom.fileInput.files[0]));
  dom.dropzone.addEventListener("keydown", (event) => {
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      dom.fileInput.click();
    }
  });

  dom.speed.addEventListener("input", () => (dom.speedOut.textContent = formatSpeed(dom.speed.value)));
  dom.volume.addEventListener("input", () => (dom.volumeOut.textContent = `${dom.volume.value}%`));

  /* ---------- envio e acompanhamento ---------- */

  dom.form.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (!state.file) {
      toast("Escolha um PDF antes de converter.");
      return;
    }

    const data = new FormData();
    data.append("file", state.file);
    ["title", "voice_id", "speed", "volume", "start_page", "end_page"].forEach((name) => {
      const value = dom.form.elements[name].value.trim();
      if (value) data.append(name, value);
    });

    dom.submit.disabled = true;
    dom.submit.textContent = "Enviando…";
    try {
      const conversion = await api("/conversions", { method: "POST", body: data });
      state.activeId = conversion.id;
      dom.progress.classList.remove("hidden");
      renderProgress(conversion);
      track(conversion.id);
      toast("Conversão iniciada. Acompanhe o progresso ao lado.");
      loadLibrary();
    } catch (error) {
      toast(error.message);
    } finally {
      dom.submit.disabled = false;
      dom.submit.textContent = "Converter em áudio";
    }
  });

  function playerFor(item) {
    const audio = el("audio");
    audio.controls = true;
    audio.preload = "metadata";
    audio.src = item.audio_url;
    audio.setAttribute("aria-label", `Áudio de ${item.title}`);
    return audio;
  }

  function downloadLink(item) {
    const link = el("a", "text-link", "Baixar MP3");
    link.href = `${item.audio_url}?download=1`;
    return link;
  }

  function renderProgress(item) {
    const percent = Math.round(item.progress || 0);
    dom.progressFill.style.width = `${percent}%`;
    dom.progressValue.textContent = `${percent}%`;
    dom.progressStage.textContent = item.stage || STATUS_TEXT[item.status] || "";
    dom.progressResult.replaceChildren();

    if (item.status === "completed") {
      dom.progressResult.append(playerFor(item), downloadLink(item));
      if (item.message) dom.progressResult.append(el("p", "note", item.message));
    } else if (item.status === "failed") {
      dom.progressResult.append(el("p", "error", item.message || "A conversão falhou."));
    }
  }

  function track(id) {
    if (state.pollers.has(id)) return;

    const poll = async () => {
      try {
        const item = await api(`/conversions/${id}`);
        if (id === state.activeId) renderProgress(item);
        refreshRow(item);
        if (!ACTIVE_STATUSES.has(item.status)) {
          stopPolling(id);
          loadLibrary();
          if (item.status === "failed") toast(item.message || "A conversão falhou.");
        }
      } catch (error) {
        stopPolling(id);
        toast(error.message);
      }
    };

    state.pollers.set(id, window.setInterval(poll, POLL_INTERVAL_MS));
    syncBusy();
    poll();
  }

  function stopPolling(id) {
    window.clearInterval(state.pollers.get(id));
    state.pollers.delete(id);
    syncBusy();
  }

  /* ---------- biblioteca ---------- */

  async function loadLibrary() {
    try {
      const { items } = await api("/conversions");
      dom.library.replaceChildren(...items.map(buildRow));
      dom.libraryEmpty.classList.toggle("hidden", items.length > 0);
      items
        .filter((item) => ACTIVE_STATUSES.has(item.status))
        .forEach((item) => track(item.id));
    } catch (error) {
      toast(error.message);
    }
  }

  function refreshRow(item) {
    const current = dom.library.querySelector(`[data-id="${item.id}"]`);
    if (current) current.replaceWith(buildRow(item));
  }

  function buildRow(item) {
    const row = el("article", "item");
    row.dataset.id = item.id;

    const isDone = item.status === "completed";
    const isFailed = item.status === "failed";
    const isActive = ACTIVE_STATUSES.has(item.status);
    const tone = isDone ? "is-done" : isFailed ? "is-failed" : "is-processing";
    const statusText = isActive
      ? `${item.stage || STATUS_TEXT[item.status]}, ${Math.round(item.progress || 0)}%`
      : STATUS_TEXT[item.status] || item.status;

    const voice = state.voiceLabels[item.voice_id] || item.voice_id;
    row.append(
      el("h3", "item-title", item.title),
      el("p", `item-state ${tone}`, statusText),
      el(
        "p",
        "item-meta",
        `${voice}, ${formatSpeed(item.speed)} de velocidade e volume de ${item.volume}%. Criado em ${formatDate(item.created_at)}.`
      )
    );

    if (isDone) row.append(playerFor(item));
    if (isDone && item.message) row.append(el("p", "note", item.message));
    if (isFailed && item.message) row.append(el("p", "error", item.message));

    const actions = el("div", "item-actions");
    if (isDone) actions.append(downloadLink(item));
    const remove = el("button", "text-button danger", "Excluir");
    remove.type = "button";
    remove.disabled = isActive;
    remove.addEventListener("click", () => deleteItem(item));
    actions.append(remove);
    row.append(actions);

    return row;
  }

  async function deleteItem(item) {
    if (!window.confirm(`Excluir "${item.title}" e o áudio gerado?`)) return;
    try {
      await api(`/conversions/${item.id}`, { method: "DELETE" });
      if (item.id === state.activeId) dom.progress.classList.add("hidden");
      toast("Audiobook excluído.");
      loadLibrary();
    } catch (error) {
      toast(error.message);
    }
  }

  /* ---------- inicialização ---------- */

  async function init() {
    try {
      const { voices } = await api("/voices");
      voices.forEach((voice) => (state.voiceLabels[voice.id] = voice.label));
    } catch (error) {
      toast(error.message);
    }
    loadLibrary();
  }

  dom.refresh.addEventListener("click", loadLibrary);
  init();
})();
