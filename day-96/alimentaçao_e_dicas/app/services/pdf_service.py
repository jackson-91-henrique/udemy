"""Gera o PDF com as informações nutricionais de um alimento (biblioteca ReportLab)."""
from datetime import datetime
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.services.saude import AVISO_SAUDE, PORCAO_PADRAO, resumo_carboidratos, tabela_para_diabetes, texto_porcao
from app.utils import atribuicao_para, rotulo_codigo

VERDE_ESCURO = colors.HexColor("#14532d")
VERDE = colors.HexColor("#16a34a")
VERDE_CLARO = colors.HexColor("#f0fdf4")
CINZA = colors.HexColor("#6b7280")
CINZA_LINHA = colors.HexColor("#cbd5e1")


def _seguro(texto):
    """Troca caracteres que a fonte padrão do PDF não desenha por '?'."""
    return str(texto or "").encode("cp1252", "replace").decode("cp1252")


def _paragrafo(texto, estilo):
    """Cria um parágrafo escapando os caracteres especiais do ReportLab (<, > e &)."""
    return Paragraph(escape(_seguro(texto)), estilo)


def _informacoes(produto):
    pares = [
        ("Marca", produto["marcas"]),
        ("Quantidade", produto["quantidade"]),
        ("Categorias", produto["categorias"]),
        ("Nutri-Score", produto["nutriscore"].upper()),
        (rotulo_codigo(produto), produto["codigo"]),
    ]
    return [(rotulo, valor) for rotulo, valor in pares if valor]


def _estilo_tabela(tamanho=10, colunas_direita=None):
    """Estilo comum das tabelas. `colunas_direita` = (primeira, última) das colunas de números."""
    comandos = [
        ("BACKGROUND", (0, 0), (-1, 0), VERDE),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), tamanho),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, VERDE_CLARO]),
        ("GRID", (0, 0), (-1, -1), 0.25, CINZA_LINHA),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]
    if colunas_direita:
        primeira, ultima = colunas_direita
        comandos.append(("ALIGN", (primeira, 0), (ultima, -1), "RIGHT"))
    return TableStyle(comandos)


def gerar_pdf_alimento(produto, porcao=PORCAO_PADRAO):
    """Recebe o dicionário do alimento e a porção em gramas. Devolve os bytes do PDF."""
    buffer = BytesIO()
    documento = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=2 * cm,
        rightMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
        title=_seguro(f"{produto['nome']} - Alimentação e dicas"),
        author="Alimentação e dicas",
    )

    base = getSampleStyleSheet()
    estilo_titulo = ParagraphStyle(
        "TituloAlimento",
        parent=base["Title"],
        fontName="Helvetica-Bold",
        fontSize=20,
        leading=24,
        textColor=VERDE_ESCURO,
        alignment=TA_LEFT,
        spaceAfter=6,
    )
    estilo_texto = ParagraphStyle(
        "TextoAlimento",
        parent=base["Normal"],
        fontName="Helvetica",
        fontSize=10.5,
        leading=15,
        textColor=colors.HexColor("#1f2937"),
    )
    estilo_secao = ParagraphStyle(
        "SecaoAlimento",
        parent=base["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=13,
        textColor=VERDE_ESCURO,
        spaceBefore=14,
        spaceAfter=6,
    )
    estilo_rodape = ParagraphStyle(
        "RodapeAlimento",
        parent=estilo_texto,
        fontSize=8.5,
        textColor=CINZA,
    )

    tabela_dados = [["Nutriente (por 100 g)", "Quantidade"]]
    tabela_dados += [[_seguro(item["rotulo"]), _seguro(item["texto"])] for item in produto["nutrientes"]]
    tabela = Table(tabela_dados, colWidths=[11 * cm, 5 * cm], hAlign="LEFT")
    tabela.setStyle(_estilo_tabela(10, (1, 1)))

    # Tabela para quem tem diabetes: valores por 100 g e na porção escolhida, com classificação
    linhas_saude = tabela_para_diabetes(produto, porcao)
    tabela_saude_dados = [["Nutriente", "Por 100 g", "Na porção", "Classificação"]]
    tabela_saude_dados += [
        [_seguro(linha["rotulo"]), _seguro(linha["por_100"]), _seguro(linha["na_porcao"]), _seguro(linha["classificacao"] or "—")]
        for linha in linhas_saude
    ]
    tabela_saude = Table(tabela_saude_dados, colWidths=[6 * cm, 3.5 * cm, 3.5 * cm, 4 * cm], hAlign="LEFT")
    tabela_saude.setStyle(_estilo_tabela(9.5, (1, 2)))

    carbo = resumo_carboidratos(produto, porcao)
    if carbo:
        texto_carbo = (
            f"Nesta porção de {texto_porcao(porcao)} há {carbo['na_porcao']} de carboidratos, "
            f"cerca de {carbo['porcoes']} porções de carboidrato (1 porção = {carbo['por_porcao']} g)."
        )
    else:
        texto_carbo = "Este produto não informa carboidratos."

    historia = [
        _paragrafo(produto["nome"], estilo_titulo),
        _paragrafo(f"Gerado em {datetime.now():%d/%m/%Y}", estilo_rodape),
        Spacer(1, 0.3 * cm),
    ]
    for rotulo, valor in _informacoes(produto):
        historia.append(_paragrafo(f"{rotulo}: {valor}", estilo_texto))

    historia += [
        Paragraph("Informações nutricionais", estilo_secao),
        tabela,
        Paragraph("Para quem tem diabetes", estilo_secao),
        _paragrafo(
            f"Valores na porção de {texto_porcao(porcao)}. A classificação (baixo, médio ou alto) "
            "usa os limites da rotulagem brasileira (ANVISA) e vale para 100 g.",
            estilo_texto,
        ),
        Spacer(1, 0.2 * cm),
        tabela_saude,
        Spacer(1, 0.3 * cm),
        _paragrafo(texto_carbo, estilo_texto),
        _paragrafo(AVISO_SAUDE, estilo_rodape),
        Paragraph("Ingredientes", estilo_secao),
        _paragrafo(produto["ingredientes"] or "Não informados.", estilo_texto),
        Spacer(1, 1 * cm),
        _paragrafo(atribuicao_para(produto), estilo_rodape),
    ]

    documento.build(historia)
    return buffer.getvalue()
