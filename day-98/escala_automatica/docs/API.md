# Endpoints da API (`/api`)

Todas as respostas são JSON. Erros de regra retornam `{"erro", "codigo", "motivos"}`.

| Método | Caminho | Função |
|---|---|---|
| GET | `/api/medicos` | Lista médicos ativos |
| POST | `/api/medicos` | Cadastra médico: `nome`, `crm_numero`, `uf`, `especialidade` (opcional), `senha`, `confirmar_senha`. Retorna 201 |
| POST | `/api/medicos/<id>/senha` | Altera a senha: `senha_atual`, `senha_nova`, `confirmar_senha` |
| DELETE | `/api/medicos/<id>` | Remove do cadastro. Se houver histórico, arquiva. Retorna `acao` (`excluido` ou `arquivado`) e `plantoes_liberados` |
| GET | `/api/escala?ano=2027&mes=1` | Escala do mês agrupada por dia |
| POST | `/api/escala/gerar` | Refaz as propostas automáticas (`{"ano", "mes"}`). Mantém confirmados, trocas e ajustes manuais |
| POST | `/api/escala/confirmar` | Confirma as propostas com médico do mês |
| PATCH | `/api/plantoes/<id>` | Ajuste manual (`{"medico_id": 3}` ou `null` para vaga) |
| GET | `/api/plantoes/<id>/candidatos` | Quem pode assumir o plantão, com motivos |
| GET | `/api/trocas` | Histórico de trocas |
| POST | `/api/trocas` | Executa a troca (`plantao_id`, `destino_id`, e senhas se exigido) |
| GET | `/api/estatisticas?ano=&mes=` | Horas, plantões, última folga e próximo plantão por médico |

## Códigos de erro

| Código | Status | Significado |
|---|---|---|
| `DADOS_INVALIDOS` | 400 | Campo ausente ou fora do formato, UF inválida ou senhas que não coincidem |
| `CRM_DUPLICADO` | 422 | Já existe médico com o mesmo CRM e UF |
| `SENHA_REPETIDA` | 422 | A nova senha é igual à atual |
| `REGRA_DESCANSO` | 422 | Médico não pode assumir (descanso de 2 dias ou férias) |
| `SENHAS_NECESSARIAS` | 422 | Troca exige a senha dos dois médicos |
| `PLANTAO_PASSADO` | 422 | Plantão já aconteceu e não pode ser trocado |
| `SENHA_INVALIDA` | 403 | Senha incorreta (na troca ou na senha atual) |
| `NAO_ENCONTRADO` | 404 | Médico ou plantão inexistente, ou inativo |
| `PERIODO_INVALIDO` | 400 | Mês ou ano fora do intervalo |
