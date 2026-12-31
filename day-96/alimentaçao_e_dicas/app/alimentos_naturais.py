"""Lista de alimentos in natura (frutas, legumes, grãos...) com nome em português.

Cada item tem:
- consulta: nome em inglês usado na base USDA FoodData Central;
- termos: as formas como o visitante pode escrever o nome (a busca ignora acento e maiúsculas);
- foto_busca: termo em inglês usado para encontrar uma foto livre (Wikimedia Commons);
- emoji: ilustração de reserva, usada quando não há foto.
"""
import re

from app.utils import normalizar_texto, slugify

CATEGORIAS = ("Frutas", "Legumes e verduras", "Grãos, leguminosas e castanhas", "Proteínas e laticínios")

# Complemento para a busca de foto, para a Wikimedia Commons achar a imagem certa
SUFIXO_FOTO = {
    "Frutas": "fruit",
    "Legumes e verduras": "vegetable",
    "Grãos, leguminosas e castanhas": "food",
    "Proteínas e laticínios": "food",
}


def _item(nome, categoria, consulta, termos, emoji, foto):
    return {
        "nome": nome,
        "slug": slugify(nome),
        "categoria": categoria,
        "consulta": consulta,
        "termos": termos,
        "emoji": emoji,
        "foto_busca": f"{foto} {SUFIXO_FOTO[categoria]}",
    }


FRUTAS = "Frutas"
LEGUMES = "Legumes e verduras"
GRAOS = "Grãos, leguminosas e castanhas"
PROTEINAS = "Proteínas e laticínios"

