# API do Space Invaders

Base: `/api`. Respostas em JSON.

| Método | Rota           | Descrição                                   |
|--------|----------------|---------------------------------------------|
| GET    | `/api/health`  | Status do servidor (`{"status": "ok"}`)     |
| GET    | `/api/scores`  | Top 10 pontuações, da maior para a menor    |
| POST   | `/api/scores`  | Salva uma pontuação                         |

## POST /api/scores

Corpo:

```json
{ "player": "Ana", "score": 120 }
```

- `player` é opcional (máximo 20 caracteres; vazio vira "Anônimo").
- `score` é obrigatório: inteiro entre 0 e 10.000.000.

Respostas: `201` com o registro criado, ou `400` com `{"error": "..."}`.
