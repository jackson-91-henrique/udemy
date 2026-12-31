# Passo a passo no PowerShell (Windows)

Cada bloco é uma janela para copiar e colar, na ordem. Coloque o zip em `C:\dev\codigo\udemy\day-83\`. Se ele estiver em outro lugar, troque o caminho do primeiro comando.

**Versões de Python que funcionam:** 3.12, 3.13 e 3.14. Confira a sua com `python --version`.

## 1. Extrair o zip

```powershell
Expand-Archive -Path "C:\dev\codigo\udemy\day-83\site_casas_aluguel.zip" -DestinationPath "C:\dev\codigo\udemy\day-83" -Force
```

## 2. Entrar na pasta do projeto

```powershell
cd C:\dev\codigo\udemy\day-83\site_casas_aluguel
```

## 3. Liberar a ativação de scripts (só uma vez por computador)

Se aparecer "execução de scripts desabilitada" mais adiante, rode este bloco. Se perguntar algo, responda `S`.

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

## 4. Criar o ambiente virtual (venv)

Se você já tentou instalar antes e deu erro, apague a pasta `venv` antiga e crie outra. Um venv com instalação quebrada não se conserta sozinho.

```powershell
if (Test-Path .\venv) { Remove-Item -Recurse -Force .\venv }
python -m venv venv
```

Se `python` não for reconhecido, use o lançador do Windows: `py -3.14 -m venv venv` (ou `py -3.13`, `py -3.12`).

## 5. Ativar o ambiente virtual

Você vai ver `(venv)` no começo da linha quando estiver ativo.

```powershell
.\venv\Scripts\Activate.ps1
```

## 6. Atualizar o pip e instalar as dependências

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Ao final, a última linha deve ser `Successfully installed ...`. Se aparecer `Failed building wheel`, veja a tabela de problemas no fim deste arquivo.

## 7. Criar a sua conta de acesso

Use o seu e-mail e a senha que quiser (mínimo de 6 caracteres). Este exemplo usa o e-mail `jack91@gmail.com` e a senha `12345678`. Troque pelos seus dados.

```powershell
python gerenciar_usuarios.py criar --email jack91@gmail.com --nome "Jack" --senha 12345678
```

Se preferir não deixar a senha no histórico do terminal, rode sem `--senha`. O programa pede a senha duas vezes, sem mostrar na tela:

```powershell
python gerenciar_usuarios.py criar --email jack91@gmail.com --nome "Jack"
```

## 8. Criar casas de exemplo para a sua conta (opcional)

```powershell
python seed.py --email jack91@gmail.com
```

## 9. Rodar o site

```powershell
python run.py
```

Abra no navegador **http://127.0.0.1:5000** e entre com o e-mail e a senha do passo 7. Para parar o servidor, pressione `Ctrl + C`.

## 10. Rodar os testes automatizados

```powershell
python -m pytest
```

Quando tudo passar, a última linha mostra `40 passed` (ou um número parecido).

## 11. Sair do ambiente virtual

```powershell
deactivate
```

---

## Gerenciando contas e casas pelo terminal

Todos os comandos rodam dentro da pasta do projeto, com o venv ativo.

```powershell
# ver todas as contas cadastradas (a senha nunca aparece)
python gerenciar_usuarios.py listar

# criar uma conta
python gerenciar_usuarios.py criar --email outra@exemplo.com --nome "Outra Pessoa" --senha abcdef

# trocar a senha de uma conta existente
python gerenciar_usuarios.py senha --email jack91@gmail.com --senha nova12345

# ver as casas de uma conta, com o id de cada uma
python gerenciar_usuarios.py listar-casas --email jack91@gmail.com

# apagar só algumas casas, pelo id (pede SIM; as fotos também são apagadas)
python gerenciar_usuarios.py apagar-casas --email jack91@gmail.com --ids 7 8 9 10 11 12
```

### Remover uma conta

Uma conta com casas nunca é apagada por engano. O programa exige que você escolha o que fazer com as casas:

```powershell
# passa as casas para outra conta (nenhuma casa é apagada) e remove esta conta
python gerenciar_usuarios.py remover --email demo@alugue.com --transferir-casas-para jack91@gmail.com

# apaga a conta, as casas e as fotos junto
python gerenciar_usuarios.py remover --email demo@alugue.com --apagar-casas

# conta sem casas: remove direto
python gerenciar_usuarios.py remover --email outra@exemplo.com
```

Os comandos de remoção e de apagar casas pedem que você digite `SIM`. Qualquer outra resposta cancela, e nada é apagado.

**Sobre a senha do banco `instance\alugue.db`:** o banco SQLite não tem senha. Ele é um arquivo comum dentro da pasta `instance`. As senhas dos usuários não ficam escritas em lugar nenhum: o banco guarda só um código embaralhado (hash) de cada senha, e esse código não pode ser revertido para a senha original. Se você esquecer a senha, use o comando `senha` acima para definir uma nova.

Para ver o banco com interface, use o PyCharm: aba **Database** → **+** → **Data Source** → **SQLite** → em *File*, escolha `instance\alugue.db`. Não precisa de usuário nem senha.

---

## Rodando pelo PyCharm

1. **File → Open** e escolha a pasta `C:\dev\codigo\udemy\day-83\site_casas_aluguel`.
2. **File → Settings → Project: site_casas_aluguel → Python Interpreter**.
3. Clique na engrenagem ⚙ ao lado do interpretador → **Add Interpreter → Add Local Interpreter → Existing**.
4. Selecione `C:\dev\codigo\udemy\day-83\site_casas_aluguel\venv\Scripts\python.exe` e confirme.
5. No terminal do PyCharm, rode os comandos do passo 7 (criar conta) e, se quiser, o passo 8 (seed).
6. Clique em **Run** no arquivo `run.py` e acesse **http://127.0.0.1:5000**.

## Problemas comuns

| Erro | Causa | Solução |
|---|---|---|
| `Failed building wheel for pillow` e `RequiredDependencyException: zlib` | Pillow antigo sem instalador pronto para a sua versão do Python (no seu caso, 3.14 com Pillow 11.0.0). O pip tentou compilar do código-fonte e o Windows não tem a biblioteca zlib. | Use o `requirements.txt` novo (Pillow 12.0.0), apague a pasta `venv` e refaça os passos 4 a 6. |
| `running scripts is disabled on this system` | A política de execução do PowerShell bloqueia scripts. | Rode o passo 3 e depois o passo 5. |
| `python não é reconhecido` | Python instalado sem a opção de PATH. | Reinstale marcando "Add python.exe to PATH", ou use `py -3.14`. |
| `Address already in use` (porta 5000) | Outro servidor usando a porta. | Feche o outro servidor ou troque a porta em `run.py`. |
| `no such table` | O banco ainda não foi criado. | Rode `python run.py` uma vez (ele cria as tabelas) e tente de novo. |
| `ModuleNotFoundError: No module named 'app'` | Comando rodado fora da pasta do projeto. | Rode `cd C:\dev\codigo\udemy\day-83\site_casas_aluguel` antes. |
| `Não existe nenhuma conta com o e-mail` | E-mail digitado diferente do cadastrado. | Rode `python gerenciar_usuarios.py listar` para ver os e-mails. |
| Fotos não aparecem | Pasta de fotos ausente. | As pastas `static\fotos\casas` e `static\fotos\perfis` são criadas sozinhas ao rodar o site. |
