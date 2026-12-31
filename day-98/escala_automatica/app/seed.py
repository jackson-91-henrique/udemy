"""Dados de exemplo: médicos, ausências e escala do mês atual."""
from datetime import date

from werkzeug.security import generate_password_hash

from app.automacao import gerar_escala
from app.extensions import db
from app.models import Ausencia, Medico
from app.servicos import confirmar_escala

SENHA_DEMO = "123456"  # senha de demonstração (anterior à regra de 8 caracteres)

# (nome, UF do CRM, número do CRM, especialidade)
MEDICOS = [
    ("Dra. Ana Souza", "BA", "10001", "Clínica geral"),
    ("Dr. Bruno Lima", "BA", "10002", "Emergência"),
    ("Dra. Carla Mendes", "BA", "10003", "Pediatria"),
    ("Dr. Diego Rocha", "SP", "20004", "Clínica geral"),
    ("Dra. Elisa Tavares", "SP", "20005", "Cardiologia"),
    ("Dr. Felipe Nunes", "SP", "20006", "Emergência"),
    ("Dra. Gabriela Prado", "SP", "20007", "Pediatria"),
    ("Dr. Henrique Alves", "RJ", "30008", "Ortopedia"),
    ("Dra. Isabela Moraes", "RJ", "30009", "Clínica geral"),
    ("Dr. João Pereira", "RJ", "30010", "Emergência"),
    ("Dra. Laura Gomes", "MG", "40011", "Cardiologia"),
    ("Dr. Marcelo Dias", "MG", "40012", "Ortopedia"),
    ("Dra. Mariana Ribeiro", "MG", "40013", "Clínica geral"),
    ("Dr. Nicolas Freitas", "PR", "50014", "Emergência"),
    ("Dra. Olívia Castro", "PR", "50015", "Cardiologia"),
    ("Dr. Paulo Vieira", "PR", "50016", "Ortopedia"),
]


def popular_banco():
    """Cria médicos e ausências de exemplo e gera a escala do mês atual."""
    hash_demo = generate_password_hash(SENHA_DEMO)  # calculado uma vez para todos
    medicos = [
        Medico(nome=nome, crm=f"CRM/{uf} {numero}", especialidade=especialidade,
               senha_hash=hash_demo, ativo=True)
        for nome, uf, numero, especialidade in MEDICOS
    ]
    db.session.add_all(medicos)
    db.session.flush()

    por_nome = {m.nome: m for m in medicos}
    db.session.add_all([
        Ausencia(medico=por_nome["Dr. Henrique Alves"], tipo="afastamento",
                 inicio=date(2026, 12, 20), fim=date(2026, 12, 22)),
        Ausencia(medico=por_nome["Dra. Carla Mendes"], tipo="ferias",
                 inicio=date(2027, 1, 5), fim=date(2027, 1, 19)),
    ])
    db.session.commit()

    hoje = date.today()
    gerar_escala(hoje.year, hoje.month)
    confirmar_escala(hoje.year, hoje.month)
