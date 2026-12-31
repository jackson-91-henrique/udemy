"""Geração de PDF (reportlab) e TXT para a escala mensal."""
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.constantes import MESES

COR_CABECALHO = colors.HexColor("#4F46E5")
COR_ZEBRA = colors.HexColor("#EEF2FF")
COR_GRADE = colors.HexColor("#C7D2FE")


def _tabela(linhas, larguras):
    tabela = Table(linhas, colWidths=larguras, repeatRows=1)
    tabela.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), COR_CABECALHO),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, COR_ZEBRA]),
        ("GRID", (0, 0), (-1, -1), 0.25, COR_GRADE),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    return tabela


def _documento(buffer, titulo):
    return SimpleDocTemplate(
        buffer, pagesize=A4, title=titulo,
        leftMargin=1.5 * cm, rightMargin=1.5 * cm, topMargin=1.5 * cm, bottomMargin=1.5 * cm,
    )


def escala_em_pdf(ano, mes, dias, horas_medicos):
    titulo = f"Escala de plantões - {MESES[mes - 1]}/{ano}"
    estilos = getSampleStyleSheet()

    linhas = [["Data", "Dia", "Turno", "Horário", "Médico(a)", "Situação"]]
    for dia in dias:
        for turno in dia["turnos"]:
            linhas.append([
                dia["data_fmt"],
                dia["dia_semana"],
                turno["nome"],
                f"{turno['inicio']} - {turno['fim']}",
                turno["medico_nome"] or "VAGA ABERTA",
                "Confirmado" if turno["status"] == "confirmado" else "Proposto",
            ])

    linhas_horas = [["Médico(a)", "CRM", "Plantões", "Horas"]]
    for h in horas_medicos:
        linhas_horas.append([h["nome"], h["crm"], str(h["plantoes_mes"]), f"{h['horas_mes']} h"])

    buffer = BytesIO()
    elementos = [
        Paragraph(escape(titulo), estilos["Title"]),
        Spacer(1, 0.4 * cm),
        _tabela(linhas, [2 * cm, 1.4 * cm, 2.4 * cm, 3 * cm, 5.6 * cm, 2.6 * cm]),
        Spacer(1, 0.6 * cm),
        Paragraph("Horas trabalhadas no mês", estilos["Heading2"]),
        _tabela(linhas_horas, [7 * cm, 3.5 * cm, 3 * cm, 3 * cm]),
    ]
    _documento(buffer, titulo).build(elementos)
    return buffer.getvalue()


def escala_em_txt(ano, mes, dias, horas_medicos):
    titulo = f"ESCALA DE PLANTÕES - {MESES[mes - 1].upper()} / {ano}"
    linhas = [titulo, "=" * len(titulo), ""]
    for dia in dias:
        linhas.append(f"{dia['data_fmt']} ({dia['dia_semana']})")
        for turno in dia["turnos"]:
            medico = turno["medico_nome"] or "VAGA ABERTA"
            situacao = "confirmado" if turno["status"] == "confirmado" else "proposto"
            linhas.append(f"  {turno['nome']:<8} {turno['inicio']}-{turno['fim']}  {medico:<26} [{situacao}]")
        linhas.append("")
    linhas += ["HORAS TRABALHADAS NO MÊS", "-" * 60]
    for h in horas_medicos:
        linhas.append(f"{h['nome']:<30} {h['plantoes_mes']:>3} plantões  {h['horas_mes']:>4} h")
    return "\n".join(linhas) + "\n"


