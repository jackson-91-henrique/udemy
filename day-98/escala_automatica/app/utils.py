import calendar
from datetime import date

from app.erros import ServicoErro


def intervalo_do_mes(ano, mes):
    ultimo = calendar.monthrange(ano, mes)[1]
    return date(ano, mes, 1), date(ano, mes, ultimo)


def ler_ano_mes(dados):
    """Lê ano e mês de request.args ou de um JSON. Padrão: mês atual."""
    hoje = date.today()
    try:
        ano = int(dados.get("ano", hoje.year))
        mes = int(dados.get("mes", hoje.month))
    except (TypeError, ValueError):
        raise ServicoErro("Ano ou mês inválido.", codigo="PERIODO_INVALIDO", status=400)
    if not 1 <= mes <= 12 or not 2000 <= ano <= 2100:
        raise ServicoErro("Período fora do intervalo permitido.", codigo="PERIODO_INVALIDO", status=400)
    return ano, mes
