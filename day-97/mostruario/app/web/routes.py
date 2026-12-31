"""Páginas do site: catálogo, carrinho, checkout, conta e webhook do Stripe."""
from pathlib import Path

from flask import (
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    send_from_directory,
    url_for,
)
from flask_login import current_user, login_required, login_user, logout_user
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from ..cart import add_item, cart_lines, clear_cart, remove_item, set_quantity
from ..extensions import csrf, db
from ..forms import LoginForm, RegisterForm
from ..models import Order, OrderItem, Photo, Place, User
from ..payments import (
    aplicar_pagamento,
    criar_sessao_checkout,
    processar_evento,
    recuperar_sessao,
    stripe_configured,
    verificar_evento,
)
from ..utils import is_safe_next
from . import web_bp


def _parse_quantity(value, minimum: int = 0) -> int:
    try:
        numero = int(value)
    except (TypeError, ValueError):
        return minimum
    return max(minimum, min(numero, current_app.config["MAX_QUANTITY"]))


def _redirect_back(default_endpoint: str):
    destino = request.form.get("next") or request.args.get("next")
    if is_safe_next(destino):
        return redirect(destino)
    return redirect(url_for(default_endpoint))


# ---------- Catálogo ----------

@web_bp.get("/")
def home():
    place_slug = request.args.get("lugar")
    places = db.session.scalars(select(Place).order_by(Place.name)).all()

    current_place = None
    stmt = select(Photo).order_by(Photo.featured.desc(), Photo.title)
    if place_slug:
        current_place = db.first_or_404(select(Place).where(Place.slug == place_slug))
        stmt = stmt.where(Photo.place_id == current_place.id)
    photos = db.session.scalars(stmt).all()

    featured = db.session.scalars(
        select(Photo).where(Photo.featured.is_(True)).order_by(Photo.id)
    ).all()

    return render_template(
        "home.html",
        photos=photos,
        places=places,
        current_place=current_place,
        featured=featured,
    )


@web_bp.get("/fotos/<slug>")
def photo_detail(slug: str):
    photo = db.first_or_404(select(Photo).where(Photo.slug == slug))
    related = db.session.scalars(
        select(Photo)
        .where(Photo.place_id == photo.place_id, Photo.id != photo.id)
        .order_by(Photo.id)
        .limit(3)
    ).all()
    return render_template(
        "photo.html",
        photo=photo,
        related=related,
        max_quantity=current_app.config["MAX_QUANTITY"],
    )


# ---------- Carrinho ----------

@web_bp.get("/carrinho")
def cart():
    lines, total = cart_lines()
    return render_template(
        "cart.html",
        lines=lines,
        total=total,
        max_quantity=current_app.config["MAX_QUANTITY"],
    )


@web_bp.post("/carrinho/adicionar/<int:photo_id>")
def cart_add(photo_id: int):
    photo = db.get_or_404(Photo, photo_id)
    quantidade = _parse_quantity(request.form.get("quantidade", 1), minimum=1)
    add_item(photo.id, quantidade)
    flash(f"“{photo.title}” foi adicionada ao carrinho.", "success")
    return _redirect_back("web.cart")


@web_bp.post("/carrinho/atualizar/<int:photo_id>")
def cart_update(photo_id: int):
    db.get_or_404(Photo, photo_id)
    quantidade = _parse_quantity(request.form.get("quantidade", 1), minimum=0)
    set_quantity(photo_id, quantidade)
    flash("Carrinho atualizado.", "success")
    return redirect(url_for("web.cart"))


@web_bp.post("/carrinho/remover/<int:photo_id>")
def cart_remove(photo_id: int):
    remove_item(photo_id)
    flash("Item removido do carrinho.", "info")
    return redirect(url_for("web.cart"))


# ---------- Checkout ----------

@web_bp.post("/finalizar-compra")
def checkout():
    if not current_user.is_authenticated:
        flash("Entre na sua conta para finalizar a compra.", "info")
        return redirect(url_for("web.login", next=url_for("web.cart")))

    lines, total = cart_lines()
    if not lines:
        flash("Seu carrinho está vazio.", "info")
        return redirect(url_for("web.cart"))

    if not stripe_configured():
        flash("Os pagamentos ainda não estão configurados. Defina STRIPE_SECRET_KEY no arquivo .env.", "error")
        return redirect(url_for("web.cart"))

    # O pedido é gravado antes de falar com o Stripe. Assim, mesmo que a chamada falhe,
    # existe um registro para conferência.
    pedido = Order(user_id=current_user.id, total_cents=total, status="pending")
    for line in lines:
        photo = line["photo"]
        pedido.items.append(
            OrderItem(
                photo_id=photo.id,
                title=photo.title,
                unit_price_cents=photo.price_cents,
                quantity=line["quantity"],
            )
        )
    db.session.add(pedido)
    db.session.commit()

    try:
        sessao = criar_sessao_checkout(pedido, current_user.email)
    except Exception:
        current_app.logger.exception("Falha ao criar a sessão de checkout do pedido %s.", pedido.id)
        pedido.status = "cancelled"
        db.session.commit()
        flash("Não foi possível iniciar o pagamento agora. Tente novamente em instantes.", "error")
        return redirect(url_for("web.cart"))

    pedido.stripe_session_id = sessao["id"]
    pedido.checkout_url = sessao["url"]
    db.session.commit()
    return redirect(sessao["url"], code=303)


