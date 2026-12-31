# Metodologia

Este documento explica de onde vêm os dados, como foram limpos e cruzados, quais definições foram usadas e
quais são as limitações da análise.

## 1. Fontes

| Arquivo (pasta `data/`) | Conteúdo | Linhas |
| --- | --- | --- |
| `Deaths_by_Police_US.csv` | Pessoas mortas por policiais em serviço nos EUA, de janeiro de 2015 a julho de 2017 (The Washington Post) | 2.535 |
| `Pct_People_Below_Poverty_Level.csv` | Porcentagem de pessoas abaixo da linha de pobreza, por lugar (Censo) | 29.329 |
| `Pct_Over_25_Completed_High_School.csv` | Porcentagem de pessoas com 25 anos ou mais que concluíram o ensino médio, por lugar | 29.329 |
| `Median_Household_Income_2015.csv` | Renda familiar mediana (2015), por lugar | 29.322 |
| `Share_of_Race_By_City.csv` | Participação de cada grupo racial na população, por lugar | 29.268 |

As mortes são as do banco de dados do Washington Post, que cobre desde 1º de janeiro de 2015. Os dados do
Censo estão no nível de **lugar** (cidade, vila, CDP etc.), não no nível de estado. O notebook original
indica a fonte em `factfinder.census.gov`.

## 2. Leitura e limpeza

**Encoding.** Todos os CSVs são lidos em `windows-1252`, como no notebook original.

**Marcadores do Censo.** Alguns valores não são números: `-`, `(X)`, `2,500-` e `250,000+`. Eles viram
`NaN` (valor ausente) com `pd.to_numeric(..., errors="coerce")`, depois que as vírgulas de milhar são
removidas. Nada é preenchido com zero, porque zero distorceria médias e correlações.

**Datas.** A coluna `date` está no formato `dd/mm/aa` (ex.: `02/01/15` é 2 de janeiro de 2015). Foi lida
com `format="%d/%m/%y"`.

**Valores ausentes nas mortes.**

| Campo | Casos sem informação |
| --- | --- |
| Raça (`race`) | 195 |
| Idade (`age`) | 77 |
| Arma (`armed`) | 9 |

Raça ausente aparece como "Não informado" nos gráficos. Idade ausente fica fora das análises de idade.

**Sexo.** `M` vira "Masculino" e `F` vira "Feminino". Não há outros valores.

**Raça.** `W` é branca, `B` é negra, `H` é hispânica, `A` é asiática, `N` é nativa americana e `O` é outra.
No Censo, hispânicos são uma **origem**, não uma raça, e se sobrepõem às demais categorias.

## 3. Cruzamento entre mortes e Censo

O Censo identifica os lugares com sufixos (`Baltimore city`, `Abanda CDP`, `Juneau city and borough`), e os
óbitos usam só o nome (`Baltimore`). O cruzamento é feito pelo par **(estado, nome)**:

1. No Censo, o sufixo final é removido e o nome vai para minúsculas (`baltimore`).
2. Nos óbitos, o nome vai para minúsculas (`baltimore`). O sufixo não é removido, porque cidades como
   `Carson City` teriam o nome cortado.
3. Quando o mesmo par aparece mais de uma vez no Censo (96 pares, como "Cottonwood city" e "Cottonwood CDP",
   ambos no Arizona), fica o lugar de sufixo mais prioritário: `city` antes de `CDP`, `town`, `village` e `borough`.

**Resultado:** **88,6% das mortes** (2.246 de 2.535) foram cruzadas com um lugar do Censo. As 10 cidades
com mais mortes foram todas encontradas. Os 289 casos sem cruzamento aparecem nos gráficos de estado e
de tempo, mas não nos de cidade.

## 4. Definições usadas

**Taxa de pobreza e de ensino por estado.** É a média simples dos lugares de cada estado. Um lugar de 300
pessoas pesa o mesmo que um de 300 mil. Os valores são taxas médias, não taxas ponderadas pela população.

**Composição racial por estado.** Média simples da participação de cada grupo entre os lugares do estado.
Como hispânicos se sobrepõem às outras categorias, a soma das barras pode passar de 100%.

**Armado, desarmado e indeterminado.** Os casos são agrupados a partir do texto livre da coluna `armed`:

| Categoria | Exemplos de texto original |
| --- | --- |
| Arma de fogo | `gun`, `gun and knife`, `guns and explosives` |
| Arma branca / objeto | `knife`, `machete`, `hammer`, `baseball bat` |
| Veículo | `vehicle` |
| Arma de brinquedo | `toy weapon` |
| Outros meios | `Taser`, `bean-bag gun` |
| Desarmado | `unarmed` |
| Indeterminado | `undetermined`, `unknown weapon`, ausente |

