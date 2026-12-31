"""Constantes de negócio da escala."""

# Regra 1: descanso mínimo antes e depois de cada plantão.
DIAS_DESCANSO = 2
# Regra 2: se algum médico da troca trabalhou nos últimos 3 dias, exige senha dos dois.
DIAS_ALERTA_TROCA = 3
# Quantos plantões de cada tipo são necessários por dia.
DEMANDA_POR_DIA = {"normal": 1, "longo": 1, "noturno": 1}

TURNOS = {
    "normal": {"nome": "Normal", "inicio": "08:00", "fim": "16:00", "horas": 8},
    "longo": {"nome": "Longo", "inicio": "07:00", "fim": "19:00", "horas": 12},
    "noturno": {"nome": "Noturno", "inicio": "19:00", "fim": "07:00", "horas": 12},
}
ORDEM_TURNOS = ["normal", "longo", "noturno"]
NOMES_AUSENCIA = {"ferias": "Férias", "afastamento": "Afastamento", "folga": "Folga"}
MESES = [
    "Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho",
    "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro",
]
DIAS_SEMANA = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"]

# ---- Cadastro de médicos ----
ESPECIALIDADE_PADRAO = "Clínica geral"
ESPECIALIDADES = ["Clínica geral", "Emergência", "Pediatria", "Cardiologia", "Ortopedia"]
SENHA_MIN = 8
SENHA_MAX = 64
UFS = [
    "AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", "MT", "MS", "MG", "PA",
    "PB", "PR", "PE", "PI", "RJ", "RN", "RS", "RO", "RR", "SC", "SP", "SE", "TO",
]
