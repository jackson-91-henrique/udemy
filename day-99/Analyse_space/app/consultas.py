"""Consultas ao banco usadas pelas páginas e pela API."""

import math

from sqlalchemy import case, func, or_

from app.extensions import db
from app.models import Lancamento, Modelo

RESULTADOS = {"sucesso": "Success", "falha": "falha"}


def buscar_lancamentos(termo="", ano_inicio=None, ano_fim=None, resultado="",
                       foguete="", organizacao="", pagina=1, por_pagina=25):
    consulta = Lancamento.query
    termo = (termo or "").strip()
    if termo:
        padrao = f"%{termo}%"
        consulta = consulta.filter(or_(
            Lancamento.missao.ilike(padrao),
            Lancamento.foguete.ilike(padrao),
            Lancamento.organizacao.ilike(padrao),
            Lancamento.local.ilike(padrao),
        ))
    if ano_inicio is not None:
        consulta = consulta.filter(Lancamento.ano >= ano_inicio)
    if ano_fim is not None:
        consulta = consulta.filter(Lancamento.ano <= ano_fim)
    if resultado == "sucesso":
        consulta = consulta.filter(Lancamento.status_missao == "Success")
    elif resultado == "falha":
        consulta = consulta.filter(Lancamento.status_missao != "Success")
    if foguete:
        consulta = consulta.join(Modelo, Lancamento.modelo_id == Modelo.id).filter(Modelo.slug == foguete)
    if organizacao:
        consulta = consulta.filter(Lancamento.organizacao == organizacao)

    total = consulta.count()
    paginas = max(1, math.ceil(total / por_pagina))
    pagina = min(max(1, pagina), paginas)
    itens = (consulta.order_by(Lancamento.data.desc(), Lancamento.id.desc())
             .offset((pagina - 1) * por_pagina).limit(por_pagina).all())
    return {"itens": itens, "total": total, "pagina": pagina, "paginas": paginas}


def ultimos_lancamentos(limite=8):
    return Lancamento.query.order_by(Lancamento.data.desc(), Lancamento.id.desc()).limit(limite).all()


def organizacoes_mais_ativas(limite=40):
    linhas = (db.session.query(Lancamento.organizacao, func.count(Lancamento.id))
              .group_by(Lancamento.organizacao)
              .order_by(func.count(Lancamento.id).desc())
              .limit(limite).all())
    return [nome for nome, _ in linhas]


def estatisticas_por_modelo():
    """Dicionário slug -> {total, sucessos, primeiro, ultimo}, calculado em uma consulta."""
    linhas = (db.session.query(
        Modelo.slug,
        func.count(Lancamento.id),
        func.sum(case((Lancamento.status_missao == "Success", 1), else_=0)),
        func.min(Lancamento.data),
        func.max(Lancamento.data),
    ).outerjoin(Lancamento, Lancamento.modelo_id == Modelo.id)
     .group_by(Modelo.slug).all())
    resultado = {}
    for slug, total, sucessos, primeiro, ultimo in linhas:
        total = total or 0
        sucessos = sucessos or 0
        resultado[slug] = {
            "total": total,
            "sucessos": sucessos,
            "taxa_sucesso_pct": round(sucessos / total * 100, 1) if total else None,
            "primeiro": primeiro,
            "ultimo": ultimo,
        }
    return resultado


def missoes_para_analise():
    linhas = Lancamento.query.with_entities(
        Lancamento.data, Lancamento.organizacao, Lancamento.pais,
        Lancamento.status_missao, Lancamento.preco_milhoes, Lancamento.status_foguete,
    ).all()
    return [
        {
            "data": data,
            "organizacao": organizacao,
            "pais": pais,
            "status_missao": status,
            "preco": preco,
            "status_foguete": status_foguete,
        }
        for data, organizacao, pais, status, preco, status_foguete in linhas
    ]


def contar_lancamentos():
    return db.session.query(func.count(Lancamento.id)).scalar() or 0


def estatistica_vazia():
    return {"total": 0, "sucessos": 0, "taxa_sucesso_pct": None, "primeiro": None, "ultimo": None}