ALIMENTOS_NATURAIS = (
    # Frutas
    _item("Banana", FRUTAS, "banana raw", ("banana", "bananas"), "🍌", "banana"),
    _item("Maçã", FRUTAS, "apple raw", ("maçã", "maca", "maçãs", "macas"), "🍎", "apple"),
    _item("Laranja", FRUTAS, "orange raw", ("laranja", "laranjas"), "🍊", "orange"),
    _item("Tangerina", FRUTAS, "tangerines raw", ("tangerina", "tangerinas", "mexerica", "mexericas", "bergamota"), "🍊", "tangerine"),
    _item("Limão-siciliano", FRUTAS, "lemon raw",
          ("limão", "limao", "limão siciliano", "limao siciliano", "limões", "limoes"), "🍋", "lemon"),
    _item("Limão-taiti", FRUTAS, "lime raw",
          ("limão taiti", "limao taiti", "limão tahiti", "limao tahiti", "limão verde", "limao verde", "lima"), "🍋", "lime"),
    _item("Abacaxi", FRUTAS, "pineapple raw", ("abacaxi", "abacaxis"), "🍍", "pineapple"),
    _item("Manga", FRUTAS, "mango raw", ("manga", "mangas"), "🥭", "mango"),
    _item("Mamão", FRUTAS, "papaya raw", ("mamão", "mamao", "mamões"), "🍈", "papaya"),
    _item("Melancia", FRUTAS, "watermelon raw", ("melancia", "melancias"), "🍉", "watermelon"),
    _item("Melão", FRUTAS, "cantaloupe raw", ("melão", "melao", "melões"), "🍈", "cantaloupe"),
    _item("Uva", FRUTAS, "grapes raw", ("uva", "uvas"), "🍇", "grapes"),
    _item("Morango", FRUTAS, "strawberries raw", ("morango", "morangos"), "🍓", "strawberry"),
    _item("Cereja", FRUTAS, "cherries sweet raw", ("cereja", "cerejas"), "🍒", "cherry"),
    _item("Amora", FRUTAS, "blackberries raw", ("amora", "amoras"), "🫐", "blackberry"),
    _item("Framboesa", FRUTAS, "raspberries raw", ("framboesa", "framboesas"), "🍓", "raspberry"),
    _item("Mirtilo", FRUTAS, "blueberries raw", ("mirtilo", "mirtilos", "blueberry"), "🫐", "blueberry"),
    _item("Açaí", FRUTAS, "acai berries raw", ("açaí", "acai"), "🫐", "acai berry"),
    _item("Jabuticaba", FRUTAS, "jaboticaba raw", ("jabuticaba", "jabuticabas"), "🫐", "jaboticaba"),
    _item("Acerola", FRUTAS, "acerola raw", ("acerola", "acerolas"), "🍒", "acerola"),
    _item("Pitanga", FRUTAS, "surinam cherry raw", ("pitanga", "pitangas"), "🍒", "surinam cherry"),
    _item("Goiaba", FRUTAS, "guavas raw", ("goiaba", "goiabas"), "🍐", "guava"),
    _item("Maracujá", FRUTAS, "passionfruit raw", ("maracujá", "maracuja", "maracujás"), "🍈", "passion fruit"),
    _item("Caju", FRUTAS, "cashew apple raw", ("caju", "cajus"), "🍎", "cashew apple"),
    _item("Caju-cajá", FRUTAS, "hog plum raw", ("cajá", "caja", "cajás"), "🍑", "hog plum"),
    _item("Graviola", FRUTAS, "soursop raw", ("graviola", "graviolas"), "🍈", "soursop"),
    _item("Jaca", FRUTAS, "jackfruit raw", ("jaca", "jacas"), "🍈", "jackfruit"),
    _item("Carambola", FRUTAS, "starfruit raw", ("carambola", "carambolas"), "⭐", "starfruit"),
    _item("Abacate", FRUTAS, "avocado raw", ("abacate", "abacates"), "🥑", "avocado"),
    _item("Coco", FRUTAS, "coconut meat raw", ("coco",), "🥥", "coconut"),
    _item("Kiwi", FRUTAS, "kiwifruit raw", ("kiwi", "kiwis"), "🥝", "kiwi fruit"),
    _item("Pera", FRUTAS, "pears raw", ("pera", "peras"), "🍐", "pear"),
    _item("Pêssego", FRUTAS, "peaches raw", ("pêssego", "pessego", "pêssegos"), "🍑", "peach"),
    _item("Ameixa", FRUTAS, "plums raw", ("ameixa", "ameixas"), "🍑", "plum"),
    _item("Damasco", FRUTAS, "apricots raw", ("damasco", "damascos", "albricoque"), "🍑", "apricot"),
    _item("Caqui", FRUTAS, "persimmons japanese raw", ("caqui", "caquis"), "🍊", "persimmon"),
    _item("Romã", FRUTAS, "pomegranates raw", ("romã", "romãs", "roma"), "🍎", "pomegranate"),
    _item("Figo", FRUTAS, "figs raw", ("figo", "figos"), "🍐", "fig"),

    # Legumes e verduras
    _item("Tomate", LEGUMES, "tomatoes red ripe raw", ("tomate", "tomates"), "🍅", "tomato"),
    _item("Cenoura", LEGUMES, "carrots raw", ("cenoura", "cenouras"), "🥕", "carrot"),
    _item("Batata-doce", LEGUMES, "sweet potato raw", ("batata doce", "batata-doce"), "🍠", "sweet potato"),
    _item("Batata-inglesa", LEGUMES, "potatoes raw", ("batata", "batata inglesa", "batata-inglesa"), "🥔", "potato"),
    _item("Mandioca", LEGUMES, "cassava raw", ("mandioca", "macaxeira", "aipim"), "🥔", "cassava"),
    _item("Inhame", LEGUMES, "yam raw", ("inhame", "inhames"), "🍠", "yam"),
    _item("Abobrinha", LEGUMES, "squash summer zucchini raw", ("abobrinha", "abobrinhas", "zucchini"), "🥒", "zucchini"),
    _item("Abóbora", LEGUMES, "pumpkin raw", ("abóbora", "abobora"), "🎃", "pumpkin"),
    _item("Chuchu", LEGUMES, "chayote raw", ("chuchu", "chuchus"), "🥒", "chayote"),
    _item("Pepino", LEGUMES, "cucumber raw", ("pepino", "pepinos"), "🥒", "cucumber"),
    _item("Pimentão", LEGUMES, "peppers sweet green raw", ("pimentão", "pimentao", "pimentões"), "🫑", "bell pepper"),
    _item("Berinjela", LEGUMES, "eggplant raw", ("berinjela", "berinjelas"), "🍆", "eggplant"),
    _item("Quiabo", LEGUMES, "okra raw", ("quiabo", "quiabos"), "🌿", "okra"),
    _item("Vagem", LEGUMES, "green beans raw", ("vagem", "vagens"), "🌿", "green beans"),
    _item("Brócolis", LEGUMES, "broccoli raw", ("brócolis", "brocolis", "brócoli", "brocoli"), "🥦", "broccoli"),
    _item("Couve-flor", LEGUMES, "cauliflower raw", ("couve-flor", "couve flor", "couveflor"), "🥦", "cauliflower"),
    _item("Couve", LEGUMES, "collards raw", ("couve",), "🥬", "collard greens"),
    _item("Repolho", LEGUMES, "cabbage raw", ("repolho", "repolhos"), "🥬", "cabbage"),
    _item("Alface", LEGUMES, "lettuce raw", ("alface",), "🥬", "lettuce"),
    _item("Rúcula", LEGUMES, "arugula raw", ("rúcula", "rucula"), "🥬", "arugula"),
    _item("Espinafre", LEGUMES, "spinach raw", ("espinafre",), "🥬", "spinach"),
    _item("Beterraba", LEGUMES, "beets raw", ("beterraba", "beterrabas"), "🥕", "beetroot"),
    _item("Cebola", LEGUMES, "onions raw", ("cebola", "cebolas"), "🧅", "onion"),
    _item("Alho", LEGUMES, "garlic raw", ("alho",), "🧄", "garlic"),
    _item("Gengibre", LEGUMES, "ginger root raw", ("gengibre",), "🌿", "ginger"),
    _item("Salsa", LEGUMES, "parsley raw", ("salsa", "salsinha"), "🌿", "parsley"),
    _item("Milho-verde", LEGUMES, "sweet corn raw", ("milho verde", "milho", "espiga"), "🌽", "corn"),

    # Grãos, leguminosas e castanhas
    _item("Feijão-preto", GRAOS, "beans black mature seeds raw",
          ("feijão preto", "feijao preto", "feijão", "feijao"), "🥣", "black beans"),
    _item("Lentilha", GRAOS, "lentils raw", ("lentilha", "lentilhas"), "🥣", "lentils"),
    _item("Grão-de-bico", GRAOS, "chickpeas raw", ("grão de bico", "grao de bico", "grão-de-bico"), "🥣", "chickpeas"),
    _item("Ervilha", GRAOS, "peas green raw", ("ervilha", "ervilhas"), "🌱", "green peas"),
    _item("Soja", GRAOS, "soybeans mature seeds raw", ("soja", "grão de soja"), "🥣", "soybeans"),
    _item("Arroz-integral", GRAOS, "rice brown raw", ("arroz integral",), "🍚", "brown rice"),
    _item("Arroz-branco", GRAOS, "rice white raw", ("arroz branco", "arroz"), "🍚", "white rice"),
    _item("Aveia", GRAOS, "oats raw", ("aveia",), "🌾", "oats"),
    _item("Quinoa", GRAOS, "quinoa raw", ("quinoa", "quinua"), "🌾", "quinoa"),
    _item("Amendoim", GRAOS, "peanuts raw", ("amendoim", "amendoins"), "🥜", "peanut"),
    _item("Castanha-do-pará", GRAOS, "brazil nuts raw",
          ("castanha do pará", "castanha do para", "castanha-do-pará"), "🌰", "brazil nut"),
    _item("Castanha-de-caju", GRAOS, "cashew nuts raw",
          ("castanha de caju", "castanha-de-caju", "castanha caju"), "🌰", "cashew nut"),
    _item("Amêndoa", GRAOS, "almonds raw", ("amêndoa", "amendoa", "amêndoas"), "🌰", "almond"),
    _item("Noz", GRAOS, "walnuts raw", ("noz", "nozes"), "🌰", "walnut"),

    # Proteínas e laticínios
    _item("Ovo", PROTEINAS, "egg whole raw", ("ovo", "ovos"), "🥚", "egg"),
    _item("Frango (peito)", PROTEINAS, "chicken breast raw", ("frango", "peito de frango"), "🍗", "chicken breast"),
    _item("Salmão", PROTEINAS, "salmon raw", ("salmão", "salmao"), "🐟", "salmon"),
    _item("Leite integral", PROTEINAS, "milk whole", ("leite", "leite integral"), "🥛", "milk"),
    _item("Iogurte natural", PROTEINAS, "yogurt plain whole", ("iogurte natural", "iogurte", "iogurte integral"), "🥛", "yogurt"),
)

