# Todo List

Site de lista de tarefas feito com Flask. Use sem conta, crie uma conta para salvar suas listas no banco de dados ou comece com os modelos prontos. Com login, você pode deixar uma lista pública para que outras pessoas a vejam e copiem em Listas prontas.

## Funcionalidades

- Criar, excluir e trocar de lista, com contagem de tarefas concluídas
- Adicionar, marcar e excluir tarefas, e limpar as concluídas
- Listas prontas: modelos de compras, rotina, estudos, viagem, mudança e projeto
- Listas públicas: com login, escolha se a lista aparece em Listas prontas para todas as pessoas
- Copiar listas públicas de outras pessoas, com ou sem conta
- Uso sem conta: as listas ficam salvas no navegador
- Importação: ao entrar na conta, as listas do navegador podem ser salvas nela
- Cadastro e entrada opcionais, com senha protegida por hash
- Proteção contra CSRF, validação no servidor e acesso restrito à dona
- Testes automatizados

## Onde as listas ficam salvas

- **Sem conta:** no navegador desta pessoa. Outro navegador ou outro computador não vê essas listas.
- **Com conta:** no banco de dados `instance/todo.db`, nas tabelas `listas` e `tarefas`. As listas públicas ficam no mesmo banco, marcadas como públicas.
- **Modelos prontos:** no código, em `app/listas_prontas.py`.

Para ver as listas do banco no terminal, use o comando `flask --app run listas`, explicado mais abaixo.

## Estrutura do projeto

```text
todo_list/
├── app/                      # Pacote principal da aplicação
│   ├── __init__.py           # Fábrica create_app(), erros e cabeçalhos de segurança
│   ├── config.py             # Configurações (desenvolvimento, testes e produção)
│   ├── extensions.py         # db, Base das tabelas, login_manager e csrf
│   ├── models.py             # Usuario, Lista e Tarefa
│   ├── servicos.py           # Consultas com regras de acesso
│   ├── listas_prontas.py     # Modelos prontos de listas
│   ├── migracoes.py          # Atualiza bancos antigos sem apagar dados
│   ├── cli.py                # Comando flask --app run listas
│   ├── web/                  # Páginas HTML (blueprint "web")
│   │   ├── __init__.py
│   │   ├── forms.py          # Formulários de cadastro e entrada
│   │   └── routes.py
│   └── api/                  # API JSON em /api (blueprint "api")
│       ├── __init__.py
│       └── routes.py
├── static/                   # Arquivos estáticos
│   ├── css/style.css
│   ├── js/                   # comum.js, armazenamento.js e lista.js
│   ├── img/ilustracao.svg
│   ├── favicon/              # favicon.svg e favicon.ico
│   └── fotos/                # Pasta reservada para fotos do site
├── templates/                # Páginas Jinja2
│   ├── base.html
│   ├── _macros.html
│   ├── index.html
│   ├── lista.html
│   ├── auth/                 # cadastro.html e entrar.html
│   └── erros/erro.html
├── docs/                     # API.md e ARQUITETURA.md
├── instance/                 # Banco de dados SQLite (todo.db), criado automaticamente
├── tests/                    # Testes automatizados com pytest
├── venv/                     # Ambiente virtual (criado por você, não vem no zip)
├── run.py                    # Ponto de entrada do site
├── requirements.txt          # Dependências de execução
├── requirements-dev.txt      # Dependências de desenvolvimento e testes
├── pytest.ini
└── README.md
```

## Pré-requisitos

- Python 3.10 ou superior (na instalação, marque "Add python.exe to PATH")
- PowerShell aberto na pasta do projeto

## Passo a passo no PowerShell

Entre na pasta do projeto:

```powershell
cd "C:\dev\codigo\udemy\day-89\todo_list"
```

Crie o ambiente virtual dentro da pasta do projeto:

```powershell
python -m venv venv
```

Ative o ambiente virtual. Quando estiver ativo, o prompt começa com `(venv)`:

```powershell
.\venv\Scripts\Activate.ps1
```

Atualize o pip e instale as dependências de desenvolvimento, que incluem as de execução:

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
```

Rode os testes:

```powershell
python -m pytest
```

Inicie o site:

```powershell
python run.py
```

Abra no navegador: **http://127.0.0.1:5000**

Para parar o servidor, pressione `Ctrl + C`. Para sair do ambiente virtual:

```powershell
deactivate
```

## Conferir as listas salvas

Com o ambiente virtual ativo, dentro da pasta do projeto:

```powershell
flask --app run listas
```

O comando mostra todas as listas do banco: nome, se são públicas ou privadas, quem é a dona e as tarefas, com as concluídas marcadas com `x`.

## Configurar o PyCharm

Os avisos vermelhos do PyCharm, como "Unresolved reference 'app'" ou "'db'", aparecem quando o IDE não usa o Python do projeto ou não reconhece a pasta `todo_list` como raiz do código. Para resolver:

1. Em **File > Settings > Project > Python Interpreter**, clique em **Add Interpreter > Add Local Interpreter > Existing** e escolha `C:\dev\codigo\udemy\day-89\todo_list\venv\Scripts\python.exe`. A barra inferior deve mostrar Python 3.12.
2. No painel **Project**, clique com o botão direito na pasta `todo_list` e escolha **Mark Directory as > Sources Root**.
3. Em **File > Invalidate Caches**, escolha **Invalidate and Restart**.

Os avisos "Typo: In word..." são apenas de ortografia, não são erros. Para desligá-los, use **Settings > Editor > Spelling**.

## Solução de problemas

**"Os scripts foram desabilitados neste sistema" ao ativar o venv.** Permita a execução de scripts apenas para o seu usuário e confirme com `S`:

```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```

**"python não é reconhecido como comando".** Use o launcher do Python no lugar de `python`, em todos os comandos acima:

```powershell
py -m venv venv
py -m pytest
py run.py
```

**A porta 5000 já está em uso.** Feche o outro programa que usa a porta ou altere o número em `run.py`.

**Não quero perder minhas listas ao atualizar o projeto.** Não é preciso apagar o banco. Ao iniciar, o site adiciona a coluna de publicação e mantém todas as listas. As que você já tinha ficam privadas.

## Documentação

- [Arquitetura e decisões do projeto](docs/ARQUITETURA.md)
- [Referência da API JSON](docs/API.md)
