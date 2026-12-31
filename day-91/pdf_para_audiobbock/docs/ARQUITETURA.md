# Arquitetura do PDF para Audiobook

## Visão geral

O projeto é um aplicativo Flask organizado em camadas. Cada camada tem uma responsabilidade e depende apenas das de baixo.

```
Navegador (template/ + static/js/app.js)
        │  HTML                       │  JSON via fetch
        ▼                             ▼
web/routes.py                 api/routes.py  (/api/v1)
        │                             │
        └──────────────┬──────────────┘
                       ▼
            app/conversion_service.py   ← orquestra o fluxo em thread separada
               │        │          │
               ▼        ▼          ▼
     pdf_service.py  tts_service.py  audio_processing.py
     (texto do PDF)  (vozes/TTS)     (concatenação e ffmpeg)
                       │
                       ▼
                 database.py (SQLite em instance/)
```

## Fluxo de uma conversão

1. A API valida o arquivo (extensão e assinatura `%PDF-`) e as opções (`validators.py`).
2. O PDF é salvo em `instance/uploads/` com um ID aleatório, e um registro é criado no banco com status `queued`.
3. A API responde `202 Accepted` imediatamente, sem esperar a conversão.
4. Uma thread de segundo plano executa `run_pipeline`:
   - extrai o texto do intervalo de páginas (pypdf) e limpa quebras de linha e hifenizações;
   - divide o texto em blocos de até 1.800 caracteres, preferindo quebrar entre frases;
   - envia cada bloco ao provedor de voz, com nova tentativa em caso de falha;
   - junta os blocos em um MP3 e, quando preciso, aplica velocidade e volume com ffmpeg;
   - atualiza `stage` e `progress` a cada etapa, que a interface consulta a cada 1,5 segundo.
5. Ao final, o PDF original é apagado e o status vira `completed` ou `failed`.

## Provedores de voz

Cada provedor tem um método `synthesize(text, voice, speed, volume_factor)` e um atributo `native_controls`:

| Provedor | Custo | Chave | Velocidade e volume |
| -------- | ----- | ----- | ------------------- |
| `GTTSProvider` (gTTS) | gratuito | não | aplicados depois com ffmpeg (`native_controls = False`) |
| `GoogleCloudProvider` | cobrança conforme o uso do Google Cloud | `GOOGLE_TTS_API_KEY` | enviados na requisição (`native_controls = True`) |

### Como adicionar outro provedor, por exemplo o AWS Polly

1. Crie uma classe com `native_controls` e `synthesize`. Use `boto3` para chamar o Polly e converta `volume_factor` em ajuste de volume ou ative `native_controls = False` e deixe o ffmpeg fazer o ajuste.
2. Adicione as vozes em `VOICES` com `provider="polly"`.
3. Em `get_provider`, retorne a nova classe para `voice.provider == "polly"`.
4. Inclua um teste em `tests/` usando um provedor falso, como em `tests/test_pipeline.py`.

## Decisões de projeto

- **Thread em vez de fila externa.** Para uso pessoal, uma thread com estado no SQLite é simples e não exige Redis ou Celery. Em produção, o lugar natural para uma fila é o próprio `start_background`.
- **SQLite sem ORM.** O banco é um arquivo na pasta `instance/`, sem servidor. As consultas são curtas e explícitas, o que facilita o estudo de SQL e de HTTP.
- **Validação em duas camadas.** A extensão é conferida primeiro e a assinatura do arquivo depois, para que um texto renomeado para `.pdf` seja recusado.
- **Remoção do PDF original.** O arquivo enviado é apagado ao fim do processamento, pois só o áudio precisa ser guardado.
- **Testes sem rede.** Os testes usam um provedor falso e PDFs gerados em memória, então rodam offline e sem consumir cota de API.
