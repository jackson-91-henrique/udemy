"""Rotas do site: páginas, fotos, PDF e envio por e-mail.

Há duas fontes de alimentos:
- /alimento/<codigo>: produto industrializado, pelo código de barras (Open Food Facts).
- /natural/<fdc_id>: alimento in natura, pelo número FDC (USDA FoodData Central).
"""
from io import BytesIO

from flask import (
    Blueprint,
    Response,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    send_file,
    send_from_directory,
    url_for,
)

from app.alimentos_naturais import alimento_por_slug, alimentos_por_categoria, encontrar_alimento_natural
from app.api import EXTENSAO_CLIENTE, EXTENSAO_USDA, ApiError
from app.fotos import EXTENSAO_FOTOS, PASTA_FOTOS, arquivo_foto_local, ilustracao_svg
from app.services.email_service import EmailError, enviar_email, montar_corpo_email
from app.services.pdf_service import gerar_pdf_alimento
from app.services.saude import (
    limitar_porcao,
    resumo_carboidratos,
    tabela_para_diabetes,
    texto_porcao,
)
from app.utils import CODIGO_RE, email_valido, slugify

bp = Blueprint("web", __name__)

DICAS = [
    {
        "icone": "🥦",
        "titulo": "Metade do prato com vegetais",
        "texto": "Legumes e verduras trazem fibras, vitaminas e minerais. Tente deixar metade do prato com eles.",
    },
    {
        "icone": "💧",
        "titulo": "Beba água ao longo do dia",
        "texto": "A água é a melhor bebida para se manter hidratado. Refrigerantes e sucos adoçados costumam ter muito açúcar.",
    },
    {
        "icone": "🍎",
        "titulo": "Prefira frutas inteiras",
        "texto": "A fruta inteira tem fibras, que ajudam na saciedade. Sucos industrializados costumam ter menos fibra.",
    },
    {
        "icone": "🧂",
        "titulo": "Reduza o sal aos poucos",
        "texto": "Alho, cebola, ervas e limão dão sabor à comida sem exagerar no sal.",
    },
    {
        "icone": "🏷️",
        "titulo": "Leia o rótulo",
        "texto": "Compare os valores por 100 g de açúcares, gorduras saturadas e sal entre produtos parecidos.",
    },
    {
        "icone": "🩸",
        "titulo": "Quem tem diabetes",
        "texto": "Veja os carboidratos e açúcares na porção que vai comer. Converse com a equipe de saúde sobre a quantidade ideal.",
    },
    {
        "icone": "🥣",
        "titulo": "Use o Nutri-Score como guia",
        "texto": "Quanto mais perto da letra A, melhor é o perfil nutricional geral do produto. É um guia, não uma regra.",
    },
]


def _cliente():
    return current_app.extensions[EXTENSAO_CLIENTE]


def _usda():
    return current_app.extensions[EXTENSAO_USDA]


def _fotos():
    return current_app.extensions[EXTENSAO_FOTOS]


def _obter_produto(codigo):
    """Devolve o produto industrializado ou responde 404 se o código for inválido ou não existir."""
    if not CODIGO_RE.fullmatch(codigo):
        abort(404)
    produto = _cliente().obter_produto(codigo)
    if produto is None:
        abort(404)
    return produto


def _obter_natural(fdc_id):
    """Devolve o alimento in natura ou responde 404 se ele não existir."""
    produto = _usda().obter_alimento(str(fdc_id))
    if produto is None:
        abort(404)
    return produto


def _com_grupo(produto, identificador):
    """Anota a qual item da lista o alimento pertence (para mostrar a foto certa)."""
    alimento = alimento_por_slug(identificador)
    if produto.get("fonte") == "usda" and alimento is not None:
        produto["grupo"] = alimento["slug"]
    return produto


def _porcao_da_url():
    return limitar_porcao(request.args.get("porcao"))


