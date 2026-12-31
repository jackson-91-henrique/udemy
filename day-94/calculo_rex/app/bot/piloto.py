"""Decisões do bot: quando pular, quando abaixar e quando a partida começou ou acabou.

Para cada obstáculo, o bot calcula em que intervalo de tempo ele atravessa a caixa do
dinossauro: começa quando a frente do obstáculo chega à frente do dino e termina quando a
parte de trás dele passa pelas costas do dino. Com isso:

- pular: o pulo precisa estar no ar, com altura suficiente, durante toda essa passagem;
- abaixar: o dino precisa estar abaixado durante a passagem (com uma pequena margem).

Obstáculos que somem atrás do dinossauro continuam sendo acompanhados pela velocidade do
cenário. Assim o abaixar não é solto cedo demais, que era o que acontecia antes.

Nada aqui toca no teclado ou na tela, então é fácil de testar com dados falsos.
"""
import math
from dataclasses import dataclass
from typing import Optional

from .parametros import Parametros
from .visao import ABAIXAR, PULAR, Obstaculo, tipo_do_obstaculo

IGNORAR_TIPO = "ignorar"

PARADO = "parado"
JOGANDO = "jogando"
DISTANCIA_MAXIMA_ACOMPANHADA = 1.5  # segundos sem ver um obstáculo antes de esquecê-lo
JANELA_DE_BASES = 5                 # quantas medidas da base guardar para classificar o obstáculo


@dataclass(frozen=True)
class Comando:
    pular: bool = False      # apertar a barra de espaço agora
    abaixado: bool = False   # o dinossauro deve estar abaixado neste instante
    # Se não pular agora: em quantos segundos o pulo deve começar no jogo (para quem quiser agendar)
    pular_em: Optional[float] = None


class EstimadorVelocidade:
    """Velocidade do cenário, em unidades por segundo.

    Antes de medir, segue a aceleração do jogo (ele começa em 6 px por quadro e acelera).
    Depois, suaviza as medidas feitas nos obstáculos que aparecem na tela.
    """

    def __init__(self, params: Parametros, agora: float = 0.0):
        self.p = params
        self._inicio = agora
        self._medido = False
        self.velocidade = params.velocidade_inicial

    def prever(self, agora: float) -> None:
        if not self._medido:
            previsao = self.p.velocidade_inicial + self.p.aceleracao * (agora - self._inicio)
            self.velocidade = min(previsao, self.p.velocidade_maxima_jogo)

    def medir(self, velocidade_medida: float) -> None:
        if not 0 < velocidade_medida <= self.p.velocidade_maxima * 1.3:
            return
        if not self._medido:
            self.velocidade = velocidade_medida
            self._medido = True
        else:
            self.velocidade = 0.8 * self.velocidade + 0.2 * velocidade_medida
        self.velocidade = min(max(self.velocidade, self.p.velocidade_minima), self.p.velocidade_maxima)


MARGEM_DE_MUDANCA = 4.0  # o obstáculo só muda de categoria se a base passar essa margem do limite
GRADE_PLANEJAMENTO = 0.002  # passo (s) da busca do instante do pulo
FOLGA_DUCK = 0.02           # folga (s) entre soltar 'para baixo' e apertar espaço: no Chrome, espaço com 'para baixo' segurado não pula
MARGEM_PULO = 0.03          # margem (s) exigida nas bordas da janela de cada pulo, para absorver o atraso do teclado e da tela


