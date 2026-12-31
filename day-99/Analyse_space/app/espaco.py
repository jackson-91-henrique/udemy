"""Leitura do CSV de lançamentos e cálculos da análise espacial.

Funções puras (sem Flask nem banco), para que possam ser testadas sozinhas.
"""

import csv
import re
from collections import Counter, defaultdict
from datetime import datetime

MESES = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez"]

MESES_INGLES = {
    "Jan": 1, "Feb": 2, "Mar": 3, "Apr": 4, "May": 5, "Jun": 6,
    "Jul": 7, "Aug": 8, "Sep": 9, "Oct": 10, "Nov": 11, "Dec": 12,
}

# Formatos do CSV: "Fri Aug 07, 2020 05:12 UTC" e "Thu Aug 29, 2019"
PADRAO_DATA = re.compile(
    r"^[A-Za-z]{3} (?P<mes>[A-Za-z]{3}) (?P<dia>\d{1,2}), (?P<ano>\d{4})"
    r"(?: (?P<hora>\d{2}):(?P<minuto>\d{2}) UTC)?$"
)

# Locais que não são nomes de países (sugestões do notebook original)
AJUSTES_LOCAL = {
    "New Mexico": "USA",
    "Pacific Missile Range Facility": "USA",
    "Gran Canaria": "USA",
    "Yellow Sea": "China",
    "Shahrud Missile Test Site": "Iran",
    "Barents Sea": "Russia",
}

NOMES_PAISES = {
    "Russia": "Rússia",
    "USA": "EUA",
    "Kazakhstan": "Cazaquistão",
    "France": "França",
    "China": "China",
    "Japan": "Japão",
    "India": "Índia",
    "New Zealand": "Nova Zelândia",
    "Iran": "Irã",
    "Israel": "Israel",
    "Kenya": "Quênia",
    "Australia": "Austrália",
    "North Korea": "Coreia do Norte",
    "South Korea": "Coreia do Sul",
    "Brazil": "Brasil",
    "Norway": "Noruega",
    "Pacific Ocean": "Oceano Pacífico",
}

BLOCO_URSS = {"Russia", "Kazakhstan"}  # Baikonur fica no Cazaquistão
BLOCO_EUA = {"USA"}

ROTULOS_STATUS = {
    "Success": "Sucesso",
    "Failure": "Falha",
    "Partial Failure": "Falha parcial",
    "Prelaunch Failure": "Falha antes do lançamento",
}


def nome_pais(chave):
    return NOMES_PAISES.get(chave, chave)


def ler_data(texto):
    """Converte a data do CSV em datetime. Retorna None se o formato não for reconhecido."""
    casamento = PADRAO_DATA.match((texto or "").strip())
    if not casamento:
        return None
    mes = MESES_INGLES.get(casamento.group("mes"))
    if mes is None:
        return None
    try:
        return datetime(
            int(casamento.group("ano")),
            mes,
            int(casamento.group("dia")),
            int(casamento.group("hora") or 0),
            int(casamento.group("minuto") or 0),
        )
    except ValueError:
        return None


def pais_de(localizacao):
    """Usa o último trecho do local: 'Cape Canaveral, USA' -> 'USA'."""
    ultimo = (localizacao or "").split(",")[-1].strip()
    return AJUSTES_LOCAL.get(ultimo, ultimo)


def ler_preco(texto):
    """Preço em US$ milhões. Remove a vírgula de milhar: '5,000.0' -> 5000.0."""
    limpo = (texto or "").replace(",", "").strip()
    try:
        return float(limpo)
    except ValueError:
        return None


def ler_csv(caminho):
    """Lê o CSV de lançamentos e devolve uma lista de dicionários limpos."""
    registros = []
    with open(caminho, encoding="utf-8", newline="") as arquivo:
        for linha in csv.DictReader(arquivo):
            data = ler_data(linha.get("Date"))
            if data is None:
                continue
            foguete, _, missao = (linha.get("Detail") or "").partition(" | ")
            registros.append({
                "organizacao": linha["Organisation"].strip(),
                "local": linha["Location"].strip(),
                "pais": pais_de(linha["Location"]),
                "data": data,
                "foguete": foguete.strip(),
                "missao": missao.strip() or "Missão sem nome",
                "status_missao": linha["Mission_Status"].strip(),
                "status_foguete": linha["Rocket_Status"].strip(),
                "preco": ler_preco(linha.get("Price")),
                "fonte": (linha.get("Fonte") or "").strip() or "nextspaceflight",
            })
    return registros


def _media(valores):
    return round(sum(valores) / len(valores), 2) if valores else None


def _decada(ano):
    return ano // 10 * 10


