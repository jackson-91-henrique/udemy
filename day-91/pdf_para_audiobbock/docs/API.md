# API REST do PDF para Audiobook

Base URL local: `http://127.0.0.1:5000/api/v1`

Todas as respostas são JSON, exceto o download do áudio. Erros seguem o formato:

```json
{ "error": "Mensagem explicando o problema e como corrigir." }
```

## Endpoints

| Método | Caminho | Função | Sucesso |
| ------ | ------- | ------ | ------- |
| GET | `/health` | Verifica se a API está no ar | 200 |
| GET | `/voices` | Lista as vozes e se cada uma está disponível | 200 |
| GET | `/conversions` | Lista os audiobooks, do mais recente ao mais antigo | 200 |
| POST | `/conversions` | Envia um PDF e inicia a conversão | 202 |
| GET | `/conversions/{id}` | Consulta status e progresso | 200 |
| GET | `/conversions/{id}/audio` | Toca ou baixa o MP3 (`?download=1` força o download) | 200 |
| DELETE | `/conversions/{id}` | Remove o audiobook e o áudio | 204 |

## Criar uma conversão

Campos de formulário (`multipart/form-data`):

| Campo | Obrigatório | Padrão | Regra |
| ----- | ----------- | ------ | ----- |
| `file` | sim | | PDF com texto selecionável, até `MAX_UPLOAD_MB` |
| `voice_id` | não | `gtts-pt-br` | Um dos IDs de `/voices` |
| `speed` | não | `1.0` | De 0.5 a 2.0 (aceita vírgula) |
| `volume` | não | `100` | De 50 a 150, em porcentagem |
| `start_page` | não | 1 | Número inteiro maior que zero |
| `end_page` | não | última | Maior ou igual a `start_page` |
| `title` | não | nome do arquivo | Até 120 caracteres |

Resposta `202 Accepted`:

```json
{
  "id": "3f1c9a0e2b7d4c8f9a6e1d2c3b4a5f60",
  "title": "Dom Casmurro",
  "status": "queued",
  "stage": "Na fila",
  "progress": 0,
  "voice_id": "gtts-pt-br",
  "speed": 1.25,
  "volume": 110,
  "audio_url": null,
  "created_at": "2026-12-27T13:05:00+00:00"
}
```

Status possíveis: `queued`, `processing`, `completed`, `failed`.

## Exemplos no PowerShell

Use `curl.exe`. No Windows PowerShell, `curl` sozinho é um alias de outro comando.

```powershell
curl.exe -X POST http://127.0.0.1:5000/api/v1/conversions `
  -F "file=@C:\Users\SeuUsuario\Downloads\livro.pdf" `
  -F "voice_id=gtts-pt-br" `
  -F "speed=1.25" `
  -F "volume=110" `
  -F "title=Meu livro"
```

```powershell
curl.exe http://127.0.0.1:5000/api/v1/conversions/SEU_ID
```

```powershell
curl.exe -L -o audiobook.mp3 "http://127.0.0.1:5000/api/v1/conversions/SEU_ID/audio?download=1"
```

## Erros comuns

| Código | Quando acontece |
| ------ | --------------- |
| 400 | Nenhum arquivo foi enviado no campo `file` |
| 404 | Conversão inexistente |
| 409 | Áudio ainda não está pronto, ou a conversão está em andamento ao tentar excluir |
| 413 | Arquivo maior que o limite de `MAX_UPLOAD_MB` |
| 415 | O arquivo não é um PDF de verdade (confere-se a assinatura `%PDF-`) |
| 422 | Opção inválida, como velocidade fora do intervalo ou voz premium sem chave |
