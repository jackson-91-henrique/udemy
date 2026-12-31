from io import BytesIO

from flask import abort, redirect, render_template, request, send_file, url_for

from app.constantes import ESPECIALIDADE_PADRAO, ESPECIALIDADES, MESES, UFS
from app.erros import ServicoErro
from app.exportacao import escala_em_pdf, escala_em_txt
from app.models import Medico
from app.servicos import (
    escala_do_mes,
    estatisticas_medicos,
    historico_trocas,
    opcoes_trocas_futuras,
    resumo_do_mes,
    troca_para_dict,
)
from app.utils import ler_ano_mes
from web import web_bp


@web_bp.errorhandler(ServicoErro)
def erro_de_servico(erro):
    return erro.mensagem, erro.status


@web_bp.get("/")
def inicio():
    return redirect(url_for("web.escala_painel"))


@web_bp.get("/escala")
def escala_painel():
    ano, mes = ler_ano_mes(request.args)
    estat = estatisticas_medicos(ano, mes)
    return render_template(
        "escala/painel.html",
        ano=ano,
        mes=mes,
        nome_mes=MESES[mes - 1],
        meses=list(enumerate(MESES, start=1)),
        dias=escala_do_mes(ano, mes),
        medicos=Medico.query.filter_by(ativo=True).order_by(Medico.nome).all(),
        estat=estat,
        maior_horas=max([m["horas_mes"] for m in estat] + [1]),
        resumo=resumo_do_mes(ano, mes),
    )


@web_bp.get("/escala/medicos")
def escala_medicos():
    ano, mes = ler_ano_mes(request.args)
    return render_template(
        "escala/medicos.html",
        ano=ano,
        mes=mes,
        nome_mes=MESES[mes - 1],
        meses=list(enumerate(MESES, start=1)),
        estat=estatisticas_medicos(ano, mes),
        ufs=UFS,
        especialidades=ESPECIALIDADES,
        especialidade_padrao=ESPECIALIDADE_PADRAO,
    )


@web_bp.get("/escala/trocas")
def escala_trocas():
    return render_template(
        "escala/trocas.html",
        opcoes=opcoes_trocas_futuras(),
        historico=[troca_para_dict(t) for t in historico_trocas()],
    )


@web_bp.get("/escala/exportar/<formato>")
def exportar_escala(formato):
    ano, mes = ler_ano_mes(request.args)
    dias = escala_do_mes(ano, mes)
    horas = estatisticas_medicos(ano, mes)
    nome = f"escala_{ano}_{mes:02d}"
    if formato == "pdf":
        conteudo = escala_em_pdf(ano, mes, dias, horas)
        return send_file(BytesIO(conteudo), mimetype="application/pdf",
                         as_attachment=True, download_name=f"{nome}.pdf")
    if formato == "txt":
        conteudo = escala_em_txt(ano, mes, dias, horas).encode("utf-8-sig")
        return send_file(BytesIO(conteudo), mimetype="text/plain",
                         as_attachment=True, download_name=f"{nome}.txt")
    abort(404)
