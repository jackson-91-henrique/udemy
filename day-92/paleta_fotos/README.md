# paleta_fotos

Envie uma foto e descubra as cores distintas que ela tem, inclusive as dos degradês. Copie o código HEX de qualquer cor, guarde as que quiser ou salve o conjunto inteiro como paleta. Não é preciso criar conta.

## Funcionalidades

- Extrai as cores de imagens PNG, JPG, GIF, WEBP e BMP de até 8 MB.
- Controle de "Diferença mínima entre cores" (de 5 a 100): quanto menor o valor, mais cores aparecem.
- Copia o HEX de uma cor com um clique.
- Salva cores avulsas ou conjuntos (paletas) e permite apagar cores ou conjuntos inteiros, sempre com confirmação.
- Traz 6 paletas prontas, que não podem ser alteradas nem apagadas.
- Cadastro e login opcionais. As senhas são guardadas com hash.

## Tecnologias

Python 3.12, Flask (rotas e servidor), Pillow e NumPy (análise das imagens), SQLite (banco de dados) e HTML, CSS e JavaScript puros, sem frameworks de front-end.

## Requisitos

- Python 3.12. O projeto foi desenvolvido e testado com essa versão.
- Um navegador atualizado.

## Primeira execução

Cada passo traz os comandos para Windows (PowerShell) e para Linux e macOS.

### 1. Extraia o zip e entre na pasta do projeto

Linux e macOS:

```bash
unzip paleta_fotos.zip
cd paleta_fotos
```

Windows (PowerShell):

```powershell
Expand-Archive paleta_fotos.zip
cd paleta_fotos
```

### 2. Apague a pasta `venv/` que veio no zip

Ela foi criada em outro computador, com Windows, e não funciona em outra máquina. Não é necessária: o próximo passo cria um ambiente novo.

Windows (PowerShell):

```powershell
Remove-Item -Recurse -Force venv
```

Linux e macOS:

```bash
rm -rf venv
```

### 3. Crie o ambiente virtual e instale as dependências

