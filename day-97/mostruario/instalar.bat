@echo off
rem Instalador do Mostruario Moderno (Windows).
rem Apaga o venv antigo, cria um novo, instala o requirements.txt, testa o fuso,
rem prepara o banco e verifica o .env. Uso, na pasta do projeto:  .\instalar.bat
setlocal
cd /d "%~dp0"

echo.
echo [1/6] Apagando o venv antigo, se existir...
if exist "venv" rmdir /s /q "venv"
if exist "venv" (
    echo Nao consegui apagar a pasta venv. Feche o PyCharm e outros terminais que usam o venv e rode de novo.
    goto erro
)

echo.
echo [2/6] Criando o venv novo com o Python deste computador...
python -m venv venv
if errorlevel 1 goto erro

echo.
echo [3/6] Instalando as bibliotecas do requirements.txt (inclui stripe e tzdata)...
"venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 goto erro
"venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto erro

echo.
echo [4/6] Testando o fuso de Brasilia (America/Sao_Paulo)...
"venv\Scripts\python.exe" -c "import zoneinfo; print('Fuso OK:', zoneinfo.ZoneInfo('America/Sao_Paulo'))"
if errorlevel 1 (
    echo O fuso America/Sao_Paulo nao foi encontrado mesmo com o tzdata instalado. Mande esta mensagem completa.
    goto erro
)

echo.
echo [5/6] Preparando o banco instance\mostruario.db (cria so se ainda nao existir)...
"venv\Scripts\python.exe" -c "from app import create_app; create_app(); print('Banco OK')"
if errorlevel 1 goto erro

echo.
echo [6/6] Verificando a configuracao do .env...
"venv\Scripts\python.exe" verificar_configuracao.py

echo.
echo Instalacao concluida. Os proximos passos estao no README.md, secao Inicio rapido.
goto fim

:erro
echo.
echo A instalacao parou. Veja a mensagem acima.
endlocal
exit /b 1

:fim
endlocal
