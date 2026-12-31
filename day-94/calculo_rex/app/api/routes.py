"""Rotas JSON do Rex Automatizado."""
import time

from flask import Blueprint, current_app, jsonify, request

from ..bot.calibracao import calibrar_na_tela, carregar_calibracao, deslocar_calibracao, recalibrar_para_janela
from ..bot.janela import MENSAGENS, JanelaMudou, calibracao_na_janela, estado_janela, exigir_area
from ..bot.previa import gerar_previa
from ..bot.referencia import alinhar_referencia
from ..bot.teclado import apertar_espaco
from ..config import Config
from ..db import estatisticas, limpar_partidas, listar_partidas, salvar_partida

bp = Blueprint("api", __name__)

# A calibração nunca é apagada pelo bot: ela só muda quando o usuário calibra de novo (é um arquivo só,
# então a nova substitui a antiga) ou quando o bot mede o dinossauro de novo para um tamanho novo do jogo.
# Se não consegue se ajustar, o bot para e pede para calibrar, mas a calibração salva continua no lugar.


def _bot():
    return current_app.extensions["bot"]


def _erro(mensagem: str, codigo: int):
    return jsonify({"erro": mensagem}), codigo


def _json_dict() -> dict:
    dados = request.get_json(silent=True)
    return dados if isinstance(dados, dict) else {}


def _com_foco(janela) -> bool:
    return janela is None or janela.get("com_foco", True)


def _registrar_janela(args) -> None:
    """A página informa a posição e o tamanho do jogo (heartbeat de 700 ms)."""
    if "x" not in args:
        return
    try:
        janela = {
            "x": int(args["x"]), "y": int(args["y"]),
            "w": int(args["w"]), "h": int(args["h"]),
            "visivel": args.get("visivel") == "1",
            "com_foco": args.get("foco", "1") != "0",
            "recebido_em": time.monotonic(),
        }
    except (KeyError, ValueError):
        return
    _bot().atualizar_janela(janela)


@bp.get("/status")
def status():
    _registrar_janela(request.args)
    calibracao = carregar_calibracao()
    return jsonify({
        "bot": _bot().status(),
        "calibracao": calibracao,
        "janela": {"estado": estado_janela(calibracao, _bot().janela),
                   "com_foco": _com_foco(_bot().janela)},
        "estatisticas": estatisticas(),
    })


@bp.post("/jogo/comecar")
def comecar_jogo():
    if _bot().status()["ativo"]:
        return _erro("Desligue o bot antes de mexer no jogo.", 409)
    try:
        apertar_espaco()
    except Exception as erro:
        return _erro(f"Não consegui apertar espaço no jogo: {erro}", 500)
    return jsonify({"mensagem": "Espaço enviado ao jogo."}), 202


@bp.post("/bot/iniciar")
def iniciar_bot():
    bot = _bot()
    calibracao = carregar_calibracao()
    janela = bot.janela
    estado = estado_janela(calibracao, janela)
    if estado == "sem_calibracao":
        return _erro(MENSAGENS[estado], 400)
    if estado in ("sem_janela", "fora_da_tela"):
        return _erro(MENSAGENS[estado], 409)
    if not _com_foco(janela):
        return _erro(MENSAGENS["sem_foco"], 409)

    # O jogo mudou de tamanho (zoom ou janela redimensionada): ajusta sozinho, sem pedir calibração
    if estado == "tamanho":
        recalibrada = recalibrar_para_janela(calibracao, janela)
        if recalibrada is None:
            return _erro(MENSAGENS["tamanho"], 409)
        calibracao = recalibrada

    # Confere a tela com a referência (só aqui, com o dinossauro parado no chão). Se não confere,
    # tenta achar o dinossauro de novo antes de desistir.
    conferencia = alinhar_referencia(calibracao_na_janela(calibracao, janela))
    if conferencia is not None and conferencia["ok"] is None:
        # Não dá para ver o dinossauro agora (tela em branco ou no meio de uma troca de cores)
        return _erro("Não consigo ver o dinossauro agora. Deixe o jogo visível e tente de novo.", 409)
    if conferencia is None or conferencia["ok"] is False:
        recalibrada = recalibrar_para_janela(calibracao, janela)
        if recalibrada is None:
            return _erro(MENSAGENS["referencia"], 409)
        calibracao = recalibrada
    elif conferencia["dx"] or conferencia["dy"]:
        calibracao = deslocar_calibracao(calibracao, conferencia["dx"], conferencia["dy"])

    atual = {"calibracao": calibracao}

    # Estas funções rodam na thread do bot, que não tem contexto do Flask. Por isso o
    # controlador é pego aqui, na requisição, e a thread lê a janela direto dele.
    def area_atual():
        try:
            return exigir_area(atual["calibracao"], bot.janela)
        except JanelaMudou as erro:
            if erro.motivo != "tamanho":
                raise
            nova = recalibrar_para_janela(atual["calibracao"], bot.janela)
            if nova is None:
                raise
            atual["calibracao"] = nova
            return exigir_area(nova, bot.janela)

    def obter_foco():
        return _com_foco(bot.janela)

    if not bot.iniciar(area_atual, Config.CONTAGEM_REGRESSIVA, salvar_partida, obter_foco=obter_foco):
        return _erro("O bot já está em execução.", 409)
    return jsonify({"mensagem": "Bot ligado. Começa em instantes.", "bot": bot.status()}), 202


@bp.post("/bot/parar")
def parar_bot():
    _bot().parar()
    return jsonify({"mensagem": "Parada solicitada.", "bot": _bot().status()})


@bp.get("/calibracao")
def obter_calibracao():
    return jsonify({"calibracao": carregar_calibracao()})


@bp.post("/calibracao")
def gravar_calibracao():
    if _bot().status()["ativo"]:
        return _erro("Desligue o bot antes de calibrar de novo.", 409)
    dados = _json_dict()
    try:
        calibracao = calibrar_na_tela(
            {"topo": dados.get("topo"), "pe": dados.get("pe"), "frente": dados.get("frente")},
            dados.get("origem"),
            dados.get("tamanho"),
        )
    except ValueError as erro:
        return _erro(str(erro), 400)
    except Exception as erro:  # captura de tela pode falhar por permissão ou tela bloqueada
        return _erro(f"Não consegui capturar a tela: {erro}", 500)
    return jsonify({"calibracao": calibracao})


@bp.get("/previa")
def previa():
    calibracao = carregar_calibracao()
    if calibracao is None:
        return _erro("Calibre a área do jogo antes de ver a prévia.", 400)
    janela = _bot().janela
    area = calibracao_na_janela(calibracao, janela) or calibracao
    try:
        dados = gerar_previa(area)
        conferencia = alinhar_referencia(area)
    except Exception as erro:
        return _erro(f"Não consegui capturar a tela: {erro}", 500)
    dados["janela"] = estado_janela(calibracao, janela)
    dados["referencia"] = bool(conferencia and conferencia["ok"])
    return jsonify(dados)


@bp.get("/partidas")
def partidas():
    return jsonify({"partidas": listar_partidas()})


@bp.delete("/partidas")
def apagar_partidas():
    limpar_partidas()
    return jsonify({"mensagem": "Histórico apagado."})


@bp.get("/estatisticas")
def obter_estatisticas():
    return jsonify(estatisticas())
