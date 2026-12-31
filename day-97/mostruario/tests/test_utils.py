from app.utils import format_brl, is_safe_next


def test_format_brl_formata_moeda_brasileira():
    assert format_brl(8990) == "R$ 89,90"
    assert format_brl(159900) == "R$ 1.599,00"
    assert format_brl(0) == "R$ 0,00"


def test_is_safe_next_aceita_somente_caminhos_internos():
    assert is_safe_next("/carrinho")
    assert not is_safe_next("https://site-externo.com")
    assert not is_safe_next("//site-externo.com")
    assert not is_safe_next("/\\site-externo.com")
    assert not is_safe_next(None)
