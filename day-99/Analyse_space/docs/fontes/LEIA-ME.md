# Fontes dos dados

A base de lançamentos (`app/data/lancamentos.csv`) é montada por `docs/ferramentas/construir_lancamentos.py` a partir dos arquivos desta pasta.

## Arquivos

| Arquivo | O que é | Licença |
|---|---|---|
| `mission_launches_original.csv` | Dados do curso, extraídos de nextspaceflight.com, até 7/8/2020 | Uso educacional |
| `gcat_launchlog_2026-03-17.tsv` | Registro de lançamentos do GCAT, uma linha por satélite. Espelho diário de sizhewang25, snapshot de 17/3/2026 | CC-BY-4.0 |
| `tracker_lancamentos_2025_2026.csv` | Lançamentos orbitais de 2025 a 2026, do tracker LEO Launch Cost & Cadence Index | MIT |
| `GCAT_relatorio_dos_dados.md` | Relatório do espelho do GCAT, com contagens e observações | CC-BY-4.0 |
| `LICENCA_GCAT_CC-BY-4.0.txt` | Texto da licença do GCAT | CC-BY-4.0 |
| `LICENCA_tracker_MIT.txt` | Texto da licença do tracker | MIT |

## Fontes originais

- **GCAT (General Catalog of Artificial Space Objects):** Jonathan McDowell, https://planet4589.org/space/gcat/. Espelho usado: https://github.com/sizhewang25/jonathon-space-archive.
- **Tracker LEO Launch Cost & Cadence Index:** Jackson Pope, https://jackson-the-pope.github.io/launch-index/ e https://github.com/jackson-the-pope/launch-index.
- **Dados do curso:** nextspaceflight.com, via os dados fornecidos no enunciado.

## Como a base foi montada

1. Os dados do curso entram até 7 de agosto de 2020, sem alteração.
2. Do GCAT entram os lançamentos orbitais e de espaço profundo de 8 de agosto de 2020 a 31 de dezembro de 2024. O GCAT repete o lançamento para cada satélite, então cada lançamento é contado uma vez, pelo código de lançamento.
3. Do tracker entram os lançamentos de 1º de janeiro de 2025 a 27 de dezembro de 2026.
4. Os dicionários de tradução (estados, sítios de lançamento e provedores) estão em `docs/ferramentas/mapeamentos_gcat.py`, extraídos do tracker sob licença MIT. O aviso de licença fica no próprio arquivo.
5. Os códigos de agência e de sítio sem nome no dicionário foram completados à mão, conferindo o foguete e o local de cada lançamento. O sítio SPFLA não teve identificação confiável e mantém o código original.
6. O status do foguete é "ativo" se o foguete voou em 2024 ou depois, e "aposentado" se não voou.
7. Preços não existem nos dados de 2020 em diante, então a coluna de preço fica vazia para esses lançamentos.

## Atribuição

Os dados do GCAT são de Jonathan McDowell e são distribuídos sob CC-BY-4.0. Ao reutilizá-los, cite a fonte e indique alterações, como foi feito aqui.