def _tipo_do_rastro(rastro: dict, p: Parametros) -> str:
    """Tipo do obstáculo, com histerese.

    As asas do pterodáctilo batem: a base oscila algumas unidades a cada batida. Se a classificação
    seguisse cada medida (ou a mediana), a oscilação na fronteira faria o bot trocar abaixar por pular
    no meio da passagem. Por isso o tipo só muda quando a mediana passa a margem do limite.
    """
    bases = sorted(rastro["bases"])
    mediana = bases[len(bases) // 2]
    atual = rastro.get("tipo")
    if atual is None:
        novo = tipo_do_obstaculo(mediana, p)
    elif atual == ABAIXAR and mediana >= p.base_pulo + MARGEM_DE_MUDANCA:
        novo = PULAR
    elif atual == PULAR and mediana <= p.base_pulo - MARGEM_DE_MUDANCA:
        novo = ABAIXAR
    else:
        novo = atual
    if novo == IGNORAR_TIPO:
        novo = tipo_do_obstaculo(mediana, p)
    rastro["tipo"] = novo
    return novo


def _fracao_de_altura_do_pulo(altura_necessaria: float, p: Parametros) -> tuple[float, float]:
    """Trecho do pulo (0 a 1) em que o dinossauro fica pelo menos nessa altura: (início, fim).

    A altura segue uma parábola com pico em 0,5, então o trecho é simétrico em torno disso.
    """
    razao = min(1.0, max(0.0, altura_necessaria / p.altura_pulo))
    inicio = (1 - math.sqrt(1 - razao)) / 2
    return inicio, 1 - inicio


class Piloto:
    """Decide, quadro a quadro, quando pular e quando abaixar."""

    def __init__(self, params: Optional[Parametros] = None, agora: float = 0.0):
        self.p = params or Parametros()
        self.velocidade = EstimadorVelocidade(self.p, agora)
        self.saltos = 0
        self.abaixadas = 0
        self._rastros: list[dict] = []     # obstáculos acompanhados, mesmo os que já sumiram
        self._inicio_pulo: Optional[float] = None      # quando o último pulo começou no jogo
        self._pulo_planejado: Optional[float] = None   # quando começa um pulo agendado, ainda não feito
        self._abaixado_antes = False

    # ----- acompanhamento -----

    def _acompanhar(self, obstaculos: list[Obstaculo], agora: float) -> None:
        p = self.p
        vistos = [o for o in obstaculos if tipo_do_obstaculo(o.base, p) != "ignorar"]
        v = self.velocidade.velocidade
        atualizados: list[dict] = []
        usados: set[int] = set()

        for obstaculo in sorted(vistos, key=lambda o: o.x1):
            melhor, melhor_distancia = None, None
            for indice, rastro in enumerate(self._rastros):
                if indice in usados:
                    continue
                dt = agora - rastro["t"]
                x1_previsto = rastro["x1"] - v * dt
                distancia = abs(x1_previsto - obstaculo.x1)
                tolerancia = 8.0 + 0.1 * v * dt
                if distancia <= tolerancia and (melhor_distancia is None or distancia < melhor_distancia):
                    melhor, melhor_distancia = indice, distancia

            if melhor is None:
                atualizados.append({"x1": obstaculo.x1, "t": agora, "x0": obstaculo.x0,
                                    "topo": obstaculo.topo, "base": obstaculo.base,
                                    "bases": [obstaculo.base]})
                continue

            rastro = self._rastros[melhor]
            usados.add(melhor)
            dt = agora - rastro["t"]
            if dt >= 0.01:
                # O obstáculo andou para a esquerda: a diferença de posição mede a velocidade
                self.velocidade.medir((rastro["x1"] - obstaculo.x1) / dt)
            rastro.update(x1=obstaculo.x1, t=agora, topo=obstaculo.topo, base=obstaculo.base)
            rastro["bases"] = (rastro["bases"] + [obstaculo.base])[-JANELA_DE_BASES:]
            if obstaculo.x0 is not None:
                rastro["x0"] = obstaculo.x0
            atualizados.append(rastro)

        # Os que não foram vistos continuam por um tempo, pela previsão, até a parte de trás passar
        for indice, rastro in enumerate(self._rastros):
            if indice in usados:
                continue
            dt = agora - rastro["t"]
            x1_previsto = rastro["x1"] - v * dt
            if dt < DISTANCIA_MAXIMA_ACOMPANHADA and x1_previsto > p.x_dino_traseira:
                atualizados.append(rastro)
        self._rastros = atualizados

    def _passagem(self, rastro: dict, v: float, agora: float) -> tuple[float, float]:
        """Quando (em segundos a partir de agora) o obstáculo entra e sai da caixa do dinossauro."""
        p = self.p
        dt = agora - rastro["t"]
        x1 = rastro["x1"] - v * dt
        t_saida = (x1 - p.x_dino_traseira) / v
        if rastro["x0"] is None:
            t_entrada = 0.0          # já estava na frente do dinossauro quando foi visto
        else:
            x0 = rastro["x0"] - v * dt
            t_entrada = max(0.0, (x0 - p.x_dino_direita) / v)
        return t_entrada, t_saida

    # ----- decisões -----

    def _janelas(self, agora: float, v: float) -> tuple[list[tuple[float, float]], list[tuple[float, float]]]:
        """Janelas de tempo (a partir de agora) dos obstáculos que o bot ainda precisa tratar.

        Pulo: (início mais cedo, início mais tarde) do pulo. Um pulo que começa em s cobre o
        obstáculo se s está nessa janela: no ar, alto o bastante, durante toda a passagem.
        Abaixar: (entrada, saída) da passagem, com a margem de ação.
        """
        p = self.p
        pulos: list[tuple[float, float]] = []
        abaixos: list[tuple[float, float]] = []
        for rastro in self._rastros:
            tipo = _tipo_do_rastro(rastro, p)
            if tipo not in (PULAR, ABAIXAR):
                continue
            t_entrada, t_saida = self._passagem(rastro, v, agora)
            if t_saida <= 0:
                continue
            if tipo == PULAR:
                altura_necessaria = min(p.altura_pulo, p.base_chao - rastro["topo"] + p.folga_altura)
                inicio, fim = _fracao_de_altura_do_pulo(altura_necessaria, p)
                a = t_saida - fim * p.duracao_pulo          # início mais cedo: já alto na saída
                b = t_entrada - inicio * p.duracao_pulo     # início mais tarde: já alto na entrada
                if b >= 0:                                   # janela já perdida não tem o que planejar
                    pulos.append((a, b))
            else:
                abaixos.append((t_entrada - p.margem_acao, t_saida + p.margem_acao))
        return pulos, abaixos

    @staticmethod
    def _na_zona_de_abaixar(s: float, abaixos: list[tuple[float, float]]) -> bool:
        """True se apertar espaço em s cairia enquanto o dino tem que estar abaixado.

        A zona é semiaberta, [entrada - folga, saída + folga): assim, empurrar s para o fim da zona
        já o tira de dentro dela (com intervalo fechado, o empurrão nunca sairia).
        """
        return any(entrada - FOLGA_DUCK <= s < saida + FOLGA_DUCK for entrada, saida in abaixos)

    def _empurrar_para_fora(self, s: float, abaixos: list[tuple[float, float]]) -> float:
        """Se s cai na zona de abaixar, empurra s para depois dela."""
        while self._na_zona_de_abaixar(s, abaixos):
            s = min(saida for entrada, saida in abaixos if entrada - FOLGA_DUCK <= s < saida + FOLGA_DUCK) + FOLGA_DUCK
        return s

    def _encaixa(self, s: float, pulos: list[tuple[float, float]], abaixos: list[tuple[float, float]],
                 margem: float) -> bool:
        """True se um pulo começando em s, e os que forem preciso depois, cobrem todos os obstáculos
        com pelo menos `margem` de folga em cada borda da janela.

        Um pulo novo só pode começar depois que o anterior pousar. Por isso, quando dois obstáculos
        estão perto, o primeiro pulo precisa sair mais cedo, para deixar tempo de pouso para o segundo.
        """
        T = self.p.duracao_pulo
        if self._na_zona_de_abaixar(s, abaixos):
            return False
        inicios = [s]
        ultimo = s
        for a, b in sorted(pulos, key=lambda janela: janela[1]):   # mais urgente primeiro
            if any(a + margem <= j <= b - margem for j in inicios):
                continue                                           # já coberto por um pulo planejado
            novo = self._empurrar_para_fora(max(a + margem, ultimo + T), abaixos)
            if novo > b - margem:
                return False
            inicios.append(novo)
            ultimo = novo
        return True

    def _melhor_inicio(self, inferior: float, superior: float, pulos, abaixos, margem: float) -> Optional[float]:
        """Instante do próximo pulo com mais folga nas bordas das janelas que ele cobre, ou None."""
        melhor, melhor_folga = None, -1.0
        passo = GRADE_PLANEJAMENTO
        n = int(math.floor((superior - inferior) / passo + 1e-9))
        for k in range(n + 1):
            s = inferior + k * passo
            if not self._encaixa(s, pulos, abaixos, margem):
                continue
            cobertos = [(a, b) for a, b in pulos if a + margem <= s <= b - margem]
            if not cobertos:
                continue                                    # este pulo não cobre nada: é desperdício
            folga = min(min(s - a, b - s) for a, b in cobertos)
            if folga > melhor_folga:
                melhor, melhor_folga = s, folga
        return melhor

    def _proximo_pulo(self, agora: float, v: float) -> Optional[float]:
        """Em quantos segundos (a partir de agora) o próximo pulo deve começar no jogo.

        Escolhe o instante que cobre o obstáculo mais urgente e deixa tempo de pouso para os
        seguintes. Entre os instantes possíveis, prefere o mais longe das bordas da janela, que é
        o meio quando há um obstáculo só. Devolve None se nenhum obstáculo pede pulo.
        """
        p = self.p
        T = p.duracao_pulo
        pulos, abaixos = self._janelas(agora, v)
        inferior = p.latencia                     # o pulo só sai depois que a tecla chega ao jogo
        if self._inicio_pulo is not None and agora < self._inicio_pulo + T:
            no_ar = self._inicio_pulo - agora      # pulo já apertado: início no jogo, relativo a agora
            inferior = max(inferior, no_ar + T)    # só pode pousar antes de pular de novo
            pulos = [(a, b) for a, b in pulos if not (a <= no_ar <= b)]   # este pulo já cobre
        if not pulos:
            return None
        ultimo_b = min(b for _, b in pulos)

        # Primeiro tenta com margem de segurança; sem plano assim, aceita margem zero (o melhor possível)
        for margem in (MARGEM_PULO, 0.0):
            superior = ultimo_b - margem
            # Um pulo já agendado continua valendo enquanto cobre tudo com essa margem
            if self._pulo_planejado is not None:
                fixo = self._pulo_planejado - agora
                if inferior - 1e-9 <= fixo <= superior + 1e-9 and self._encaixa(fixo, pulos, abaixos, margem):
                    return fixo
            s = self._melhor_inicio(inferior, superior, pulos, abaixos, margem)
            if s is not None:
                return s

        # Nada encaixa: sem plano possível. Segue o mais urgente, o mais cedo que der.
        urgente_a, urgente_b = min(pulos, key=lambda janela: janela[1])
        return max(inferior, min(ultimo_b, (urgente_a + urgente_b) / 2))

    def _deve_abaixar(self, agora: float, v: float) -> bool:
        p = self.p
        for rastro in self._rastros:
            if _tipo_do_rastro(rastro, p) != ABAIXAR:
                continue
            t_entrada, t_saida = self._passagem(rastro, v, agora)
            # Aperta quando o começo da passagem chega (com a latência), solta depois da passagem
            if t_entrada - p.margem_acao <= p.latencia and t_saida + p.margem_acao > p.latencia:
                return True
        return False

    def cancelar_pulo_planejado(self) -> None:
        """Quem agendou o pulo desistiu dele (por exemplo, o jogo perdeu o foco)."""
        self._pulo_planejado = None

    def confirmar_pulo_planejado(self, agora_envio: float) -> None:
        """Quem agendou o pulo avisa que o enviou agora. O pulo começa na latência depois."""
        if self._pulo_planejado is None:
            return
        self._inicio_pulo = max(self._pulo_planejado, agora_envio + self.p.latencia)
        self._pulo_planejado = None
        self.saltos += 1

    def decidir(self, obstaculos: list[Obstaculo], agora: float, cego: bool = False) -> Comando:
        """Decide o que fazer neste quadro.

        - pular=True: apertar espaço agora (o pulo começa na latência);
        - pular_em=t: há um pulo agendado para daqui a t segundos (o início no jogo). Quem
          agenda envia a tecla em (t - latência) e chama confirmar_pulo_planejado;
        - abaixado: o dinossauro deve estar abaixado neste instante.

        cego=True quando a tela não está legível (por exemplo, no meio da troca de cores).
        Nesse caso o bot não aprende nada novo: segue com o que já sabia, com a posição prevista.
        """
        p = self.p
        self.velocidade.prever(agora)
        if not cego:
            self._acompanhar(obstaculos, agora)
        v = self.velocidade.velocidade
        inicio = self._proximo_pulo(agora, v)      # em quantos segundos o pulo deve começar no jogo
        pular = False
        pular_em: Optional[float] = None

        if inicio is None:
            self._pulo_planejado = None
        elif inicio <= p.latencia + 1e-9:
            pular = True                           # o pulo tem que sair já: aperta agora
            self._pulo_planejado = None
            self._inicio_pulo = agora + p.latencia
            self.saltos += 1
        else:
            self._pulo_planejado = agora + inicio  # aperta em (inicio - latencia); o instante fica fixo
            pular_em = inicio

        # Abaixar: vale para qualquer pássaro baixo que esteja na passagem, havendo ou não cactos.
        # Só não abaixa enquanto o dinossauro está no ar ou quando vai pular agora.
        no_ar_agora = self._inicio_pulo is not None and agora < self._inicio_pulo + p.duracao_pulo
        abaixado = (not pular) and (not no_ar_agora) and self._deve_abaixar(agora, v)
        if abaixado and not self._abaixado_antes:
            self.abaixadas += 1
        self._abaixado_antes = abaixado
        return Comando(pular=pular, abaixado=abaixado, pular_em=pular_em)


class Sequencia:
    """Descobre se a partida está rolando: se a tela para de mudar, o dino morreu."""

    def __init__(self, params: Optional[Parametros] = None):
        self.p = params or Parametros()
        self.estado = PARADO
        self._ultimo_evento: Optional[float] = None

    def suspender(self) -> None:
        """O bot não estava vendo o jogo (fora de foco ou fora da área): a tela parada nesse tempo não conta.

        O estado (jogando ou parado) continua o mesmo; só o relógio da tela parada recomeça na volta.
        Sem isso, voltar ao foco com o jogo pausado virava "terminou" na primeira leitura.
        """
        self._ultimo_evento = None

    def atualizar(self, movimento: float, agora: float) -> Optional[str]:
        """Retorna 'iniciou', 'terminou', 'pressionar_espaco' ou None."""
        if movimento > self.p.limiar_movimento:
            self._ultimo_evento = agora
            if self.estado == PARADO:
                self.estado = JOGANDO
                return "iniciou"
            return None
        if self._ultimo_evento is None:
            self._ultimo_evento = agora
        if agora - self._ultimo_evento < self.p.tempo_parado:
            return None
        self._ultimo_evento = agora
        if self.estado == JOGANDO:
            self.estado = PARADO
            return "terminou"
        return "pressionar_espaco"