Os percentuais de armas são calculados sobre os casos **determinados** (2.391, ou seja, excluindo os 144
indeterminados). "Armado" inclui veículos e brinquedos, por isso o número é maior que o de arma de fogo.

**Doença mental.** É o campo `signs_of_mental_illness`: sinais registrados pelo levantamento, não um
diagnóstico clínico.

**Índice raça × população nas cidades.** Para cada cidade do top 10 e cada grupo:

```
índice = participação do grupo nas mortes  ÷  participação do grupo na população (Censo)
```

Ambas as participações usam só os casos com raça informada. 1,0 significa proporção igual. Acima de 1, o
grupo aparece mais nas mortes do que na população. Como o Censo deste conjunto não traz a população
absoluta de cada grupo, o índice compara **proporções**, não taxas por 100 mil habitantes. Hispânicos no
Censo são uma origem que se sobrepõe às outras categorias, então o índice dessa categoria é aproximado.

**Densidade das idades (KDE).** Estimativa de densidade por kernel gaussiano, com largura de banda pela
regra de Silverman: `h = 1,06 · desvio · n^(-1/5)`. Implementada com numpy, sem scipy.

**Correlação e regressão.** Correlação de Pearson (`numpy.corrcoef`) e reta de mínimos quadrados
(`numpy.polyfit`, grau 1) entre pobreza e escolaridade, estado a estado (51 pontos, incluindo DC).

**Média móvel de 3 meses.** Média do mês atual com os dois anteriores. Meses sem mortes contam como zero.

## 5. Limitações

1. **Sem população absoluta.** Os números de mortes por estado são contagens brutas. Califórnia, Texas e
   Flórida são grandes e aparecem no topo por tamanho, não só por risco. Para taxas por 100 mil habitantes,
   seria preciso juntar um arquivo com a população de cada estado ou cidade.
2. **Médias não ponderadas.** Pobreza e escolaridade por estado são médias simples de lugares. Estados com
   muitos lugares pequenos podem ter médias diferentes das que um cálculo ponderado daria.
3. **Lugares, não municípios.** O Censo aqui lista lugares (incluindo CDPs e vilas). Nem toda cidade com
   mortes tem correspondência exata.
4. **2017 é parcial.** O conjunto termina em 31/07/2017. O total anual de 2017 é menor só porque o ano não
   está completo.
5. **Dados de imprensa.** O Washington Post compila casos a partir de fontes públicas, notícias e bases
   independentes. Pode haver casos não registrados, e a informação sobre raça, doença mental ou arma depende
   do que foi divulgado em cada caso.
6. **Correlação não é causa.** A relação forte entre pobreza e escolaridade não diz que uma causa a outra.
   A correlação entre mortes e pobreza entre estados é fraca, e não prova nada sobre a polícia.
7. **Gráficos de Plotly, não de Seaborn.** O notebook original usa Seaborn e Matplotlib. Para o site, os
   gráficos são feitos com Plotly.js, que roda no navegador. As mesmas perguntas foram respondidas. Os
   jointplots com KDE bivariado não foram replicados; a dispersão com regressão cobre a mesma relação.

## 6. Período dos dados e atualização pendente

Esta versão usa as mortes de 2015 a 2017 e os dados do Censo de 2015. Um pedido para estender a análise até
2026 (óbitos a partir de 2018 e dados do Censo mais recentes) não foi atendido nesta versão. O acesso ao
repositório do Washington Post e à API do Censo não foi concluído, e a decisão foi manter o conjunto atual.

Para atualizar no futuro:

1. Baixar `fatal-police-shootings-data.csv` do repositório `washingtonpost/data-police-shootings` e juntar os
   casos novos aos 2.535 atuais.
2. Aceitar também a data no formato `AAAA-MM-DD`. Hoje `_limpar_fatalidades` (em `app/services/dados.py`)
   só lê `dd/mm/aa`. Com `errors="coerce"`, as datas de um arquivo novo viram vazias sem aviso, e o teste
   `dados.fatalidades["data"].notna().all()` é que acusa o problema.
3. Conferir os nomes das colunas do arquivo novo, porque o formato pode ter mudado.
4. Trocar os CSVs do Censo em `data/` por tabelas mais recentes do ACS por lugar (pobreza, escolaridade,
   renda e raça).
5. Atualizar os números fixos dos testes (`tests/`), das respostas (`docs/RESPOSTAS.md`) e os textos de
   `app/templates/analise.html` que descrevem os anos.
