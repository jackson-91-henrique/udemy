# Referência da API JSON

Base: `/api`. Todas as respostas são JSON.

## Quem pode fazer o quê

- **Leitura pública:** listas públicas e modelos prontos não exigem login.
- **Listas privadas:** só a pessoa dona enxerga. Para as outras, a API responde `404`, como se a lista não existisse.
- **Escrita:** criar, copiar, alterar e excluir exigem login. Sem login, respondem `401`.
- **Dona da lista:** só quem criou a lista altera tarefas e a publicação. Outra pessoa recebe `404`.
- **Proteção CSRF:** `POST`, `PATCH` e `DELETE` exigem o cabeçalho `X-CSRFToken`. O valor vem da meta tag `csrf-token` das páginas HTML. Se faltar ou tiver expirado, a resposta é `400` com a mensagem "Sua sessão expirou".

## Formato de uma lista

```json
{
  "id": 4,
  "nome": "Roteiro de Lisboa",
  "publica": true,
  "minha": false,
  "autor": "Ana",
  "tarefas": [
    { "id": 7, "texto": "Visitar Belém", "concluida": false }
  ]
}
```

| Campo     | Significado                                                       |
| --------- | ----------------------------------------------------------------- |
| `id`      | Número que identifica a lista                                     |
| `nome`    | Nome da lista, com até 100 caracteres                             |
| `publica` | `true` se a lista aparece em Listas prontas para todas as pessoas |
| `minha`   | `true` se a lista pertence à pessoa logada                        |
| `autor`   | Primeiro nome da dona da lista                                    |
| `tarefas` | Lista de tarefas, cada uma com `id`, `texto` e `concluida`        |

## Endpoints

| Método | Caminho                            | Quem pode                                       | Descrição                                                                            |
| ------ | ---------------------------------- | ----------------------------------------------- | ------------------------------------------------------------------------------------ |
| GET    | /api/sessao                        | Qualquer pessoa                                 | Informa se há alguém logado e quem é                                                 |
| GET    | /api/modelos                       | Qualquer pessoa                                 | Lista os modelos prontos                                                             |
| GET    | /api/listas/publicas               | Qualquer pessoa                                 | Listas públicas de todas as pessoas                                                  |
| GET    | /api/listas                        | Com login                                       | Listas da pessoa logada, públicas e privadas                                         |
| GET    | /api/listas/{id}                   | Dona, ou qualquer pessoa se a lista for pública | Detalha uma lista                                                                    |
| POST   | /api/listas                        | Com login                                       | Cria uma lista vazia ou a partir de um modelo. `publica` é opcional (padrão `false`) |
| PATCH  | /api/listas/{id}                   | Dona                                            | Torna a lista pública (`true`) ou privada (`false`)                                  |
| POST   | /api/listas/{id}/copiar            | Com login, para listas públicas ou próprias     | Copia a lista para a conta, com tarefas pendentes                                    |
| DELETE | /api/listas/{id}                   | Dona                                            | Exclui a lista e suas tarefas                                                        |
| POST   | /api/listas/{id}/tarefas           | Dona                                            | Adiciona uma tarefa                                                                  |
| POST   | /api/listas/{id}/limpar-concluidas | Dona                                            | Remove as tarefas concluídas                                                         |
| POST   | /api/listas/importar               | Com login                                       | Salva na conta as listas guardadas no navegador, como privadas                       |
| PATCH  | /api/tarefas/{id}                  | Dona                                            | Altera `concluida` (verdadeiro ou falso) ou `texto`                                  |
| DELETE | /api/tarefas/{id}                  | Dona                                            | Exclui uma tarefa                                                                    |

## Exemplos

### Listas públicas (sem login)

```text
GET /api/listas/publicas
```

Resposta `200`: uma lista de objetos. Para quem não é a dona, `minha` vem como `false`.

### Criar lista pública a partir de um modelo

```text
POST /api/listas
{ "modelo": "compras", "publica": true }
```

Resposta `201`: a lista criada, com `"publica": true` e `"minha": true`.

### Tornar pública ou tirar de público

```text
PATCH /api/listas/3
{ "publica": false }
```

### Copiar a lista de outra pessoa

```text
POST /api/listas/4/copiar
{ "publica": false }
```

Resposta `201`: nova lista da pessoa logada, com todas as tarefas pendentes. A lista original não muda.

### Marcar uma tarefa

```text
PATCH /api/tarefas/7
{ "concluida": true }
```

### Importar listas guardadas no navegador

```text
POST /api/listas/importar
{
  "listas": [
    { "nome": "Mercado", "tarefas": [{ "texto": "Leite", "concluida": true }] }
  ]
}
```

Resposta `201`: as listas salvas na conta, todas privadas.

## Respostas

| Código | Quando acontece                                                      |
| ------ | -------------------------------------------------------------------- |
| 200    | Consulta feita com sucesso                                           |
| 201    | Recurso criado (lista, cópia, tarefa ou importação)                  |
| 204    | Recurso excluído (a resposta não tem conteúdo)                       |
| 400    | Dados inválidos, ou token CSRF ausente ou expirado                   |
| 401    | A operação exige login                                               |
| 404    | A lista ou tarefa não existe, é privada de outra pessoa ou não é sua |

## Limites

| Campo                       | Limite         |
| --------------------------- | -------------- |
| Nome da lista               | 100 caracteres |
| Texto da tarefa             | 200 caracteres |
| Listas por importação       | 50             |
| Tarefas por lista importada | 200            |

Espaços repetidos são normalizados. Textos vazios são recusados com `400`.
