# Respostas às perguntas do notebook

Os números vêm do código do projeto (`app/services/analise.py`) e podem ser conferidos no site, na página
`/analise`. Percentuais de armas e doença mental usam como base só os casos com informação. Metodologia e
limitações estão em `docs/METODOLOGIA.md`. Estas respostas valem para os dados de 2015 a 2017 e o Censo de 2015
(ver a seção 6 da metodologia).

## Introdução e dados

- **Total de mortes:** 2.535, entre 02/01/2015 e 31/07/2017.
- **Homens e mulheres:** 2.428 homens (95,8%) e 107 mulheres (4,2%). São cerca de 23 homens para
  cada mulher.

## 1. Taxa de pobreza por estado

- **Maior:** Mississippi (MS), com 26,9% (média dos lugares do estado).
- **Menor:** Nova Jersey (NJ), com 8,2%.
- Gráfico: barras ordenadas do maior para o menor.

## 2. Conclusão do ensino médio por estado

- **Menor taxa:** Texas (TX), com 75,7% das pessoas com 25 anos ou mais.
- **Maior taxa:** Maranhão (MA), com 92,4%.
- Gráfico: barras em ordem crescente.

## 3. Pobreza × ensino médio

- **Linha com dois eixos:** a pobreza e a conclusão do ensino médio se movem em sentidos opostos. Onde a pobreza
  é alta, a escolaridade tende a ser baixa.
- **Dispersão com regressão:** a correlação de Pearson é **r = −0,86**, uma relação negativa e forte. A reta tem
  inclinação de −0,83: para cada ponto percentual a mais de pobreza, a conclusão do ensino médio cai cerca de
  0,8 ponto, em média.

## 4. Composição racial por estado

- Gráfico de barras agrupadas: para cada estado, a participação média de brancos, negros, hispânicos, asiáticos e
  nativos americanos.
- **Maior participação de negros:** entre os estados, Mississippi (MS), com 42,1%. O Distrito de Columbia (DC)
  tem 50,7%, mas não é estado; ele aparece nas outras análises.
- **Menor participação de negros:** Montana (MT), com 0,2%.
- **Menor participação de brancos:** Havaí (HI), com 33,5%.

## 5. Mortes por raça (gráfico de rosca e de barras)

| Raça | Mortes | % do total | % dos casos com raça informada |
| --- | ---: | ---: | ---: |
| Branca | 1.201 | 47,4% | 51,3% |
| Negra | 618 | 24,4% | 26,4% |
| Hispânica | 423 | 16,7% | 18,1% |
| Asiática | 39 | 1,5% | 1,7% |
| Nativa americana | 31 | 1,2% | 1,3% |
| Outra | 28 | 1,1% | 1,2% |
| Não informado | 195 | 7,7% | — |

Pessoas brancas são o grupo com mais casos em números absolutos. Quando se compara com a população, a
proporção muda: veja a pergunta 10.

## 6. Doença mental

- **633 de 2.535 pessoas (25,0%)** tinham sinais de doença mental registrados.
- Entre os grupos, o registro aparece em 31,8% dos brancos e 15,4% dos negros. Isso reflete o que foi
  divulgado em cada caso, não necessariamente a condição real das pessoas.

## 7. Tipo de morte, idade e gênero

- **Tipo de morte:** 2.363 casos foram "baleado" e 172 foram "baleado e atingido por Taser". Quase todos os
  casos são por tiro, em homens e em mulheres.
- **Taser por gênero:** 167 homens (6,9% dos homens) e 5 mulheres (4,7% das mulheres).
- **Idade:** a mediana é de 34 anos para homens baleados e de 36 anos para mulheres baleadas. A diferença é
  pequena, e a amostra feminina é menor: 99 mulheres baleadas com idade informada.
- Gráfico de caixa (boxplot): mostra a mediana (linha no meio da caixa), o intervalo interquartil (caixa) e os
  valores extremos.

## 8. Armados?

Entre os **2.391 casos com informação** sobre arma:

- **92,8%** estavam com algum objeto ou arma. Esse número inclui veículos (177 casos) e brinquedos (104).
- **59,0%** tinham arma de fogo (1.398 casos registrados como arma de fogo).
- **7,2%** estavam desarmados (171 casos).
- Depois da arma de fogo, o tipo mais comum é a faca, com 373 casos.

