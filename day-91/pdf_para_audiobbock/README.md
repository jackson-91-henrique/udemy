# PDF para Audiobook

Aplicação web em Python que transforma um PDF com texto em um audiobook em MP3. Por padrão, usa vozes gratuitas. Vozes premium do Google Cloud são opcionais.

## Funcionalidades

- Envio por arrastar e soltar, com validação do conteúdo real do PDF.
- Conversão de um intervalo de páginas ou do livro inteiro.
- Cinco vozes gratuitas (português do Brasil e de Portugal, inglês americano e britânico, espanhol) e quatro vozes premium.
- Velocidade de 0,5× a 2,0× e volume de 50% a 150%.
- Progresso em tempo real, reprodução no navegador, download e exclusão.
- API REST documentada em `docs/API.md`.
- Testes automatizados com pytest.

## Tecnologias

Python 3.10 ou superior, Flask, pypdf, gTTS, Google Cloud Text-to-Speech (REST), requests, SQLite e pytest. O ffmpeg é necessário para aplicar velocidade e volume nas vozes gratuitas.

## Estrutura do projeto

```
pdf_para_audiobbock/
├── app/              núcleo: serviços de PDF, voz, áudio, validação e banco
├── api/              endpoints REST (JSON) em /api/v1
├── web/              rotas das páginas HTML
├── template/         templates Jinja2 (base.html e index.html)
├── static/
│   ├── css/          estilos (style.css)
│   ├── js/           lógica da interface (app.js)
│   ├── img/          logotipo
│   ├── favicon/      ícone do site
│   └── fotos/        imagens do projeto
├── docs/             documentação da API e da arquitetura
├── instance/         banco SQLite, PDFs temporários e áudios gerados
├── tests/            testes automatizados
├── venv/             ambiente virtual (criado pelo comando de instalação)
├── config.py         configurações centrais
├── run.py            ponto de entrada da aplicação
├── requirements.txt  dependências de execução
├── requirements-dev.txt  dependências de execução e de testes
├── pytest.ini        configuração dos testes
└── .env.example      modelo de variáveis de ambiente
```

## Instalação no Windows (PowerShell)

Use um PowerShell novo, aberto fora do PyCharm. Execute os comandos na ordem.

```powershell
cd "C:\dev\codigo\udemy\day-91\pdf_para_audiobbock"
py -3 -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements-dev.txt
Copy-Item .env.example .env
winget install --id Gyan.FFmpeg -e --accept-source-agreements --accept-package-agreements
```

## Execução

Sempre que abrir um PowerShell novo, entre na pasta e ative a venv antes de qualquer comando Python:

```powershell
cd "C:\dev\codigo\udemy\day-91\pdf_para_audiobbock"
.\venv\Scripts\Activate.ps1
python -m pytest -v
python run.py
```

Abra `http://127.0.0.1:5000` no navegador. Para parar o servidor, pressione `Ctrl + C`.

## Configuração

Edite o arquivo `.env` (criado a partir de `.env.example`):

| Variável | Para que serve | Padrão |
| -------- | -------------- | ------ |
| `SECRET_KEY` | Chave de assinatura do Flask | valor de desenvolvimento |
| `FLASK_DEBUG` | `1` recarrega o servidor ao salvar arquivos | `1` |
| `HOST` / `PORT` | Endereço e porta do servidor | `127.0.0.1` / `5000` |
| `MAX_UPLOAD_MB` | Tamanho máximo do PDF | `25` |
| `GOOGLE_TTS_API_KEY` | Chave para as vozes premium | vazio (premium desativadas) |
| `FFMPEG_PATH` | Caminho completo do `ffmpeg.exe`, só se o projeto não o encontrar sozinho | `ffmpeg` |

### Vozes premium (opcional)

1. Acesse o console do Google Cloud e crie um projeto.
2. Ative a API "Cloud Text-to-Speech".
3. Em Credenciais, crie uma chave de API e restrinja-a à Text-to-Speech API.
4. Cole a chave em `GOOGLE_TTS_API_KEY` no `.env` e reinicie o servidor.

Confira a cota gratuita e as regras de cobrança no próprio painel do Google Cloud.

## Solução de problemas

- **`ffmpeg` não é reconhecido no terminal.** Feche o PowerShell e abra um novo, fora do PyCharm. Se ainda não funcionar, atualize o PATH e ative a venv **depois** (nesta ordem; ativar antes apaga a venv do PATH):

  ```powershell
  $env:Path = [System.Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path", "User")
  .\venv\Scripts\Activate.ps1
  ffmpeg -version
  ```

  O projeto também procura o ffmpeg nas pastas do winget, então a conversão funciona mesmo sem o PATH atualizado.

- **`No module named pytest` ou `No module named 'flask'`.** O Python em uso não é o da venv. Ative a venv (`.\venv\Scripts\Activate.ps1`) e confira com `Get-Command python`. O caminho deve terminar em `venv\Scripts\python.exe`.

- **`ImportError: cannot import name 'find_ffmpeg'`.** A pasta ainda tem a versão antiga do projeto. Aplique o projeto completo corrigido (veja o arquivo de saída esperada).

- **A mensagem `Set-ExecutionPolicy : ... substituída por uma política definida em um escopo mais específico` apareceu.** Não é uma falha do projeto. Se o `Activate.ps1` funcionou, pode ignorar. Para ver as políticas ativas, use `Get-ExecutionPolicy -List`.

- **O PyCharm mostra sublinhados vermelhos como "Unresolved reference 'app'".** Isso é configuração da IDE, não erro do Python. Abra a pasta `pdf_para_audiobbock` como projeto (File, Open) e escolha o interpretador `venv\Scripts\python.exe` em Settings, Project, Python Interpreter. Os avisos de ortografia e de Jinja nos arquivos HTML podem ser ignorados.

- **"Escolha um PDF antes de converter".** Nenhum arquivo foi selecionado. Clique na área de envio ou arraste o PDF para ela antes de converter.

- **Falha de conexão nas vozes gratuitas.** As vozes gratuitas usam a internet. Verifique a conexão e tente novamente depois de alguns instantes, pois o serviço pode limitar requisições em uso intenso.

- **"Não encontramos texto selecionável".** O PDF é uma imagem digitalizada. É preciso aplicar OCR antes de converter.

- **Porta 5000 ocupada.** Defina `PORT=5001` no `.env`.

## Próximos passos

Para adicionar outro provedor, como o AWS Polly, veja a seção "Como adicionar outro provedor" em `docs/ARQUITETURA.md`.
