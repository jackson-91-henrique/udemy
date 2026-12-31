from app.extensions import db


class Modelo(db.Model):
    """Ficha técnica de um modelo de foguete."""

    __tablename__ = "modelos"

    id = db.Column(db.Integer, primary_key=True)
    slug = db.Column(db.String(60), unique=True, nullable=False)
    nome = db.Column(db.String(80), nullable=False)
    fabricante = db.Column(db.String(80), nullable=False)
    pais = db.Column(db.String(40), nullable=False)
    status = db.Column(db.String(20), nullable=False)
    prefixos = db.Column(db.String(200), nullable=False)
    altura_m = db.Column(db.Float)
    diametro_m = db.Column(db.Float)
    massa_kg = db.Column(db.Float)
    empuxo_kn = db.Column(db.Float)
    carga_util_leo_kg = db.Column(db.Float)
    estagios = db.Column(db.Integer)
    cor = db.Column(db.String(10), nullable=False)
    descricao = db.Column(db.Text, nullable=False)
    imagem = db.Column(db.String(120), nullable=False)

    lancamentos = db.relationship("Lancamento", back_populates="modelo", order_by="Lancamento.data")


class Lancamento(db.Model):
    """Um lançamento espacial. Os dados vêm do CSV combinado (ver docs/fontes)."""

    __tablename__ = "lancamentos"

    id = db.Column(db.Integer, primary_key=True)
    data = db.Column(db.DateTime, nullable=False, index=True)
    ano = db.Column(db.Integer, nullable=False, index=True)
    mes = db.Column(db.Integer, nullable=False)
    organizacao = db.Column(db.String(120), nullable=False, index=True)
    pais = db.Column(db.String(60), nullable=False)
    local = db.Column(db.String(200), nullable=False)
    foguete = db.Column(db.String(160), nullable=False)
    missao = db.Column(db.String(300), nullable=False)
    status_missao = db.Column(db.String(40), nullable=False)
    status_foguete = db.Column(db.String(40), nullable=False)
    preco_milhoes = db.Column(db.Float)
    fonte = db.Column(db.String(200), nullable=False)
    modelo_id = db.Column(db.Integer, db.ForeignKey("modelos.id"), index=True)

    modelo = db.relationship("Modelo", back_populates="lancamentos")

    @property
    def sucesso(self):
        return self.status_missao == "Success"

    def __repr__(self):
        return f"<Lancamento {self.data:%Y-%m-%d} {self.foguete}>"

