from datetime import datetime

from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db


class Medico(db.Model):
    __tablename__ = "medicos"

    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(120), nullable=False)
    crm = db.Column(db.String(20), nullable=False, unique=True)
    especialidade = db.Column(db.String(80), nullable=False, default="Clínica geral")
    senha_hash = db.Column(db.String(255), nullable=False)
    ativo = db.Column(db.Boolean, nullable=False, default=True)

    def definir_senha(self, senha):
        self.senha_hash = generate_password_hash(senha)

    def verificar_senha(self, senha):
        return bool(senha) and check_password_hash(self.senha_hash, senha)


class Ausencia(db.Model):
    __tablename__ = "ausencias"

    id = db.Column(db.Integer, primary_key=True)
    medico_id = db.Column(db.Integer, db.ForeignKey("medicos.id"), nullable=False)
    tipo = db.Column(db.String(20), nullable=False, default="ferias")
    inicio = db.Column(db.Date, nullable=False)
    fim = db.Column(db.Date, nullable=False)

    medico = db.relationship("Medico")


class Plantao(db.Model):
    __tablename__ = "plantoes"

    id = db.Column(db.Integer, primary_key=True)
    data = db.Column(db.Date, nullable=False, index=True)
    tipo = db.Column(db.String(20), nullable=False)
    horas = db.Column(db.Integer, nullable=False)
    medico_id = db.Column(db.Integer, db.ForeignKey("medicos.id"), nullable=True)
    status = db.Column(db.String(20), nullable=False, default="proposto")
    origem = db.Column(db.String(20), nullable=False, default="automatico")

    medico = db.relationship("Medico")


class Troca(db.Model):
    __tablename__ = "trocas"

    id = db.Column(db.Integer, primary_key=True)
    plantao_id = db.Column(db.Integer, db.ForeignKey("plantoes.id"), nullable=False)
    solicitante_id = db.Column(db.Integer, db.ForeignKey("medicos.id"), nullable=True)
    destino_id = db.Column(db.Integer, db.ForeignKey("medicos.id"), nullable=False)
    status = db.Column(db.String(20), nullable=False, default="aprovada")
    exigiu_senhas = db.Column(db.Boolean, nullable=False, default=False)
    criado_em = db.Column(db.DateTime, nullable=False, default=datetime.now)

    plantao = db.relationship("Plantao")
    solicitante = db.relationship("Medico", foreign_keys=[solicitante_id])
    destino = db.relationship("Medico", foreign_keys=[destino_id])


