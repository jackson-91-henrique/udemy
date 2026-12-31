"""Modelos prontos de listas. Cada modelo cria uma lista já preenchida."""

MODELOS_PRONTOS = [
    {
        "id": "compras",
        "nome": "Lista de compras",
        "descricao": "Itens básicos para a feira ou o supermercado da semana.",
        "tarefas": [
            "Arroz", "Feijão", "Azeite", "Café", "Pão integral", "Leite",
            "Frutas da estação", "Legumes e verduras", "Produtos de limpeza",
        ],
    },
    {
        "id": "rotina",
        "nome": "Rotina diária",
        "descricao": "Hábitos simples para começar e terminar bem o dia.",
        "tarefas": [
            "Beber um copo de água ao acordar",
            "Fazer 20 minutos de exercício",
            "Revisar a agenda do dia",
            "Ler por 15 minutos",
            "Organizar a mesa de trabalho",
            "Revisar o dia antes de dormir",
        ],
    },
    {
        "id": "estudos",
        "nome": "Plano de estudos",
        "descricao": "Organize sessões de estudo, exercícios e revisões.",
        "tarefas": [
            "Definir o objetivo da semana",
            "Estudar o conteúdo principal",
            "Fazer exercícios práticos",
            "Revisar as anotações",
            "Resumir o que foi aprendido",
            "Fazer um simulado ou projeto",
        ],
    },
    {
        "id": "viagem",
        "nome": "Planejamento de viagem",
        "descricao": "Documentos, reservas e malas sem esquecimentos.",
        "tarefas": [
            "Conferir a validade dos documentos",
            "Reservar a hospedagem",
            "Comprar as passagens",
            "Definir o roteiro",
            "Montar a lista da bagagem",
            "Avisar familiares ou vizinhos",
            "Carregar celular e carregadores",
        ],
    },
    {
        "id": "mudanca",
        "nome": "Mudança de casa",
        "descricao": "Um passo a passo para a mudança sem sustos.",
        "tarefas": [
            "Pesquisar empresas de mudança",
            "Separar o que será doado",
            "Comprar caixas e fita adesiva",
            "Atualizar o endereço em bancos e órgãos",
            "Limpar o imóvel antigo",
            "Conferir chaves e vistoria",
        ],
    },
    {
        "id": "trabalho",
        "nome": "Projeto de trabalho",
        "descricao": "Acompanhe entregas e marcos de um projeto.",
        "tarefas": [
            "Definir escopo e objetivos",
            "Levantar requisitos com a equipe",
            "Criar o cronograma",
            "Desenvolver a primeira versão",
            "Revisar e testar",
            "Apresentar os resultados",
        ],
    },
]


def obter_modelo(modelo_id):
    """Devolve o modelo com o id informado ou None."""
    return next((modelo for modelo in MODELOS_PRONTOS if modelo["id"] == modelo_id), None)
