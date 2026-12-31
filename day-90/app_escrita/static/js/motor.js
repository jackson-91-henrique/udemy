/*
 * Regras do App Escrita que não dependem da tela.
 *
 * Aqui ficam o tempo de inatividade, as teclas que contam como escrita e as
 * cores do alerta. O site (site.js) usa estas funções, e os testes em
 * tests/js/motor.test.mjs as executam com Node.js, sem navegador.
 */

// Vermelho claro (início do alerta) e vermelho profundo (fim do alerta), em RGB
export const ALERTA_CLARO = [254, 202, 202];
export const ALERTA_ESCURO = [127, 29, 29];

// Estas teclas apagam ou quebram o texto, então contam como escrita
const TECLAS_DE_EDICAO = new Set(["Backspace", "Delete", "Enter"]);

export function limitar01(valor) {
  return Math.min(1, Math.max(0, valor));
}

/**
 * Contagem regressiva que reinicia a cada escrita.
 *
 * Não cria timers: quem decide quando desenhar é o site, que consulta
 * situacao() periodicamente. Assim só existe um agendamento por vez.
 */
export class MotorDeTempo {
  #limite;
  #aviso;
  #relogio;
  #prazo = null; // instante em que o texto será apagado; null = contagem parada

  constructor({ limite, aviso, relogio = () => performance.now() } = {}) {
    if (!(Number.isFinite(limite) && limite > 0)) {
      throw new RangeError("O limite precisa ser um número maior que zero.");
    }
    if (!(Number.isFinite(aviso) && aviso > 0 && aviso <= limite)) {
      throw new RangeError("O aviso precisa ser maior que zero e não maior que o limite.");
    }
    this.#limite = limite;
    this.#aviso = aviso;
    this.#relogio = relogio;
  }

  get ativo() {
    return this.#prazo !== null;
  }

  /** Chamado a cada tecla que escreve: a contagem volta para o limite inteiro. */
  registrarEscrita() {
    this.#prazo = this.#relogio() + this.#limite;
  }

  parar() {
    this.#prazo = null;
  }

  situacao() {
    if (this.#prazo === null) {
      return {
        restante: null,
        progresso: 1,
        ativo: false,
        expirado: false,
        emAlerta: false,
        nivelAlerta: 0,
      };
    }

    const restante = Math.max(0, this.#prazo - this.#relogio());
    const expirado = restante === 0;
    const emAlerta = !expirado && restante <= this.#aviso;

    return {
      restante,
      progresso: limitar01(restante / this.#limite),
      ativo: true,
      expirado,
      emAlerta,
      // 0 no início do aviso, 1 no último instante antes de apagar
      nivelAlerta: emAlerta ? limitar01(1 - restante / this.#aviso) : 0,
    };
  }
}

/**
 * Diz se uma tecla conta como escrita (reinicia a contagem).
 * Shift, setas, Esc, Tab, teclas de função e atalhos com Ctrl, Alt ou Meta não contam.
 */
export function ehTeclaDeEscrita({ key, ctrlKey = false, metaKey = false, altKey = false } = {}) {
  if (metaKey) return false;
  // Ctrl ou Alt sozinhos são atalhos. Ctrl+Alt juntos é o AltGr, que digita símbolos.
  if (ctrlKey !== altKey) return false;
  if (TECLAS_DE_EDICAO.has(key)) return true;
  return typeof key === "string" && [...key].length === 1;
}

export function misturar(a, b, t) {
  const fator = limitar01(t);
  return a.map((valor, i) => Math.round(valor + (b[i] - valor) * fator));
}

export function hexParaRgb(hex) {
  const limpo = String(hex).trim().replace(/^#/, "");
  if (!/^[0-9a-fA-F]{6}$/.test(limpo)) {
    throw new RangeError(`Cor inválida: ${hex}`);
  }
  return [0, 2, 4].map((i) => parseInt(limpo.slice(i, i + 2), 16));
}

export function rgbParaHex(rgb) {
  const partes = rgb.map((valor) => {
    const inteiro = Math.min(255, Math.max(0, Math.round(valor)));
    return inteiro.toString(16).padStart(2, "0");
  });
  return `#${partes.join("").toUpperCase()}`;
}

/** Cor do banner de alerta para um nível de 0 (claro) a 1 (profundo). */
export function corAlerta(nivel) {
  return rgbParaHex(misturar(ALERTA_CLARO, ALERTA_ESCURO, nivel));
}

/** Texto preto em fundo claro e texto branco em fundo escuro. */
export function corTextoLegivel(hex) {
  const [r, g, b] = hexParaRgb(hex);
  const luminancia = (0.299 * r + 0.587 * g + 0.114 * b) / 255;
  return luminancia > 0.55 ? "#111827" : "#FFFFFF";
}
