# API

Todas as rotas respondem JSON e ficam em `/api`.

| Método | Rota | O que faz |
| --- | --- | --- |
| GET | `/status` | Estado do bot, calibração salva e estado da janela. Recebe a posição do jogo (heartbeat). |
| POST | `/jogo/comecar` | Aperta espaço no jogo (passo 1). |
| GET | `/calibracao` | Calibração salva, ou `null`. |
| POST | `/calibracao` | Salva a calibração a partir dos três cliques. |
| GET | `/previa` | Imagem com os obstáculos que o bot está lendo. |
| POST | `/bot/iniciar` | Liga o bot. Ajusta a calibração sozinho quando pode. |
| POST | `/bot/parar` | Para o bot. A calibração continua salva. |
| GET | `/partidas` | Histórico das partidas. |
| DELETE | `/partidas` | Apaga o histórico. |
| GET | `/estatisticas` | Totais e melhor partida. |

## Heartbeat do `/status`

A página envia, a cada 700 ms, na query string:

- `x`, `y`: posição do jogo em pixels físicos;
- `w`, `h`: tamanho do jogo em pixels físicos;
- `visivel`: `1` se a área de captura está inteira na tela;
- `foco`: `1` se o jogo está com o foco da página (opcional; padrão `1`).

A resposta traz `janela.estado` (`ok`, `tamanho`, `fora_da_tela`, `sem_janela`) e
`janela.com_foco`.

## Respostas de `/bot/iniciar`

| Código | Quando |
| --- | --- |
| 202 | Bot ligado. |
| 400 | Não há calibração salva. |
| 409 | Não dá para ligar agora. A mensagem diz o motivo: página sem resposta, jogo fora da tela, jogo sem foco, ou o layout mudou e o dinossauro não foi achado de novo. Em todos os casos a calibração salva continua no lugar. |

## Motivos de parada do bot

Nenhum motivo apaga a calibração salva.

- `tamanho` e `referencia`: o bot não conseguiu se ajustar sozinho. Calibre de novo para substituir a calibração.
- `manual`, `fora_da_tela`, `sem_janela`, `erro`: o bot só parou; a calibração segue como está.
