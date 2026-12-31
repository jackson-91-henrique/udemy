def formatar_numero(valor, casas=0):
    """Número no padrão brasileiro: 4324 -> '4.324' e 89.7 (casas=1) -> '89,7'."""
    if valor is None:
        return "—"
    texto = f"{valor:,.{casas}f}"
    return texto.replace(",", "_").replace(".", ",").replace("_", ".")


def formatar_percentual(valor, casas=1):
    if valor is None:
        return "—"
    return f"{formatar_numero(valor, casas)}%"


def formatar_data(valor):
    """Data no padrão brasileiro: 07/08/2020."""
    if valor is None:
        return "—"
    return f"{valor.day:02d}/{valor.month:02d}/{valor.year}"


def formatar_milhoes(valor, casas=1):
    if valor is None:
        return "—"
    return f"US$ {formatar_numero(valor, casas)} mi"


def formatar_kg(valor):
    if valor is None:
        return "—"
    if valor >= 1000:
        return f"{formatar_numero(valor / 1000, 1)} t"
    return f"{formatar_numero(valor)} kg"


def formatar_metros(valor):
    if valor is None:
        return "—"
    return f"{formatar_numero(valor, 1)} m"
