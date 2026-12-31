# Instalação e uso no Windows (PowerShell)

## Pré-requisitos
- Windows 10 ou 11
- Python 3.11 ou superior (testado com 3.12)
- Google Chrome ou Microsoft Edge

## Atualizar a versão que você já tem

Pare o site com `Ctrl + C` na janela do PowerShell onde ele está rodando. Depois, na mesma janela:

```powershell
cd C:\dev\codigo\udemy\day-94\calculo_rex
Expand-Archive -Path "$HOME\Downloads\calculo_rex.zip" -DestinationPath "C:\dev\codigo\udemy\day-94\calculo_rex" -Force
Remove-Item -Path "run_bot.py", "app\bot\cli.py", "template\calibracao.html", "static\js\calibracao.js" -ErrorAction SilentlyContinue
Remove-Item -Path "instance\calibracao.json", "instance\referencia.png" -ErrorAction SilentlyContinue
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pytest tests -v
python run.py
```

Todos os testes devem aparecer como `PASSED`. A pasta `venv` que você já criou continua valendo.

## Instalação do zero

```powershell
Expand-Archive -Path "$HOME\Downloads\calculo_rex.zip" -DestinationPath "C:\dev\codigo\udemy\day-94\calculo_rex" -Force
cd C:\dev\codigo\udemy\day-94\calculo_rex
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned -Force
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pytest tests -v
python run.py
```

Se o `Set-ExecutionPolicy` mostrar um aviso dizendo que a política foi substituída, pode ignorar: o `Activate.ps1` funciona do mesmo jeito.

## Usar o site

1. Abra o Chrome ou o Edge em **http://127.0.0.1:5000/jogar**.
2. Role a página até o jogo aparecer inteiro.
3. Siga o passo a passo, na ordem: **Começar o jogo**, **Pausar o jogo**, **Calibrar área do jogo** (três cliques no dinossauro parado) e, por fim, marque o **AI/Bot Mode**.

Detalhes de cada passo, e o que fazer quando a calibração precisa ser refeita, estão em `docs/CALIBRACAO.md`.

## Problemas comuns

| Sintoma | Solução |
|---|---|
| `Activate.ps1 não pode ser carregado` | Rode `Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned -Force` e tente de novo |
| `python` não reconhecido | Use `py -3.12` no lugar de `python` |
| `Address already in use` ao subir o site | Outro programa usa a porta 5000. Feche-o e rode `python run.py` de novo |
| A caixa do jogo aparece em branco ou com aviso de conexão recusada | O site do jogo não permite ser mostrado dentro de outra página. Me avise para trocar por uma versão do jogo que roda aqui mesmo |
| "Calibre a área do jogo" ao ligar o bot | Faça o passo a passo: começar, pausar e calibrar |
| "O tamanho do jogo mudou" | Pause o jogo e calibre de novo |
| "A imagem do jogo mudou desde a calibração" | O layout do jogo trocou. Pause e calibre de novo |
| "O jogo saiu da área visível" | Role a página até o jogo aparecer inteiro |
| O bot não pula ou bate no obstáculo | Confira a prévia no fim da página. Se a linha vermelha não estiver na frente do dinossauro, calibre de novo |
