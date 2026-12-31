"""Testes das decisões: pulo no momento certo, abaixar, velocidade, pulo agendado e partida."""
from app.bot.parametros import Parametros
from app.bot.piloto import Piloto, Sequencia
from app.bot.visao import Obstaculo


def cacto(x0, largura=17):
    return Obstaculo(x1=x0 + largura, topo=105, base=140, x0=x0)


def pterodactilo_baixo(x0):
    return Obstaculo(x1=x0 + 46, topo=100, base=140, x0=x0)


def pterodactilo_medio(x0):
    return Obstaculo(x1=x0 + 46, topo=75, base=115, x0=x0)


def rodar(piloto, obstaculos_do_instante, duracao, passo=1 / 60):
    """Simula o bot: a cada quadro chama o planejador e aplica o que ele pediu, com a latência."""
    p = piloto.p
    comandos, t = [], 0.0
    agendado = None
    while t < duracao:
        obstaculos = obstaculos_do_instante(t)
        comando = piloto.decidir(obstaculos, t)
        comandos.append((round(t, 3), comando))
        if comando.pular_em is not None and agendado is None:
            agendado = t + comando.pular_em - p.latencia
        if agendado is not None and t >= agendado:
            piloto.confirmar_pulo_planejado(t)
            agendado = None
        t += passo
    return comandos


def test_pula_no_momento_certo_com_velocidade_padrao():
    p = Parametros()
    piloto = Piloto(p, 0.0)
    velocidade = 360.0                       # 6 px por quadro a 60 fps
    comandos = rodar(piloto, lambda t: [cacto(300 - velocidade * t)], 0.6)
    pulos = [t for t, c in comandos if c.pular]
    assert len(pulos) == 1
    # Pulo começa quando o cacto ainda está a uns 80 unidades da frente do dino
    distancia = (300 - velocidade * pulos[0]) - p.x_dino_direita
    assert 60 <= distancia <= 110


def test_nao_pula_de_novo_enquanto_esta_no_ar():
    piloto = Piloto(agora=0.0)
    t = 0.0
    for _ in range(30):                      # ~0,5 s, dentro do pulo
        piloto.decidir([Obstaculo(x1=150.0, topo=105, base=140, x0=130.0)], t)
        t += 1 / 60
    assert piloto.saltos == 1


def test_abaixa_para_pterodactilo_medio_sem_pular():
    piloto = Piloto(agora=0.0)
    velocidade = 360.0
    comandos = rodar(piloto, lambda t: [pterodactilo_medio(300 - velocidade * t)], 1.2)
    assert any(c.abaixado for _, c in comandos)
    assert not any(c.pular for _, c in comandos)


def test_abaixar_cobre_o_pterodactilo_inteiro():
    # Regressão: o abaixar era solto cedo demais e o pterodáctilo acertava a cabeça
    p = Parametros()
    piloto = Piloto(p, 0.0)
    velocidade = 360.0
    comandos = rodar(piloto, lambda t: [pterodactilo_medio(300 - velocidade * t)], 1.2)
    t_entrada = (300 - p.x_dino_direita) / velocidade
    t_saida = (300 + 46 - p.x_dino_traseira) / velocidade
    abaixado = [t for t, c in comandos if c.abaixado]
    assert abaixado, "devia abaixar"
    assert min(abaixado) <= t_entrada + 0.02
    assert max(abaixado) >= t_saida - 0.02


def test_pulo_marcado_cobre_o_cacto_seguinte():
    # Dois cactos seguidos e perto: um pulo só deve cobrir os dois, sem pulo extra
    p = Parametros()
    piloto = Piloto(p, 0.0)
    velocidade = 360.0
    obstaculos = lambda t: [cacto(300 - velocidade * t), cacto(330 - velocidade * t)]  # noqa: E731
    comandos = rodar(piloto, obstaculos, 1.0)
    assert sum(1 for _, c in comandos if c.pular) == 1


