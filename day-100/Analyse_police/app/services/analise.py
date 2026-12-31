"""Respostas às perguntas do notebook 'Fatal Force', calculadas com pandas e numpy.

Cada função recebe um objeto Dados (services/dados.py) e devolve dicionários simples,
prontos para virar JSON na API. Percentuais de armas e doença mental usam como base
apenas os casos com informação (ver docs/METODOLOGIA.md).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .dados import NAO_INFORMADO, RACAS, SHARE_DA_RACA, Dados

ORDEM_RACAS = ["W", "B", "H", "A", "N", "O"]
RACAS_COM_CENSO = ["W", "B", "H", "A", "N"]  # raças que têm equivalente no Censo
ORDEM_CATEGORIAS_ARMA = [
    "Arma de fogo",
    "Arma branca / objeto",
    "Veículo",
    "Arma de brinquedo",
    "Outros meios",
    "Desarmado",
    "Indeterminado",
]
NOMES_ARMAS = {
    "gun": "Arma de fogo",
    "knife": "Faca",
    "vehicle": "Veículo",
    "toy weapon": "Arma de brinquedo",
    "machete": "Facão (machete)",
    "Taser": "Taser",
    "ax": "Machado",
    "sword": "Espada",
    "baseball bat": "Taco de beisebol",
    "hammer": "Martelo",
    "box cutter": "Estilete",
    "metal pipe": "Cano de metal",
    "hatchet": "Machadinha",
    "crossbow": "Besta",
    "screwdriver": "Chave de fenda",
    "blunt object": "Objeto contundente",
    "gun and knife": "Arma de fogo e faca",
    "scissors": "Tesoura",
    "rock": "Pedra",
    "shovel": "Pá",
}


def _pct(parte, total, casas: int = 1):
    if not total:
        return None
    return round(100.0 * float(parte) / float(total), casas)


def _f(valor, casas: int = 2):
    """Número para JSON: NaN vira None."""
    if valor is None or pd.isna(valor):
        return None
    return round(float(valor), casas)


def _kde(valores, inicio: float, fim: float, pontos: int = 101):
    """Estimativa de densidade por kernel gaussiano (regra de Silverman), feita com numpy."""
    x = np.asarray(valores, dtype=float)
    grade = np.linspace(inicio, fim, pontos)
    if len(x) < 2 or x.std(ddof=1) == 0:
        return grade, np.zeros_like(grade)
    largura = 1.06 * x.std(ddof=1) * len(x) ** (-1 / 5)
    z = (grade[:, None] - x[None, :]) / largura
    densidade = np.exp(-0.5 * z**2).sum(axis=1) / (len(x) * largura * np.sqrt(2 * np.pi))
    return grade, densidade


# --------------------------------------------------------------------------- Pobreza e escolaridade


def pobreza_por_estado(dados: Dados) -> dict:
    serie = dados.estados["pobreza"].dropna().sort_values(ascending=False)
    return {
        "unidade": "%",
        "itens": [{"estado": estado, "valor": _f(valor)} for estado, valor in serie.items()],
    }


def ensino_por_estado(dados: Dados) -> dict:
    serie = dados.estados["ensino"].dropna().sort_values(ascending=True)
    return {
        "unidade": "%",
        "itens": [{"estado": estado, "valor": _f(valor)} for estado, valor in serie.items()],
    }


def pobreza_ensino_linha(dados: Dados) -> dict:
    tab = dados.estados[["pobreza", "ensino"]].dropna().sort_values("pobreza", ascending=False)
    return {
        "estados": tab.index.tolist(),
        "pobreza": [_f(v) for v in tab["pobreza"]],
        "ensino": [_f(v) for v in tab["ensino"]],
    }


def pobreza_ensino_dispersao(dados: Dados) -> dict:
    tab = dados.estados[["pobreza", "ensino"]].dropna()
    x = tab["pobreza"].to_numpy(dtype=float)
    y = tab["ensino"].to_numpy(dtype=float)
    correlacao = float(np.corrcoef(x, y)[0, 1])
    inclinacao, intercepto = np.polyfit(x, y, 1)
    xs = [float(x.min()), float(x.max())]
    return {
        "pontos": [
            {"estado": estado, "pobreza": _f(a), "ensino": _f(b)}
            for estado, a, b in zip(tab.index, x, y)
        ],
        "correlacao": _f(correlacao, 3),
        "inclinacao": _f(inclinacao, 3),
        "intercepto": _f(intercepto, 2),
        "reta": {"x": xs, "y": [_f(inclinacao * v + intercepto) for v in xs]},
    }


def composicao_racial(dados: Dados) -> dict:
    colunas = {
        "Branca": "share_white",
        "Negra": "share_black",
        "Hispânica": "share_hispanic",
        "Asiática": "share_asian",
        "Nativa americana": "share_native_american",
    }
    tab = dados.estados[list(colunas.values())].sort_values("share_white", ascending=False)
    return {
        "estados": tab.index.tolist(),
        "series": {rotulo: [_f(v, 1) for v in tab[coluna]] for rotulo, coluna in colunas.items()},
    }


# --------------------------------------------------------------------------- Vítimas


def mortes_por_raca(dados: Dados) -> dict:
    f = dados.fatalidades
    total = int(len(f))
    cont = f["raca_nome"].value_counts()
    return {
        "total": total,
        "itens": [
            {"raca": nome, "mortes": int(n), "percentual": _pct(n, total)}
            for nome, n in cont.items()
        ],
    }


def mortes_por_genero(dados: Dados) -> dict:
    f = dados.fatalidades
    total = int(len(f))
    cont = f["genero"].value_counts()
    return {
        "total": total,
        "itens": [
            {"genero": nome, "mortes": int(n), "percentual": _pct(n, total)}
            for nome, n in cont.items()
        ],
    }


def idade_por_modo_genero(dados: Dados) -> dict:
    f = dados.fatalidades.dropna(subset=["idade"])
    grupos = []
    for (genero, modo), parte in f.groupby(["genero", "modo"]):
        grupos.append(
            {
                "genero": genero,
                "modo": modo,
                "n": int(len(parte)),
                "mediana": _f(parte["idade"].median(), 1),
                "idades": [int(v) for v in parte["idade"]],
            }
        )
    return {"grupos": grupos}


def armas(dados: Dados) -> dict:
    f = dados.fatalidades
    total = int(len(f))
    cont = f["categoria_arma"].value_counts()
    categorias = [
        {"categoria": c, "mortes": int(cont.get(c, 0)), "percentual": _pct(cont.get(c, 0), total)}
        for c in ORDEM_CATEGORIAS_ARMA
    ]
    determinados = int((f["categoria_arma"] != "Indeterminado").sum())
    armados = int((~f["categoria_arma"].isin(["Desarmado", "Indeterminado"])).sum())
    com_arma_de_fogo = int((f["categoria_arma"] == "Arma de fogo").sum())
    desarmados = int((f["categoria_arma"] == "Desarmado").sum())

    bruto = f["armed"].dropna()
    bruto = bruto[~bruto.isin(["unarmed", "undetermined", "unknown weapon"])]
    cont_tipos = bruto.value_counts()
    tipos = [
        {"arma": NOMES_ARMAS.get(nome, nome), "mortes": int(n)}
        for nome, n in cont_tipos.head(12).items()
    ]
    resto = int(cont_tipos.iloc[12:].sum())
    if resto:
        tipos.append({"arma": "Outras", "mortes": resto})

    return {
        "total": total,
        "base": determinados,
        "categorias": categorias,
        "tipos": tipos,
        "percentual_armado": _pct(armados, determinados),
        "percentual_arma_de_fogo": _pct(com_arma_de_fogo, determinados),
        "percentual_desarmado": _pct(desarmados, determinados),
    }


def doenca_mental(dados: Dados) -> dict:
    f = dados.fatalidades
    total = int(len(f))
    com_sinais = int(f["doenca_mental"].sum())
    return {
        "total": total,
        "com_sinais": com_sinais,
        "sem_sinais": total - com_sinais,
        "percentual": _pct(com_sinais, total),
    }


# --------------------------------------------------------------------------- Idade


def idade_histograma(dados: Dados) -> dict:
    idades = dados.fatalidades["idade"].dropna().to_numpy(dtype=float)
    bordas = np.arange(0, 101, 5)  # faixas de 5 anos
    contagem, _ = np.histogram(idades, bins=bordas)
    densidade = contagem / (len(idades) * 5)
    grade, kde = _kde(idades, 0, 100)
    return {
        "n": int(len(idades)),
        "mediana": _f(np.median(idades), 1),
        "media": _f(idades.mean(), 1),
        "abaixo_25_percentual": _pct((idades < 25).sum(), len(idades)),
        "bordas": bordas[:-1].astype(int).tolist(),
        "densidade": [_f(v, 4) for v in densidade],
        "kde": {"x": [_f(v, 1) for v in grade], "y": [_f(v, 4) for v in kde]},
    }


def idade_kde_raca(dados: Dados) -> dict:
    f = dados.fatalidades.dropna(subset=["idade"])
    grade = None
    series = []
    for codigo in ORDEM_RACAS:
        nome = RACAS[codigo]
        idades = f.loc[f["raca_nome"] == nome, "idade"].to_numpy(dtype=float)
        if len(idades) < 5:
            continue
        grade, densidade = _kde(idades, 0, 100)
        series.append(
            {
                "raca": nome,
                "n": int(len(idades)),
                "mediana": _f(np.median(idades), 1),
                "y": [_f(v, 4) for v in densidade],
            }
        )
    return {
        "x": [_f(v, 1) for v in grade] if grade is not None else [],
        "series": series,
    }


# --------------------------------------------------------------------------- Cidades


def _ranking_cidades(f: pd.DataFrame, n: int) -> pd.DataFrame:
    tab = (
        f.groupby(["estado", "chave_cidade"])
        .agg(cidade=("cidade", "first"), mortes=("id", "size"))
        .reset_index()
    )
    return tab.sort_values(["mortes", "cidade"], ascending=[False, True]).head(n)


def top_cidades(dados: Dados, n: int = 10) -> dict:
    ranking = _ranking_cidades(dados.fatalidades, n)
    return {
        "itens": [
            {"cidade": r["cidade"], "estado": r["estado"], "mortes": int(r["mortes"])}
            for _, r in ranking.iterrows()
        ]
    }


def taxa_raca_top_cidades(dados: Dados, n: int = 10) -> dict:
    """Para cada cidade do top N: participação de cada raça nas mortes vs. no Censo.

    índice = participação nas mortes / participação na população.
    1,0 = proporção igual; acima de 1 = aparece mais nas mortes do que na população.
    """
    f = dados.fatalidades
    ranking = _ranking_cidades(f, n)
    detalhes = []
    matriz = []
    for _, r in ranking.iterrows():
        chave = (r["estado"], r["chave_cidade"])
        sub = f[(f["estado"] == r["estado"]) & (f["chave_cidade"] == r["chave_cidade"])]
        conhecidos = sub[sub["race"].notna()]
        n_conhecidos = len(conhecidos)
        censo = dados.cidades.loc[chave] if chave in dados.cidades.index else None

        participacao_mortes, participacao_populacao, indices = [], [], []
        for codigo in RACAS_COM_CENSO:
            parte_mortes = (
                (conhecidos["race"] == codigo).sum() / n_conhecidos if n_conhecidos else None
            )
            parte_pop = None
            if censo is not None and not pd.isna(censo[SHARE_DA_RACA[codigo]]):
                valor = float(censo[SHARE_DA_RACA[codigo]])
                parte_pop = valor / 100 if valor > 0 else None
            participacao_mortes.append(_f(100 * parte_mortes, 1) if parte_mortes is not None else None)
            participacao_populacao.append(_f(100 * parte_pop, 1) if parte_pop is not None else None)
            indice = (
                _f(parte_mortes / parte_pop, 2)
                if parte_mortes is not None and parte_pop is not None
                else None
            )
            indices.append(indice)

        matriz.append(indices)
        detalhes.append(
            {
                "cidade": f"{r['cidade']} ({r['estado']})",
                "mortes": int(r["mortes"]),
                "censo_encontrado": censo is not None,
                "participacao_mortes": participacao_mortes,
                "participacao_populacao": participacao_populacao,
                "indice": indices,
            }
        )

    return {
        "racas": [RACAS[c] for c in RACAS_COM_CENSO],
        "cidades": [d["cidade"] for d in detalhes],
        "matriz": matriz,
        "detalhes": detalhes,
    }


# --------------------------------------------------------------------------- Estados e tempo


def mapa_estados(dados: Dados) -> dict:
    mortes = dados.fatalidades.groupby("estado").size().rename("mortes")
    tab = pd.concat([mortes, dados.estados["pobreza"]], axis=1)
    tab["mortes"] = tab["mortes"].fillna(0).astype(int)
    tab = tab.sort_index()
    completo = tab.dropna(subset=["pobreza"])
    correlacao = float(
        np.corrcoef(completo["mortes"].to_numpy(float), completo["pobreza"].to_numpy(float))[0, 1]
    )
    top_mortes = completo.sort_values("mortes", ascending=False, kind="stable").index[:10].tolist()
    top_pobreza = completo.sort_values("pobreza", ascending=False, kind="stable").index[:10].tolist()
    return {
        "estados": [
            {"estado": estado, "mortes": int(m), "pobreza": _f(p)}
            for estado, m, p in zip(tab.index, tab["mortes"], tab["pobreza"])
        ],
        "correlacao_mortes_pobreza": _f(correlacao, 3),
        "top10_mortes": top_mortes,
        "top10_pobreza": top_pobreza,
        "em_comum": [e for e in top_mortes if e in top_pobreza],
    }


def tendencia_mensal(dados: Dados) -> dict:
    f = dados.fatalidades.dropna(subset=["data"])
    mensal = f.groupby(f["data"].dt.to_period("M")).size()
    indice = pd.period_range(mensal.index.min(), mensal.index.max(), freq="M")
    mensal = mensal.reindex(indice, fill_value=0)
    media_movel = mensal.rolling(3, min_periods=1).mean()
    anual = f.groupby("ano").size()
    pico = mensal.idxmax()
    return {
        "meses": [str(p) for p in indice],
        "mortes": [int(v) for v in mensal],
        "media_movel_3": [_f(v, 1) for v in media_movel],
        "anual": [{"ano": int(a), "mortes": int(v)} for a, v in anual.items()],
        "media_mensal": _f(mensal.mean(), 1),
        "mes_maximo": {"mes": str(pico), "rotulo": pico.strftime("%m/%Y"), "mortes": int(mensal.max())},
    }


# --------------------------------------------------------------------------- Destaques (textos da home e da análise)


def destaques(dados: Dados) -> dict:
    """Números que aparecem nos textos de resposta das páginas."""
    f = dados.fatalidades
    total = int(len(f))
    idades = f["idade"].dropna()

    info_armas = armas(dados)
    pobreza = dados.estados["pobreza"].dropna()
    ensino = dados.estados["ensino"].dropna()
    dispersao = pobreza_ensino_dispersao(dados)
    mapa = mapa_estados(dados)
    tendencia = tendencia_mensal(dados)
    cidade = top_cidades(dados, 1)["itens"][0]

    cont_estado = f["estado"].value_counts()
    cont_raca = f["raca_nome"].value_counts().drop(NAO_INFORMADO, errors="ignore")
    raca_top = cont_raca.index[0]
    ano_top = max(tendencia["anual"], key=lambda item: item["mortes"])
    medianas_raca = f.dropna(subset=["idade"]).groupby("raca_nome")["idade"].median()

    return {
        "total_mortes": total,
        "periodo": {
            "inicio": f["data"].min().strftime("%d/%m/%Y"),
            "fim": f["data"].max().strftime("%d/%m/%Y"),
        },
        "percentual_homens": _pct((f["genero"] == "Masculino").sum(), total),
        "idade_mediana": _f(idades.median(), 1),
        "percentual_menores_25": _pct((idades < 25).sum(), len(idades)),
        "percentual_doenca_mental": doenca_mental(dados)["percentual"],
        "percentual_armado": info_armas["percentual_armado"],
        "percentual_arma_de_fogo": info_armas["percentual_arma_de_fogo"],
        "percentual_desarmado": info_armas["percentual_desarmado"],
        "base_armas": info_armas["base"],
        "estado_mais_mortes": {"estado": cont_estado.index[0], "mortes": int(cont_estado.iloc[0])},
        "cidade_mais_mortes": cidade,
        "raca_mais_mortes": {
            "raca": raca_top,
            "mortes": int(cont_raca.iloc[0]),
            "percentual": _pct(cont_raca.iloc[0], cont_raca.sum()),
        },
        "estado_mais_pobre": {"estado": pobreza.idxmax(), "valor": _f(pobreza.max())},
        "estado_menos_pobre": {"estado": pobreza.idxmin(), "valor": _f(pobreza.min())},
        "estado_maior_ensino": {"estado": ensino.idxmax(), "valor": _f(ensino.max())},
        "estado_menor_ensino": {"estado": ensino.idxmin(), "valor": _f(ensino.min())},
        "correlacao_pobreza_ensino": dispersao["correlacao"],
        "correlacao_mortes_pobreza": mapa["correlacao_mortes_pobreza"],
        "ano_mais_mortes": ano_top,
        "mes_maximo": tendencia["mes_maximo"],
        "media_mensal": tendencia["media_mensal"],
        "mediana_idade_por_raca": {
            nome: _f(medianas_raca[nome], 1)
            for nome in ("Branca", "Negra", "Hispânica")
            if nome in medianas_raca.index
        },
    }
