"""Carregamento e limpeza dos dados: Washington Post (mortes) + Censo dos EUA.

Regras principais (detalhes em docs/METODOLOGIA.md):
- Os CSVs são lidos em windows-1252, como no notebook original.
- Valores do Censo com marcadores ('-', '(X)', '2,500-', '250,000+') viram NaN.
- Cidades dos óbitos são cruzadas com os lugares do Censo pelo par (estado, nome).
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import pandas as pd

ENCODING = "windows-1252"

ARQUIVOS = {
    "fatalidades": "Deaths_by_Police_US.csv",
    "renda": "Median_Household_Income_2015.csv",
    "pobreza": "Pct_People_Below_Poverty_Level.csv",
    "ensino": "Pct_Over_25_Completed_High_School.csv",
    "raca": "Share_of_Race_By_City.csv",
}

RACAS = {
    "W": "Branca",
    "B": "Negra",
    "H": "Hispânica",
    "A": "Asiática",
    "N": "Nativa americana",
    "O": "Outra",
}
NAO_INFORMADO = "Não informado"
GENEROS = {"M": "Masculino", "F": "Feminino"}
MODOS = {"shot": "Baleado", "shot and Tasered": "Baleado e atingido por Taser"}

# Participação (em %) de cada raça no Censo, na mesma ordem dos códigos do WaPo.
SHARE_DA_RACA = {
    "W": "share_white",
    "B": "share_black",
    "H": "share_hispanic",
    "A": "share_asian",
    "N": "share_native_american",
}
COLUNAS_CENSO = ["pobreza", "ensino", "renda", *SHARE_DA_RACA.values()]

# Sufixos que o Censo põe no nome dos lugares: "Baltimore city", "Abanda CDP", "Juneau city and borough".
SUFIXOS_LUGAR = re.compile(
    r"\s+(city and borough|metropolitan government|consolidated government|urban county"
    r"|city|CDP|town|village|borough|municipality|township)\s*$",
    re.IGNORECASE,
)
# Quando duas linhas do Censo viram o mesmo nome, fica a de menor número (ex.: "city" antes de "village").
PRIORIDADE_SUFIXO = {
    "city and borough": 0,
    "city": 0,
    "cdp": 1,
    "town": 2,
    "village": 3,
    "borough": 4,
    "municipality": 5,
    "township": 6,
}


def chave_lugar(nome: str) -> tuple[str, int]:
    """Devolve (nome sem sufixo em minúsculas, prioridade do sufixo)."""
    texto = str(nome).strip()
    achado = SUFIXOS_LUGAR.search(texto)
    sufixo = achado.group(1).lower() if achado else ""
    base = SUFIXOS_LUGAR.sub("", texto).strip().lower()
    return base, PRIORIDADE_SUFIXO.get(sufixo, 9)


def categoria_arma(valor) -> str:
    """Agrupa o texto livre da coluna 'armed' em poucas categorias."""
    if pd.isna(valor):
        return "Indeterminado"
    texto = str(valor).strip().lower()
    if texto == "unarmed":
        return "Desarmado"
    if texto in {"undetermined", "unknown weapon"}:
        return "Indeterminado"
    if "toy" in texto:
        return "Arma de brinquedo"
    if texto in {"taser", "bean-bag gun"}:
        return "Outros meios"
    if "gun" in texto:
        return "Arma de fogo"
    if texto == "vehicle":
        return "Veículo"
    return "Arma branca / objeto"


def _numero(serie: pd.Series) -> pd.Series:
    """Converte texto do Censo em número; marcadores inválidos viram NaN."""
    texto = serie.astype(str).str.replace(",", "", regex=False).str.strip()
    return pd.to_numeric(texto, errors="coerce")


def _ler(pasta: Path, chave: str) -> pd.DataFrame:
    caminho = pasta / ARQUIVOS[chave]
    if not caminho.is_file():
        raise FileNotFoundError(f"Arquivo de dados não encontrado: {caminho}")
    return pd.read_csv(caminho, encoding=ENCODING)


def _limpar_fatalidades(bruto: pd.DataFrame) -> pd.DataFrame:
    df = bruto.copy()
    df["data"] = pd.to_datetime(df["date"], format="%d/%m/%y", errors="coerce")
    df["idade"] = pd.to_numeric(df["age"], errors="coerce")
    df["genero"] = df["gender"].map(GENEROS).fillna(NAO_INFORMADO)
    df["raca_nome"] = df["race"].map(RACAS).fillna(NAO_INFORMADO)
    df["modo"] = df["manner_of_death"].map(MODOS).fillna(df["manner_of_death"])
    df["categoria_arma"] = df["armed"].map(categoria_arma)
    df["doenca_mental"] = df["signs_of_mental_illness"].astype(bool)
    df["cidade"] = df["city"].astype(str).str.strip()
    df["estado"] = df["state"].astype(str).str.strip().str.upper()
    # Nos óbitos o nome da cidade não tem sufixo; só minúsculas.
    df["chave_cidade"] = df["cidade"].str.lower()
    df["ano"] = df["data"].dt.year
    return df


def _chaves(df: pd.DataFrame, coluna_estado: str, coluna_lugar: str) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "estado": df[coluna_estado].astype(str).str.strip().str.upper(),
            "lugar": df[coluna_lugar].astype(str).str.strip(),
        }
    )


def _montar_lugares(
    pobreza: pd.DataFrame,
    ensino: pd.DataFrame,
    renda: pd.DataFrame,
    raca: pd.DataFrame,
) -> pd.DataFrame:
    """Uma linha por lugar do Censo, com todas as medidas juntas."""
    base = _chaves(pobreza, "Geographic Area", "City")
    base["pobreza"] = _numero(pobreza["poverty_rate"])

    ens = _chaves(ensino, "Geographic Area", "City")
    ens["ensino"] = _numero(ensino["percent_completed_hs"])

    ren = _chaves(renda, "Geographic Area", "City")
    ren["renda"] = _numero(renda["Median Income"])

    rac = _chaves(raca, "Geographic area", "City")
    for coluna in SHARE_DA_RACA.values():
        rac[coluna] = _numero(raca[coluna])

    base = base.drop_duplicates(["estado", "lugar"], keep="first")
    for tabela in (ens, ren, rac):
        tabela = tabela.drop_duplicates(["estado", "lugar"], keep="first")
        base = base.merge(tabela, on=["estado", "lugar"], how="left")

    chaves = base["lugar"].map(chave_lugar)
    base["chave"] = chaves.map(lambda par: par[0])
    base["prioridade"] = chaves.map(lambda par: par[1])
    return base.reset_index(drop=True)


@dataclass(frozen=True)
class Dados:
    """Tudo que as análises precisam. Tratar como somente leitura."""

    fatalidades: pd.DataFrame  # uma linha por pessoa morta
    lugares: pd.DataFrame  # uma linha por lugar do Censo
    cidades: pd.DataFrame  # um lugar por (estado, chave) para cruzar com os óbitos
    estados: pd.DataFrame  # média por estado (índice = sigla)


@lru_cache(maxsize=4)
def carregar_dados(diretorio: str) -> Dados:
    """Lê os CSVs uma vez por processo (cache por caminho)."""
    pasta = Path(diretorio)
    fatalidades = _limpar_fatalidades(_ler(pasta, "fatalidades"))
    lugares = _montar_lugares(
        _ler(pasta, "pobreza"),
        _ler(pasta, "ensino"),
        _ler(pasta, "renda"),
        _ler(pasta, "raca"),
    )
    cidades = (
        lugares.sort_values("prioridade", kind="stable")
        .drop_duplicates(["estado", "chave"], keep="first")
        .set_index(["estado", "chave"])
    )
    estados = lugares.groupby("estado")[COLUNAS_CENSO].mean()
    estados["lugares"] = lugares.groupby("estado")["pobreza"].count()
    return Dados(fatalidades, lugares, cidades, estados)
