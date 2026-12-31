# O que mudou nesta versão

Problema observado: o bot morria cedo demais, às vezes já no primeiro obstáculo, e não passava de
um ou dois pulos seguidos. A análise quadro a quadro de uma morte mostrou três causas.

## 1. Planejamento dos pulos (`app/bot/piloto.py`)

Antes, cada obstáculo era tratado sozinho, no meio da janela em que o pulo cobre ele. Um pulo novo
só pode começar depois que o anterior pousa (0,58 s). Quando dois cactos vinham seguidos, o primeiro
pulo caía no meio da janela e pousava tarde para o segundo.

Agora o bot escolhe o instante do pulo que cobre o obstáculo mais urgente **e** deixa tempo de pouso
para o seguinte, com margem de 30 ms nas bordas da janela. Um plano agendado é mantido enquanto
continuar valendo, e é trocado se a leitura seguinte mostrar que ele ficou tarde.

## 2. Visão até a borda do canvas (`app/bot/parametros.py`, `fim_visao`)

A visão ia só até x=420. O bot só enxergava um obstáculo quando ele já estava quase no dinossauro,
e sem essa antecedência não dá para planejar a cadeia de pulos. Agora vai até x=600.

## 3. Laço de controle (`app/bot/jogador.py`)

- A imagem é datada pelo meio da captura, e não pelo início do laço.
- O bot solta `down` antes de apertar `space` (no Chrome, o pulo é ignorado com `down` segurado).
- A janela de espera do pulo agendado acompanha o tempo real de cada quadro. Com a janela fixa de
  30 ms, um quadro de 40 ms fazia o aperto sair atrasado.

## Resultados na simulação (mesmo modelo do Chrome, parâmetros `PERIODO=2 LATENCIA=3 INVERSAO_PX=6000 FADE_S=12 pteros_desde=8.5`)

| Versão | 60 s (40 sementes) | 120 s (30 sementes) |
| --- | --- | --- |
| Original, visão 420 (sua configuração) | 42,7 s, 11/40 sobrevivem | 42,4 s, 0/30 sobrevivem |
| Original, visão 600 (só a visão mudou) | 54,2 s, 29/40 | 72,8 s, 1/30 |
| **Esta versão** (planejador + visão 600) | **54,5 s, 30/40** | **78,3 s, 4/30** |

Em 224 cenas de dois cactos próximos (`python tests/cenas_cadeia.py .`), com velocidade já medida,
o planejador original morre em 9% dos casos e esta versão em 0%. Se a velocidade inicial prevista
estiver errada (o bot começa achando 360 px/s e o obstáculo anda a 480), o original chega a morrer
em quase metade das cenas porque mantém um plano tardio; esta versão corrige o plano. Esse caso
extremo não está no script.

**Atenção:** a simulação é um modelo. A latência (`latencia` em `parametros.py`) é o ajuste mais
sensível: com 8 quadros (133 ms) de atraso, só 1 de 40 partidas sobrevive a 60 s. Meça a latência
do seu computador antes de confiar nos números.

## Como validar

```
python -m pytest -q
PERIODO=2 LATENCIA=3 PRECISO=1 INVERSAO_PX=6000 FADE_S=12 python tests/simulacao_chrome.py . 40 60 8.5
```

Para comparar com a versão antiga da visão: `FIM_VISAO=420 python tests/simulacao_chrome.py ...`.

## 4. Calibração que não some sozinha e botões ao lado do jogo

Problema observado: o bot ficava pedindo "A imagem do jogo mudou... calibre de novo" e apagava a
calibração sem motivo.

- **Causa 1 (conferência no fim da partida).** Ao fim de cada partida o bot conferia a tela com a
  referência. Na tela de Game Over, o cacto que bateu no dinossauro fica encostado no recorte, e a
  conferência falhava. Em uma varredura de posições de cacto encostado, ela falhou em cerca de
  metade dos casos. Agora a conferência só roda ao ligar o bot.
- **Causa 2 (pausa virava fim de partida).** Ao perder o foco ou sair da área visível com o jogo
  parado, a primeira leitura ao voltar contava a tela parada como fim de partida, e a conferência
  disparava. Agora o tempo fora de vista não conta, e a partida interrompida não vai para o histórico.
- **Causa 3 (calibração apagada).** Qualquer falha de conferência apagava `calibracao.json` e
  `referencia.png`. Agora o bot nunca apaga a calibração: ela só muda quando você calibra de novo
  (a nova substitui a antiga, porque o arquivo é um só) ou quando o bot se reajusta a um tamanho novo.
- **Início pelo interruptor.** O clique no AI/Bot Mode tirava o foco do jogo, e o bot recusava o
  início com "sem foco" por causa de uma leitura de antes do clique. Agora o foco volta ao jogo e o
  servidor é informado antes de ligar.
- **Layout.** Começar o jogo, Pausar, Calibrar, Ver o que o bot enxerga e o AI/Bot Mode ficam numa
  coluna à direita do jogo, fixa ao rolar a página. Assim não cobrem a tela do jogo.