Windows (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Linux e macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Depois de ativar, o nome `(.venv)` aparece no início da linha do terminal. Sempre que abrir um terminal novo, ative o ambiente de novo antes de rodar o projeto.

### 4. Rode os testes

```bash
python -m pytest
```

O resultado esperado é `17 passed`. Use `python -m pytest` e não apenas `pytest`: com o comando puro, a importação de `app` falha porque a pasta do projeto não entra no caminho de importação. Os testes usam um banco e uma pasta de imagens temporários, então não alteram os dados reais.

### 5. Inicie o site

```bash
python run.py
```

Abra [http://127.0.0.1:5000](http://127.0.0.1:5000) no navegador. Para parar o servidor, pressione `Ctrl+C` no terminal.

## O que acontece na primeira execução

- Ao iniciar, o programa cria sozinho o banco `instance/paleta_fotos.sqlite`, com as tabelas e as 6 paletas prontas. Não é preciso criar nada manualmente.
- O zip já traz um banco com dados de uso anterior (um usuário, duas paletas salvas, seis cores salvas) e 18 imagens em `static/fotos/`. Para começar do zero, pare o servidor e apague `instance/paleta_fotos.sqlite` e as imagens dentro de `static/fotos/`, mantendo os arquivos `.gitkeep`. O banco é recriado na próxima execução.
- As imagens enviadas no site são salvas em `static/fotos/`.

## Configuração

| Item | Onde fica | Padrão | Para que serve |
|---|---|---|---|
| `SECRET_KEY` | variável de ambiente | `mude-esta-chave-em-producao` | Assina a sessão de login. Defina um valor próprio antes de publicar. |
| Tamanho máximo do envio | `MAX_CONTENT_LENGTH` em `app/config.py` | 8 MB | Limite de cada upload. |
| Formatos aceitos | `ALLOWED_EXTENSIONS` em `app/config.py` | png, jpg, jpeg, gif, webp, bmp | Extensões aceitas no envio. |
| Limite de cores | `MAX_CORES` em `app/config.py` | 200 | Máximo de cores extraídas de uma imagem e de cores enviadas numa mesma requisição. |

Para definir a `SECRET_KEY` antes de rodar o projeto:

Windows (PowerShell):

```powershell
$env:SECRET_KEY = "uma-chave-longa-e-aleatoria"
```

Linux e macOS:

```bash
export SECRET_KEY="uma-chave-longa-e-aleatoria"
```

## Como a extração funciona

A imagem é reduzida para no máximo 300 pixels de lado. Tons muito parecidos são agrupados, para que um degradê vire poucos grupos, e cada grupo recebe a cor média real dos seus pixels. Grupos menores que 0,02% da imagem, ou com menos de 5 pixels, são descartados como ruído de compressão. Transparência vira fundo branco. Por fim, uma cor só entra na lista se for pelo menos `tolerancia` diferente de todas as que já foram escolhidas. As regras completas, com a explicação para quem usa o site, estão em [docs/guia.md](docs/guia.md).

## Estrutura do projeto

```
paleta_fotos/
├── run.py               # ponto de entrada: cria o app e inicia o servidor
├── requirements.txt     # dependências do projeto
├── app/
│   ├── __init__.py      # create_app(): monta o Flask, registra as rotas e carrega o usuário logado
│   ├── config.py        # configurações (SECRET_KEY, banco, pasta de envio, limites)
│   ├── db.py            # conexão com o SQLite, esquema e paletas prontas
│   └── services.py      # extração de cores e regras de salvar e apagar
├── api/
│   └── __init__.py      # rotas JSON (/api/...)
├── web/
│   └── __init__.py      # páginas (/, /registro, /entrar, /sair)
├── template/            # páginas HTML (Jinja2)
├── static/
│   ├── css/style.css
│   ├── js/app.js        # interações da página principal
│   ├── favicon/favicon.svg
│   └── fotos/           # imagens enviadas
├── instance/            # banco SQLite (criado automaticamente)
├── docs/
│   └── guia.md          # guia de uso para quem usa o site
└── tests/
    └── test_app.py      # testes automatizados
```

## Rotas

| Método | Rota | Função |
|---|---|---|
| GET | `/` | Página inicial |
| GET/POST | `/registro` | Criar conta (opcional) |
| GET/POST | `/entrar` | Entrar |
| GET | `/sair` | Sair |
| POST | `/api/extrair` | Recebe a imagem (`imagem`) e a `tolerancia` e devolve as cores e quais delas já estão salvas |
| GET | `/api/cores` | Lista as cores salvas |
| POST | `/api/cores/salvar` | Salva cores escolhidas (JSON com `cores`) |
| POST | `/api/cores/apagar` | Apaga cores salvas (JSON com `cores`) |
| GET | `/api/paletas` | Lista as paletas, prontas e salvas |
| POST | `/api/paletas/salvar` | Salva um conjunto como paleta (JSON com `cores`) |
| POST | `/api/paletas/apagar` | Apaga conjuntos salvos (JSON com `ids`) |
| POST | `/api/paletas/<id>/cores/apagar` | Tira cores de um conjunto salvo (JSON com `cores`) |

## Testes

Os 17 testes em `tests/test_app.py` cobrem a extração de cores (cores dominantes, degradês, transparência e tolerância), o salvamento e a exclusão de cores e conjuntos, a proteção das paletas prontas, a validação dos dados enviados e a página inicial. Para rodar, use `python -m pytest`, como indicado na primeira execução.

## Solução de problemas

- **`ModuleNotFoundError: No module named 'app'` ao rodar `pytest`.** Rode `python -m pytest` em vez de `pytest`.
- **`python` ou `pip` não são reconhecidos (Windows).** Instale o Python 3.12 pelo site python.org e marque a opção "Add python.exe to PATH" durante a instalação.
- **O PowerShell bloqueia a ativação do ambiente** com a mensagem de que a execução de scripts está desabilitada. Rode `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` e confirme. Como alternativa, no Prompt de Comando use `.venv\Scripts\activate.bat`.
- **A porta 5000 está ocupada.** No macOS, o AirPlay Receiver usa essa porta. Desative-o nas configurações do sistema ou troque a porta no `run.py`, por exemplo `app.run(debug=True, port=8000)`.
- **O envio falha por tamanho.** O servidor recusa arquivos acima de 8 MB. Reduza a imagem ou ajuste `MAX_CONTENT_LENGTH` em `app/config.py`.

## Antes de publicar

- Troque a `SECRET_KEY` por um valor próprio, como descrito na seção de configuração.
- Não publique com `python run.py`. Esse comando liga o modo de depuração (`debug=True`), que serve apenas para desenvolvimento. Para produção, use um servidor WSGI próprio.
- As imagens enviadas ficam acessíveis pela URL `/static/fotos/<nome>` e não são apagadas automaticamente. Considere uma rotina de limpeza.

## Antes de versionar no Git

O projeto ainda não tem `.gitignore`. Antes do primeiro commit, ignore:

- `venv/` e `.venv/`
- `instance/*.sqlite`
- `static/fotos/*`, exceto o `.gitkeep`
- `__pycache__/` e `.pytest_cache/`
