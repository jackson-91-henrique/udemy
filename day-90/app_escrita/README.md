# App Escrita

Aplicativo em que o rascunho **desaparece se você parar de digitar por 5 segundos**. Foi feito para vencer o bloqueio criativo e segue a ideia do *The Most Dangerous Writing App*.

O app roda no navegador. Você executa `python run.py`, um servidor local é iniciado e o site abre automaticamente. O site é o próprio aplicativo: a antiga janela Tkinter foi removida, e as regras são as mesmas.

## Recursos

- Contagem de 5 s que reinicia a cada tecla de escrita, com um único agendamento pendente (`setTimeout` e `clearTimeout`).
- Shift, setas, Ctrl, Alt, Esc e teclas de função não reiniciam a contagem.
- Alerta gradual: nos últimos 2 s, a faixa fica vermelha clara e vai escurecendo até o vermelho profundo. No zero, o texto pisca e some.
- Inspirações para vencer o bloqueio, vindas de `templates/inspiracoes.json` ("Gerar outra").
- Meta de palavras: ao atingi-la, o texto fica seguro e pode ser copiado, baixado ou salvo.
- Modo Hardcore: texto oculto e Backspace desligado.
- Botões: Tentar novamente, Copiar, Baixar .txt e Salvar na pasta (em `instance/rascunhos`).
- Ctrl+S salva o rascunho na pasta, em vez de abrir o "Salvar página" do navegador.

## Estrutura do projeto

```text
app_escrita/
├── app/            Configurações e servidor HTTP (servidor.py, config.py)
├── api/            Rotas da API e serviços: inspirações e rascunhos
├── static/         Arquivos estáticos entregues ao site
│   ├── css/        estilo.css
│   ├── js/         motor.js (regras testáveis) e site.js (página)
│   ├── img/        logo.png
│   ├── favicon/    favicon.ico
│   └── fotos/      fotos para uso futuro
├── templates/      inspiracoes.json (frases editáveis)
├── web/            index.html (a página do aplicativo)
├── docs/           Guia de uso e arquitetura
├── instance/       Dados locais: rascunhos salvos (fora do Git)
├── tests/          Testes automatizados (Python e JavaScript)
├── venv/           Ambiente virtual (criado pelo comando, não vai no zip)
├── run.py          Ponto de entrada: python run.py
├── package.json    Atalho para os testes de JavaScript (npm test)
├── pytest.ini      Configuração dos testes
├── requirements.txt
└── README.md
```

## Como rodar no Windows (PowerShell)

Todos os comandos são executados dentro da pasta `app_escrita`:

```powershell
cd C:\dev\codigo\udemy\day-90\app_escrita
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pytest
python run.py
```

O comando `python run.py` deixa o terminal aberto, porque é ele que mantém o servidor rodando. Para encerrar, pressione Ctrl+C nesse terminal.

Se o PowerShell bloquear a ativação do venv, rode uma vez:

```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned -Force
```

Testes das regras em JavaScript (opcional, precisa do [Node.js](https://nodejs.org)):

```powershell
npm test
```

## Documentação

- [Guia de uso](docs/guia_de_uso.md): como usar, regras, atalhos e solução de problemas.
- [Arquitetura](docs/arquitetura.md): como as partes do projeto se conectam.
