# Rex Automatizado

Bot em Python que joga o **Jogo do Dinossauro do Google** dentro de um site Flask. O bot enxerga a tela com **Pillow**, decide quando pular ou abaixar e aperta a barra de espaço com **pyautogui**.

Tudo fica na página **Jogar**: o jogo embutido, o passo a passo (começar, pausar, calibrar e ligar o bot), o check **AI/Bot Mode** e a prévia do que o bot enxerga. Não precisa de terminal além de iniciar o site.

## Estrutura

```
calculo_rex/
├── app/          aplicação Flask (fábrica, config, banco)
│   ├── api/      rotas JSON (/api/...)
│   ├── web/      páginas (/, /jogar, /historico)
│   └── bot/      visão (Pillow), decisões, teclado (pyautogui), calibração, janela, referência, prévia
├── template/     páginas HTML (Jinja2)
├── static/       css/, js/, img/, fotos/, favicon/
├── docs/         instalação, passo a passo, funcionamento e API
├── tests/        testes automatizados (pytest)
├── instance/     banco, calibração e referência (criados automaticamente)
├── venv/         ambiente virtual (criado no passo de instalação)
├── run.py        sobe o site
└── requirements.txt
```

## Começo rápido (PowerShell)

```powershell
cd C:\dev\codigo\udemy\day-94\calculo_rex
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pytest tests -v
python run.py
```

Depois abra **http://127.0.0.1:5000/jogar**. O passo a passo está em `docs/CALIBRACAO.md`.

## Aviso

Use somente no seu computador. O bot controla o teclado. Para parar na hora, desmarque o AI/Bot Mode ou mova o mouse para o canto superior esquerdo da tela (failsafe do pyautogui).

#3. Apagar o venv antigo
cd "C:\dev\codigo\udemy\day-94\calculo_rex"
Remove-Item -Recurse -Force .\venv -ErrorAction SilentlyContinue
if (Test-Path .\venv) { Write-Host "venv ainda existe: feche o site e rode de novo" -ForegroundColor Red } else { Write-Host "venv antigo apagado" }

#4. Criar o venv novo
py -3.12 -m venv venv
if (!(Test-Path .\venv\Scripts\python.exe)) { python -m venv venv }
Test-Path .\venv\Scripts\python.exe

#5. Ativar o venv e instalar as dependências
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned -Force
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -c "import sys; print(sys.executable)"

#6. Rodar os testes
python -m pytest tests -v

#7. Subir o site
python run.py

