"""Cria casas de demonstração para um anunciante que JÁ tem conta.

O seed não cria nenhum usuário e não tem login fixo. Primeiro crie a conta
pelo terminal e depois gere as casas para ela:

    python gerenciar_usuarios.py criar --email jack91@gmail.com --nome "Jack" --senha 12345678
    python seed.py --email jack91@gmail.com

Se a conta já tiver casas, o seed não mexe em nada.
"""
import argparse
import sys

from sqlalchemy import select

from app import create_app
from app.extensions import db
from app.models import Casa, Usuario

EXEMPLOS = [
    dict(nome="Casa dos Girassóis", localizacao="Rua das Acácias, 120", bairro="Jardim das Flores",
         tipo="Casa", valor_aluguel=1800, quartos=2, banheiros=2, vagas=1, area_m2=90,
         tem_garagem=True, agua_separada=True, luz_separada=True, portao=True, lote="independente",
         mobiliada=False, aceita_pets=True, status="disponivel",
         descricao="Casa ampla, com quintal e área de serviço. Rua tranquila, perto de escola e mercado."),
    dict(nome="Sobrado Vila Verde", localizacao="Av. dos Ipês, 500", bairro="Vila Nova",
         tipo="Sobrado", valor_aluguel=2900, quartos=3, banheiros=3, vagas=2, area_m2=140,
         tem_garagem=True, agua_separada=True, luz_separada=True, portao=True, lote="independente",
         mobiliada=False, aceita_pets=True, status="disponivel",
         descricao="Sobrado com dois andares, suíte e varanda. Condomínio fechado com portaria."),
    dict(nome="Apartamento Central", localizacao="Rua Sete, 33 ap 201", bairro="Centro",
         tipo="Apartamento", valor_aluguel=1200, quartos=1, banheiros=1, vagas=0, area_m2=52,
         tem_garagem=False, agua_separada=False, luz_separada=False, portao=False, lote=None,
         mobiliada=True, aceita_pets=False, status="alugada",
         descricao="Apartamento mobiliado, próximo ao transporte público. Já alugado."),
    dict(nome="Kitnet Estudante", localizacao=None, bairro="Bela Vista",
         tipo="Kitnet", valor_aluguel=750, quartos=1, banheiros=1, vagas=None, area_m2=24,
         tem_garagem=None, agua_separada=None, luz_separada=None, portao=None, lote=None,
         mobiliada=True, aceita_pets=None, status="disponivel",
         descricao="Kitnet compacta e econômica, ideal para quem estuda na região."),
    dict(nome=None, localizacao="Estrada do Campo, km 4", bairro="Parque Verde",
         tipo="Chácara", valor_aluguel=3400, quartos=3, banheiros=2, vagas=4, area_m2=800,
         tem_garagem=True, agua_separada=False, luz_separada=True, portao=True, lote="dividido",
         mobiliada=False, aceita_pets=True, status="disponivel",
         descricao="Chácara com área verde, pomar e espaço para cachorro. Água por poço."),
    dict(nome="Casa Morada do Sol", localizacao="Rua Bem-Te-Vi, 88", bairro="Morada do Sol",
         tipo="Casa", valor_aluguel=2100, quartos=2, banheiros=2, vagas=2, area_m2=110,
         tem_garagem=True, agua_separada=True, luz_separada=False, portao=True, lote="independente",
         mobiliada=False, aceita_pets=True, status="disponivel",
         descricao="Casa com garagem coberta para dois carros e área gourmet."),
]


def criar_exemplos(dono_id):
    """Cria as casas de exemplo para o dono informado. Retorna quantas foram criadas."""
    for i, dados in enumerate(EXEMPLOS, start=1):
        telefone = f"3199900{i:04d}"
        db.session.add(Casa(proprietario_id=dono_id, telefone_contato=telefone, **dados))
    db.session.commit()
    return len(EXEMPLOS)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Cria casas de demonstração para uma conta existente.")
    parser.add_argument("--email", required=True, help="e-mail de uma conta já cadastrada")
    args = parser.parse_args(argv)

    app = create_app()
    with app.app_context():
        email = args.email.strip().lower()
        dono = db.session.scalar(select(Usuario).where(Usuario.email == email))
        if dono is None:
            print(f"ERRO: não existe conta com o e-mail {email}.", file=sys.stderr)
            print("Crie a conta antes: python gerenciar_usuarios.py criar --email ... --nome ...", file=sys.stderr)
            return 1

        ja_tem_casas = db.session.scalar(select(Casa.id).where(Casa.proprietario_id == dono.id))
        if ja_tem_casas is not None:
            print("Essa conta já tem casas cadastradas. Nada foi alterado.")
            return 0

        total = criar_exemplos(dono.id)
        print(f"Pronto! {total} casas de exemplo criadas para {email}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
