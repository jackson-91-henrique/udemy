# Calibração

A calibração diz ao bot onde o jogo está na tela e em que escala ele aparece. Ela é feita
uma vez e **fica salva** em `instance/calibracao.json` (com a imagem de referência em
`instance/referencia.png`). Não é preciso calibrar de novo ao desligar o bot, ao recarregar a
página ou ao rolar a página.

**Uma nova calibração substitui a anterior.** O arquivo é um só: calibrar de novo troca o
`calibracao.json` e o `referencia.png` pelos novos. O bot nunca apaga a calibração sozinho.

## Como calibrar

1. Clique em **Começar o jogo** e depois em **Pausar o jogo**, na coluna à direita do jogo, com o dinossauro no chão.
2. Clique em **Calibrar a área do jogo** e marque, nesta ordem:
   - o topo da cabeça do dinossauro;
   - a base dos pés, onde ele encosta no chão;
   - a ponta do focinho.
3. A prévia mostra os obstáculos que o bot está lendo. Confira se o dinossauro está
   dentro da área e se a linha vermelha passa na frente dele.

Com a calibração salva, o AI/Bot Mode (também na coluna à direita do jogo) já fica liberado na próxima visita.

## O que acontece quando a janela muda

| O que mudou | O que o bot faz |
| --- | --- |
| A página rolou, ou a janela mudou de lugar | A área de captura acompanha o jogo. Nada a fazer. |
| O tamanho do jogo mudou (janela redimensionada ou zoom) | Ajusta sozinho: mede o dinossauro de novo na escala nova. Se não achar, para e pede para calibrar. |
| O jogo saiu da área visível ou perdeu o foco | O bot espera, sem apertar nada, até o jogo voltar. A partida interrompida não entra no histórico. |
| O layout não confere ao ligar o bot | Tenta achar o dinossauro de novo. Se não achar, não liga e pede para calibrar. |
| Você desligou o bot | Nada. A calibração fica salva. |
| Você calibrou de novo | A calibração nova substitui a anterior. |

Nenhum desses casos apaga a calibração. Ela só muda quando você calibra de novo, ou quando o
bot se reajusta sozinho a um tamanho novo do jogo.

## Como o ajuste automático funciona

Quando o tamanho do jogo muda, a escala muda na mesma proporção (o jogo acompanha a
página). O bot projeta os três pontos da calibração antiga para o tamanho novo, procura o
dinossauro perto deles nos pixels e recalcula a escala. Se não achar nesse tamanho, tenta
sem mudar a escala. Quando acha, a calibração nova é salva e o bot segue.

## Imagem de referência

O bot guarda um recorte da cabeça e do corpo do dinossauro e confere a tela com ele antes
de ligar. Não confere no fim das partidas, porque na tela de Game Over o cacto que bateu no
dinossauro atrapalha a comparação. A comparação tolera 1 pixel de variação nas bordas, então
um detalhe pequeno (como os olhos de Game Over) não conta como tela diferente. Um tema
claro/escuro diferente conta como tela diferente.
