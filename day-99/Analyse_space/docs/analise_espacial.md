# Análise da corrida espacial

Respostas às perguntas do enunciado, calculadas sobre a base completa de 5.820 lançamentos (1957 a 2026). Os mesmos números aparecem na página Análise do site. Os cálculos estão em `app/espaco.py`.

A base junta três fontes, descritas em `docs/fontes/LEIA-ME.md`. Os dados originais vão até 7 de agosto de 2020. Depois disso, os lançamentos vêm do GCAT (até 2024) e do tracker (2025 e 2026). Os voos suborbitais e os testes aparecem só nos dados originais.

## 1. Quem lançou mais missões em cada período?

| Período | Organização | Lançamentos |
|---|---|---|
| Anos 1950 | US Navy | 17 |
| Anos 1960 | RVSN USSR | 439 |
| Anos 1970 | RVSN USSR | 814 |
| Anos 1980 | RVSN USSR | 436 |
| Anos 1990 | VKS RF | 104 |
| Anos 2000 | Arianespace | 68 |
| Anos 2010 | CASC | 108 |
| Anos 2020 (até 2026) | SpaceX | 663 |

Desde o começo da série, a RVSN USSR soma 1.777 lançamentos. A SpaceX é a segunda, com 749, e a CASC é a terceira, com 608.

## 2. Como o custo variou?

Os preços só existem nos dados originais, até agosto de 2020. A média por lançamento, em US$ milhões:

- Anos 1960: 293 (33 valores)
- Anos 1970: 1.160 (6 valores, todos da NASA)
- Anos 1980: 562 (44 valores)
- Anos 1990: 241 (132 valores)
- Anos 2000: 143 (210 valores)
- Anos 2010: 86 (487 valores)
- 2020: 57 (52 valores)

A tendência é de queda forte. A média dos anos 1970 vem de só 6 valores e não deve ser lida sozinha. Como os dados não trazem preço depois de 2020, não é possível dizer o custo dos lançamentos de 2021 a 2026.

## 3. Quais são os meses mais populares para lançamentos?

| Mês | Lançamentos | Mês | Lançamentos |
|---|---|---|---|
| Janeiro | 364 | Julho | 459 |
| Fevereiro | 428 | Agosto | 504 |
| Março | 477 | Setembro | 503 |
| Abril | 497 | Outubro | 508 |
| Maio | 446 | Novembro | 488 |
| Junho | 517 | Dezembro | 629 |

Dezembro é o mês com mais lançamentos, e janeiro, com menos. Os dados não dizem o motivo. O enunciado sugere o clima como hipótese, mas a base não permite confirmá-la.

## 4. As missões ficaram mais seguras?

Taxa de falhas (qualquer resultado diferente de sucesso) por período:

| Período | Lançamentos | Taxa de falhas |
|---|---|---|
| Anos 1950 | 51 | 68,6% |
| Anos 1960 | 774 | 20,9% |
| Anos 1970 | 1.012 | 7,3% |
| Anos 1980 | 631 | 6,3% |
| Anos 1990 | 642 | 8,3% |
| Anos 2000 | 475 | 6,7% |
| Anos 2010 | 676 | 6,4% |
| Anos 2020 (até 2026) | 1.559 | 4,0% |

Sim, a taxa caiu muito. Foi de 68,6% nos anos 1950 para cerca de 7% nos anos 1970, e ficou entre 6,3% e 8,3% de 1980 a 2010.

Há uma ressalva para os anos 2020. Esse trecho vem do GCAT e do tracker, que contam só lançamentos orbitais. Os dados anteriores incluem voos suborbitais e testes, que costumam falhar mais. A taxa de 4,0% não deve ser comparada diretamente com as décadas anteriores.

## EUA e bloco soviético

Lançamentos por período, dos EUA e do bloco soviético (Rússia e Cazaquistão, pela localização de Baikonur):

| Período | EUA | Bloco soviético |
|---|---|---|
| Anos 1950 | 40 | 11 |
| Anos 1960 | 319 | 442 |
| Anos 1970 | 143 | 815 |
| Anos 1980 | 116 | 436 |
| Anos 1990 | 289 | 189 |
| Anos 2000 | 195 | 83 |
| Anos 2010 | 228 | 114 |
| Anos 2020 (até 2026) | 747 | 127 |

O bloco soviético lança mais que os EUA de 1960 a 1980. Desde os anos 1990, os EUA lançam mais em todas as décadas.

## Limitações

- Os dados originais e os dados novos contam lançamentos de forma diferente, como explicado acima.
- Os preços só existem até 2020. Dois valores muito altos (5.000 e 1.160 milhões de dólares) puxam as médias para cima.
- Dados de 2026 vão até 27 de dezembro, data da última atualização do tracker.
- O notebook do curso (`docs/notebook/`) continua na versão inicial, com as células de código vazias. A análise foi feita em código, no site.
