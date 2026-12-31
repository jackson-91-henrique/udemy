# Space Invaders

Jogo clássico feito com **Flask** (backend), **HTML5 Canvas** (jogo) e ranking salvo em **SQLite**.

## Controles

- ← → ou A / D: mover a nave
- Espaço: atirar

## Como executar (PowerShell, a partir da pasta do projeto)

```powershell
python -m venv venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pytest -v
python run.py
```

Depois abra: http://127.0.0.1:5000

Documentação da API: `docs/API.md`.
