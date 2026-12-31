/*
 * App Escrita · a página é o próprio aplicativo
 *
 * As regras de tempo, teclas e cores ficam em motor.js, que é testado com Node.js.
 * Os números (5 s, meta de palavras...) vêm do servidor pela rota /api/config,
 * então este arquivo não repete nenhum valor de configuração.
 */

import {
  MotorDeTempo,
  ehTeclaDeEscrita,
  corAlerta,
  corTextoLegivel,
} from "./motor.js";

const SEGURO = "#34d399";
const DESTAQUE = "#7c8cff";
const SUPERFICIE = "#141b2f";
const TEXTO = "#e6eaf5";
const VERMELHO_FORTE = "#dc2626";

const $ = (id) => document.getElementById(id);
const editor = $("editor");
const banner = $("banner");
const barra = $("barra");
const bannerTitulo = $("banner-titulo");
const bannerContagem = $("banner-contagem");
const bannerMensagem = $("banner-mensagem");
const contador = $("contador-palavras");
const metaEl = $("meta");
const hardcoreEl = $("hardcore");
const fraseEl = $("demo-frase");
const statusEl = $("status");
const conexaoEl = $("conexao");
const versaoEl = $("versao");

let cfg = null;        // configurações vindas do servidor
let motor = null;      // MotorDeTempo criado com os números do servidor
let tickId = null;     // o único setTimeout de atualização pendente
let piscadaId = null;  // o único setTimeout de piscada pendente
let concluido = false; // meta atingida: o texto fica seguro na tela
let apagando = false;  // piscada final em andamento
let ultimaFrase = null;

const mostrarStatus = (texto) => { statusEl.textContent = texto; };

function marcarConexao(ok) {
  conexaoEl.textContent = ok ? "Conectado ao servidor local" : "Sem conexão";
  conexaoEl.className = ok ? "pilula pilula-ok" : "pilula pilula-erro";
}

function ativarControles(ativo) {
  document.querySelectorAll("[data-controle]").forEach((el) => {
    el.disabled = !ativo;
  });
}

async function chamarApi(caminho, opcoes = {}) {
  let resposta;
  try {
    resposta = await fetch(caminho, {
      ...opcoes,
      headers: { Accept: "application/json", ...(opcoes.headers || {}) },
    });
  } catch {
    throw new Error("Sem conexão com o servidor. Confira se o 'python run.py' ainda está rodando.");
  }
  const dados = await resposta.json().catch(() => ({}));
  if (!resposta.ok) {
    throw new Error(dados.erro || `Erro ${resposta.status} do servidor.`);
  }
  return dados;
}

function metaAtual() {
  const valor = parseInt(metaEl.value, 10);
  const base = Number.isNaN(valor) ? cfg.metaPadrao : valor;
  return Math.min(cfg.metaMaxima, Math.max(cfg.metaMinima, base));
}

function atualizarContador() {
  const texto = editor.value;
  const palavras = texto.trim() ? texto.trim().split(/\s+/).length : 0;
  contador.textContent = `${palavras} de ${metaAtual()} palavras · ${texto.length} caracteres`;
  return palavras;
}

function pintar({ fundo, texto, cor, progresso, titulo, contagem, mensagem }) {
  banner.style.setProperty("--fundo", fundo);
  banner.style.setProperty("--texto", texto);
  banner.style.setProperty("--barra", cor);
  barra.style.width = `${progresso * 100}%`;
  bannerTitulo.textContent = titulo;
  bannerContagem.textContent = contagem;
  bannerMensagem.textContent = mensagem;
}

