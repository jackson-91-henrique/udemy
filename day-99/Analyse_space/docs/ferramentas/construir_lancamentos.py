"""Constrói app/data/lancamentos.csv juntando três fontes.

1. Dados originais do curso (nextspaceflight.com): até 7/8/2020.
2. Catálogo GCAT de Jonathan McDowell (CC-BY-4.0), espelho de 17/3/2026:
   de 8/8/2020 a 31/12/2024. Cada lançamento aparece uma vez (o GCAT repete
   a linha por satélite; aqui agrupamos pelo Launch_Tag).
3. Tracker LEO Launch Cost & Cadence Index (licença MIT), que usa o GCAT:
   de 1/1/2025 a 27/12/2026.

Só entram lançamentos orbitais e de espaço profundo, como no tracker.

Uso, com a venv ativa e na pasta do projeto:
    python docs/ferramentas/construir_lancamentos.py
"""

import csv
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from app.espaco import ler_data  # noqa: E402
from mapeamentos_gcat import PROVIDER, PROVIDER_JOINT, SITE_NAME, STATE_COUNTRY  # noqa: E402

FONTES = RAIZ / "docs" / "fontes"
SAIDA = RAIZ / "app" / "data" / "lancamentos.csv"

INICIO_GCAT = datetime(2020, 8, 8)
FIM_GCAT = datetime(2024, 12, 31, 23, 59)
INICIO_TRACKER = datetime(2025, 1, 1)

COLUNAS = ["Organisation", "Location", "Date", "Detail", "Rocket_Status", "Price", "Mission_Status", "Fonte"]
FONTE_ORIGINAL = "nextspaceflight (dados originais do curso)"
FONTE_GCAT = "GCAT, Jonathan McDowell (CC-BY-4.0), espelho de 17/03/2026"
FONTE_TRACKER = "LEO Launch Cost & Cadence Index, Jackson Pope (MIT), dados do GCAT"

DIAS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
MESES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
PADRAO_GCAT = re.compile(r"^(19\d\d|20\d\d)\s+([A-Z][a-z]{2})\s+(\d{1,2})(?:\s+(\d{3,4})(?::(\d{2}))?)?$")
MESES_NUM = {nome: i + 1 for i, nome in enumerate(MESES)}

# Complementos aos mapeamentos do GCAT, confirmados pelo foguete e pelo local de cada código.
AGENCIA_EXTRA = {
    "ABLSS": "ABL Space Systems",
    "ADD": "Agency for Defense Development",
    "ASTRV": "Astra",
    "ESA": "ESA",
    "IRSA": "Iran Space Agency",
    "KCST": "KCST (Coreia do Norte)",
    "NGISC": "Northrop Grumman",
    "RELSP": "Relativity Space",
    "STSM": "Roscosmos",
    "ULAB": "ULA",
    "VORB": "Virgin Orbit",
    "VVKO/GKLS": "Roscosmos",
}
SITIO_EXTRA = {
    "PSCA": "Pacific Spaceport Complex (Alasca)",
    "MHV": "Mojave",
    "USC": "Uchinoura",
    "SHAHR": "Shahrud",
    "SOHAE": "Sohae",
    "JEJU": "Jeju",
}
ESTADO_EXTRA = {"I-ESA": "France"}  # Kourou (CSG) fica na Guiana Francesa
SITIOS_BAIKONUR = {"Baikonur"}  # no original, Baikonur aparece como Cazaquistão

# Nomes de países como aparecem na última parte do campo Location (usados pelo app)
PAIS_CURTO = {"United States": "USA"}


def formatar_data(data, hora):
    """Escreve a data no mesmo formato do CSV original: 'Fri Aug 07, 2020 05:12 UTC'."""
    base = f"{DIAS[data.weekday()]} {MESES[data.month - 1]} {data.day:02d}, {data.year}"
    return f"{base} {hora} UTC" if hora else base


def data_gcat(texto):
    m = PADRAO_GCAT.match((texto or "").strip())
    if not m:
        return None, ""
    ano, mes, dia, hhmm, _segundos = m.groups()
    try:
        data = datetime(int(ano), MESES_NUM[mes], int(dia))
    except (KeyError, ValueError):
        return None, ""
    hora = ""
    if hhmm:
        hhmm = hhmm.zfill(4)
        hora = f"{hhmm[:2]}:{hhmm[2:]}"
    return data, hora