## 9. Idade das pessoas mortas

- **Menos de 25 anos:** 18,3% das pessoas com idade informada.
- **Mediana:** 34 anos. Metade dos casos tem entre 26 e 45 anos.
- **Histograma e KDE:** a curva mostra a distribuição das idades em faixas de 5 anos, com estimativa suave.

## 10. Distribuição das idades por raça (KDE)

| Raça | Mediana de idade | Casos com idade informada |
| --- | ---: | ---: |
| Branca | 38 anos | 1.192 |
| Negra | 30 anos | 609 |
| Hispânica | 31 anos | 413 |
| Asiática | 35 anos | 38 |
| Nativa americana | 29 anos | 31 |
| Outra | 29,5 anos | 28 |

Há diferença: as curvas de pessoas negras e hispânicas mortas se concentram em idades mais baixas que as de
pessoas brancas. Os grupos asiático, nativo e "outra" têm poucos casos, então a comparação é menos firme.

## 11. Cidades com mais mortes

Ranking das 10 cidades com mais casos:

1. Los Angeles (CA): 39
2. Phoenix (AZ): 31
3. Houston (TX): 26
4. Chicago (IL): 25
5. Las Vegas (NV): 21
6. San Antonio (TX): 20
7. Columbus (OH): 17
8. Miami (FL): 17
9. Austin (TX): 16
10. St. Louis (MO): 15

Essas são as cidades com mais **casos registrados**, não as mais perigosas por habitante. Sem a população de
cada cidade, não dá para afirmar o risco por pessoa.

## 12. Taxa de morte por raça nas 10 cidades

O índice compara a participação de cada grupo nas mortes com a participação na população (1,0 = proporção
igual).

- **Pessoas negras:** o índice é maior que 1 em **todas** as 10 cidades, de 1,10 (Phoenix) a 2,89 (Los
  Angeles). Em sete das dez cidades, o índice passa de 2.
- **Pessoas brancas:** o índice fica em torno de 1 ou abaixo em todas as cidades, com o maior valor de 1,01 em
  Austin.
- **Hispânicos e nativos:** os resultados variam muito de uma cidade para outra. Como o Censo marca hispânicos como
  origem, o índice dessa categoria é aproximado.

## 13. Mapa de mortes por estado

Os estados com mais casos são:

| Estado | Mortes |
| --- | ---: |
| Califórnia (CA) | 424 |
| Texas (TX) | 225 |
| Flórida (FL) | 154 |
| Arizona (AZ) | 118 |
| Ohio (OH) | 79 |
| Oklahoma (OK) | 78 |
| Colorado (CO) | 74 |
| Geórgia (GA) | 70 |
| Carolina do Norte (NC) | 69 |
| Missouri (MO) | 64 |

- **Comparação com a pobreza:** os dez estados mais pobres são MS, AZ, GA, NM, AR, LA, SC, WV, OK e AL. Só três
  aparecem nas duas listas: Arizona, Oklahoma e Geórgia.
- **Correlação:** r = 0,24 entre número de mortes e taxa de pobreza. É uma relação fraca.
- Os três primeiros estados são também os mais populosos, então o número bruto reflete o tamanho. Sem população,
  não dá para dizer quais estados são proporcionalmente mais perigosos.

## 14. Mortes ao longo do tempo

- **Período:** 31 meses, de janeiro de 2015 a julho de 2017.
- **Média mensal:** 81,8 mortes.
- **Por ano:** 991 em 2015, 963 em 2016 e 581 em 2017 (só até julho, por isso o total cai).
- **Mês de pico:** julho de 2015, com 104 casos. Depois vêm fevereiro de 2017 (100) e agosto de 2015 (94).
- **Tendência:** não há alta ou queda clara. Os dois anos completos ficam em torno de 80 mortes por mês, e a
  média móvel de 3 meses oscila sem direção definida.

## Epílogo

Depois de analisar os dados, compare com a análise do próprio
[The Washington Post](https://www.washingtonpost.com/graphics/investigations/police-shootings-database/).
