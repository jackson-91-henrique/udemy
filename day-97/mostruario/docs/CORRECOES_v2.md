# Correções da versão 2

## Erro que você viu: `TypeError: descriptor '__getitem__' requires a 'typing.Union'`

- **Causa:** o SQLAlchemy 2.0.36 não é compatível com o Python 3.14. Ele quebra ao ler
  anotações `Mapped[Optional[...]]` das tabelas.
- **Correção:** `SQLAlchemy==2.0.59`, a última versão da linha 2.0. Testada em Python 3.10, 3.12, 3.13 e 3.14.

## Outras correções da análise

| Problema | Onde | Correção |
|---|---|---|
| Chave do `.env` ignorada quando o Bloco de Notas salva com BOM | `app/config.py` | Leitura com `utf-8-sig` |
| `.env` em ANSI com acento derrubava o site ao iniciar | `app/config.py` | Fallback automático para `cp1252` |
| `.env.example` com acentos, que causam problemas de codificação | `.env.example` | Versão só com ASCII |
| Texto de exemplo da chave do Stripe era tratado como chave real | `app/payments.py` | Só considera configurado se a chave começar com `sk_` |
| Teste deixava um arquivo aberto (`ResourceWarning`) | `tests/test_checkout.py` | `download.close()` |
| Conexão do SQLite fechada em momento aleatório (erro intermitente no 3.14) | `tests/conftest.py` | `db.engine.dispose()` ao fim de cada teste |
| Testes rodavam só com CSRF desligado, então a proteção não era testada | `tests/test_csrf.py` (novo) | Testes com CSRF ligado para formulários, API e webhook |
| Dependências sem versão exata, o que podia mudar entre computadores | `requirements.txt` | `stripe==12.5.2` fixado |

## Testes

46 testes passam em Python 3.10, 3.12, 3.13 e 3.14, em três rodadas consecutivas,
com avisos tratados como erro (`pytest -W error`).

## Como aplicar no seu computador

Veja a seção "Recriar o ambiente" em `docs/SOLUCAO_DE_PROBLEMAS.md`.
