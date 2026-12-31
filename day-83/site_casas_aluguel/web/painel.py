"""Painel do anunciante: criar, editar, marcar como alugada e remover anúncios.

Todas as rotas exigem login, e só o dono do anúncio pode alterá-lo.
"""
from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import select

from app.extensions import db
from app.forms import CasaForm, PerfilForm
from app.models import STATUS, Casa, Foto
from app.services import ErroFoto, apagar_foto, processar_fotos, salvar_imagem
from app.utils import (
    bool_para_sim_nao,
    formatar_telefone,
    sim_nao_para_bool,
    somente_digitos,
    url_segura,
)

bp = Blueprint("painel", __name__, url_prefix="/painel")


def _casa_do_usuario(casa_id):
    casa = db.get_or_404(Casa, casa_id)
    if casa.proprietario_id != current_user.id:
        abort(403)
    return casa


def _texto(valor):
    valor = (valor or "").strip()
    return valor or None


def _aplicar_formulario(casa, form):
    """Copia os dados validados do formulário para o objeto Casa."""
    casa.nome = _texto(form.nome.data)
    casa.localizacao = _texto(form.localizacao.data)
    casa.bairro = _texto(form.bairro.data)
    casa.tipo = form.tipo.data
    casa.descricao = _texto(form.descricao.data)
    casa.valor_aluguel = form.valor_aluguel.data
    casa.telefone_contato = somente_digitos(form.telefone_contato.data)
    casa.quartos = form.quartos.data
    casa.banheiros = form.banheiros.data
    casa.vagas = form.vagas.data
    casa.area_m2 = form.area_m2.data
    casa.tem_garagem = sim_nao_para_bool(form.tem_garagem.data)
    casa.agua_separada = sim_nao_para_bool(form.agua_separada.data)
    casa.luz_separada = sim_nao_para_bool(form.luz_separada.data)
    casa.portao = sim_nao_para_bool(form.portao.data)
    casa.mobiliada = sim_nao_para_bool(form.mobiliada.data)
    casa.aceita_pets = sim_nao_para_bool(form.aceita_pets.data)
    casa.lote = form.lote.data or None
    casa.status = form.status.data


def _casa_para_formulario(casa):
    """Converte os dados do banco para os valores que o formulário espera."""
    return {
        "nome": casa.nome or "",
        "localizacao": casa.localizacao or "",
        "bairro": casa.bairro or "",
        "tipo": casa.tipo,
        "descricao": casa.descricao or "",
        "valor_aluguel": casa.valor_aluguel,
        "telefone_contato": formatar_telefone(casa.telefone_contato),
        "quartos": casa.quartos,
        "banheiros": casa.banheiros,
        "vagas": casa.vagas,
        "area_m2": casa.area_m2,
        "tem_garagem": bool_para_sim_nao(casa.tem_garagem),
        "agua_separada": bool_para_sim_nao(casa.agua_separada),
        "luz_separada": bool_para_sim_nao(casa.luz_separada),
        "portao": bool_para_sim_nao(casa.portao),
        "mobiliada": bool_para_sim_nao(casa.mobiliada),
        "aceita_pets": bool_para_sim_nao(casa.aceita_pets),
        "lote": casa.lote or "",
        "status": casa.status,
    }


@bp.route("/")
@login_required
def minhas_casas():
    casas = db.session.scalars(
        select(Casa)
        .where(Casa.proprietario_id == current_user.id)
        .order_by(Casa.criado_em.desc())
    ).all()
    stats = {
        "total": len(casas),
        "disponiveis": sum(1 for c in casas if c.status == "disponivel"),
        "alugadas": sum(1 for c in casas if c.status == "alugada"),
        "visualizacoes": sum(c.visualizacoes for c in casas),
    }
    return render_template("painel/minhas_casas.html", casas=casas, stats=stats)


@bp.route("/casas/nova", methods=["GET", "POST"])
@login_required
def nova_casa():
    form = CasaForm()
    if form.validate_on_submit():
        try:
            caminhos = processar_fotos(request.files.getlist("fotos"))
        except ErroFoto as erro:
            flash(str(erro), "erro")
        else:
            casa = Casa(proprietario_id=current_user.id)
            _aplicar_formulario(casa, form)
            casa.fotos = [Foto(arquivo=caminho, ordem=i) for i, caminho in enumerate(caminhos)]
            db.session.add(casa)
            db.session.commit()
            flash("Anúncio publicado! Ele já aparece para quem está buscando casas.", "sucesso")
            return redirect(url_for("main.casa_detalhe", casa_id=casa.id))
    return render_template("painel/casa_form.html", form=form, casa=None)