def orbital(codigo):
    return (codigo or "").strip()[:1] in {"O", "D", "N"}


def resultado_gcat(codigo):
    """Traduz o código do GCAT (ex.: OS, OF, OS75, OF40) para o vocabulário do app."""
    c = (codigo or "").strip()
    resto = c[1:]
    if resto.startswith("E"):
        return "Failure"
    if re.fullmatch(r"S\d+", resto) or resto.startswith("S"):
        return "Success"
    if re.fullmatch(r"F\d+", resto):
        return "Partial Failure"
    if resto.startswith("F"):
        return "Failure"
    return "Unclassified"


def resultado_tracker(texto):
    mapa = {
        "Success": "Success",
        "Success (near-orbital)": "Success",
        "Partial success": "Success",
        "Failure": "Failure",
        "Partial failure": "Partial Failure",
    }
    return mapa.get((texto or "").strip(), "Unclassified")


def nome_foguete(lv):
    if lv.startswith("Chang Zheng"):
        return "Long March" + lv[len("Chang Zheng"):]
    return lv


def provedor(agencia, avisos):
    if agencia in PROVIDER_JOINT:
        return PROVIDER_JOINT[agencia]
    if agencia in PROVIDER:
        return PROVIDER[agencia]
    if agencia in AGENCIA_EXTRA:
        return AGENCIA_EXTRA[agencia]
    avisos["agencias_sem_nome"][agencia] += 1
    return agencia


def pais_curto(pais):
    return PAIS_CURTO.get(pais, pais)


def ler_original():
    linhas = []
    with open(FONTES / "mission_launches_original.csv", encoding="utf-8", newline="") as arquivo:
        for linha in csv.DictReader(arquivo):
            data = ler_data(linha["Date"])
            if data is None:
                continue
            linhas.append({
                "data": data,
                "Organisation": linha["Organisation"].strip(),
                "Location": linha["Location"].strip(),
                "Date": linha["Date"].strip(),
                "Detail": linha["Detail"].strip(),
                "Rocket_Status": linha["Rocket_Status"].strip(),
                "Price": linha["Price"].strip(),
                "Mission_Status": linha["Mission_Status"].strip(),
                "Fonte": FONTE_ORIGINAL,
                "foguete": linha["Detail"].split(" | ")[0].strip(),
            })
    return linhas


def ler_gcat(avisos):
    """Uma linha por lançamento. O GCAT repete o lançamento para cada satélite."""
    cabecalho = None
    primeiros = {}
    with open(FONTES / "gcat_launchlog_2026-03-17.tsv", encoding="utf-8", errors="replace") as arquivo:
        for linha in arquivo:
            if linha.startswith("#") and cabecalho is None and "\t" in linha and not linha.startswith("# "):
                cabecalho = linha[1:].rstrip("\n").split("\t")
                continue
            if linha.startswith("#") or not linha.strip() or cabecalho is None:
                continue
            partes = [p.strip() for p in linha.rstrip("\n").split("\t")]
            if len(partes) < len(cabecalho):
                partes += [""] * (len(cabecalho) - len(partes))
            registro = dict(zip(cabecalho, partes))
            primeiros.setdefault(registro["Launch_Tag"], registro)

    linhas = []
    for tag, r in primeiros.items():
        if not orbital(r["Launch_Code"]):
            continue
        data, hora = data_gcat(r["Launch_Date"])
        if data is None or not (INICIO_GCAT <= data <= FIM_GCAT):
            continue
        estado = r.get("LVState", "").strip()
        pais = ESTADO_EXTRA.get(estado) or STATE_COUNTRY.get(estado)
        if not pais:
            avisos["estados_sem_pais"][estado] += 1
            pais = estado or "Desconhecido"
        codigo_sitio = r["Launch_Site"].strip()
        sitio = SITE_NAME.get(codigo_sitio) or SITIO_EXTRA.get(codigo_sitio)
        if not sitio:
            avisos["sitios_sem_nome"][codigo_sitio] += 1
            sitio = codigo_sitio or "Local desconhecido"
        sitio = sitio.split(",")[0].strip()
        if sitio in SITIOS_BAIKONUR:
            pais = "Kazakhstan"
        resultado = resultado_gcat(r["Launch_Code"])
        if resultado == "Unclassified":
            avisos["resultados_nao_classificados"][r["Launch_Code"]] += 1
        foguete = nome_foguete(r["LV_Type"])
        missao = (r.get("Name") or r.get("PLName") or "Missão sem nome").replace("  ", " ").strip()
        linhas.append({
            "data": data,
            "hora": hora,
            "Organisation": provedor(r["Agency"], avisos),
            "Location": f"{sitio}, {pais_curto(pais)}",
            "Detail": f"{foguete} | {missao}",
            "Mission_Status": resultado,
            "Price": "",
            "Fonte": FONTE_GCAT,
            "foguete": foguete,
        })
    return linhas