function desenhar() {
  if (apagando) return;

  if (concluido) {
    pintar({
      fundo: "#0e2a24", texto: SEGURO, cor: SEGURO, progresso: 1,
      titulo: "Meta atingida", contagem: "Seguro",
      mensagem: "Seu texto está salvo na tela. Copie ou baixe quando quiser.",
    });
    return;
  }

  const situacao = motor.situacao();
  const limiteSegundos = (cfg.limiteInatividadeMs / 1000).toFixed(1);

  if (!situacao.ativo) {
    pintar({
      fundo: SUPERFICIE, texto: TEXTO, cor: DESTAQUE, progresso: 1,
      titulo: "Tempo restante", contagem: `${limiteSegundos} s`,
      mensagem: "Comece a escrever. Se parar, o texto some.",
    });
    return;
  }

  const segundos = (situacao.restante / 1000).toFixed(1);

  if (situacao.emAlerta) {
    const fundo = corAlerta(situacao.nivelAlerta);
    const texto = corTextoLegivel(fundo);
    pintar({
      fundo, texto, cor: texto, progresso: situacao.progresso,
      titulo: "Atenção: o tempo está acabando",
      contagem: `${segundos} s`,
      mensagem: `Continue escrevendo! Sem digitar, o texto some em ${segundos} s.`,
    });
    return;
  }

  pintar({
    fundo: SUPERFICIE, texto: TEXTO, cor: SEGURO, progresso: situacao.progresso,
    titulo: "Tempo restante", contagem: `${segundos} s`,
    mensagem: "Ótimo ritmo. Continue escrevendo sem pausas.",
  });
}

function registrarEscrita() {
  if (concluido || apagando || !motor) return;
  motor.registrarEscrita();
  clearTimeout(tickId);                                  // cancela o agendamento anterior
  tickId = setTimeout(tick, cfg.intervaloAtualizacaoMs); // e cria um só, sem acumular
}

function tick() {
  tickId = null;
  if (apagando) return;

  const palavras = atualizarContador();
  if (!concluido && palavras >= metaAtual()) concluir();
  if (concluido) {
    desenhar();
    return;
  }

  const situacao = motor.situacao();
  if (situacao.expirado) {
    expirar();
    return;
  }

  desenhar();
  tickId = setTimeout(tick, cfg.intervaloAtualizacaoMs);
}

function concluir() {
  concluido = true;
  motor.parar();
  mostrarStatus("Meta atingida! O texto está seguro: copie ou baixe quando quiser.");
}

function expirar() {
  motor.parar();
  if (!editor.value.trim()) {
    desenhar();
    return;
  }

  apagando = true;
  editor.readOnly = true;
  pintar({
    fundo: VERMELHO_FORTE, texto: "#FFFFFF", cor: "#FFFFFF", progresso: 0,
    titulo: "Tempo esgotado", contagem: "0.0 s", mensagem: "Apagando o texto...",
  });

  let piscadas = cfg.quantidadePiscadas * 2;
  const piscar = () => {
    piscadaId = null;
    if (piscadas <= 0) {
      apagar();
      return;
    }
    editor.classList.toggle("piscando", piscadas % 2 === 0);
    piscadas -= 1;
    piscadaId = setTimeout(piscar, cfg.duracaoPiscadaMs);
  };
  piscar();
}

function apagar() {
  apagando = false;
  editor.readOnly = false;
  editor.classList.remove("piscando");
  editor.value = "";
  atualizarContador();
  desenhar();
  mostrarStatus("O texto desapareceu. Comece de novo quando quiser.");
  novaInspiracao();
}

function recomecar() {
  clearTimeout(tickId);
  clearTimeout(piscadaId);
  tickId = null;
  piscadaId = null;
  motor.parar();
  apagando = false;
  concluido = false;
  editor.readOnly = false;
  editor.classList.remove("piscando");
  editor.value = "";
  atualizarContador();
  desenhar();
  novaInspiracao();
  mostrarStatus("Página limpa. Comece de novo!");
  editor.focus();
}

async function copiar() {
  const texto = editor.value;
  if (!texto.trim()) {
    mostrarStatus("Não há texto para copiar ainda.");
    return;
  }
  try {
    await navigator.clipboard.writeText(texto);
  } catch {
    editor.select();                 // plano B para navegadores sem permissão
    document.execCommand("copy");
    editor.setSelectionRange(texto.length, texto.length);
  }
  mostrarStatus("Texto copiado. Cole onde quiser com Ctrl+V.");
}

