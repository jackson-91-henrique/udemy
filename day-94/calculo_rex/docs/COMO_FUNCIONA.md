# Como o bot funciona

O bot é um laço que roda em uma thread (`app/bot/jogador.py`). A cada leitura ele captura
só a faixa de visão do jogo, decide e aperta as teclas.

## 1. Visão (`app/bot/visao.py`)

- Captura apenas a faixa à frente do dinossauro (da posição 98 até 600, a borda do canvas),
  abaixo do placar. Menos pixels: leitura mais rápida.
- Separa o fundo dos objetos pelo contraste (funciona no modo claro e no escuro).
- Ignora a linha do chão: ela não separa obstáculos, e só é descartada quando sozinha tem
  altura de chão. Pedrinhas e pontinhos também são descartados pela largura e altura mínimas.
- Cada obstáculo recebe borda direita, topo e base. A base diz o que fazer:
  - base abaixo de 118: **pular** (cacto, pterodáctilo baixo);
  - base entre 93 e 118: **abaixar** (pterodáctilo na altura da cabeça);
  - base acima de 93: **ignorar** (passa por cima).

## 2. Decisão (`app/bot/piloto.py`)

Para cada obstáculo, o bot calcula em que intervalo de tempo ele atravessa a caixa do
dinossauro: começa quando a frente do obstáculo chega à frente do dino e termina quando a
parte de trás passa pelas costas.

- **Pulo**: o pulo precisa estar no ar, alto o bastante, durante toda essa passagem. Cada obstáculo
  que pede pulo define uma janela de instantes em que o pulo pode começar. O bot não escolhe o
  meio de cada janela isoladamente: ele escolhe o instante que cobre o obstáculo mais urgente
  **e deixa tempo de pouso para o próximo**, porque um pulo novo só começa depois que o anterior
  pousa. Entre os instantes possíveis, prefere o que tem mais folga nas bordas da janela, com
  margem mínima de 30 ms (`MARGEM_PULO`). Sem plano com essa margem, aceita margem zero.
- **Abaixar**: o dinossauro fica abaixado da entrada à saída do pterodáctilo, com uma
  margem de 60 ms para cada lado. Vale mesmo com cactos à vista (antes, a presença de um cacto
  cancelava o abaixar, e o dinossauro levantava em cima do pássaro).
- **Classificação estável**: as asas do pterodáctilo batem e a base dele oscila. O tipo do
  obstáculo só muda quando a mediana das últimas medidas passa 4 unidades além do limite, então
  a oscilação não faz o bot trocar abaixar por pular no meio da passagem.
- **Velocidade**: o jogo começa em 6 px por quadro e acelera. O bot segue essa aceleração
  e depois corrige pela medida real, a partir do deslocamento dos obstáculos na tela.
- Obstáculos que somem atrás do dinossauro continuam sendo acompanhados pela velocidade,
  até a parte de trás deles passar. Assim o abaixar não é solto cedo.

### Pulo agendado

O bot não aperta espaço só quando lê o obstáculo. Quando sabe o instante do pulo, ele agenda o
aperto para esse instante (menos a latência do teclado e do jogo). Um plano agendado continua
valendo enquanto cobre todos os obstáculos com a margem. Se a leitura seguinte mostra que ele
ficou tarde (por exemplo, porque a velocidade medida é maior que a prevista), o bot troca o
instante por outro. Assim o plano não fica preso ao primeiro palpite.

### Visão até a borda do canvas

A visão vai até x=600 (`fim_visao`), a borda do canvas. Antes ia só até 420, e o bot só enxergava
um obstáculo quando ele já estava quase na frente do dinossauro. Sem essa antecedência, o bot
não consegue planejar dois pulos seguidos: o primeiro pulo precisa sair antes de o segundo
cacto ser visto.

## Troca de cores (noite)

O jogo inverte as cores do fundo de tempos em tempos. A visão usa o fundo mais comum da imagem,
então funciona com fundo claro e escuro. A conferência da imagem de referência também compara só
o dinossauro, separado do fundo de cada imagem: o mesmo dinossauro com cores invertidas não conta
como layout trocado. Durante a troca gradual, quando o contraste some, o limite de visão acompanha
o contraste; se mesmo assim a tela ficar ilegível, o bot segue com o que já sabia e não para.

## 3. Ação (`app/bot/jogador.py`)

- `pyautogui` aperta `space` para pular e segura `down` para abaixar.
- Antes de apertar `space`, o bot solta `down`: no Chrome, espaço com `down` segurado não pula.
- O aperto agendado usa uma janela de espera que acompanha o tempo real de cada quadro do laço.
  Se a janela fosse fixa e menor que um quadro, o aperto sairia atrasado em até um quadro inteiro.
- A imagem é datada pelo meio da captura, e não pelo início do laço, para alinhar a posição dos
  obstáculos com o tempo do planejador.
- Só aperta teclas quando o jogo está em primeiro plano. Se você trocar de janela, o bot
  para de apertar e volta sozinho quando você clicar no jogo.
- Se o jogo sair da área visível (rolar a página, trocar de aba), o bot pausa e espera o jogo
  voltar. Ele só para de vez quando a página deixa de responder.
- Início da partida: a tela deixa de mudar. O bot aperta `space` para começar e detecta o
  primeiro movimento. Fim da partida: a tela para de mudar por 0,9 s.
- Pausa ou perda de foco não é fim de partida: o tempo fora de vista não entra nesse relógio, e
  a partida interrompida não vai para o histórico.
- A imagem de referência é conferida só ao ligar o bot, com o dinossauro parado no chão. Não é
  conferida no fim da partida: na tela de Game Over o cacto que bateu no dinossauro fica encostado
  no recorte e a comparação falharia sem motivo.

## 4. Parâmetros (`app/bot/parametros.py`)

As medidas seguem o jogo original do Chrome, a 60 quadros por segundo:

| Parâmetro | Valor | O que é |
| --- | --- | --- |
| `altura_pulo` | 88 | Altura de pico do pulo |
| `duracao_pulo` | 0,583 s | Tempo no ar (35 quadros, integração discreta da física do jogo) |
| `latencia` | 0,05 s | Tempo entre apertar a tecla e o jogo reagir |
| `margem_acao` | 0,06 s | Folga ao abaixar |
| `velocidade_inicial` | 360 | Velocidade inicial, em unidades por segundo |
| `aceleracao` | 3,6 | Quanto a velocidade cresce por segundo de jogo |
| `fim_visao` | 600 | Até onde o bot enxerga à direita (a borda do canvas) |
| `MARGEM_PULO` | 0,03 s | Folga mínima nas bordas da janela de cada pulo (em `piloto.py`) |

Se o bot errar sempre do mesmo jeito, os primeiros ajustes costumam ser `latencia` (se ele
pula tarde) e `duracao_pulo` (se ele cai antes ou depois do obstáculo). A `latencia` é o ajuste
mais sensível: na simulação, 80 ms a mais já reduz pela metade a quantidade de partidas que
sobrevivem a 60 s. Ela precisa ser medida no seu computador, não só estimada.

## Limite honesto

Os valores do pulo vêm da física do jogo original, mas não foram medidos no jogo que você
usa. Por isso a validação de precisão foi feita numa simulação desse modelo. Na prática,
confira a prévia e ajuste `latencia` e `duracao_pulo` se for preciso.
