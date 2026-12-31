# API JSON · Alugue Sua Casa

A API é **somente leitura**, com um endpoint de autocompletar. Não precisa de login. Todas as respostas são JSON.

Base local: `http://127.0.0.1:5000/api`

## Endpoints

### `GET /api/health`
Verifica se o serviço está no ar.

```json
{ "status": "ok", "servico": "Alugue Sua Casa" }
```

### `GET /api/casas`
Lista as casas com filtros e paginação.

| Parâmetro | Tipo | Descrição |
|---|---|---|
| `bairro` | texto | Procura no bairro e na localização (sem diferenciar maiúsculas). |
| `preco_min` | inteiro | Valor mínimo do aluguel (R$). |
| `preco_max` | inteiro | Valor máximo do aluguel (R$). |
| `quartos` | inteiro | Mínimo de quartos. |
| `status` | `todas`, `disponivel`, `alugada` | Situação do anúncio. Padrão: `todas`. |
| `ordem` | `recentes`, `menor_preco`, `maior_preco` | Ordenação. Padrão: `recentes`. |
| `pagina` | inteiro | Página (começa em 1). |
| `por_pagina` | inteiro (1 a 50) | Itens por página. Padrão: 9. |

Exemplo de resposta (resumida):

```json
{
  "total": 6,
  "pagina": 1,
  "paginas": 1,
  "por_pagina": 9,
  "itens": [
    {
      "id": 1,
      "titulo": "Casa dos Girassóis",
      "bairro": "Jardim das Flores",
      "localizacao": "Rua das Acácias, 120",
      "tipo": "Casa",
      "valor_aluguel": 1800,
      "valor_formatado": "R$ 1.800",
      "quartos": 2,
      "banheiros": 2,
      "vagas": 1,
      "area_m2": 90,
      "status": "disponivel",
      "status_label": "Casa para alugar",
      "capa": null,
      "pagina": "http://127.0.0.1:5000/casas/1"
    }
  ]
}
```

### `GET /api/casas/<id>`
Detalhes de uma casa, com contato, comodidades e fotos. Retorna `404` em JSON se não existir.

Campos extras: `descricao`, `telefone_contato`, `comodidades` (`tem_garagem`, `agua_separada`, `luz_separada`, `portao`, `mobiliada`, `aceita_pets`, `lote`), `fotos` (lista de URLs), `visualizacoes`, `criado_em` e `anunciante` (primeiro nome).

Valores `true`, `false` ou `null` nas comodidades significam "sim", "não" ou "não informado".

### `GET /api/bairros?q=<texto>`
Sugestões de bairros para o autocompletar (até 10, sem repetição).

```json
{ "bairros": ["Santo Antônio", "Savassi"] }
```

## Exemplos no PowerShell

```powershell
Invoke-RestMethod "http://127.0.0.1:5000/api/casas?modo=valor&preco_min=1000&preco_max=2000"
Invoke-RestMethod "http://127.0.0.1:5000/api/casas/1"
Invoke-RestMethod "http://127.0.0.1:5000/api/bairros?q=jar"
```

## Erros

- `404` em JSON para casa inexistente ou rota de API desconhecida.
- Parâmetros inválidos não geram erro: o valor volta para o padrão.