function baixar() {
  const texto = editor.value;
  if (!texto.trim()) {
    mostrarStatus("Ainda não há texto para baixar.");
    return;
  }

  const agora = new Date();
  const pad = (n) => String(n).padStart(2, "0");
  const nome = `rascunho_${agora.getFullYear()}${pad(agora.getMonth() + 1)}${pad(agora.getDate())}` +
    `_${pad(agora.getHours())}${pad(agora.getMinutes())}${pad(agora.getSeconds())}.txt`;

  const url = URL.createObjectURL(new Blob([texto], { type: "text/plain;charset=utf-8" }));
  const link = Object.assign(document.createElement("a"), { href: url, download: nome });
  document.body.appendChild(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
  mostrarStatus(`Arquivo ${nome} baixado.`);
}

async function salvarNaPasta() {
  if (apagando) {
    mostrarStatus("O texto está sendo apagado. Não dá mais para salvar.");
    return;
  }
  const texto = editor.value;
  if (!texto.trim()) {
    mostrarStatus("Ainda não há texto para salvar.");
    return;
  }

  mostrarStatus("Salvando na pasta instance/rascunhos...");
  try {
    const dados = await chamarApi("/api/rascunhos", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ texto }),
    });
    mostrarStatus(`Rascunho salvo em instance/rascunhos como ${dados.arquivo}.`);
  } catch (erro) {
    mostrarStatus(erro.message);
  }
}

async function novaInspiracao() {
  try {
    const anterior = encodeURIComponent(ultimaFrase ?? "");
    const dados = await chamarApi(`/api/inspiracao?anterior=${anterior}`);
    ultimaFrase = dados.frase;
    fraseEl.textContent = `“${dados.frase}”`;
  } catch (erro) {
    fraseEl.textContent = erro.message;
  }
}

// Eventos ------------------------------------------------------------------

editor.addEventListener("keydown", (e) => {
  if (apagando) {
    e.preventDefault();
    return;
  }
  if (hardcoreEl.checked && (e.key === "Backspace" || e.key === "Delete")) {
    e.preventDefault();
    return;
  }
  if (ehTeclaDeEscrita(e)) registrarEscrita();
});

editor.addEventListener("paste", (e) => {
  if (apagando) {
    e.preventDefault();
    return;
  }
  registrarEscrita();
});

editor.addEventListener("cut", (e) => {
  if (apagando || hardcoreEl.checked) {
    e.preventDefault();
    return;
  }
  registrarEscrita();
});

editor.addEventListener("input", atualizarContador);

// Ctrl+S salva na pasta em vez de abrir o "Salvar página" do navegador
document.addEventListener("keydown", (e) => {
  if ((e.ctrlKey || e.metaKey) && !e.altKey && e.key.toLowerCase() === "s") {
    e.preventDefault();
    salvarNaPasta();
  }
});

hardcoreEl.addEventListener("change", () => {
  editor.classList.toggle("oculto", hardcoreEl.checked);
  mostrarStatus(
    hardcoreEl.checked
      ? "Modo Hardcore: texto oculto e Backspace desligado."
      : "Modo Hardcore desligado. Seu texto volta a aparecer."
  );
});

metaEl.addEventListener("input", atualizarContador);
$("btn-recomecar").addEventListener("click", recomecar);
$("btn-copiar").addEventListener("click", copiar);
$("btn-baixar").addEventListener("click", baixar);
$("btn-salvar").addEventListener("click", salvarNaPasta);
$("btn-frase").addEventListener("click", novaInspiracao);

// Início -------------------------------------------------------------------

async function iniciar() {
  try {
    cfg = await chamarApi("/api/config");
  } catch (erro) {
    marcarConexao(false);
    mostrarStatus(`${erro.message} Depois, atualize esta página (F5).`);
    fraseEl.textContent = "Sem inspiração enquanto o servidor estiver desligado.";
    return;
  }

  motor = new MotorDeTempo({ limite: cfg.limiteInatividadeMs, aviso: cfg.janelaAvisoMs });
  metaEl.min = cfg.metaMinima;
  metaEl.max = cfg.metaMaxima;
  metaEl.value = cfg.metaPadrao;
  versaoEl.textContent = cfg.versao;
  editor.placeholder = "Comece a escrever aqui...";

  marcarConexao(true);
  ativarControles(true);
  atualizarContador();
  desenhar();
  novaInspiracao();
}

iniciar();