def resumo_analise(missoes):
    """Recebe missões (dicionários com data, organizacao, pais, status_missao, preco,
    status_foguete) e devolve todos os números usados na página e nos gráficos."""
    total = len(missoes)
    if total == 0:
        raise ValueError("Não há lançamentos para analisar.")

    sucessos = sum(1 for m in missoes if m["status_missao"] == "Success")
    anos = [m["data"].year for m in missoes]
    primeiro_ano, ultimo_ano = min(anos), max(anos)
    intervalo = list(range(primeiro_ano, ultimo_ano + 1))

    lancamentos_ano = Counter(anos)
    falhas_ano = Counter(m["data"].year for m in missoes if m["status_missao"] != "Success")
    eua_ano = Counter(m["data"].year for m in missoes if m["pais"] in BLOCO_EUA)
    urss_ano = Counter(m["data"].year for m in missoes if m["pais"] in BLOCO_URSS)

    precos_ano = defaultdict(list)
    gastos_org = defaultdict(float)
    precos_org = Counter()
    for m in missoes:
        if m["preco"] is not None:
            precos_ano[m["data"].year].append(m["preco"])
            gastos_org[m["organizacao"]] += m["preco"]
            precos_org[m["organizacao"]] += 1

    orgs = Counter(m["organizacao"] for m in missoes)
    paises = Counter(m["pais"] for m in missoes if m["pais"] != "Pacific Ocean")
    meses = Counter(m["data"].month for m in missoes)
    status = Counter(m["status_missao"] for m in missoes)

    por_decada = defaultdict(Counter)
    total_decada = Counter()
    falhas_decada = Counter()
    eua_decada = Counter()
    urss_decada = Counter()
    for m in missoes:
        d = _decada(m["data"].year)
        por_decada[d][m["organizacao"]] += 1
        total_decada[d] += 1
        if m["status_missao"] != "Success":
            falhas_decada[d] += 1
        if m["pais"] in BLOCO_EUA:
            eua_decada[d] += 1
        if m["pais"] in BLOCO_URSS:
            urss_decada[d] += 1

    lideres, falhas_por_decada, blocos, precos_decada = [], [], [], []
    for d in sorted(por_decada):
        organizacao, quantidade = por_decada[d].most_common(1)[0]
        periodo = f"Anos {d}"
        lideres.append({"periodo": periodo, "organizacao": organizacao, "lancamentos": quantidade})
        falhas_por_decada.append({
            "periodo": periodo,
            "lancamentos": total_decada[d],
            "falhas": falhas_decada[d],
            "taxa_pct": round(falhas_decada[d] / total_decada[d] * 100, 1),
        })
        blocos.append({"periodo": periodo, "eua": eua_decada[d], "urss": urss_decada[d]})
        valores = [v for ano in range(d, d + 10) for v in precos_ano.get(ano, [])]
        precos_decada.append({"periodo": periodo, "media": _media(valores), "valores": len(valores)})

    gastos_top = sorted(gastos_org.items(), key=lambda item: item[1], reverse=True)[:10]

    meses_total = [meses.get(numero, 0) for numero in range(1, 13)]
    mes_maior = max(range(12), key=lambda i: meses_total[i])
    mes_menor = min(range(12), key=lambda i: meses_total[i])

    return {
        "resumo": {
            "total_lancamentos": total,
            "sucessos": sucessos,
            "taxa_sucesso_pct": round(sucessos / total * 100, 1),
            "primeiro_ano": primeiro_ano,
            "ultimo_ano": ultimo_ano,
            "organizacoes": len(orgs),
            "paises": len(paises),
            "lancamentos_ultimo_ano": lancamentos_ano.get(ultimo_ano, 0),
            "lancamentos_foguete_ativo": sum(1 for m in missoes if m["status_foguete"] == "StatusActive"),
        },
        "top_organizacoes": [{"nome": n, "lancamentos": q} for n, q in orgs.most_common(10)],
        "top_paises": [{"nome": nome_pais(n), "lancamentos": q} for n, q in paises.most_common(10)],
        "anos": {
            "rotulos": intervalo,
            "lancamentos": [lancamentos_ano.get(a, 0) for a in intervalo],
            "eua": [eua_ano.get(a, 0) for a in intervalo],
            "urss": [urss_ano.get(a, 0) for a in intervalo],
            "taxa_falha_pct": [
                round(falhas_ano.get(a, 0) / lancamentos_ano[a] * 100, 1) if lancamentos_ano.get(a) else None
                for a in intervalo
            ],
            "preco_medio": [_media(precos_ano.get(a, [])) for a in intervalo],
        },
        "meses": {
            "rotulos": MESES,
            "lancamentos": meses_total,
            "mes_maior": MESES[mes_maior],
            "mes_maior_total": meses_total[mes_maior],
            "mes_menor": MESES[mes_menor],
            "mes_menor_total": meses_total[mes_menor],
        },
        "status": [
            {"rotulo": ROTULOS_STATUS.get(nome, nome), "quantidade": quantidade}
            for nome, quantidade in status.most_common()
        ],
        "lideres_por_decada": lideres,
        "falhas_por_decada": falhas_por_decada,
        "blocos_por_decada": blocos,
        "precos_por_decada": precos_decada,
        "gastos_top10": [
            {
                "nome": nome,
                "total_milhoes": round(total_gasto, 1),
                "media_por_lancamento": round(total_gasto / precos_org[nome], 1),
            }
            for nome, total_gasto in gastos_top
        ],
    }