def ler_tracker(avisos):
    linhas = []
    with open(FONTES / "tracker_lancamentos_2025_2026.csv", encoding="utf-8", newline="") as arquivo:
        for r in csv.DictReader(arquivo):
            data = datetime.strptime(r["date_utc"], "%Y-%m-%d")
            if data < INICIO_TRACKER:
                continue
            hora = (r.get("time_utc") or "")[:5]
            foguete = r["vehicle"].strip()
            pais = pais_curto(r["country"].strip())
            sitio = (r["launch_site"].strip() or "Local desconhecido").split(",")[0].strip()
            if sitio in SITIOS_BAIKONUR:
                pais = "Kazakhstan"
            missao = (r.get("mission") or "Missão sem nome").strip()
            linhas.append({
                "data": data,
                "hora": hora,
                "Organisation": r["provider"].strip(),
                "Location": f"{sitio}, {pais}",
                "Detail": f"{foguete} | {missao}",
                "Mission_Status": resultado_tracker(r["outcome"]),
                "Price": "",
                "Fonte": FONTE_TRACKER,
                "foguete": foguete,
            })
    return linhas


def main():
    avisos = {
        "agencias_sem_nome": Counter(),
        "estados_sem_pais": Counter(),
        "sitios_sem_nome": Counter(),
        "resultados_nao_classificados": Counter(),
    }
    originais = ler_original()
    gcat = ler_gcat(avisos)
    tracker = ler_tracker(avisos)

    # Tracker e GCAT cobrem períodos diferentes; por segurança, dedupe por (data, foguete, missão)
    chaves_vistas = set()
    novos = []
    for linha in gcat + tracker:
        chave = (linha["data"].date(), linha["Detail"])
        if chave in chaves_vistas:
            continue
        chaves_vistas.add(chave)
        novos.append(linha)

    # Status do foguete: "ativo" se o foguete voou em 2024 ou depois, senão "aposentado"
    voou_recente = {linha["foguete"] for linha in novos if linha["data"].year >= 2024}
    for linha in novos:
        linha["Rocket_Status"] = "StatusActive" if linha["foguete"] in voou_recente else "StatusRetired"

    tudo = originais + novos
    tudo.sort(key=lambda linha: linha["data"])
    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    with open(SAIDA, "w", encoding="utf-8", newline="") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=COLUNAS, extrasaction="ignore")
        escritor.writeheader()
        for linha in tudo:
            if "hora" in linha:
                linha["Date"] = formatar_data(linha["data"], linha["hora"])
            escritor.writerow(linha)

    por_ano = Counter(linha["data"].year for linha in novos)
    print(f"originais: {len(originais)} | GCAT 2020-2024: {len(gcat)} | tracker 2025-2026: {len(tracker)} | total gravado: {len(tudo)}")
    print("novos por ano:", {ano: por_ano[ano] for ano in sorted(por_ano)})
    for chave, contador in avisos.items():
        print(f"{chave}: {contador.most_common(12)}")
    print("fontes de lançamentos novos:", Counter(linha["Fonte"] for linha in novos))
    print("baikonur (GIK-1) no mapa:", SITE_NAME.get("GIK-1"), "| VOST:", SITE_NAME.get("VOST"))


if __name__ == "__main__":
    main()