def _porcao_do_formulario():
    return limitar_porcao(request.form.get("porcao"))


def url_produto(produto, porcao=None):
    """Endereço da página de detalhe, qualquer que seja a fonte do alimento."""
    if produto.get("fonte") == "usda":
        args = {"fdc_id": produto["codigo"]}
        if produto.get("grupo"):
            args["grupo"] = produto["grupo"]
        if porcao is not None:
            args["porcao"] = porcao
        return url_for("web.natural", **args)
    args = {"codigo": produto["codigo"]}
    if porcao is not None:
        args["porcao"] = porcao
    return url_for("web.alimento", **args)


def url_pdf(produto, porcao=None):
    args = {"fdc_id": produto["codigo"]} if produto.get("fonte") == "usda" else {"codigo": produto["codigo"]}
    if porcao is not None:
        args["porcao"] = porcao
    endpoint = "web.natural_pdf" if produto.get("fonte") == "usda" else "web.alimento_pdf"
    return url_for(endpoint, **args)


def url_email(produto):
    if produto.get("fonte") == "usda":
        return url_for("web.natural_email", fdc_id=produto["codigo"])
    return url_for("web.alimento_email", codigo=produto["codigo"])


@bp.app_context_processor
def ajudantes_de_links():
    """Deixa as funções de endereço disponíveis em todos os templates."""
    return {"url_produto": url_produto, "url_pdf": url_pdf, "url_email": url_email}


@bp.errorhandler(ApiError)
def erro_na_api(erro):
    return render_template("erro.html", titulo="Serviço indisponível", mensagem=str(erro)), 503


@bp.route("/")
def index():
    return render_template("index.html", dicas=DICAS)


@bp.route("/frutas")
def frutas():
    return render_template("frutas.html", categorias=alimentos_por_categoria())


@bp.route("/buscar")
def buscar():
    termo = request.args.get("q", "", type=str).strip()[:100]
    pagina = max(request.args.get("pagina", 1, type=int), 1)
    resultado = None
    erro = None
    natural = None
    erro_natural = None

    if termo:
        try:
            resultado = _cliente().buscar(
                termo,
                pagina=pagina,
                tamanho=current_app.config["RESULTADOS_POR_PAGINA"],
            )
        except ApiError as exc:
            erro = str(exc)

        # Alimentos in natura aparecem só na primeira página, antes dos produtos prontos
        if pagina == 1:
            natural, erro_natural = _buscar_natural(termo)

    return render_template(
        "buscar.html",
        termo=termo,
        pagina=pagina,
        resultado=resultado,
        erro=erro,
        natural=natural,
        erro_natural=erro_natural,
    )


def _buscar_natural(termo):
    """Consulta a USDA. Se o nome estiver na lista, usa o nome em inglês dela; senão, busca o termo livre."""
    alimento = encontrar_alimento_natural(termo)
    consulta = alimento["consulta"] if alimento else termo
    natural = {"alimento": alimento, "resultado": None}
    try:
        resultado = _usda().buscar(consulta, tamanho=current_app.config["RESULTADOS_NATURAIS"])
    except ApiError as exc:
        return natural, str(exc)

    grupo = alimento["slug"] if alimento else None
    for produto in resultado["produtos"]:
        produto["grupo"] = grupo
    natural["resultado"] = resultado
    return natural, None


@bp.route("/foto/<slug>")
def foto(slug):
    """Foto do alimento: arquivo próprio, foto da Commons ou ilustração de reserva."""
    alimento = alimento_por_slug(slug)
    if alimento is None:
        abort(404)

    arquivo = arquivo_foto_local(slug)
    if arquivo:
        return send_from_directory(str(PASTA_FOTOS), arquivo)

    credito = _fotos().buscar_foto(alimento["foto_busca"])
    if credito:
        return redirect(credito["url"])

    return Response(ilustracao_svg(alimento["nome"], alimento["emoji"]), mimetype="image/svg+xml")


