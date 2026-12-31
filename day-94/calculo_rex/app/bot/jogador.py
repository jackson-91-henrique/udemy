"""Loop do bot: captura a faixa de visão, decide e aperta as teclas.

O aperto de pulo é agendado: quando o planejador diz em quanto tempo o pulo deve começar,
o bot espera esse instante e aperta a barra de espaço nele. Assim o tempo de decisão do
loop (a cada leitura da tela) não atrasa o pulo.
"""
import threading
import time
from datetime import datetime
from typing import Callable, Optional

from .captura import capturar
from .janela import JanelaMudou
from .parametros import Parametros
from .piloto import Piloto, Sequencia
from .visao import analisar, area_de_visao, escala_da_calibracao, faixa_visivel, fracao_alterada

Relatorio = Callable[..., None]
AoTerminarPartida = Callable[[str, float, int, int], None]
JANELA_DE_ESPERA = 0.03   # nos últimos 30 ms antes do pulo, o bot só espera (não captura)


def _sem_relatorio(fase, mensagem, **dados):
    return None


class JogadorRex:
    """Joga partidas seguidas. A calibração pode ser um dicionário fixo ou uma função
    que devolve a área atual (e lança JanelaMudou quando ela não vale mais).

    obter_foco devolve False quando o jogo não está em primeiro plano: aí o bot não aperta nada.
    """

    def __init__(
        self,
        calibracao,
        parar: threading.Event,
        relatorio: Optional[Relatorio] = None,
        ao_terminar_partida: Optional[AoTerminarPartida] = None,
        contagem: int = 5,
        parametros: Optional[Parametros] = None,
        ao_encerrar: Optional[Callable[[str], None]] = None,
        obter_foco: Optional[Callable[[], bool]] = None,
    ):
        self.obter_calibracao = calibracao if callable(calibracao) else (lambda: calibracao)
        self.parar = parar
        self.relatorio = relatorio or _sem_relatorio
        self.ao_terminar_partida = ao_terminar_partida
        self.contagem = contagem
        self.p = parametros or Parametros()
        self.ao_encerrar = ao_encerrar
        self.obter_foco = obter_foco

    def executar(self) -> None:
        try:
            import pyautogui  # importado aqui para os testes rodarem sem tela
        except Exception as erro:
            self.relatorio("erro", f"Não consegui carregar o pyautogui: {erro}")
            return

        pyautogui.PAUSE = 0
        pyautogui.FAILSAFE = True
        fase, mensagem, motivo = "parado", "Bot desligado.", "manual"
        try:
            if self._contagem_regressiva():
                self._jogar(pyautogui)
        except pyautogui.FailSafeException:
            fase, mensagem, motivo = "erro", "Parada de emergência: o mouse foi para um canto da tela.", "erro"
        except JanelaMudou as erro:
            fase, mensagem, motivo = "erro", erro.mensagem, erro.motivo
        except Exception as erro:
            fase, mensagem, motivo = "erro", f"Erro durante o jogo: {erro}", "erro"
        finally:
            pyautogui.keyUp("down")
        self.relatorio(fase, mensagem)
        if self.ao_encerrar:
            self.ao_encerrar(motivo)

    def _contagem_regressiva(self) -> bool:
        for restante in range(self.contagem, 0, -1):
            self.relatorio("contagem", f"Bot ligado. Começa em {restante}s. Mantenha o jogo visível.", restante=restante)
            if self.parar.wait(1.0):
                return False
        # Sem isso a tela ficaria presa em "Começa em 1s" enquanto o jogo não começa
        self.relatorio("parado", "Aguardando o jogo começar. O bot aperta espaço para iniciar.")
        return True

    def _jogar(self, pyautogui) -> None:
        p = self.p
        sequencia = Sequencia(p)
        piloto: Optional[Piloto] = None
        referencia = None
        instante_referencia = 0.0
        abaixado = False
        pendente: Optional[float] = None   # instante (perf_counter) em que o pulo agendado deve sair
        inicio_partida = 0.0
        iniciada_em = ""
        partida_interrompida = False       # saiu da tela ou do foco no meio da partida: a duração ficou errada
        ultimo_relatorio = 0.0
        custo_iteracao = 0.02              # quanto dura um quadro do laço (medido; começa com um palpite)

        while not self.parar.is_set():
            agora = time.perf_counter()

            # Pulo agendado perto da hora: espera o instante exato e aperta. A janela de espera passa
            # de um quadro do laço: se o laço ainda pudesse ler a tela depois da hora, o aperto sairia
            # atrasado em até um quadro inteiro.
            janela = max(JANELA_DE_ESPERA, 1.5 * custo_iteracao)
            if pendente is not None and pendente - agora <= janela:
                while time.perf_counter() < pendente and not self.parar.is_set():
                    time.sleep(0.0005)
                if self.parar.is_set():
                    break
                if abaixado:
                    # No Chrome, espaço com "para baixo" segurado não pula: solta antes de apertar
                    pyautogui.keyUp("down")
                    abaixado = False
                pyautogui.press("space")
                piloto.confirmar_pulo_planejado(time.perf_counter())
                pendente = None
                continue

            try:
                calibracao = self.obter_calibracao()  # lança JanelaMudou se a área não vale mais
                fora_da_tela = False
            except JanelaMudou as erro:
                # Rolou a página ou trocou de aba e o jogo saiu da área visível: pausa e espera,
                # em vez de parar. Só para de vez quando a página deixa de responder.
                if erro.motivo != "fora_da_tela":
                    raise
                fora_da_tela = True
            if fora_da_tela or (self.obter_foco is not None and not self.obter_foco()):
                # Sem o jogo visível ou sem o foco: não aperta nada até ele voltar
                if abaixado:
                    pyautogui.keyUp("down")
                    abaixado = False
                pendente = None
                if piloto is not None:
                    piloto.cancelar_pulo_planejado()
                    partida_interrompida = True
                # O tempo fora de vista não conta como tela parada, e a próxima leitura não é comparada com a de antes
                sequencia.suspender()
                referencia = None
                mensagem = ("O jogo saiu da área visível. Role a página até ele aparecer inteiro." if fora_da_tela
                            else "O jogo não está em primeiro plano. Clique na página do jogo para o bot continuar.")
                self.relatorio("parado", mensagem)
                time.sleep(0.1)
                continue

            inicio_leitura = time.perf_counter()
            cinza = capturar(area_de_visao(calibracao, p))
            # A imagem representa o meio da captura: é esse o instante que o planejador usa
            agora_imagem = (inicio_leitura + time.perf_counter()) / 2
            ex, ey = escala_da_calibracao(calibracao)

            # Compara a tela com a de 0,25 s atrás: tela parada = partida acabou
            if referencia is None or agora - instante_referencia >= 0.25:
                referencia, instante_referencia = cinza, agora
            movimento = fracao_alterada(cinza, referencia)

            evento = sequencia.atualizar(movimento, agora)
            if evento == "pressionar_espaco":
                pyautogui.press("space")
            elif evento == "iniciou":
                piloto = Piloto(p, agora_imagem)
                inicio_partida = agora
                partida_interrompida = False
                iniciada_em = datetime.now().isoformat(timespec="seconds")
            elif evento == "terminou" and piloto is not None:
                if abaixado:
                    pyautogui.keyUp("down")
                    abaixado = False
                pendente = None
                duracao = agora - inicio_partida
                if self.ao_terminar_partida and duracao >= 1.0 and not partida_interrompida:
                    self.ao_terminar_partida(iniciada_em, duracao, piloto.saltos, piloto.abaixadas)
                self.relatorio("aguardando", "Partida encerrada. Reiniciando...",
                               saltos=piloto.saltos, abaixadas=piloto.abaixadas, tempo=round(duracao, 1))
                piloto = None

            if piloto is not None:
                obstaculos = analisar(cinza, p, x0=p.inicio_visao, y0=p.topo_visao, escala=(ex, ey))
                # Tela ilegível (troca de cores no meio): o planejador segue com o que já sabia
                cego = not faixa_visivel(cinza, p, x0=p.inicio_visao, y0=p.topo_visao, escala=(ex, ey))
                comando = piloto.decidir(obstaculos, agora_imagem, cego=cego)
                # Primeiro muda o abaixar (o pulo nunca sai com "para baixo" segurado); depois o espaço
                if comando.abaixado != abaixado:
                    if comando.abaixado:
                        pyautogui.keyDown("down")
                    else:
                        pyautogui.keyUp("down")
                    abaixado = comando.abaixado
                if comando.pular:
                    pyautogui.press("space")
                    pendente = None
                elif comando.pular_em is not None:
                    pendente = agora_imagem + comando.pular_em - p.latencia
                else:
                    pendente = None
                if agora - ultimo_relatorio >= 0.25:
                    ultimo_relatorio = agora
                    self.relatorio("jogando", "Desviando dos obstáculos...", saltos=piloto.saltos,
                                   abaixadas=piloto.abaixadas, tempo=round(agora - inicio_partida, 1))

            custo_iteracao = 0.8 * custo_iteracao + 0.2 * (time.perf_counter() - agora)
            folga = p.intervalo_quadro - (time.perf_counter() - agora)
            if folga > 0:
                time.sleep(folga)
