/*
 * Testes das regras do App Escrita, executados com o Node.js (sem navegador).
 *
 * Rodar, a partir da pasta app_escrita:
 *   node --test tests/js/motor.test.mjs
 *   (ou: npm test)
 */

import { test } from "node:test";
import assert from "node:assert/strict";

import {
  MotorDeTempo,
  ehTeclaDeEscrita,
  corAlerta,
  corTextoLegivel,
  misturar,
} from "../../static/js/motor.js";

// Relógio controlado pelo teste: o tempo só passa quando o teste manda
function relogioManual() {
  let agora = 0;
  return {
    agora: () => agora,
    avancar: (ms) => {
      agora += ms;
    },
  };
}

function motorComRelogio() {
  const relogio = relogioManual();
  const motor = new MotorDeTempo({ limite: 5000, aviso: 2000, relogio: relogio.agora });
  return { motor, relogio };
}

test("a contagem só começa com a primeira escrita", () => {
  const { motor } = motorComRelogio();
  assert.equal(motor.ativo, false);
  assert.equal(motor.situacao().restante, null);

  motor.registrarEscrita();
  assert.equal(motor.ativo, true);
  assert.equal(motor.situacao().restante, 5000);
});

test("o texto é apagado quando o limite passa sem escrita", () => {
  const { motor, relogio } = motorComRelogio();
  motor.registrarEscrita();

  relogio.avancar(4999);
  assert.equal(motor.situacao().expirado, false);

  relogio.avancar(1);
  assert.equal(motor.situacao().expirado, true);
  assert.equal(motor.situacao().restante, 0);
});

test("cada escrita reinicia a contagem inteira", () => {
  const { motor, relogio } = motorComRelogio();
  motor.registrarEscrita();
  relogio.avancar(4000);

  motor.registrarEscrita();
  relogio.avancar(4000);
  assert.equal(motor.situacao().expirado, false);
  assert.equal(motor.situacao().restante, 1000);
});

test("o alerta aparece só nos últimos dois segundos", () => {
  const { motor, relogio } = motorComRelogio();
  motor.registrarEscrita();

  relogio.avancar(2500); // faltam 2500 ms
  assert.equal(motor.situacao().emAlerta, false);

  relogio.avancar(1000); // faltam 1500 ms
  assert.equal(motor.situacao().emAlerta, true);
});

test("o nível do alerta vai de 0 a 1", () => {
  const { motor, relogio } = motorComRelogio();
  motor.registrarEscrita();

  relogio.avancar(3000); // faltam 2000 ms: início do aviso
  assert.equal(motor.situacao().nivelAlerta, 0);

  relogio.avancar(1000); // faltam 1000 ms: no meio do aviso
  assert.equal(motor.situacao().nivelAlerta, 0.5);
});

test("parar() desliga a contagem sem apagar nada", () => {
  const { motor, relogio } = motorComRelogio();
  motor.registrarEscrita();
  motor.parar();

  relogio.avancar(10000);
  assert.equal(motor.ativo, false);
  assert.equal(motor.situacao().expirado, false);
});

test("valores inválidos são recusados", () => {
  assert.throws(() => new MotorDeTempo({ limite: 0, aviso: 1 }), RangeError);
  assert.throws(() => new MotorDeTempo({ limite: 5000, aviso: 6000 }), RangeError);
});

test("teclas que escrevem reiniciam a contagem", () => {
  for (const key of ["a", " ", "Enter", "Backspace", "Delete", "ç", "😀"]) {
    assert.equal(ehTeclaDeEscrita({ key }), true, `deveria contar: ${key}`);
  }
});

test("teclas de controle não reiniciam a contagem", () => {
  const casos = [
    { key: "Shift" },
    { key: "ArrowLeft" },
    { key: "Escape" },
    { key: "Tab" },
    { key: "F5" },
    { key: "a", ctrlKey: true },
    { key: "a", altKey: true },
    { key: "a", metaKey: true },
  ];
  for (const evento of casos) {
    assert.equal(ehTeclaDeEscrita(evento), false, `não deveria contar: ${JSON.stringify(evento)}`);
  }
});

test("AltGr (Ctrl+Alt) conta como escrita, porque digita símbolos", () => {
  assert.equal(ehTeclaDeEscrita({ key: "@", ctrlKey: true, altKey: true }), true);
});

test("cores do alerta", () => {
  assert.equal(corAlerta(0), "#FECACA");
  assert.equal(corAlerta(1), "#7F1D1D");
});

test("texto escuro em fundo claro e texto branco em fundo escuro", () => {
  assert.equal(corTextoLegivel("#FECACA"), "#111827");
  assert.equal(corTextoLegivel("#7F1D1D"), "#FFFFFF");
});

test("misturar calcula o ponto médio entre duas cores", () => {
  assert.deepEqual(misturar([0, 0, 0], [255, 255, 255], 0.5), [128, 128, 128]);
});