# Índice já normalizado (sem acento, minúsculas), montado uma vez ao importar o módulo
_INDICE = tuple(
    (normalizar_texto(termo), alimento)
    for alimento in ALIMENTOS_NATURAIS
    for termo in alimento["termos"]
)

_POR_SLUG = {alimento["slug"]: alimento for alimento in ALIMENTOS_NATURAIS}


def encontrar_alimento_natural(termo):
    """Devolve o alimento da lista que combina com o termo pesquisado, ou None.

    Procura o nome inteiro das palavras (não pedaços de palavra). Havendo mais de uma
    possibilidade, vale o nome mais longo. Ex.: 'limão taiti' acha o limão-taiti, não o siciliano.
    """
    texto = normalizar_texto(termo)
    if not texto:
        return None

    melhor = None
    tamanho_melhor = 0
    for termo_normalizado, alimento in _INDICE:
        if len(termo_normalizado) > tamanho_melhor and re.search(rf"\b{re.escape(termo_normalizado)}\b", texto):
            melhor = alimento
            tamanho_melhor = len(termo_normalizado)
    return melhor


def alimento_por_slug(slug):
    """Devolve o alimento com esse identificador (ex.: 'banana'), ou None."""
    return _POR_SLUG.get(slug or "")


def alimentos_por_categoria():
    """Lista de (categoria, [alimentos]) na ordem de CATEGORIAS."""
    return [
        (categoria, [alimento for alimento in ALIMENTOS_NATURAIS if alimento["categoria"] == categoria])
        for categoria in CATEGORIAS
    ]
