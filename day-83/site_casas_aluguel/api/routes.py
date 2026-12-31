"""Rotas da API JSON. Documentação completa em docs/API.md."""
from flask import Blueprint, jsonify, request, url_for

from app.extensions import db
from app.models import STATUS, Casa
from app.services import buscar_bairros, consulta_casas, ler_filtros
from app.utils import formatar_moeda

bp = Blueprint("api", __name__, url_prefix="/api")


def serializar_casa(casa, detalhado=False):
    capa = casa.capa
    dados = {
        "id": casa.id,
        "titulo": casa.titulo,
        "bairro": casa.bairro,
        "localizacao": casa.localizacao,
        "tipo": casa.tipo,
        "valor_aluguel": casa.valor_aluguel,
        "valor_formatado": formatar_moeda(casa.valor_aluguel),
        "quartos": casa.quartos,
        "banheiros": casa.banheiros,
        "vagas": casa.vagas,
        "area_m2": casa.area_m2,
        "status": casa.status,
        "status_label": STATUS[casa.status],
        "capa": url_for("static", filename=f"fotos/{capa.arquivo}", _external=True) if capa else None,
        "pagina": url_for("main.casa_detalhe", casa_id=casa.id, _external=True),
    }
    if detalhado:
        dados.update({
            "descricao": casa.descricao,
            "telefone_contato": casa.telefone_contato,
            "comodidades": {
                "tem_garagem": casa.tem_garagem,
                "agua_separada": casa.agua_separada,
                "luz_separada": casa.luz_separada,
                "portao": casa.portao,
                "mobiliada": casa.mobiliada,
                "aceita_pets": casa.aceita_pets,
                "lote": casa.lote,
            },
            "fotos": [
                url_for("static", filename=f"fotos/{foto.arquivo}", _external=True)
                for foto in casa.fotos
            ],
            "visualizacoes": casa.visualizacoes,
            "criado_em": casa.criado_em.isoformat(),
            "anunciante": casa.proprietario.primeiro_nome,
        })
    return dados


@bp.get("/health")
def health():
    return jsonify(status="ok", servico="Alugue Sua Casa")


@bp.get("/casas")
def listar_casas():
    filtros = ler_filtros(request.args)
    por_pagina = min(max(request.args.get("por_pagina", type=int) or 9, 1), 50)
    paginacao = db.paginate(
        consulta_casas(filtros), page=filtros["pagina"], per_page=por_pagina, error_out=False
    )
    return jsonify(
        total=paginacao.total,
        pagina=paginacao.page,
        paginas=paginacao.pages,
        por_pagina=por_pagina,
        itens=[serializar_casa(casa) for casa in paginacao.items],
    )


@bp.get("/casas/<int:casa_id>")
def detalhe_casa(casa_id):
    casa = db.get_or_404(Casa, casa_id)
    return jsonify(serializar_casa(casa, detalhado=True))


@bp.get("/bairros")
def listar_bairros():
    return jsonify(bairros=buscar_bairros(request.args.get("q", "")))
