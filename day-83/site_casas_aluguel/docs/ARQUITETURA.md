# Arquitetura · Alugue Sua Casa

## Visão geral

O projeto é uma aplicação **Flask** organizada em camadas. Cada pasta tem uma responsabilidade clara:

```
site_casas_aluguel/
├── app/          → núcleo: configuração, banco, formulários e regras de negócio
├── web/          → páginas HTML (blueprints: main, auth, painel)
├── api/          → API JSON somente leitura
├── template/     → HTML (Jinja2): base, páginas, partials e macros
├── static/       → arquivos públicos
│   ├── css/      → estilos
│   ├── js/       → comportamentos opcionais
│   ├── img/      → logo, ilustrações e imagens do site
│   ├── fotos/    → fotos enviadas pelos usuários (casas e perfis)
│   └── favicon.* → ícone da aba
├── instance/     → dados locais que não vão para o código (banco SQLite)
├── tests/        → testes automatizados (pytest)
├── docs/         → documentação (esta pasta)
├── venv/         → ambiente virtual (criado pelo comando; não vai no zip)
├── run.py        → ponto de entrada do site
├── seed.py       → casas de exemplo para uma conta existente
├── gerenciar_usuarios.py → criar, listar, trocar senha e remover contas (terminal)
├── requirements.txt
└── pytest.ini
```

## Fluxo de uma requisição

1. O navegador pede uma página, por exemplo `/buscar?modo=valor`.
2. O **blueprint** correspondente (`web/main.py`) recebe a requisição.
3. Para dados, ele usa as **regras de negócio** de `app/services.py` (filtros, fotos, favoritos).
4. Os dados vêm do banco via **modelos** (`app/models.py`, SQLAlchemy).
5. O resultado é renderizado com o **template** (`template/buscar.html`), que inclui partials e macros.

## Responsabilidades por arquivo

| Arquivo | Papel |
|---|---|
| `app/__init__.py` | Fábrica `create_app()`: registra blueprints, filtros do Jinja, erros e cabeçalhos de segurança. |
| `app/config.py` | Configurações (caminhos, limites de upload, banco, sessão). |
| `app/extensions.py` | Instâncias de `db`, `login_manager` e `csrf`. |
| `app/models.py` | Tabelas: `Usuario`, `Casa`, `Foto`, `Favorito`. |
| `app/forms.py` | Formulários e validações (cadastro, login, casa, perfil). |
| `app/services.py` | Fotos (validar, redimensionar, apagar), busca, favoritos. |
| `app/utils.py` | Funções puras: formatar moeda e telefone, links de WhatsApp e mapa, conversões sim/não. |
| `web/main.py` | Início, busca, detalhe, favoritar, favoritos, como funciona. |
| `web/auth.py` | Cadastro, entrar e sair. |
| `web/painel.py` | Painel do anunciante: criar, editar, status, capa, remover, perfil. |
| `api/routes.py` | Endpoints JSON (`/api/casas`, `/api/casas/<id>`, `/api/bairros`). |

## Modelo de dados

```
usuarios 1 ──< casas 1 ──< fotos
   │               │
   └──< favoritos >┘
```

- **usuarios**: nome, e-mail (único), senha (hash), telefone opcional, foto de perfil opcional.
- **casas**: nome e/ou localização (pelo menos um), bairro, tipo, valor, telefone, características (quartos, banheiros, vagas, área), respostas sim/não, lote, status, visualizações.
- **fotos**: caminho do arquivo, ordem (a de ordem 0 é a capa).
- **favoritos**: relação usuário x casa, sem duplicar (restrição `UNIQUE`).

Respostas "sim/não" são colunas booleanas que aceitam `NULL`, que significa "não informado". Assim, a diferença entre "não" e "não sei" não se perde.

## Segurança

- **Senhas** guardadas com hash (`werkzeug.security`), nunca em texto puro.
- **CSRF**: todos os formulários enviam um token (Flask-WTF). Requisições sem token são recusadas com erro 400.
- **Autorização**: as rotas do painel exigem login (`@login_required`) e checam que o usuário é o dono da casa (`_casa_do_usuario`). Outros recebem 403.
- **Redirecionamentos**: só caminhos internos são aceitos (`url_segura`), evitando redirecionar para sites externos.
- **Uploads**: a extensão é validada, o arquivo é aberto com Pillow para confirmar que é imagem, há limite de tamanho e a imagem é regravada como JPEG (isso remove metadados como a localização da câmera).
- **Cabeçalhos HTTP**: `X-Content-Type-Options`, `X-Frame-Options` e `Referrer-Policy`.
- **SQL**: consultas via SQLAlchemy, sem concatenar texto do usuário. Buscas com `icontains(..., autoescape=True)`.
- **Produção**: defina a variável de ambiente `SECRET_KEY` com um valor longo e aleatório. Sem ela, o projeto usa uma chave de desenvolvimento, que não é segura.

## Decisões de projeto

- **Application factory**: facilita testes com configurações diferentes.
- **Blueprints**: cada parte do site tem seu arquivo, o que facilita manutenção.
- **Pasta `template/`** (singular, como pedido): o Flask foi configurado com `template_folder` apontando para ela.
- **Sem migrações**: o banco é criado com `db.create_all()` na primeira execução. Para evoluir o banco em produção, o próximo passo seria usar Flask-Migrate.
- **SQLite**: simples para estudo e desenvolvimento. Para produção, basta trocar `DATABASE_URL`.
- **Fotos no disco**: em produção, o ideal é um serviço de armazenamento (S3 ou similar).
