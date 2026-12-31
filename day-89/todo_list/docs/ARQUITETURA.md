# Arquitetura do Todo List

## Visão geral

O projeto segue o padrão *application factory*. A função `create_app()`, em `app/__init__.py`, monta a aplicação: carrega a configuração, inicia as extensões, registra os blueprints, atualiza o banco, registra os comandos de terminal e configura os erros e os cabeçalhos de segurança.

```text
navegador ──► Flask ──► blueprint web ──► templates/ (HTML)
                  └──► blueprint api ──► JSON
                              │
                    servicos.py (consultas com regras de acesso)
                              │
                       models.py ──► SQLite (instance/todo.db)
```

## Onde cada lista fica salva

| Tipo de lista         | Quem vê                                      | Onde fica                                                           | Como conferir                                          |
| --------------------- | -------------------------------------------- | ------------------------------------------------------------------- | ------------------------------------------------------ |
| Visitante (sem conta) | Só esta pessoa, neste navegador              | Armazenamento local do navegador, chave `todolist.listas.convidado` | No Chrome ou Edge: F12, aba Application, Local Storage |
| Conta, privada        | Só a dona                                    | Tabela `listas` com `publica = 0`, no arquivo `instance/todo.db`    | `flask --app run listas`, ou um visualizador de SQLite |
| Conta, pública        | Todas as pessoas (só leitura para as outras) | Mesma tabela, com `publica = 1`                                     | Igual à privada                                        |
| Modelos prontos       | Todas                                        | Código Python, em `app/listas_prontas.py`                           | Abrir o arquivo                                        |

## Modelo de dados

| Tabela   | Colunas principais                     | Observação                                |
| -------- | -------------------------------------- | ----------------------------------------- |
| usuarios | id, nome, email, senha_hash, criado_em | A senha nunca é guardada em texto puro    |
| listas   | id, nome, usuario_id, publica          | `publica` vale 0 (privada) ou 1 (pública) |
| tarefas  | id, texto, concluida, lista_id         | Excluir a lista exclui as tarefas dela    |

## Regras de acesso

| Ação                                 | Visitante             | Dona da lista | Outra pessoa logada |
| ------------------------------------ | --------------------- | ------------- | ------------------- |
| Ver lista pública                    | Sim                   | Sim           | Sim                 |
| Ver lista privada                    | Não                   | Sim           | Não                 |
| Copiar lista de outra pessoa         | Sim, para o navegador | Não se aplica | Sim, para a conta   |
| Tornar pública ou privada            | Não                   | Sim           | Não                 |
| Adicionar, marcar ou excluir tarefas | Não                   | Sim           | Não                 |
| Excluir a lista                      | Não                   | Sim           | Não                 |

## Fluxo de publicação

- Com login, ao criar uma lista (ou um modelo, ou uma cópia), o sistema pergunta se ela fica pública. Se a pessoa cancelar, nada é criado.
- No topo de cada lista da pessoa aparece o botão "Tornar pública" ou "Tirar de público".
- Uma lista pública aparece em duas partes da página: em "Suas listas", para a dona, e em "Listas prontas", para todas as pessoas, inclusive quem não tem conta.
- Visitantes não publicam listas, porque não têm conta.

## Camadas

| Camada       | Arquivos             | Responsabilidade                                               |
| ------------ | -------------------- | -------------------------------------------------------------- |
| Configuração | app/config.py        | Chaves, caminho do banco e opções por ambiente                 |
| Extensões    | app/extensions.py    | Banco (db), base das tabelas (Base), login e proteção CSRF     |
| Modelos      | app/models.py        | Tabelas, senha com hash e conversão para dicionário            |
| Serviços     | app/servicos.py      | Consultas com regras de acesso (dona, pública, privada)        |
| Migração     | app/migracoes.py     | Adiciona colunas novas em bancos antigos, sem apagar dados     |
| Comandos     | app/cli.py           | Comando `flask --app run listas`, para ver o banco no terminal |
| Páginas      | app/web/             | Rotas HTML, formulários e redirecionamentos                    |
| API          | app/api/             | Rotas JSON com validação e códigos HTTP                        |
| Apresentação | templates/ e static/ | Layout, estilos e interação no navegador                       |

## Atualização do banco

`db.create_all()` cria as tabelas que não existem, mas não altera tabelas antigas. Por isso, `app/migracoes.py` adiciona a coluna `publica` a bancos criados antes desta versão. As listas existentes são mantidas e ficam privadas, até a dona decidir publicá-las. A atualização pode rodar várias vezes: se a coluna já existir, nada acontece.

## Segurança

- Senhas guardadas com hash (`werkzeug.security`). A senha em texto puro nunca é salva.
- Proteção CSRF em todos os formulários e chamadas de escrita.
- Toda consulta de lista ou tarefa confere quem está pedindo. Recurso de outra pessoa que não é público responde `404`.
- Cabeçalhos `Content-Security-Policy`, `X-Content-Type-Options`, `X-Frame-Options` e `Referrer-Policy`.
- Cookies de sessão com `HttpOnly` e `SameSite=Lax`. Em produção, também `Secure`.
- O JavaScript escapa todo texto do usuário antes de montar o HTML.

## Testes

Os testes ficam em `tests/`. Eles usam um banco SQLite em memória, e a migração usa um arquivo temporário.

- `test_paginas.py`: páginas, erros, cabeçalhos e tipos MIME
- `test_auth.py`: cadastro, entrada, saída e validações
- `test_api.py`: listas e tarefas, importação, limites e isolamento entre contas
- `test_listas_publicas.py`: listas públicas e privadas, publicar, copiar e página de listas
- `test_migracoes.py`: atualização de banco antigo sem perda de dados
- `test_cli.py`: comando de terminal das listas

Execute com `python -m pytest` na raiz do projeto.

## Próximos passos sugeridos

- Edição do nome das listas pela interface (a API já aceita `texto` nas tarefas)
- Paginação da lista de listas públicas, quando houver muitas
- Migrações versionadas com Flask-Migrate, caso o modelo de dados mude com frequência
