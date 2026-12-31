"""Informações para quem tem diabetes: porção, carboidratos e classificação dos nutrientes.

Os limites de classificação são os da rotulagem brasileira (ANVISA, RDC 429/2020), para
alimentos sólidos, por 100 g. Servem de referência para ler o rótulo. Não são uma regra de dieta,
e a orientação individual é da equipe de saúde.
"""
import math

from app.utils import formatar_numero

PORCAO_PADRAO = 100.0
PORCAO_MINIMA = 1.0
PORCAO_MAXIMA = 1000.0

# Gramas de carboidrato que valem 1 "porção de carboidrato" na contagem.
# É uma convenção usada em materiais de educação em diabetes. Confirme com seu nutricionista.
CARBOIDRATO_POR_PORCAO_G = 10

# Sódio (mg) = sal (g) x 400, porque o sal tem cerca de 40% de sódio
MG_SODIO_POR_G_SAL = 400

# Nutrientes que aparecem destacados na tabela para diabetes
CHAVES_DESTAQUE = ("carbohydrates_100g", "sugars_100g", "fiber_100g", "salt_100g", "saturated-fat_100g")

AVISO_SAUDE = (
    "Estas informações ajudam a organizar a alimentação, mas não substituem a orientação de médico, "
    "nutricionista ou equipe de saúde. Não use estes números para decidir doses de insulina ou de outros "
    "remédios sem orientação profissional."
)


def _faixa(valor, baixo_ate, alto_a_partir):
    """Classifica como baixo, médio ou alto. Sem valor, não há classificação."""
    if valor is None:
        return None, None
    if valor <= baixo_ate:
        return "baixo", "Baixo"
    if valor >= alto_a_partir:
        return "alto", "Alto"
    return "medio", "Médio"


def classificar_acucar(valor):
    """Açúcar total: baixo até 5 g por 100 g; alto a partir de 15 g."""
    return _faixa(valor, baixo_ate=5, alto_a_partir=15)


def classificar_gordura_saturada(valor):
    """Gordura saturada: baixa até 1,5 g por 100 g; alta a partir de 6 g."""
    return _faixa(valor, baixo_ate=1.5, alto_a_partir=6)


def classificar_sal(valor):
    """Sal: baixo até 0,3 g (120 mg de sódio); alto a partir de 1,5 g (600 mg de sódio)."""
    return _faixa(valor, baixo_ate=0.3, alto_a_partir=1.5)


def classificar_fibra(valor):
    """Fibras são algo bom: 'fonte' a partir de 3 g por 100 g; 'rico' a partir de 6 g."""
    if valor is None:
        return None, None
    if valor >= 6:
        return "bom", "Rico em fibras"
    if valor >= 3:
        return "bom", "Fonte de fibras"
    return "neutro", "Pouca fibra"


CLASSIFICADORES = {
    "sugars_100g": classificar_acucar,
    "saturated-fat_100g": classificar_gordura_saturada,
    "salt_100g": classificar_sal,
    "fiber_100g": classificar_fibra,
}


def _sem_classificacao(_valor):
    return None, None


def limitar_porcao(valor):
    """Transforma o valor digitado em gramas entre 1 e 1000. Valor inválido vira a porção padrão (100 g)."""
    try:
        numero = float(str(valor).strip().replace(",", "."))
    except (TypeError, ValueError):
        return PORCAO_PADRAO
    if not math.isfinite(numero):
        return PORCAO_PADRAO
    return round(min(max(numero, PORCAO_MINIMA), PORCAO_MAXIMA), 1)


def texto_porcao(porcao):
    """Ex.: 100.0 -> '100 g'; 12.5 -> '12,5 g'."""
    casas = 0 if float(porcao).is_integer() else 1
    return formatar_numero(porcao, casas, "g")


def _valor(produto, chave):
    for item in produto["nutrientes"]:
        if item["chave"] == chave:
            return item["valor"]
    return None


def tabela_para_diabetes(produto, porcao=PORCAO_PADRAO):
    """Linhas da tabela: valor por 100 g, valor na porção, classificação e destaque."""
    porcao = limitar_porcao(porcao)
    linhas = []
    for item in produto["nutrientes"]:
        valor = item["valor"]
        classe, classificacao = CLASSIFICADORES.get(item["chave"], _sem_classificacao)(valor)
        na_porcao = None if valor is None else valor * porcao / 100
        linhas.append({
            "rotulo": item["rotulo"],
            "chave": item["chave"],
            "por_100": item["texto"],
            "na_porcao": formatar_numero(na_porcao, item["casas"], item["unidade"]),
            "classe": classe,
            "classificacao": classificacao or "",
            "destaque": item["chave"] in CHAVES_DESTAQUE,
        })
    return linhas


def resumo_carboidratos(produto, porcao=PORCAO_PADRAO):
    """Carboidratos da porção e quantas porções de carboidrato ela equivale. None se o produto não informa."""
    porcao = limitar_porcao(porcao)
    valor = _valor(produto, "carbohydrates_100g")
    if valor is None:
        return None
    gramas = valor * porcao / 100
    return {
        "na_porcao": formatar_numero(gramas, 1, "g"),
        "porcoes": formatar_numero(gramas / CARBOIDRATO_POR_PORCAO_G, 1),
        "por_porcao": CARBOIDRATO_POR_PORCAO_G,
    }
