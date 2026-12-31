"""Cadastro de médicos: inclusão, remoção (ou arquivamento) e troca de senha."""
import re
from datetime import date

from sqlalchemy import or_

from app.constantes import ESPECIALIDADE_PADRAO, SENHA_MAX, SENHA_MIN, UFS
from app.erros import ServicoErro
from app.extensions import db
from app.models import Ausencia, Medico, Plantao, Troca


def _texto(valor, minimo, maximo, rotulo):
    texto = str(valor or "").strip()
    if not minimo <= len(texto) <= maximo:
        raise ServicoErro(
            f"{rotulo} deve ter entre {minimo} e {maximo} caracteres.",
            codigo="DADOS_INVALIDOS",
            status=400,
        )
    return texto


def normalizar_crm(numero, uf):
    """Monta o CRM no formato 'CRM/UF NÚMERO', por exemplo 'CRM/SP 123456'."""
    digitos = re.sub(r"\D", "", str(numero or ""))
    sigla = str(uf or "").strip().upper()
    if not 3 <= len(digitos) <= 10:
        raise ServicoErro(
            "Informe o número do CRM com de 3 a 10 dígitos.",
            codigo="DADOS_INVALIDOS",
            status=400,
        )
    if sigla not in UFS:
        raise ServicoErro("Selecione uma UF válida para o CRM.", codigo="DADOS_INVALIDOS", status=400)
    return f"CRM/{sigla} {digitos}"


def _validar_senha_nova(senha, confirmacao):
    if senha != confirmacao:
        raise ServicoErro("As senhas não coincidem.", codigo="DADOS_INVALIDOS", status=400)
    if not SENHA_MIN <= len(senha) <= SENHA_MAX:
        raise ServicoErro(
            f"A senha deve ter entre {SENHA_MIN} e {SENHA_MAX} caracteres.",
            codigo="DADOS_INVALIDOS",
            status=400,
        )


def _medico_ativo(medico_id):
    medico = db.session.get(Medico, medico_id)
    if medico is None or not medico.ativo:
        raise ServicoErro("Médico não encontrado ou inativo.", codigo="NAO_ENCONTRADO", status=404)
    return medico


def medico_para_dict(medico):
    return {
        "id": medico.id,
        "nome": medico.nome,
        "crm": medico.crm,
        "especialidade": medico.especialidade,
    }


def cadastrar_medico(dados):
    nome = _texto(dados.get("nome"), 3, 120, "O nome")
    crm = normalizar_crm(dados.get("crm_numero"), dados.get("uf"))
    especialidade = str(dados.get("especialidade") or "").strip() or ESPECIALIDADE_PADRAO
    especialidade = _texto(especialidade, 3, 80, "A especialidade")
    senha = str(dados.get("senha") or "")
    _validar_senha_nova(senha, str(dados.get("confirmar_senha") or ""))

    if Medico.query.filter_by(crm=crm).first() is not None:
        raise ServicoErro(
            f"Já existe um médico cadastrado com {crm}.",
            codigo="CRM_DUPLICADO",
            status=422,
        )

    medico = Medico(nome=nome, crm=crm, especialidade=especialidade, ativo=True)
    medico.definir_senha(senha)
    db.session.add(medico)
    db.session.commit()
    return medico


def remover_medico(medico_id):
    """Exclui o médico se ele não tem histórico; caso contrário, arquiva.

    Nos dois casos, os plantões futuros dele viram vagas automáticas e propostas
    (sem médico), prontas para serem redistribuídas com 'Gerar escala'.
    """
    medico = _medico_ativo(medico_id)
    nome = medico.nome
    hoje = date.today()

    futuros = Plantao.query.filter(Plantao.medico_id == medico.id, Plantao.data >= hoje).all()
    for plantao in futuros:
        plantao.medico_id = None
        plantao.status = "proposto"
        plantao.origem = "automatico"
    db.session.flush()

    tem_historico = (
        Plantao.query.filter(Plantao.medico_id == medico.id, Plantao.data < hoje).first() is not None
        or Troca.query.filter(
            or_(Troca.solicitante_id == medico.id, Troca.destino_id == medico.id)
        ).first() is not None
    )
    if tem_historico:
        medico.ativo = False
        acao = "arquivado"
        mensagem = (
            f"{nome} tem plantões ou trocas registrados, então foi arquivado: "
            "saiu das listas e o histórico foi mantido."
        )
    else:
        Ausencia.query.filter_by(medico_id=medico.id).delete()
        db.session.delete(medico)
        acao = "excluido"
        mensagem = f"{nome} foi removido do cadastro."

    db.session.commit()
    return {"acao": acao, "mensagem": mensagem, "plantoes_liberados": len(futuros)}


def alterar_senha_medico(medico_id, dados):
    medico = _medico_ativo(medico_id)
    if not medico.verificar_senha(str(dados.get("senha_atual") or "")):
        raise ServicoErro("A senha atual está incorreta.", codigo="SENHA_INVALIDA", status=403)

    nova = str(dados.get("senha_nova") or "")
    _validar_senha_nova(nova, str(dados.get("confirmar_senha") or ""))
    if medico.verificar_senha(nova):
        raise ServicoErro(
            "A nova senha precisa ser diferente da atual.",
            codigo="SENHA_REPETIDA",
            status=422,
        )

    medico.definir_senha(nova)
    db.session.commit()
    return medico