def inicios_fieis(piloto, obstaculos_do_instante, duracao, passo=1 / 60):
    """Como o jogador.py: primeiro o pulo agendado (se chegou a hora), depois a decisão do quadro.

    Devolve o instante em que o dino de fato começa cada pulo (no jogo).
    """
    p = piloto.p
    pendente, inicios, t = None, [], 0.0
    while t < duracao:
        if pendente is not None and t >= pendente:
            piloto.confirmar_pulo_planejado(t)
            inicios.append(piloto._inicio_pulo)
            pendente = None
        comando = piloto.decidir(obstaculos_do_instante(t), t)
        if comando.pular:
            inicios.append(t + p.latencia)
            pendente = None
        elif comando.pular_em is not None:
            pendente = t + comando.pular_em - p.latencia
        else:
            pendente = None
        t += passo
    return inicios


def test_dois_cactos_perto_pulo_antecipado_para_deixar_pouso_para_o_segundo():
    # Regressão: o primeiro pulo saía no meio da janela e pousava tarde demais para o segundo cacto.
    # Cena real (440 px/s, cacto grande logo atrás): o plano antigo morria em todas as cenas assim.
    p = Parametros()
    velocidade = 440.0
    piloto = Piloto(p, 0.0)
    piloto.velocidade.velocidade = velocidade      # a velocidade já foi medida
    piloto.velocidade._medido = True
    x1, x2, w2 = 300.0, 300.0 + 17 + 150, 25.0
    obstaculos = lambda t: [                       # noqa: E731
        Obstaculo(x1=x1 - velocidade * t + 17, topo=105, base=140, x0=x1 - velocidade * t),
        Obstaculo(x1=x2 - velocidade * t + w2, topo=90, base=140, x0=x2 - velocidade * t),
    ]
    inicios = inicios_fieis(piloto, obstaculos, 2.0)
    assert len(inicios) == 2                        # um pulo para cada cacto
    primeiro, segundo = inicios
    assert segundo - primeiro >= p.duracao_pulo     # o segundo só começa depois que o primeiro pousa
    entrada_2 = (x2 - p.x_dino_direita) / velocidade
    assert segundo <= entrada_2 - 0.02              # com folga, não colado no limite da janela


def test_estimador_converge_para_a_velocidade_real():
    piloto = Piloto(agora=0.0)
    x, t = 900.0, 0.0
    for _ in range(120):                     # obstáculo andando 8 px por quadro = 480 px/s
        piloto.decidir([Obstaculo(x1=x, topo=105, base=140, x0=x - 17)], t)
        x -= 8.0
        t += 1 / 60
    assert abs(piloto.velocidade.velocidade - 480) < 2


def test_pulo_agendado_nao_e_recalculado_a_cada_leitura():
    piloto = Piloto(agora=0.0)
    velocidade = 480.0
    t = 0.0
    planejados = []
    for _ in range(12):
        comando = piloto.decidir([cacto(400 - velocidade * t)], t)
        if comando.pular_em is not None:
            planejados.append(round(t + comando.pular_em, 3))
        t += 1 / 30
    # A primeira leitura usa só a velocidade prevista. Depois de medida, o instante fica fixo.
    assert len(set(planejados[1:])) == 1


def test_plano_antecipado_quando_a_velocidade_medida_e_maior():
    # Regressão: o bot começa prevendo 360 px/s; o cacto real anda a 480. O plano antigo ficava
    # travado no instante tardio (0,64 s) e o cacto acertava o dinossauro. Agora o pulo é antecipado.
    p = Parametros()
    piloto = Piloto(p, 0.0)
    velocidade = 480.0
    comandos = rodar(piloto, lambda t: [cacto(400 - velocidade * t)], 1.0)
    inicios = [t + c.pular_em for t, c in comandos if c.pular_em is not None]
    inicios += [t for t, c in comandos if c.pular]
    assert inicios, "devia pular"
    entrada = (400 - p.x_dino_direita) / velocidade    # quando a frente do cacto chega ao dino
    assert min(inicios) <= entrada - 0.05              # o pulo sai antes do cacto encostar