@bp.route("/casas/<int:casa_id>/editar", methods=["GET", "POST"])
@login_required
def editar_casa(casa_id):
    casa = _casa_do_usuario(casa_id)
    if request.method == "GET":
        form = CasaForm(data=_casa_para_formulario(casa))
    else:
        form = CasaForm()

    if form.validate_on_submit():
        remover_ids = set(request.form.getlist("remover_fotos"))
        fotos_mantidas = [f for f in casa.fotos if str(f.id) not in remover_ids]
        try:
            novos_caminhos = processar_fotos(
                request.files.getlist("fotos"), ja_existentes=len(fotos_mantidas)
            )
        except ErroFoto as erro:
            flash(str(erro), "erro")
        else:
            caminhos_a_apagar = [f.arquivo for f in casa.fotos if str(f.id) in remover_ids]
            for foto in list(casa.fotos):
                if str(foto.id) in remover_ids:
                    casa.fotos.remove(foto)

            _aplicar_formulario(casa, form)
            proxima_ordem = max((f.ordem for f in fotos_mantidas), default=-1) + 1
            casa.fotos.extend(
                Foto(arquivo=caminho, ordem=proxima_ordem + i)
                for i, caminho in enumerate(novos_caminhos)
            )
            db.session.commit()

            # Só apaga os arquivos depois de gravar no banco
            for caminho in caminhos_a_apagar:
                apagar_foto(caminho)

            flash("Anúncio atualizado com sucesso.", "sucesso")
            return redirect(url_for("main.casa_detalhe", casa_id=casa.id))

    return render_template("painel/casa_form.html", form=form, casa=casa)


@bp.route("/casas/<int:casa_id>/status", methods=["POST"])
@login_required
def alterar_status(casa_id):
    casa = _casa_do_usuario(casa_id)
    novo_status = request.form.get("status")
    if novo_status not in STATUS:
        abort(400)
    casa.status = novo_status
    db.session.commit()
    flash(f"Anúncio atualizado: {STATUS[novo_status]}.", "sucesso")
    return redirect(url_segura(request.form.get("next")) or url_for("painel.minhas_casas"))


@bp.route("/casas/<int:casa_id>/remover", methods=["POST"])
@login_required
def remover_casa(casa_id):
    casa = _casa_do_usuario(casa_id)
    caminhos = [f.arquivo for f in casa.fotos]
    db.session.delete(casa)
    db.session.commit()
    for caminho in caminhos:
        apagar_foto(caminho)
    flash("Anúncio removido. Ele não aparece mais nas buscas.", "info")
    return redirect(url_for("painel.minhas_casas"))


@bp.route("/casas/<int:casa_id>/fotos/<int:foto_id>/capa", methods=["POST"])
@login_required
def definir_capa(casa_id, foto_id):
    casa = _casa_do_usuario(casa_id)
    escolhida = next((f for f in casa.fotos if f.id == foto_id), None)
    if escolhida is None:
        abort(404)
    # A capa é sempre a primeira da ordem; as demais mantêm a ordem relativa
    nova_ordem = [escolhida] + [f for f in casa.fotos if f is not escolhida]
    for indice, foto in enumerate(nova_ordem):
        foto.ordem = indice
    db.session.commit()
    flash("Foto de capa atualizada.", "sucesso")
    return redirect(url_for("painel.editar_casa", casa_id=casa.id))


@bp.route("/perfil", methods=["GET", "POST"])
@login_required
def perfil():
    if request.method == "GET":
        form = PerfilForm(data={
            "nome": current_user.nome,
            "telefone": formatar_telefone(current_user.telefone) if current_user.telefone else "",
        })
    else:
        form = PerfilForm()

    if form.validate_on_submit():
        # Primeiro processa a foto (pode falhar); só depois altera o usuário
        nova_foto = None
        arquivo = request.files.get("foto_perfil")
        try:
            if arquivo and arquivo.filename:
                nome_arquivo = salvar_imagem(
                    arquivo,
                    current_app.config["PASTA_FOTOS_PERFIS"],
                    tamanho=(512, 512),
                    quadrado=True,
                )
                nova_foto = f"perfis/{nome_arquivo}"
        except ErroFoto as erro:
            flash(str(erro), "erro")
            return render_template("painel/perfil.html", form=form)

        usuario = current_user._get_current_object()
        foto_antiga = usuario.foto_perfil
        usuario.nome = form.nome.data.strip()
        usuario.telefone = somente_digitos(form.telefone.data) or None

        if nova_foto:
            usuario.foto_perfil = nova_foto
        elif form.remover_foto.data:
            usuario.foto_perfil = None

        db.session.commit()
        if foto_antiga and foto_antiga != usuario.foto_perfil:
            apagar_foto(foto_antiga)

        flash("Perfil atualizado com sucesso.", "sucesso")
        return redirect(url_for("painel.perfil"))

    return render_template("painel/perfil.html", form=form)