def _foto_do_detalhe(produto):
    """Endereço da foto e, se for foto da Commons, os créditos (autor e licença)."""
    sem_imagem = url_for("static", filename="img/sem-imagem.svg")
    if produto.get("fonte") != "usda":
        return {"src": produto["imagem"] or sem_imagem, "credito": None}

    alimento = alimento_por_slug(produto.get("grupo") or "")
    if alimento is None:
        return {"src": sem_imagem, "credito": None}
    credito = None
    if not arquivo_foto_local(alimento["slug"]):
        credito = _fotos().buscar_foto(alimento["foto_busca"])
    return {"src": url_for("web.foto", slug=alimento["slug"]), "credito": credito}


def _contexto_detalhe(produto):
    porcao = _porcao_da_url()
    return {
        "produto": produto,
        "porcao": porcao,
        "porcao_campo": f"{porcao:g}",
        "texto_porcao": texto_porcao(porcao),
        "tabela": tabela_para_diabetes(produto, porcao),
        "carbo": resumo_carboidratos(produto, porcao),
        "foto": _foto_do_detalhe(produto),
    }


@bp.route("/alimento/<codigo>")
def alimento(codigo):
    produto = _obter_produto(codigo)
    return render_template("alimento.html", **_contexto_detalhe(produto))


@bp.route("/natural/<int:fdc_id>")
def natural(fdc_id):
    produto = _com_grupo(_obter_natural(fdc_id), request.args.get("grupo", ""))
    return render_template("alimento.html", **_contexto_detalhe(produto))


@bp.route("/alimento/<codigo>/pdf")
def alimento_pdf(codigo):
    return _pdf_para_download(_obter_produto(codigo), _porcao_da_url())


@bp.route("/natural/<int:fdc_id>/pdf")
def natural_pdf(fdc_id):
    return _pdf_para_download(_obter_natural(fdc_id), _porcao_da_url())


@bp.route("/alimento/<codigo>/email", methods=["POST"])
def alimento_email(codigo):
    destinatario = _email_informado()
    if destinatario is None:
        return redirect(url_for("web.alimento", codigo=codigo))
    return _enviar_por_email(_obter_produto(codigo), destinatario, _porcao_do_formulario())


@bp.route("/natural/<int:fdc_id>/email", methods=["POST"])
def natural_email(fdc_id):
    destinatario = _email_informado()
    if destinatario is None:
        return redirect(url_for("web.natural", fdc_id=fdc_id))
    produto = _com_grupo(_obter_natural(fdc_id), request.form.get("grupo", ""))
    return _enviar_por_email(produto, destinatario, _porcao_do_formulario())


def _pdf_para_download(produto, porcao):
    arquivo = gerar_pdf_alimento(produto, porcao)
    return send_file(
        BytesIO(arquivo),
        mimetype="application/pdf",
        as_attachment=True,
        download_name=f"{slugify(produto['nome'])}.pdf",
    )


def _email_informado():
    """Lê o e-mail do formulário. Se estiver inválido, avisa e devolve None."""
    destinatario = request.form.get("email", "").strip()
    if email_valido(destinatario):
        return destinatario
    flash("Informe um e-mail válido para receber as informações.", "erro")
    return None


def _enviar_por_email(produto, destinatario, porcao):
    texto, html = montar_corpo_email(produto, porcao)
    anexo = (f"{slugify(produto['nome'])}.pdf", gerar_pdf_alimento(produto, porcao))
    assunto = f"Informações nutricionais: {produto['nome']}"
    try:
        enviar_email(
            destinatario,
            assunto=assunto,
            texto=texto,
            html=html,
            config=current_app.config,
            anexos=[anexo],
        )
    except EmailError as exc:
        flash(str(exc), "erro")
    else:
        flash(f"Pronto! Enviamos as informações para {destinatario}.", "sucesso")
    return redirect(url_produto(produto, porcao=porcao))