def test_cancelar_pulo_planejado_nao_pula():
    piloto = Piloto(agora=0.0)
    piloto.decidir([cacto(300.0)], 0.0)
    assert piloto._pulo_planejado is not None
    piloto.cancelar_pulo_planejado()
    assert piloto._pulo_planejado is None


def test_sequencia_inicia_e_termina_a_partida():
    s = Sequencia()
    assert s.atualizar(0.0, 0.0) is None
    assert s.atualizar(0.0, 0.5) is None
    assert s.atualizar(0.0, 1.0) == "pressionar_espaco"
    assert s.atualizar(0.01, 1.1) == "iniciou"
    assert s.estado == "jogando"
    assert s.atualizar(0.01, 2.0) is None
    assert s.atualizar(0.0, 2.5) is None
    assert s.atualizar(0.0, 3.2) == "terminou"
    assert s.estado == "parado"
    assert s.atualizar(0.0, 4.2) == "pressionar_espaco"   # reinicia sozinho


def test_pausa_fora_de_foco_nao_vira_fim_de_partida():
    # Regressão: o bot ficava sem ver o jogo (sem foco). Ao voltar, a tela parada nesse tempo não pode
    # contar como fim de partida. O relógio da tela parada recomeça na volta.
    s = Sequencia()
    s.atualizar(0.02, 0.0)
    s.atualizar(0.02, 0.1)
    assert s.estado == "jogando"
    s.suspender()
    assert s.atualizar(0.0, 3.0) is None
    assert s.atualizar(0.0, 3.5) is None
    assert s.atualizar(0.0, 3.95) == "terminou"   # 0,9 s parado depois de voltar


def passaro_medio(x0):
    """Pterodáctilo na altura da cabeça: precisa abaixar."""
    return Obstaculo(x1=x0 + 46, topo=75, base=115, x0=x0)


def test_abaixa_para_passaro_mesmo_com_cacto_a_vista():
    # Regressão: com um cacto visível (que pede pulo), o bot deixava de abaixar para o pássaro
    p = Parametros()
    piloto = Piloto(p, 0.0)
    velocidade = 360.0
    abaixou = False
    for k in range(240):
        t = k / 60
        obstaculos = [passaro_medio(300 - velocidade * t)]
        cacto_x = 440 - velocidade * t
        if cacto_x > 98:
            obstaculos.append(Obstaculo(x1=cacto_x + 17, topo=105, base=140, x0=cacto_x))
        abaixou |= piloto.decidir(obstaculos, t).abaixado
    assert abaixou


def test_asas_que_mudam_a_base_nao_trocam_abaixar_por_pular():
    # Regressão: a base do pássaro oscila entre 115 e 121 quando as asas batem; não pode virar pulo
    p = Parametros()
    piloto = Piloto(p, 0.0)
    velocidade = 360.0
    pulos = 0
    for k in range(180):
        t = k / 60
        base = 121 if (k // 8) % 2 else 115
        x0 = 300 - velocidade * t
        comando = piloto.decidir([Obstaculo(x1=x0 + 46, topo=75, base=base, x0=x0)], t)
        pulos += comando.pular
    assert pulos == 0


def test_tela_ilegivel_nao_apaga_os_obstaculos_ja_conhecidos():
    # Cego (troca de cores): o bot segue com o passaro que já tinha visto, sem aprender nada novo
    p = Parametros()
    piloto = Piloto(p, 0.0)
    velocidade = 360.0
    for k in range(20):
        t = k / 60
        piloto.decidir([passaro_medio(300 - velocidade * t)], t)
    assert len(piloto._rastros) == 1
    for k in range(20, 40):                 # 0,33 s sem enxergar
        t = k / 60
        piloto.decidir([], t, cego=True)
    assert len(piloto._rastros) == 1        # não foi esquecido: a tela só está ilegível
    assert piloto._rastros[0]["x1"] == 300 - velocidade * 19 / 60 + 46