@web_bp.get("/checkout/sucesso")
@login_required
def checkout_success():
    session_id = request.args.get("session_id", "").strip()
    pedido = None
    if session_id:
        pedido = db.session.scalar(
            select(Order).where(
                Order.stripe_session_id == session_id,
                Order.user_id == current_user.id,
            )
        )
    if pedido is None:
        flash("Não encontramos esse pedido na sua conta.", "error")
        return redirect(url_for("web.orders"))

    # Na volta do Stripe, consulta a sessão diretamente na API. O webhook continua
    # sendo a confirmação definitiva, caso o navegador feche antes deste passo.
    if pedido.status == "pending":
        try:
            sessao = recuperar_sessao(session_id)
            aplicar_pagamento(pedido, sessao)
            db.session.commit()
        except Exception:
            db.session.rollback()
            current_app.logger.exception("Não foi possível consultar a sessão %s no Stripe.", session_id)

    if pedido.status in ("pending", "paid", "review"):
        clear_cart()
    return render_template("order_success.html", order=pedido)


@web_bp.get("/checkout/cancelado")
@login_required
def checkout_cancel():
    return render_template("order_cancel.html")


@web_bp.post("/stripe/webhook")
@csrf.exempt
def stripe_webhook():
    """Recebe os eventos do Stripe. Responde 200 só depois de gravar o resultado.

    Qualquer resposta diferente de 2xx faz o Stripe tentar de novo, por isso uma falha
    interna responde 500 e desfaz tudo o que foi feito nesta chamada.
    """
    segredo = current_app.config["STRIPE_WEBHOOK_SECRET"] or ""
    if not segredo.startswith("whsec_"):
        # Sem isso, um segredo errado (ex.: a chave pk_) poderia aceitar eventos forjados
        # pelo simulador. Por isso a recusa é explícita.
        current_app.logger.error(
            "Webhook recusado: STRIPE_WEBHOOK_SECRET ausente ou sem o formato whsec_. "
            "Rode python verificar_configuracao.py para ver o problema."
        )
        return "Webhook não configurado corretamente.", 500

    try:
        evento = verificar_evento(request.get_data(), request.headers.get("Stripe-Signature", ""))
    except Exception:
        current_app.logger.warning("Webhook recusado: assinatura inválida, adulterada ou fora do prazo.")
        return "Assinatura inválida.", 400

    try:
        resultado = processar_evento(evento)
        db.session.commit()
    except IntegrityError:
        # Duas entregas do mesmo evento chegaram ao mesmo tempo. A outra já gravou.
        db.session.rollback()
        return "Evento já processado.", 200
    except Exception:
        db.session.rollback()
        current_app.logger.exception("Falha ao processar o evento %s.", evento.get("id"))
        return "Erro ao processar o evento.", 500

    return f"ok: {resultado}", 200


# ---------- Conta do cliente ----------

@web_bp.get("/minha-conta/pedidos")
@login_required
def orders():
    user_orders = db.session.scalars(
        select(Order).where(Order.user_id == current_user.id).order_by(Order.id.desc())
    ).all()
    return render_template("orders.html", orders=user_orders)


@web_bp.get("/minha-conta/baixar/<int:photo_id>")
@login_required
def download_photo(photo_id: int):
    comprada = db.session.scalar(
        select(OrderItem.id)
        .join(Order, OrderItem.order_id == Order.id)
        .where(
            Order.user_id == current_user.id,
            Order.status == "paid",
            OrderItem.photo_id == photo_id,
        )
        .limit(1)
    )
    if comprada is None:
        abort(403)

    photo = db.get_or_404(Photo, photo_id)
    return send_from_directory(Path(current_app.static_folder), photo.image, as_attachment=True)


# ---------- Autenticação ----------

@web_bp.route("/cadastro", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("web.home"))

    form = RegisterForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        ja_existe = db.session.scalar(select(User.id).where(User.email == email))
        if ja_existe:
            flash("Já existe uma conta com este e-mail. Tente entrar.", "error")
        else:
            user = User(name=form.name.data.strip(), email=email)
            user.set_password(form.password.data)
            db.session.add(user)
            db.session.commit()
            login_user(user)
            flash("Conta criada com sucesso. Bem-vindo!", "success")
            return redirect(url_for("web.home"))

    return render_template("register.html", form=form)


@web_bp.route("/entrar", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("web.home"))

    form = LoginForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        user = db.session.scalar(select(User).where(User.email == email))
        if user is not None and user.check_password(form.password.data):
            login_user(user, remember=form.remember_me.data)
            flash(f"Olá, {user.name.split()[0]}!", "success")
            proximo = request.args.get("next")
            return redirect(proximo if is_safe_next(proximo) else url_for("web.home"))
        flash("E-mail ou senha inválidos.", "error")

    return render_template("login.html", form=form)


@web_bp.post("/sair")
def logout():
    logout_user()
    flash("Você saiu da sua conta.", "info")
    return redirect(url_for("web.home"))
